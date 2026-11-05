"""Package R9 research sources/metadata; original weights and logit arrays stay local."""
import hashlib,json,pathlib,zipfile
R=pathlib.Path(__file__).resolve().parent;O=R/"probe-r9"
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(p):
 b=(R/p).read_bytes()
 return dict(path=p,bytes=len(b),sha256=sha(b)),b
groups=[];objects={}
for name,paths in [
 ("TOOLS",["probe_held_out_r9.py","run_guarded_probe_r9.py","verify_held_out_r9.js","package_held_out_r9.py"]),
 ("EVIDENCE",["probe-r9/"+n for n in ["HELD-OUT-VALIDATION.json","INDEPENDENT-VERIFICATION.json","WATCHDOG-VERIFICATION.json","LIVE-CLOSEOUT.json"]])]:
 rows=[]
 for p in paths:
  e,b=entry(p);rows.append(e);objects[p]=b
 g=dict(name=name,objects=rows);g["group_sha256"]=sha(canonical(g));groups.append(g)
report=json.loads(objects["probe-r9/HELD-OUT-VALIDATION.json"])
external=[]
for rec in report["records"]:
 for out in rec["outputs"].values():
  p="probe-r9/"+out["path"];e,_=entry(p)
  assert e["bytes"]==out["bytes"] and e["sha256"]==out["sha256"]
  e["storage"]="WINDOWS_ONLY_NOT_IN_ARCHIVE";external.append(e)
m=dict(schema="RHODIUM_HELD_OUT_CACHE_MANIFEST_R9",scope="PARTIAL_THREE_PUBLIC_PROMPTS_LAST_POSITION_ONLY",signature="UNSIGNED",
 parent_commit="26aef48a3f8800fd7aec14605b92eac83f6b5b5d",parent_root_sha256="c5019cec9218ee452671177056f1bbe4fff1cd98510840243a62099f2b416444",
 parent_archive_sha256="01c05a9d01960e64120df9d45bc5a207ca22e46ac30c831f91e4eb3d3220834b",
 canonicalization="UTF-8 JSON sort_keys=True separators=(',',':') ensure_ascii=False; hash body before adding its checksum field",
 groups=groups,external_objects=external)
m["root_sha256"]=sha(canonical(m));mb=canonical(m);objects["MANIFEST.json"]=mb
with (O/"MANIFEST.json").open("xb") as f:f.write(mb)
z=R/"RHODIUM-HELD-OUT-CACHE-R9-20261105.zip"
with zipfile.ZipFile(z,"x",compression=zipfile.ZIP_DEFLATED) as f:
 for p,b in sorted(objects.items()):f.writestr(p,b)
with zipfile.ZipFile(z) as f:
 assert set(f.namelist())==set(objects)
 for p,b in objects.items():assert f.read(p)==b and sha(f.read(p))==sha(b)
b=z.read_bytes()
r=dict(schema="RHODIUM_R9_PACKAGE_RECEIPT",path=str(z),bytes=len(b),sha256=sha(b),git_blob_sha1=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),root_sha256=m["root_sha256"],objects=8,groups=2,external_arrays=30,archive_readback="PASS_BYTES_AND_SHA256",models_and_arrays_uploaded=False)
with (O/"PACKAGE-RECEIPT.json").open("x",encoding="utf-8") as f:json.dump(r,f,indent=2,sort_keys=True)
print(json.dumps(r))
