import hashlib,json,pathlib,re,shutil
root=pathlib.Path(__file__).resolve().parent
previous=pathlib.Path(r"D:\Rhodium-Tests\OWNER-DIALOG-MODEL-INTEGRATION-20261105-R1")
fixed=root/"fixed-local_model_dialog.py"
pin="5fc636f51a9cf8b86e9c4162b550c9e3c1563c39e085fda33b5393b739dce4bd"
if hashlib.sha256(fixed.read_bytes()).hexdigest()!=pin:raise RuntimeError("FIXED_CLIENT_HASH")
if hashlib.sha256((root/"fixed-test_local_model_dialog.py").read_bytes()).hexdigest()!="c15545993f102f6855aedc72dd36dfe90d613e15a5e123a5bfbecc7fa7a4458b":raise RuntimeError("REGRESSION_SOURCE_HASH")
receipt=json.loads((previous/"CANDIDATE-RECEIPT-R2.json").read_text())
candidate=root/"candidate-r3";candidate.mkdir()
for name,sha in receipt["candidate_sha256"].items():
    source=previous/"candidate-r2"/name
    if hashlib.sha256(source.read_bytes()).hexdigest()!=sha:raise RuntimeError("CANDIDATE_SOURCE_CHANGED")
    (candidate/name).write_bytes(fixed.read_bytes() if name=="local_model_dialog.py" else source.read_bytes())
tests=root/"client-regressions-r2";tests.mkdir()
for name in ("session_model_dialog.py","test_session_model_dialog.py"):
    shutil.copyfile(previous/name,tests/name)
shutil.copyfile(fixed,tests/"local_model_dialog.py")
shutil.copyfile(root/"fixed-test_local_model_dialog.py",tests/"test_local_model_dialog.py")
source=(root/"probe_small_model_e2e.py").read_bytes().decode("utf-8")
assert hashlib.sha256(source.encode()).hexdigest()=="d628b85f16186378ed58ac3188bf41780058c5091609f34a5f94a1a092642997"
source=source.replace('ROOT=pathlib.Path(__file__).resolve().parent','ROOT=pathlib.Path(__file__).resolve().parent\nOUT=ROOT/"probe-r2"\nOUT.mkdir(exist_ok=True)',1)
source,n=re.subn(r'^candidate_root=.*$', 'candidate_root=ROOT/"candidate-r3"',source,count=1,flags=re.M)
assert n==1
source=source.replace("bea74525a028506c15bbd2c7bd7b575bbcd4569cbcbc07bcac9f311bb7f3483e",pin)
for name in ("STAGE.json","GRAPH-INTERFACE.json","INFERENCE-ERRORS.json","PROBE-PARTIAL.json","MODEL-PROBE.json"):
    source=source.replace('ROOT/"'+name+'"','OUT/"'+name+'"')
compile(source,"probe_small_model_e2e_r2.py","exec")
(root/"probe_small_model_e2e_r2.py").write_bytes(source.encode("utf-8"))
watch=(root/"run_guarded_probe.py").read_bytes().decode("utf-8")
assert hashlib.sha256(watch.encode()).hexdigest()=="684dacfcf0051564fa61d60374eac6f5d6aa1c4da47237f35b20b5c8898d9035"
watch=watch.replace('ROOT=pathlib.Path(__file__).resolve().parent','ROOT=pathlib.Path(__file__).resolve().parent\nOUT=ROOT/"probe-r2"\nOUT.mkdir(exist_ok=False)',1)
watch=watch.replace("probe_small_model_e2e.py","probe_small_model_e2e_r2.py")
for name in ("WATCHDOG-VERIFICATION.json","process-temp","PROBE-PROCESS.log","MODEL-PROBE.json"):
    watch=watch.replace('ROOT/"'+name+'"','OUT/"'+name+'"')
compile(watch,"run_guarded_probe_r2.py","exec")
(root/"run_guarded_probe_r2.py").write_bytes(watch.encode("utf-8"))
print(json.dumps({"candidate":"candidate-r3","output":"probe-r2","client_sha256":pin,"previous_results_preserved":True}),flush=True)
