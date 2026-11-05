import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
def canonical(doc):return json.dumps(doc,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
files={}
def add(name,path,group):
    path=path.resolve()
    raw=path.read_bytes()
    files[name]=(raw,{"path":name,"original_path":str(path),"group":group,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
for name in ("INPUT-RECEIPT.json","PYPI-METADATA.json","RUNTIME-IMPORT-VERIFICATION.json"):
    add(name,ROOT/name,"INPUTS")
for name in ("MODEL-PROBE.json","WATCHDOG-VERIFICATION.json"):
    add(name,ROOT/name,"ATTEMPT_1")
for name in ("MODEL-PROBE.json","WATCHDOG-VERIFICATION.json","GRAPH-INTERFACE.json"):
    add("probe-r2/"+name,ROOT/"probe-r2"/name,"ATTEMPT_2")
for name in ("INDEPENDENT-VERIFICATION.json","CLIENT-REGRESSION-VERIFICATION-R2.json"):
    add(name,ROOT/name,"ATTEMPT_2")
for name in ("probe_small_model_e2e.py","probe_small_model_e2e_r2.py","run_guarded_probe.py","run_guarded_probe_r2.py","prepare_probe_r2.py","verify_real_probe.js","package_proof.py"):
    add("helpers/"+name,ROOT/name,"HELPERS")
add("helpers/prepare-small-model-20261105.py",ROOT.parent/"prepare-small-model-20261105.py","HELPERS")
add("client/local_model_dialog.py",ROOT/"candidate-r3"/"local_model_dialog.py","HELPERS")
add("client/test_local_model_dialog.py",ROOT/"client-regressions-r2"/"test_local_model_dialog.py","HELPERS")
objects=[files[n][1] for n in sorted(files)]
groups=[]
for group in sorted({o["group"] for o in objects}):
    body={"group":group,"objects":[{"path":o["path"],"bytes":o["bytes"],"sha256":o["sha256"]} for o in objects if o["group"]==group]}
    groups.append({**body,"sha256":hashlib.sha256(canonical(body)).hexdigest()})
body={"schema":"RHODIUM_SMALL_MODEL_EVIDENCE_MANIFEST_V1","scope":"PARTIAL_COMPONENT_NOT_HISTORICAL_MASTER_OR_DEVICE_ACCEPTANCE","signature":"UNSIGNED","payload_policy":"MODEL_AND_WHEEL_PAYLOADS_REMAIN_ON_WINDOWS_NOT_INCLUDED","objects":objects,"groups":groups}
manifest={**body,"root_sha256":hashlib.sha256(canonical(body)).hexdigest()}
raw=canonical(manifest)+b"\n"
(ROOT/"PROOF-MANIFEST.json").write_bytes(raw)
archive=ROOT/"RHODIUM-SMALL-MODEL-PROOF-20261105.zip"
with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
    z.writestr("MANIFEST.json",raw)
    for name,(data,_) in sorted(files.items()):z.writestr(name,data)
print(json.dumps({"objects":len(objects),"root_sha256":manifest["root_sha256"],"zip_sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"zip_bytes":archive.stat().st_size,"signature":"UNSIGNED"}),flush=True)
