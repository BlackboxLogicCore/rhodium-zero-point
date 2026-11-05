"""Read selected graph structure without loading weights into a runtime."""
import ast, collections, hashlib, json, mmap, pathlib
ROOT = pathlib.Path(__file__).resolve().parent
source = (ROOT/'probe_cache_r4.py').read_bytes()
if hashlib.sha256(source).hexdigest() != '4c517b1503e991d79f15bc65dc21842bd174473be6ce9cb1122641469dd8d42f':
    raise RuntimeError('SOURCE_PIN')
tree = ast.parse(source.decode())
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('varint','fields','graph_ops')]
ns = {'collections': collections, 'mmap': mmap}
exec(compile(ast.Module(body=nodes, type_ignores=[]), 'pinned_wire_functions', 'exec'), ns)
fields, varint = ns['fields'], ns['varint']
path = ROOT/'model/model_int8.onnx'
attention = []
with path.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as buf:
    graph = [(a,b) for n,w,a,b in fields(buf,0,len(buf)) if n==7 and w==2][0]
    for n,w,a,b in fields(buf,*graph):
        if n!=1 or w!=2:continue
        item = list(fields(buf,a,b))
        strings = {n2:bytes(buf[a2:b2]).decode() for n2,w2,a2,b2 in item if w2==2 and n2 in (3,4,7)}
        if strings.get(4)!='GroupQueryAttention':continue
        attrs = {}
        for n2,w2,a2,b2 in item:
            if n2!=5 or w2!=2:continue
            pieces = list(fields(buf,a2,b2))
            name = next(bytes(buf[x:y]).decode() for k,v,x,y in pieces if k==1 and v==2)
            ints = [varint(buf,x,y)[0] for k,v,x,y in pieces if k==3 and v==0]
            attrs[name] = ints[0] if ints else 'NON_INTEGER_ATTRIBUTE'
        attention.append({'name':strings.get(3), 'domain':strings.get(7), 'attributes':attrs,
                          'inputs':[bytes(buf[x:y]).decode() for k,v,x,y in item if k==1 and v==2]})
report={'schema':'RHODIUM_GRAPH_INSPECTION_R4','attention_nodes':attention,
        'main_graph_ops':ns['graph_ops'](path),'source_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
        'inference_executed':False,'model_mutated':False}
(ROOT/'probe-r4'/'GRAPH-STRUCTURE.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'attention_nodes':len(attention),'attribute_sets':[dict(x) for x in {tuple(sorted(n['attributes'].items())) for n in attention}]}))
