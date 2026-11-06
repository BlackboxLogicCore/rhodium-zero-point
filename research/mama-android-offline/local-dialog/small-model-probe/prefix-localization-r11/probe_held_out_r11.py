"""R11 localize the first prefix and cache divergence with a single-tail control."""
import ast,gc,hashlib,json,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/"probe-r11"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    start=time.perf_counter()
    raw=(ROOT/"probe_small_model_e2e_r2.py").read_bytes()
    if hashlib.sha256(raw).hexdigest()!="27d0a5f2aa1a65b114037be5aa8e13627445202925167705192bc01b8c0dec4a":raise RuntimeError("BOOTSTRAP_PIN")
    nodes=[]
    for n in ast.parse(raw.decode().replace('OUT=ROOT/"probe-r2"','OUT=ROOT/"probe-r11"',1)).body:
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
    records=[]
    for model_name,pinpath,pinhash in models[1:]:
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
        case = cases[1]
        ids = case["token_ids"]
        caches = empty()
        def compare(expected, actual):
            delta = np.max(np.abs(expected.astype(np.float64) - actual.astype(np.float64)))
            return dict(byte_equal=expected.tobytes()==actual.tobytes(), max_abs=float(delta))
        def check(reference, reference_cache, candidate, candidate_cache):
            a, b = reference[0,-1,:], candidate[0,-1,:]
            differences = []
            for key in reference_cache:
                stats = compare(reference_cache[key], candidate_cache[key])
                if not stats["byte_equal"]:
                    differences.append(dict(tensor=key, **stats))
            return dict(logits=compare(a,b),top1_equal=int(a.argmax())==int(b.argmax()),cache_differences=differences)
        for n in range(1,len(ids)+1):
            reference, ref_cache = call(ids[:n],empty(),0)
            candidate,caches=call(ids[n-1:n],caches,n-1)
            row = dict(prefix=n,tokenwise=check(reference,ref_cache,candidate,caches))
            if n>1:
                _,prefilled=call(ids[:n-1],empty(),0)
                tail,tail_cache=call(ids[n-1:n],prefilled,n-1)
                row["single_tail"]=check(reference,ref_cache,tail,tail_cache)
            records.append(row)
    report=dict(schema="RHODIUM_PREFIX_LOCALIZATION_R11",scope="WINDOWS_CPU_PUBLIC_FIXTURE_ONLY",
                case=case,model_sha256=models[1][2],runtime=ort.__version__,
                optimization="ORT_DISABLE_ALL",records=records,elapsed_seconds=time.perf_counter()-start,
                source_sha256=digest(pathlib.Path(__file__)))
    with (OUT/"HELD-OUT-VALIDATION.json").open("x",encoding="utf-8") as output:
        json.dump(report,output,indent=2)
    print(json.dumps(dict(prefixes=len(records),elapsed_seconds=report["elapsed_seconds"])),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        (OUT/"ERROR.json").write_text(json.dumps(dict(type=type(e).__name__,message=str(e)))+"\n",encoding="utf-8");raise
