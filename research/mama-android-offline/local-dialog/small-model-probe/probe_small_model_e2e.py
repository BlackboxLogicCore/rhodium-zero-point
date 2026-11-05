"""Finite research inference with public prompts only. No owner/core access."""
import ast,hashlib,http.client,importlib.util,json,pathlib,re,secrets,sys,threading,time,zipfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=pathlib.Path(__file__).resolve().parent
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while b:=f.read(1048576):h.update(b)
    return h.hexdigest()
def stage(name):
    (ROOT/"STAGE.json").write_text(json.dumps({"stage":name,"time":time.time()}),encoding="utf-8")
stage("VERIFY_INPUTS")
receipt=json.loads((ROOT/"INPUT-RECEIPT.json").read_text(encoding="utf-8-sig"))
for name,item in receipt["model_objects"].items():
    if digest(ROOT/"model"/pathlib.PurePosixPath(name).name)!=item["sha256"]:raise RuntimeError("MODEL_OBJECT_HASH")
for wheel in receipt["wheels"]:
    p=ROOT/"wheels"/wheel["name"]
    if digest(p)!=wheel["sha256"]:raise RuntimeError("WHEEL_HASH")
    with zipfile.ZipFile(p) as z:
        for e in z.infolist():
            if e.is_dir():continue
            if (ROOT/"runtime"/e.filename).read_bytes()!=z.read(e):raise RuntimeError("RUNTIME_EXTRACTION_BYTES")
sys.path.insert(0,str(ROOT/"runtime"))
stage("IMPORT_RUNTIME")
import numpy as np
import onnxruntime as ort
ort.disable_telemetry_events()
from tokenizers import Tokenizer
candidate_root=pathlib.Path(r"D:\Rhodium-Tests\OWNER-DIALOG-MODEL-INTEGRATION-20261105-R1\candidate-r2")
pins={"local_model_dialog.py":"bea74525a028506c15bbd2c7bd7b575bbcd4569cbcbc07bcac9f311bb7f3483e","session_model_dialog.py":"53b9c889a915d131cefbd7c64bcedff77c84f2d74b77730dd50b8716e6c3cde5","rhodium_owner_dialog.py":"56824cb6cad55a6b88a9b53243bc69b93ac2e2b4927174485cee4d2fb55ea74c"}
for name,pin in pins.items():
    if digest(candidate_root/name)!=pin:raise RuntimeError("CANDIDATE_SOURCE_HASH")
