"""Isolated offline-file API runtime. No shared Python installation change."""
import hashlib,json,pathlib,shutil,time,urllib.request,urllib.parse,zipfile
ROOT=pathlib.Path(r"D:\Rhodium-Tests\OWNER-SMALL-MODEL-20261105-R1")
meta=json.loads((ROOT/"PYPI-METADATA.json").read_text(encoding="utf-8-sig"))
names=("onnxruntime","numpy","tokenizers","flatbuffers","protobuf","packaging")
wheels=[]
for name in names:
    files=meta[name]["wheels"]
    native=[f for f in files if "win_amd64" in f["filename"]]
    candidates=native or files
    if len(candidates)!=1:raise RuntimeError("WHEEL_SELECTION_NOT_UNIQUE_"+name)
    wheels.append(candidates[0])
def guard(required=0):
    if shutil.disk_usage(ROOT).free<384*1024*1024+required:raise RuntimeError("D_RESERVE")
    if shutil.disk_usage("C:\\").free<256*1024*1024:raise RuntimeError("C_RESERVE")
def download(url,path,size,sha):
    if path.exists():raise RuntimeError("OUTPUT_EXISTS")
    guard(size);part=path.with_name(path.name+".partial");n=0;h=hashlib.sha256();start=last=time.monotonic()
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Rhodium-Isolated-Research/1.0"}),timeout=30) as r,part.open("xb") as f:
        if r.status!=200 or not r.geturl().startswith("https://"):raise RuntimeError("HTTPS_RESPONSE")
        while b:=r.read(1048576):
            n+=len(b)
            if n>size:raise RuntimeError("SIZE_LIMIT")
            guard();f.write(b);h.update(b)
            if time.monotonic()-last>20:print(json.dumps({"file":path.name,"bytes":n,"expected":size}),flush=True);last=time.monotonic()
            if time.monotonic()-start>900:raise RuntimeError("DOWNLOAD_DEADLINE")
    if n!=size or (sha and h.hexdigest()!=sha):raise RuntimeError("INTEGRITY_MISMATCH")
    part.rename(path);return h.hexdigest()
guard(sum(f["size"] for f in wheels)+160*1024*1024+142*1024*1024)
archives=ROOT/"wheels";archives.mkdir();expanded=0
for f in wheels:
    if urllib.parse.urlsplit(f["url"]).hostname!="files.pythonhosted.org":raise RuntimeError("WHEEL_ORIGIN")
    p=archives/f["filename"];download(f["url"],p,f["size"],f["digests"]["sha256"])
    with zipfile.ZipFile(p) as z:expanded+=sum(e.file_size for e in z.infolist())
guard(expanded+142*1024*1024)
site=ROOT/"runtime";site.mkdir()
for f in wheels:
    with zipfile.ZipFile(archives/f["filename"]) as z:
        for e in z.infolist():
            rel=pathlib.PurePosixPath(e.filename)
            if rel.is_absolute() or ".." in rel.parts or ":" in e.filename:raise RuntimeError("UNSAFE_WHEEL_MEMBER")
            if e.is_dir():continue
            target=site/e.filename;target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():raise RuntimeError("DUPLICATE_WHEEL_MEMBER")
            target.write_bytes(z.read(e))
repo="HuggingFaceTB/SmolLM2-135M-Instruct";rev="12fd25f77366fa6b3b4b768ec3050bf629380bac"
with urllib.request.urlopen("https://huggingface.co/api/models/"+repo+"/revision/"+rev+"?blobs=true",timeout=30) as r:hf=json.load(r)
if hf["sha"]!=rev:raise RuntimeError("MODEL_REVISION")
(ROOT/"HF-METADATA.json").write_text(json.dumps(hf,indent=2)+"\n",encoding="utf-8")
sources={f["rfilename"]:f for f in hf["siblings"]};modeldir=ROOT/"model";modeldir.mkdir();objects={}
for name in ("config.json","generation_config.json","tokenizer_config.json","tokenizer.json","README.md","onnx/model_int8.onnx"):
    f=sources[name];url="https://huggingface.co/"+repo+"/resolve/"+rev+"/"+name
    size=f.get("size") or f.get("lfs",{}).get("size")
    sha=f.get("lfs",{}).get("sha256")
    if name.endswith(".onnx") and (sha!="a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc" or size!=137147867):raise RuntimeError("MODEL_PIN_CHANGED")
    path=modeldir/pathlib.PurePosixPath(name).name
    actual=download(url,path,size,sha)
    if not sha:
        raw=path.read_bytes()
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if blob!=f["blobId"]:raise RuntimeError("SOURCE_BLOB_MISMATCH")
    objects[name]={"sha256":actual,"bytes":size,"url":url,"git_blob":f.get("blobId")}
report={"schema":"RHODIUM_SMALL_MODEL_INPUTS_V1","status":"VERIFIED_INPUTS_NOT_INFERENCE","repository":repo,"revision":rev,"model_objects":objects,"wheels":[{"name":f["filename"],"url":f["url"],"bytes":f["size"],"sha256":f["digests"]["sha256"]} for f in wheels],"expanded_wheel_bytes":expanded,"isolation":"UNPACKED_WHEELS_LOCAL_FILE_APIS_ONLY","tokenizers_hub_api":"NOT_INSTALLED_NOT_USED","shared_python_modified":False,"free_after":shutil.disk_usage(ROOT).free}
(ROOT/"INPUT-RECEIPT.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report),flush=True)
