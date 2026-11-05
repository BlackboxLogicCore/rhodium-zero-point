"""Cache/reference and English control. No repeated four-case acceptance run."""
import ast,hashlib,json,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent
source=(ROOT/"probe_small_model_e2e_r2.py").read_bytes()
if hashlib.sha256(source).hexdigest()!="27d0a5f2aa1a65b114037be5aa8e13627445202925167705192bc01b8c0dec4a":raise RuntimeError("PINNED_PROBE_SOURCE_CHANGED")
text=source.decode("utf-8").replace('OUT=ROOT/"probe-r2"','OUT=ROOT/"probe-r3"',1)
tree=ast.parse(text);prefix=[]
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="alias" for t in node.targets):break
    prefix.append(node)
scope={"__file__":__file__,"__name__":"rhodium_neural_control"}
exec(compile(ast.Module(body=prefix,type_ignores=[]),"pinned_model_setup","exec"),scope)
np=scope["np"];model=scope["model"];tokenizer=scope["tokenizer"]
inputs=scope["inputs"];names=scope["output_names"];stop=scope["stop"]
def blank_cache():
    return {i.name:np.zeros((1,scope["kv_heads"],0,scope["head_dim"]),dtype=np.float16 if i.type=="tensor(float16)" else np.float32) for i in inputs if i.name.startswith("past_key_values.")}
def forward(ids,caches,past):
    data=np.array([ids],dtype=np.int64);feeds=dict(caches)
    for i in inputs:
        if i.name=="input_ids":feeds[i.name]=data
        elif i.name=="attention_mask":feeds[i.name]=np.ones((1,past+len(ids)),dtype=np.int64)
        elif i.name=="position_ids":feeds[i.name]=np.arange(past,past+len(ids),dtype=np.int64)[None,:]
        elif i.name not in feeds:raise RuntimeError("GRAPH_INPUT")
    raw=model.run(None,feeds);out=dict(zip(names,raw))
    cache={k:out[k.replace("past_key_values.","present.",1)] for k in caches}
    return out["logits"][0,-1].astype(np.float64),cache
messages=[{"role":"system","content":"You are a helpful assistant."},{"role":"user","content":"What is gravity? Answer in one short sentence."}]
prompt="".join("<|im_start|>"+m["role"]+"\n"+m["content"]+"<|im_end|>\n" for m in messages)+"<|im_start|>assistant\n"
ids=tokenizer.encode(prompt,add_special_tokens=False).ids
begin=time.perf_counter();first,cache=forward(ids,blank_cache(),0)
forced=tokenizer.encode("The",add_special_tokens=False).ids[0]
cached,_=forward([forced],cache,len(ids));full,_=forward(ids+[forced],blank_cache(),0)
cosine=float(np.dot(cached,full)/(np.linalg.norm(cached)*np.linalg.norm(full)))
numerical={"forced_token":forced,"prefix_tokens":len(ids),"cached_top1":int(np.argmax(cached)),"full_top1":int(np.argmax(full)),"same_top1":bool(np.argmax(cached)==np.argmax(full)),"cosine":cosine,"max_absolute_difference":float(np.max(np.abs(cached-full))),"scope":"ONE_TEACHER_FORCED_STEP_NOT_UNIVERSAL_CACHE_EQUIVALENCE"}
def decode(use_cache):
    current=list(ids);cache=blank_cache();past=0;generated=[];finish="length";start=time.perf_counter()
    for _ in range(32):
        if time.perf_counter()-start>40:raise RuntimeError("CONTROL_DEADLINE")
        logits,new_cache=forward(current,cache,past)
        token=int(np.argmax(logits))
        if token in stop:finish="stop";break
        generated.append(token)
        if use_cache:
            past+=len(current);current=[token];cache=new_cache
        else:
            current=ids+generated;past=0;cache=blank_cache()
    return {"text":tokenizer.decode(generated,skip_special_tokens=True),"tokens":generated,"finish_reason":finish,"seconds":time.perf_counter()-start}
cached_result=decode(True);full_result=decode(False)
report={"schema":"RHODIUM_NEURAL_CONTROL_V1","status":"DIFFERENTIAL_AND_LANGUAGE_CONTROL_MEASURED_NOT_DEVICE_ACCEPTANCE","model_sha256":scope["receipt"]["model_objects"]["onnx/model_int8.onnx"]["sha256"],"numerical":numerical,"messages":messages,"decoding":"GREEDY_ENGLISH_SYSTEM_32_TOKENS_DIFFERENT_FROM_R2","cached":cached_result,"full_recompute":full_result,"same_generated_tokens":cached_result["tokens"]==full_result["tokens"],"elapsed_seconds":time.perf_counter()-begin,"http_transport_test":False,"owner_data_used":False,"core_access":False,"source_sha256":hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()}
(ROOT/"probe-r3"/"NEURAL-CONTROL.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,ensure_ascii=True),flush=True)