sys.path.insert(0,str(candidate_root))
import local_model_dialog as client_module
from session_model_dialog import SessionModelDialog
config=json.loads((ROOT/"model/config.json").read_text())
generation=json.loads((ROOT/"model/generation_config.json").read_text())
tokenizer_config=json.loads((ROOT/"model/tokenizer_config.json").read_text())
tokenizer=Tokenizer.from_file(str(ROOT/"model/tokenizer.json"))
if "<|im_start|>" not in tokenizer_config.get("chat_template",""):raise RuntimeError("UNSUPPORTED_CHAT_TEMPLATE")
opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
opts.enable_cpu_mem_arena=False;opts.enable_mem_pattern=False
opts.add_session_config_entry("session.disable_prepacking","1")
opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
stage("LOAD_REAL_MODEL")
started=time.perf_counter()
model=ort.InferenceSession(str(ROOT/"model/model_int8.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
load_seconds=time.perf_counter()-started
inputs=model.get_inputs();output_names=[o.name for o in model.get_outputs()]
graph={"inputs":[{"name":i.name,"type":i.type,"shape":i.shape} for i in inputs],"outputs":output_names,"providers":model.get_providers()}
(ROOT/"GRAPH-INTERFACE.json").write_text(json.dumps(graph,indent=2)+"\n",encoding="utf-8")
eos=generation.get("eos_token_id",config.get("eos_token_id"));stop=set(eos if isinstance(eos,list) else [eos])
stop.add(tokenizer.token_to_id("<|im_end|>"));stop.discard(None)
kv_heads=config.get("num_key_value_heads",config["num_attention_heads"])
head_dim=config["hidden_size"]//config["num_attention_heads"]
trace=[];inference_errors=[];compute_lock=threading.Lock()
def generate(messages,max_tokens):
    if not isinstance(messages,list) or not 1<=len(messages)<=32:raise ValueError("MESSAGES")
    prompt=""
    for m in messages:
        if m.get("role") not in ("system","user","assistant") or not isinstance(m.get("content"),str):raise ValueError("ROLE")
        prompt+="<|im_start|>"+m["role"]+"\n"+m["content"]+"<|im_end|>\n"
    prompt+="<|im_start|>assistant\n"
    ids=tokenizer.encode(prompt,add_special_tokens=False).ids
    if not 1<=len(ids)<=256 or not 1<=max_tokens<=256:raise ValueError("CONTEXT_LIMIT")
    caches={}
    for i in inputs:
        if i.name.startswith("past_key_values."):
            dtype=np.float16 if i.type=="tensor(float16)" else np.float32
            caches[i.name]=np.zeros((1,kv_heads,0,head_dim),dtype=dtype)
    generated=[];past_length=0;current=np.array([ids],dtype=np.int64)
    random=np.random.default_rng(20261105);finish="length";t=time.perf_counter()
    for _ in range(max_tokens):
        if time.perf_counter()-t>25:raise RuntimeError("GENERATION_DEADLINE")
        feeds=dict(caches)
        for i in inputs:
            if i.name=="input_ids":feeds[i.name]=current
            elif i.name=="attention_mask":feeds[i.name]=np.ones((1,past_length+current.shape[1]),dtype=np.int64)
            elif i.name=="position_ids":feeds[i.name]=np.arange(past_length,past_length+current.shape[1],dtype=np.int64)[None,:]
            elif i.name not in feeds:raise RuntimeError("UNSUPPORTED_GRAPH_INPUT")
        result=model.run(None,feeds);out=dict(zip(output_names,result))
        logits=out["logits"][0,-1].astype(np.float64)/0.2;logits-=np.max(logits)
        probabilities=np.exp(logits);probabilities/=probabilities.sum()
        token=int(random.choice(len(probabilities),p=probabilities))
        for key in caches:
            present=key.replace("past_key_values.","present.",1)
            if present not in out:raise RuntimeError("MISSING_CACHE_OUTPUT")
            caches[key]=out[present]
        past_length+=current.shape[1]
        del result,out
        if token in stop:finish="stop";break
        generated.append(token);current=np.array([[token]],dtype=np.int64)
    text=tokenizer.decode(generated,skip_special_tokens=True)
    trace.append({"prompt_tokens":len(ids),"completion_tokens":len(generated),"finish_reason":finish,"seconds":time.perf_counter()-t,"text":text})
    return text,finish
alias="rhodium-smollm2-135m-int8-research"
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        if self.client_address[0]!="127.0.0.1" or self.path!="/v1/chat/completions":self.send_error(403);return
        try:
            n=int(self.headers.get("Content-Length","-1"))
            if not 1<=n<=65536:raise ValueError("BODY")
            self.connection.settimeout(5);body=json.loads(self.rfile.read(n))
            if body.get("model")!=alias or body.get("stream") is not False or body.get("temperature")!=0.2:raise ValueError("PROTOCOL")
            with compute_lock:text,finish=generate(body["messages"],body["max_tokens"])
            raw=json.dumps({"model":alias,"choices":[{"finish_reason":finish,"message":{"role":"assistant","content":text}}]}).encode()
            self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        except Exception as error:
            inference_errors.append({"type":type(error).__name__,"detail":str(error)[:500]})
            (ROOT/"INFERENCE-ERRORS.json").write_text(json.dumps(inference_errors,indent=2),encoding="utf-8")
            self.send_error(500,"RESEARCH_INFERENCE_FAILED")
stage("REAL_HTTP_INFERENCE")
server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
thread=threading.Thread(target=lambda:server.serve_forever(poll_interval=.01),daemon=True);thread.start()
manager=SessionModelDialog(client_module.LocalModelDialog("http://127.0.0.1:%d/v1/chat/completions"%server.server_port,alias))
scope=dict(BaseHTTPRequestHandler=BaseHTTPRequestHandler,json=json,re=re,secrets=secrets,time=time,
    BASE=candidate_root,OWNER="fixture@example.invalid",ORIGIN="https://fixture.invalid",
    SESSIONS={},LOCK=threading.Lock(),MODEL_DIALOG=manager,DialogError=client_module.DialogError,
    state=lambda:{"scope":"PUBLIC_FIXTURE_ONLY"},dialog=lambda prompt:{"status":"FORBIDDEN_RULES_FALLBACK"})
tree=ast.parse((candidate_root/"rhodium_owner_dialog.py").read_text(encoding="utf-8-sig"))
nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ("Handler","prune")]
if {n.name for n in nodes}!={"Handler","prune"}:raise RuntimeError("HANDLER_AST")
exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_candidate_handler","exec"),scope)
frontend=ThreadingHTTPServer(("127.0.0.1",0),scope["Handler"])
frontend_thread=threading.Thread(target=lambda:frontend.serve_forever(poll_interval=.01),daemon=True);frontend_thread.start()
def request(method,path,body,headers):
    c=http.client.HTTPConnection("127.0.0.1",frontend.server_port,timeout=35)
    c.request(method,path,body,headers);r=c.getresponse();status=r.status;returned=dict(r.getheaders());raw=r.read();c.close()
    return status,returned,raw
def login():
    status,headers,page=request("GET","/",None,{"Tailscale-User-Login":"fixture@example.invalid"})
    if status!=200:raise RuntimeError("FIXTURE_SESSION_NOT_CREATED")
    match=re.search(r'<script id="config"[^>]*>(.*?)</script>',page.decode("utf-8"))
    csrf=json.loads(match.group(1))["csrf"]
    return {"Tailscale-User-Login":"fixture@example.invalid","Cookie":headers["Set-Cookie"].split(";",1)[0],"Origin":"https://fixture.invalid","X-Rhodium-CSRF":csrf,"Content-Type":"application/json"}
answers=[];headers=None
cases=[("remember","Remember the codeword MAPLE. Reply with only that word.",True),("recall","What was the codeword I gave you? Reply with just that word.",True),("explain","Why should someone check a backup before replacing a file? Use two short sentences.",False),("german","Warum sollte man eine Datensicherung vor dem Ersetzen einer Datei pruefen? Antworte kurz auf Deutsch.",False)]
start=time.perf_counter()
try:
    for case,prompt,continued in cases:
        if headers is None or not continued:headers=login()
        t=time.perf_counter()
        status,_,raw=request("POST","/api/chat",json.dumps({"message":prompt,"mode":"local_model"}).encode("utf-8"),headers)
        data=json.loads(raw)
        answers.append({"case":case,"prompt":prompt,"http_status":status,"reply":data,"seconds":time.perf_counter()-t,"identity":"PUBLIC_FIXTURE_NOT_OWNER_LOGIN"})
        (ROOT/"PROBE-PARTIAL.json").write_text(json.dumps({"answers":answers,"generation_trace":trace,"real_model_loaded":True},ensure_ascii=False,indent=2),encoding="utf-8")
finally:
    frontend.shutdown();frontend.server_close();frontend_thread.join()
    server.shutdown();server.server_close();thread.join()
report={"schema":"RHODIUM_REAL_SMALL_MODEL_PROBE_V1","status":"REAL_INFERENCE_MEASURED_NOT_ACCEPTANCE" if trace else "MODEL_LOADED_INFERENCE_FAILED","model_sha256":receipt["model_objects"]["onnx/model_int8.onnx"]["sha256"],"runtime_versions":{"onnxruntime":ort.__version__,"numpy":np.__version__},"load_seconds":load_seconds,"answers":answers,"generation_trace":trace,"elapsed_seconds":time.perf_counter()-start,"providers":model.get_providers(),"sampling":{"temperature":0.2,"seed":20261105},"real_model":True,"real_inference_completed":bool(trace),"through_pinned_candidate_handler":True,"real_tailscale_identity":False,"real_browser":False,"inference_errors":inference_errors,"owner_data_used":False,"core_access":False,"android_tested":False,"persistent_service":False,"bridge_deployed":False,"source_sha256":digest(pathlib.Path(__file__))}
(ROOT/"MODEL-PROBE.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
stage("DONE");print(json.dumps(report,ensure_ascii=True),flush=True)
