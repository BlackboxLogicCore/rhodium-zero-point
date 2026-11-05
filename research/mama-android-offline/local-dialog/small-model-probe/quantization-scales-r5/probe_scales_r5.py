"""Expose scalar quantization scales in a separate derivative; preserve originals."""
import ast, hashlib, json, mmap, pathlib, shutil, time
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'probe-r5'


def load_wire_reader():
    raw = (ROOT/'probe_cache_r4.py').read_bytes()
    if hashlib.sha256(raw).hexdigest() != '4c517b1503e991d79f15bc65dc21842bd174473be6ce9cb1122641469dd8d42f':
        raise RuntimeError('WIRE_READER_PIN')
    nodes = [n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in ('varint','fields')]
    ns = {}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned_wire_reader','exec'),ns)
    return ns['fields']


def encode_varint(n):
    if not isinstance(n,int) or not 0 <= n < (1<<64):raise ValueError('UINT64')
    result=bytearray()
    while n>127:result.append((n&127)|128);n>>=7
    result.append(n)
    return bytes(result)


def message_field(number,payload):
    return encode_varint((number<<3)|2)+encode_varint(len(payload))+payload


def scalar_float_output(name):
    # Graph.output -> ValueInfo(name,type) -> TypeProto.tensor -> elem_type FLOAT,
    # empty TensorShapeProto denotes a scalar. Normative ONNX schema.
    tensor=b'\x08\x01'+message_field(2,b'')
    return message_field(12,message_field(1,name.encode())+message_field(2,message_field(1,tensor)))


def append_scale_outputs(original,destination,fields):
    with original.open('rb') as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as buf:
        prior=0;graph=None
        for n,w,a,b in fields(buf,0,len(buf)):
            if n==7 and w==2:
                if graph is not None:raise ValueError('MULTIPLE_GRAPHS')
                graph=(prior,a,b)
            prior=b
        if graph is None:raise ValueError('MISSING_GRAPH')
        header,a,b=graph;scales=[]
        for n,w,x,y in fields(buf,a,b):
            if n!=1 or w!=2:continue
            node=list(fields(buf,x,y))
            op=[bytes(buf[u:v]).decode() for k,t,u,v in node if k==4 and t==2]
            domain=[bytes(buf[u:v]).decode() for k,t,u,v in node if k==7 and t==2]
            if op!=['DynamicQuantizeLinear'] or domain not in ([],['']):continue
            outputs=[bytes(buf[u:v]).decode() for k,t,u,v in node if k==2 and t==2]
            if len(outputs)!=3:raise ValueError('DQL_OUTPUTS')
            scales.append(outputs[1])
        if len(scales)!=120 or len(set(scales))!=120:raise ValueError('EXPECTED_120_UNIQUE_SCALES')
        addition=b''.join(scalar_float_output(n) for n in scales)
        if shutil.disk_usage(destination.parent).free < len(buf)+len(addition)+268435456:
            raise RuntimeError('DERIVATIVE_DISK_RESERVE')
        with destination.open('xb') as target:
            def copy(start,end):
                for p in range(start,end,1048576):target.write(buf[p:min(end,p+1048576)])
            copy(0,header)
            target.write(encode_varint((7<<3)|2)+encode_varint(b-a+len(addition)))
            copy(a,b);target.write(addition);copy(b,len(buf))
    return scales


def setup():
    raw=(ROOT/'probe_small_model_e2e_r2.py').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='27d0a5f2aa1a65b114037be5aa8e13627445202925167705192bc01b8c0dec4a':
        raise RuntimeError('SETUP_PIN')
    source=raw.decode().replace('OUT=ROOT/"probe-r2"','OUT=ROOT/"probe-r5"',1)
    prefix=[]
    for node in ast.parse(source).body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='model' for t in node.targets):break
        prefix.append(node)
    ns={'__file__':__file__,'__name__':'r5_setup'}
    exec(compile(ast.Module(body=prefix,type_ignores=[]),'pinned_setup_before_model','exec'),ns)
    return ns


def main():
    begin=time.perf_counter();ns=setup();np=ns['np'];ort=ns['ort']
    original=ROOT/'model/model_int8.onnx';derived=OUT/'model-with-scale-outputs.onnx'
    scales=append_scale_outputs(original,derived,load_wire_reader())
    model=ort.InferenceSession(str(derived),sess_options=ns['opts'],providers=['CPUExecutionProvider'])
    inputs=model.get_inputs()
    prior=json.loads((ROOT/'probe-r4/CACHE-DIAGNOSTIC.json').read_bytes())
    ids=prior['input_token_ids'];forced=prior['appended_token']
    def run(tokens):
        feeds={}
        heads=ns['config'].get('num_key_value_heads',ns['config']['num_attention_heads'])
        dim=ns['config']['hidden_size']//ns['config']['num_attention_heads']
        for i in inputs:
            if i.name=='input_ids':feeds[i.name]=np.array([tokens],dtype=np.int64)
            elif i.name=='attention_mask':feeds[i.name]=np.ones((1,len(tokens)),dtype=np.int64)
            elif i.name=='position_ids':feeds[i.name]=np.arange(len(tokens),dtype=np.int64)[None,:]
            elif i.name.startswith('past_key_values.'):
                feeds[i.name]=np.zeros((1,heads,0,dim),dtype=np.float16 if i.type=='tensor(float16)' else np.float32)
            else:raise RuntimeError('GRAPH_INPUT')
        # Avoid transferring unneeded KV outputs; all graph computation is unchanged.
        result=model.run(['logits']+scales,feeds)
        values=[]
        for name,value in zip(scales,result[1:]):
            if value.shape!=() or value.dtype!=np.float32 or not np.isfinite(value) or float(value)<=0:
                raise RuntimeError('INVALID_SCALAR_SCALE')
            values.append({'name':name,'float32_le_hex':value.tobytes().hex(),'value':float(value)})
        return result[0],values
    base,base_scales=run(ids);extended,extended_scales=run(ids+[forced])
    sha=lambda b:hashlib.sha256(b).hexdigest()
    base_sha=sha(base.tobytes());extended_sha=sha(extended[:,:len(ids),:].tobytes())
    transparent=(base_sha==prior['repeated_identical_full_input']['left_sha256'] and
                 extended_sha==prior['no_cache_future_token_prefix']['right_sha256'])
    rows=[{'name':a['name'],'base':a,'extended':b,'same_bytes':a['float32_le_hex']==b['float32_le_hex']} for a,b in zip(base_scales,extended_scales)]
    report={'schema':'RHODIUM_QUANTIZATION_SCALES_R5','status':'INSTRUMENTED_DIAGNOSTIC_NOT_ACCEPTANCE',
            'model_sha256':ns['digest'](original),'derivative_sha256':ns['digest'](derived),
            'derivative_bytes':derived.stat().st_size,'original_logits_byte_exact_to_r4':transparent,
            'base_logits_sha256':base_sha,'extended_prefix_logits_sha256':extended_sha,
            'changed_scales':sum(not r['same_bytes'] for r in rows),'scales':rows,
            'input_token_ids':ids,'appended_token':forced,'elapsed_seconds':time.perf_counter()-begin,
            'source_sha256':sha(pathlib.Path(__file__).read_bytes()),'original_model_mutated':False,
            'owner_data_used':False,'core_access':False,'generated_response_test':False}
    (OUT/'SCALE-DIAGNOSTIC.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('scales','input_token_ids')}),flush=True)
    if not transparent:raise RuntimeError('INSTRUMENTATION_CHANGED_ORIGINAL_LOGITS')


if __name__=='__main__':main()
