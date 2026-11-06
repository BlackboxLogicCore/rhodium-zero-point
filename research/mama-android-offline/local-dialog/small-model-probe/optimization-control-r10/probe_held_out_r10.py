"""R9 finite held-out prompt and cache-partition validation; no deployment."""
import ast,gc,hashlib,json,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/"probe-r10"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    start=time.perf_counter()
    raw=(ROOT/"probe_small_model_e2e_r2.py").read_bytes()
    if hashlib.sha256(raw).hexdigest()!="27d0a5f2aa1a65b114037be5aa8e13627445202925167705192bc01b8c0dec4a":raise RuntimeError("BOOTSTRAP_PIN")
    nodes=[]
    for n in ast.parse(raw.decode().replace('OUT=ROOT/"probe-r2"','OUT=ROOT/"probe-r10"',1)).body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="model" for t in n.targets):break
        nodes.append(n)
    ns={"__file__":__file__,"__name__":"r9_pinned_setup"}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_setup","exec"),ns)
    np,ort,tok,config=ns["np"],ns["ort"],ns["tokenizer"],ns["config"]
    ns["opts"].graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    models=[("dynamic","model/rhodium-weight-view-r7-r3.onnx","89156e40c00f7a18c5456fee4856b6732770c6d26302c5c6d14233ca9aaabece"),
            ("fixed_r8","model/rhodium-fixed-quant-control-r8.onnx","cb8df38ff6027d6e5782d572c29386bd1cb8dd77247575b401305f786da620a7")]
    for _,p,h in models:
        if digest(ROOT/p)!=h:raise RuntimeError("MODEL_VIEW_PIN")
    heads=config.get("num_key_value_heads",config["num_attention_heads"])
    dim=config["hidden_size"]//config["num_attention_heads"]
    fixtures=[
      ("de_codeword",[("user","Merke dir das Kennwort BIRKE. Antworte nur mit diesem Wort.")]),
      ("en_arithmetic",[("user","What is two plus three? Reply with the number only.")]),
      ("de_history",[("user","Mein Testwort lautet WOLKE."),("assistant","WOLKE"),("user","Welches Testwort habe ich genannt?")])]
    cases=[]
    for name,msgs in fixtures:
        prompt="".join("<|im_start|>"+role+"\n"+text+"<|im_end|>\n" for role,text in msgs)+"<|im_start|>assistant\n"
        ids=tok.encode(prompt,add_special_tokens=False).ids
        extra=tok.encode(" The",add_special_tokens=False).ids
        if not 2<=len(ids)<=96 or not extra:raise RuntimeError("FIXTURE_BOUND")
        cases.append(dict(name=name,messages=msgs,rendered_prompt=prompt,token_ids=ids,extra_token=extra[0]))
    def save(model,case,kind,a):
        a=np.ascontiguousarray(a,dtype="<f4")
        if a.shape!=(49152,) or not np.isfinite(a).all():raise RuntimeError("LOGIT_SHAPE_FINITE")
        b=a.tobytes();name=model+"--"+case+"--"+kind+".f32le"
        with (OUT/name).open("xb") as f:f.write(b)
        return dict(path=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),argmax=int(np.argmax(a))),a
    records=[]
    for model_name,pinpath,pinhash in models:
        session=ort.InferenceSession(str(ROOT/pinpath),sess_options=ns["opts"],providers=["CPUExecutionProvider"])
        ins=session.get_inputs();output_names=[o.name for o in session.get_outputs()]
        if "logits" not in output_names:raise RuntimeError("LOGITS")
        def call(tokens,caches,past):
            feeds=dict(caches)
            for i in ins:
                if i.name=="input_ids":feeds[i.name]=np.array([tokens],dtype=np.int64)
                elif i.name=="attention_mask":feeds[i.name]=np.ones((1,past+len(tokens)),dtype=np.int64)
                elif i.name=="position_ids":feeds[i.name]=np.arange(past,past+len(tokens),dtype=np.int64)[None,:]
                elif i.name not in feeds:raise RuntimeError("INPUT")
            result=session.run(None,feeds);out=dict(zip(output_names,result))
            logits=out["logits"]
            if logits.shape!=(1,len(tokens),49152) or not np.isfinite(logits).all():raise RuntimeError("OUTPUT_SHAPE_FINITE")
            new={}
            for i in ins:
                if i.name.startswith("past_key_values."):
                    a=out[i.name.replace("past_key_values.","present.",1)]
                    if a.shape!=(1,heads,past+len(tokens),dim) or not np.isfinite(a).all():raise RuntimeError("CACHE_SHAPE_FINITE")
                    new[i.name]=a
            return logits,new
        def empty():
            return {i.name:np.zeros((1,heads,0,dim),dtype=np.float16 if i.type=="tensor(float16)" else np.float32) for i in ins if i.name.startswith("past_key_values.")}
        def run_chunks(tokens,sizes):
            if sum(sizes)!=len(tokens) or any(n<=0 for n in sizes):raise RuntimeError("PARTITION")
            caches=empty();past=0
            for n in sizes:
                logits,caches=call(tokens[past:past+n],caches,past);past+=n
            return logits[0,-1,:].copy()
        for case in cases:
            t=time.perf_counter();ids=case["token_ids"];n=len(ids)
            base=run_chunks(ids,[n]);outputs={}
            outputs["base"],_=save(model_name,case["name"],"base",base)
            full,_=call(ids+[case["extra_token"]],empty(),0)
            outputs["extended_prefix"],extended=save(model_name,case["name"],"extended_prefix",full[0,n-1,:]);del full
            comparisons=[]
            for name,sizes in [("split_first",[1,n-1]),("split_half",[n//2,n-n//2]),("tokenwise",[1]*n)]:
                arr=run_chunks(ids,sizes);outputs[name],arr=save(model_name,case["name"],name,arr)
                delta=np.abs(base.astype(np.float64)-arr.astype(np.float64))
                comparisons.append(dict(kind=name,partition=sizes,max_abs=float(delta.max()),direct_byte_equal=base.tobytes()==arr.tobytes(),same_top1=bool(np.argmax(base)==np.argmax(arr)),within_1e_4=bool(delta.max()<=1e-4)))
            delta=np.abs(base.astype(np.float64)-extended.astype(np.float64))
            rec=dict(model=model_name,case=case["name"],tokens=n,outputs=outputs,prefix=dict(max_abs=float(delta.max()),direct_byte_equal=base.tobytes()==extended.tobytes(),same_top1=bool(np.argmax(base)==np.argmax(extended))),cache_comparisons=comparisons,elapsed_seconds=time.perf_counter()-t)
            records.append(rec)
            (OUT/"PARTIAL.json").write_text(json.dumps(dict(cases=cases,records=records),indent=2),encoding="utf-8")
        del session,call,ins;gc.collect()
    report=dict(schema="RHODIUM_HELD_OUT_CACHE_VALIDATION_R10",status="MEASURED_NOT_DIALOGUE_OR_MODEL_ACCEPTANCE",hypothesis="Disabling ONNX Runtime graph optimization changes the observed cache-partition discrepancy",graph_optimization="ORT_DISABLE_ALL",cache_absolute_tolerance=1e-4,fixtures=cases,records=records,models=[dict(name=n,path=p,sha256=h) for n,p,h in models],source_sha256=digest(pathlib.Path(__file__)),elapsed_seconds=time.perf_counter()-start,original_model_sha256=digest(ROOT/"model/model_int8.onnx"),runtime=ort.__version__,generated_response_test=False,owner_data_used=False,core_access=False,persistent_service=False,device_acceptance=False,neural_reference_runtime_independent=False)
    (OUT/"HELD-OUT-VALIDATION.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(status=report["status"],records=len(records),elapsed_seconds=report["elapsed_seconds"],results=[dict(model=r["model"],case=r["case"],prefix=r["prefix"],cache=r["cache_comparisons"]) for r in records])),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        (OUT/"ERROR.json").write_text(json.dumps(dict(type=type(e).__name__,message=str(e)))+"\n",encoding="utf-8");raise
