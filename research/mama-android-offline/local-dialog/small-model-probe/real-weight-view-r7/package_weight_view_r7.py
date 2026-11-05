import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
names=["external_weight_view_r6.py","external_weight_view_r7_default_only.py","external_weight_view_r7.py","inspect_weight_locations_r7.py","test_weight_locations_r7_initial.py","test_weight_locations_r7.py","test_weight_view_regression_r7.py","run_weight_view_regression_r7.py","probe_weight_view_r7.py","probe_weight_view_r7_r2.py","probe_weight_view_r7_r3.py","run_guarded_probe_r7.py","run_guarded_probe_r7_r2.py","run_guarded_probe_r7_r3.py","verify_real_weight_view_r7.js","package_weight_view_r7.py"]
groups=[];payload={}
def add_group(label,items):
    objects=[]
    for p in items:
        p=pathlib.Path(p);b=p.read_bytes();name=label+"/"+p.name
        objects.append({"path":name,"original_path":str(p),"bytes":len(b),"sha256":sha(b)});payload[name]=b
    body={"id":label,"objects":objects};groups.append({**body,"group_sha256":sha(canonical(body))})
add_group("TOOLS",[ROOT/n for n in names])
for folder in ["probe-r7","probe-r7-r2","probe-r7-r3"]:
    add_group(folder,sorted(p for p in (ROOT/folder).iterdir() if p.is_file() and p.suffix in (".json",".log")))
external=[]
for name in ["model/model_int8.onnx","model/rhodium-weight-view-r7-r2.onnx","model/rhodium-weight-view-r7-r3.onnx","probe-r7-r3/PREFIX-30-LOGITS.f32le","probe-r7-r3/EXTENDED-PREFIX-LOGITS.f32le"]:
    p=ROOT/pathlib.PurePosixPath(name)
    external.append({"original_path":str(p),"bytes":p.stat().st_size,"sha256":sha(p.read_bytes()),"storage":"WINDOWS_ONLY_NOT_IN_ARCHIVE"})
body={"schema":"RHODIUM_REAL_WEIGHT_VIEW_R7_MANIFEST","scope":"PARTIAL_PUBLIC_MODEL_VIEW_ONLY_NOT_DIALOG_DEVICE_OR_FULL_MASTER_ACCEPTANCE","signature":"UNSIGNED","parent":{"root_sha256":"0341a9e63b083787d81daf9f3d8bec798c59201833d75bf3410e4e30227cbb13","archive_sha256":"76a66c330659d6591b4f972aae6f765114c06261fba4dc5517f74273ecb23a30"},"groups":groups,"external_objects":external}
manifest={**body,"root_sha256":sha(canonical(body))}
archive=ROOT/"RHODIUM-REAL-WEIGHT-VIEW-R7-20261105.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr("MANIFEST.json",canonical(manifest))
    for name,b in payload.items():z.writestr(name,b)
with zipfile.ZipFile(archive) as z:
    for name,b in payload.items():
        if z.read(name)!=b:raise RuntimeError("ARCHIVE_BYTES")
a=archive.read_bytes()
receipt={"schema":"RHODIUM_REAL_VIEW_PACKAGE_RECEIPT_R7","archive":str(archive),"bytes":len(a),"sha256":sha(a),"git_blob_sha1":hashlib.sha1(("blob "+str(len(a))+"\0").encode()+a).hexdigest(),"root_sha256":manifest["root_sha256"],"group_count":len(groups),"packaged_objects":len(payload),"external_windows_only_objects":len(external),"status":"PASS_NATIVE_ARCHIVE_OBJECT_BYTES_AND_CANONICAL_GROUP_ROOTS_ONLY","signature":"UNSIGNED"}
(ROOT/"probe-r7-r3/PACKAGE-RECEIPT.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps(receipt),flush=True)
