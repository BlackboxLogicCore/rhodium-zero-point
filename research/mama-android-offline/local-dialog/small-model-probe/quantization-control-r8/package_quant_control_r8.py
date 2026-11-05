import hashlib,json,pathlib,zipfile
R=pathlib.Path(r"D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1")
O=R/"probe-r8"
def sha(b): return hashlib.sha256(b).hexdigest()
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
groups=[]
payload={}
for name,paths in [
 ("TOOLS",["quant_control_graph_r8.py","test_quant_control_graph_r8.py","probe_quant_control_r8.py","run_guarded_probe_r8.py","verify_quant_control_r8.js","package_quant_control_r8.py"]),
 ("EVIDENCE",["probe-r8/"+x for x in ["CALIBRATION.json","COUNTEREXPERIMENT.json","WATCHDOG-VERIFICATION.json","INDEPENDENT-VERIFICATION.json","UNIT-TEST-RECEIPT.json","LIVE-CLOSEOUT.json"]])]:
 objects=[]
 for p in paths:
  b=(R/p).read_bytes();payload[p]=b;objects.append(dict(path=p,bytes=len(b),sha256=sha(b)))
 g=dict(name=name,objects=objects);g["group_sha256"]=sha(canon(g));groups.append(g)
external=[]
for p in ["model/model_int8.onnx","model/rhodium-weight-view-r7-r3.onnx","model/rhodium-quant-instrument-r8.onnx","model/rhodium-fixed-quant-control-r8.onnx","probe-r8/FIXED-BASE.f32le","probe-r8/FIXED-EXTENDED-PREFIX.f32le"]:
 b=(R/p).read_bytes();external.append(dict(path=p,bytes=len(b),sha256=sha(b),storage="WINDOWS_ONLY_NOT_IN_ARCHIVE"))
m=dict(schema="RHODIUM_QUANT_CONTROL_R8_MANIFEST",scope="PARTIAL_SINGLE_PUBLIC_PREFIX_CONTROL",signature="UNSIGNED",parent_commit="e16ef08bfb593466791382dde8b898597ca6db82",parent_root_sha256="31790fc947b1b768b41ee257eecfb3ceace4d8f3d43197a013ed4316e4114e86",parent_archive_sha256="c80ae7406985b8a802b2f7ada7ccef4d55dd31c3f6a87ae585a6138f740511d2",canonicalization="UTF-8 JSON sort_keys=True separators=(',',':') ensure_ascii=False; hash object before adding its checksum field",groups=groups,external_objects=external)
m["root_sha256"]=sha(canon(m))
mb=canon(m)
with (O/"MANIFEST.json").open("xb") as f:f.write(mb)
payload["MANIFEST.json"]=mb
z=R/"RHODIUM-QUANT-CONTROL-R8-20261105.zip"
with zipfile.ZipFile(z,"x",compression=zipfile.ZIP_DEFLATED) as f:
 for p,b in sorted(payload.items()): f.writestr(p,b)
with zipfile.ZipFile(z) as f:
 assert set(f.namelist())==set(payload)
 for p,b in payload.items(): assert f.read(p)==b and sha(f.read(p))==sha(b)
b=z.read_bytes()
receipt=dict(schema="RHODIUM_QUANT_CONTROL_R8_PACKAGE_RECEIPT",archive=str(z),bytes=len(b),sha256=sha(b),git_blob_sha1=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),root_sha256=m["root_sha256"],groups=len(groups),objects=sum(len(g["objects"]) for g in groups),archive_readback="PASS_DIRECT_BYTES_AND_SHA256",external_objects_in_archive=False)
with (O/"PACKAGE-RECEIPT.json").open("x",encoding="utf-8") as f:json.dump(receipt,f,sort_keys=True,indent=2)
print(json.dumps(receipt))
