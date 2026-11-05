"""Finite real-model validation of external-weight view, no service start."""
import ast,hashlib,importlib.util,json,pathlib,sys,time
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/"probe-r7-r3"
def main():
    start=time.perf_counter()
    helper=ROOT/"external_weight_view_r7.py"
    if hashlib.sha256(helper.read_bytes()).hexdigest()!="520b4239a7d7b1e3dd503a43449308653c73e79c3c027d335a3e8fcee850e6d7":raise RuntimeError("HELPER_PIN")
    raw=(ROOT/"probe_small_model_e2e_r2.py").read_bytes()
    if hashlib.sha256(raw).hexdigest()!="27d0a5f2aa1a65b114037be5aa8e13627445202925167705192bc01b8c0dec4a":raise RuntimeError("SETUP_PIN")
    code=raw.decode().replace('OUT=ROOT/"probe-r2"','OUT=ROOT/"probe-r7-r3"',1)
    nodes=[]
    for n in ast.parse(code).body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="model" for t in n.targets):break
        nodes.append(n)
    ns={"__file__":__file__,"__name__":"r7_setup"}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_setup","exec"),ns)
    spec=importlib.util.spec_from_file_location("weight_view",helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    original=ROOT/"model/model_int8.onnx"
    view=ROOT/"model/rhodium-weight-view-r7-r3.onnx"
    receipt=module.create_view(original,view,"a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc")
    (OUT/"VIEW-RECEIPT.json").write_text(json.dumps(receipt,indent=2)+"\n")
    np=ns["np"];ort=ns["ort"]
    loaded=time.perf_counter()
    model=ort.InferenceSession(str(view),sess_options=ns["opts"],providers=["CPUExecutionProvider"])
    load_seconds=time.perf_counter()-loaded
    prior_raw=(ROOT/"probe-r4/CACHE-DIAGNOSTIC.json").read_bytes()
    if hashlib.sha256(prior_raw).hexdigest()!="1989287067f88d555eb8b0bc9099d17914faab350e4bbcd9d523d47bc5101004":raise RuntimeError("PRIOR_PIN")
    prior=json.loads(prior_raw);ids=prior["input_token_ids"];token=prior["appended_token"]
    config=ns["config"];heads=config.get("num_key_value_heads",config["num_attention_heads"]);dim=config["hidden_size"]//config["num_attention_heads"]
    rows=[]
    for name,seq,expected in [("PREFIX-30-LOGITS.f32le",ids,prior["repeated_identical_full_input"]["left_sha256"]),("EXTENDED-PREFIX-LOGITS.f32le",ids+[token],prior["no_cache_future_token_prefix"]["right_sha256"])]:
        feeds={}
        for i in model.get_inputs():
            if i.name=="input_ids":feeds[i.name]=np.array([seq],dtype=np.int64)
            elif i.name=="attention_mask":feeds[i.name]=np.ones((1,len(seq)),dtype=np.int64)
            elif i.name=="position_ids":feeds[i.name]=np.arange(len(seq),dtype=np.int64)[None,:]
            elif i.name.startswith("past_key_values."):feeds[i.name]=np.zeros((1,heads,0,dim),dtype=np.float16 if i.type=="tensor(float16)" else np.float32)
            else:raise RuntimeError("INPUT")
        logits=model.run(["logits"],feeds)[0][:,:len(ids),:]
        if logits.dtype!=np.float32 or logits.shape!=(1,30,49152):raise RuntimeError("OUTPUT_SHAPE")
        data=logits.astype("<f4",copy=False).tobytes()
        actual=hashlib.sha256(data).hexdigest()
        (OUT/name).write_bytes(data)
        rows.append({"path":name,"bytes":len(data),"shape":list(logits.shape),"sha256":actual,"expected_r4_sha256":expected,"match":actual==expected})
    if module.digest_file(original)!=receipt["source_sha256"]:raise RuntimeError("ORIGINAL_CHANGED")
    report={"schema":"RHODIUM_REAL_EXTERNAL_WEIGHT_VIEW_R7","status":"PASS_TWO_REAL_MODEL_VIEW_LOGIT_INPUTS_ONLY" if all(x["match"] for x in rows) else "LOGIT_MISMATCH",
        "model_sha256":receipt["source_sha256"],"view_sha256":receipt["view_sha256"],"view_bytes":receipt["view_bytes"],"tensors":len(receipt["tensors"]),
        "external_weight_bytes":sum(x["bytes"] for x in receipt["tensors"]),"logits":rows,"load_seconds":load_seconds,"elapsed_seconds":time.perf_counter()-start,
        "providers":model.get_providers(),"runtime_version":ort.__version__,"source_sha256":hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
        "owner_data_used":False,"core_access":False,"original_mutated":False,"generated_response_test":False,"device_acceptance":False,"persistent_service":False}
    (OUT/"REAL-MODEL-VERIFICATION.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report),flush=True)
    if not all(x["match"] for x in rows):raise RuntimeError("LOGIT_MISMATCH")
if __name__=="__main__":
    try:main()
    except Exception as exc:
        (OUT/"ERROR.json").write_text(json.dumps({"type":type(exc).__name__,"message":str(exc),"source_sha256":hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()})+"\n")
        raise
