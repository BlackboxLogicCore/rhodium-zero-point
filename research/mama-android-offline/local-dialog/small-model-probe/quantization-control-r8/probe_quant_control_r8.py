"""Finite quantization intervention: one public calibration prefix, no deployment."""
import ast,gc,hashlib,importlib.util,json,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/"probe-r8"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    begin=time.perf_counter()
    helper=ROOT/"quant_control_graph_r8.py"
    if digest(helper)!="950df7950cb575132d2d687a08efe1067a94eda7417c7a68022d073a18321fb8":raise RuntimeError("HELPER_PIN")
    spec=importlib.util.spec_from_file_location("control",helper);q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
    raw=(ROOT/"probe_small_model_e2e_r2.py").read_bytes()
    if hashlib.sha256(raw).hexdigest()!="27d0a5f2aa1a65b114037be5aa8e13627445202925167705192bc01b8c0dec4a":raise RuntimeError("SETUP_PIN")
    nodes=[]
    for n in ast.parse(raw.decode().replace('OUT=ROOT/"probe-r2"','OUT=ROOT/"probe-r8"',1)).body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="model" for t in n.targets):break
        nodes.append(n)
    ns={"__file__":__file__,"__name__":"control_setup"};exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_setup","exec"),ns)
    np,ort=ns["np"],ns["ort"];view=ROOT/"model/rhodium-weight-view-r7-r3.onnx"
    if digest(view)!="89156e40c00f7a18c5456fee4856b6732770c6d26302c5c6d14233ca9aaabece":raise RuntimeError("VIEW_PIN")
    original=view.read_bytes();instrumented,descriptors=q.instrument(original)
    ip=ROOT/"model/rhodium-quant-instrument-r8.onnx"
    with ip.open("xb") as f:f.write(instrumented)
    prior_raw=(ROOT/"probe-r4/CACHE-DIAGNOSTIC.json").read_bytes()
    if hashlib.sha256(prior_raw).hexdigest()!="1989287067f88d555eb8b0bc9099d17914faab350e4bbcd9d523d47bc5101004":raise RuntimeError("INPUT_PIN")
    prior=json.loads(prior_raw);ids=prior["input_token_ids"];extra=prior["appended_token"];config=ns["config"]
    heads=config.get("num_key_value_heads",config["num_attention_heads"]);dim=config["hidden_size"]//config["num_attention_heads"]
    def run(session,tokens,extras=()):
        feeds={}
        for i in session.get_inputs():
            if i.name=="input_ids":feeds[i.name]=np.array([tokens],dtype=np.int64)
            elif i.name=="attention_mask":feeds[i.name]=np.ones((1,len(tokens)),dtype=np.int64)
            elif i.name=="position_ids":feeds[i.name]=np.arange(len(tokens),dtype=np.int64)[None,:]
            elif i.name.startswith("past_key_values."):feeds[i.name]=np.zeros((1,heads,0,dim),dtype=np.float16 if i.type=="tensor(float16)" else np.float32)
            else:raise RuntimeError("INPUT")
        return session.run(["logits"]+list(extras),feeds)
    names=[v for n in descriptors for v in n["outputs"][1:]]
    session=ort.InferenceSession(str(ip),sess_options=ns["opts"],providers=["CPUExecutionProvider"])
    results=run(session,ids,names);base=results[0][:,:30,:]
    original_base_sha=hashlib.sha256(base.astype("<f4",copy=False).tobytes()).hexdigest()
    calibration={}
    for i,n in enumerate(descriptors):
        scale,zero=results[1+2*i:3+2*i]
        if scale.shape!=() or scale.dtype!=np.float32 or zero.shape!=() or zero.dtype!=np.uint8:raise RuntimeError("SCALAR_TYPE")
        calibration[n["outputs"][1]]={"scale_f32le":scale.tobytes().hex(),"zero_u8":zero.tobytes().hex(),"zero_output":n["outputs"][2]}
    del results,base
    results=run(session,ids+[extra],names);original_extended_sha=hashlib.sha256(results[0][:,:30,:].astype("<f4",copy=False).tobytes()).hexdigest()
    changes={"scale":0,"zero":0}
    for i,n in enumerate(descriptors):
        scale,zero=results[1+2*i:3+2*i];c=calibration[n["outputs"][1]]
        changes["scale"]+=int(scale.tobytes().hex()!=c["scale_f32le"]);changes["zero"]+=int(zero.tobytes().hex()!=c["zero_u8"])
    transparent=original_base_sha==prior["repeated_identical_full_input"]["left_sha256"] and original_extended_sha==prior["no_cache_future_token_prefix"]["right_sha256"]
    (OUT/"CALIBRATION.json").write_text(json.dumps({"calibration_prefix":ids,"parameters":calibration,"extended_parameter_changes":changes,"instrumentation_preserves_r4_logits":transparent},indent=2)+"\n")
    del results,session;gc.collect()
    if not transparent:raise RuntimeError("INSTRUMENTATION_CHANGED_LOGITS")
    frozen=q.freeze(original,calibration);fp=ROOT/"model/rhodium-fixed-quant-control-r8.onnx"
    with fp.open("xb") as f:f.write(frozen)
    session=ort.InferenceSession(str(fp),sess_options=ns["opts"],providers=["CPUExecutionProvider"])
    base=run(session,ids)[0][:,:30,:];extended=run(session,ids+[extra])[0][:,:30,:]
    b=base.astype("<f4",copy=False).tobytes();e=extended.astype("<f4",copy=False).tobytes()
    with (OUT/"FIXED-BASE.f32le").open("xb") as f:f.write(b)
    with (OUT/"FIXED-EXTENDED-PREFIX.f32le").open("xb") as f:f.write(e)
    baseline_equal=hashlib.sha256(b).hexdigest()==original_base_sha
    report={"schema":"RHODIUM_FIXED_QUANT_COUNTEREXPERIMENT_R8","status":"MEASURED_SINGLE_PREFIX_CONTROL_NOT_MODEL_ACCEPTANCE","baseline_byte_equal_to_original":baseline_equal,
        "instrumented_original_hashes":{"base":original_base_sha,"extended":original_extended_sha},"fixed_hashes":{"base":hashlib.sha256(b).hexdigest(),"extended":hashlib.sha256(e).hexdigest()},
        "fixed_prefix_byte_equal":b==e,"fixed_prefix_max_abs":float(np.max(np.abs(base.astype(np.float64)-extended.astype(np.float64)))),
        "fixed_prefix_same_top1":int(np.sum(np.argmax(base,axis=-1)==np.argmax(extended,axis=-1))),"extended_dynamic_parameter_changes":changes,
        "calibrated_nodes":len(calibration),"instrumented_model_sha256":digest(ip),"fixed_model_sha256":digest(fp),"fixed_model_bytes":len(frozen),
        "original_model_sha256":digest(ROOT/"model/model_int8.onnx"),"source_view_sha256":digest(view),"elapsed_seconds":time.perf_counter()-begin,
        "source_sha256":digest(pathlib.Path(__file__)),"generated_response_test":False,"owner_data_used":False,"core_access":False,"persistent_service":False,
        "calibration_generalization_proven":False,"neural_reference_runtime_independent":False,"device_acceptance":False}
    (OUT/"COUNTEREXPERIMENT.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as exc:
        (OUT/"ERROR.json").write_text(json.dumps({"type":type(exc).__name__,"message":str(exc)})+"\n");raise
