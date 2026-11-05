"""Reuses pinned archive; extracts PE import closure plus baseline CPU backends."""
import hashlib,json,pathlib,shutil,struct,subprocess,time,urllib.request,zipfile
ROOT=pathlib.Path(r"D:\Rhodium-Tests\OWNER-LOCAL-MODEL-20261105-R1")
archive=ROOT/"llama-b12125-bin-win-cpu-x64.zip"
runtime_sha="968091ccb8c230e0cf7e0eed386310703bebae4a4fd4375f0c57db53958307d8"
model_sha="9ee36184e616dfc76df4f5dd66f908dbde6979524ae36e6cefb67f532f798cb8"
model_url="https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q2_k.gguf"
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while b:=f.read(1048576):h.update(b)
    return h.hexdigest()
def guard(required=0):
    if shutil.disk_usage(ROOT).free < 384*1024*1024+required:raise RuntimeError("D_RESERVE_INSUFFICIENT")
    if shutil.disk_usage("C:\\").free < 256*1024*1024:raise RuntimeError("C_RESERVE_INSUFFICIENT")
def imports(raw):
    pe=struct.unpack_from("<I",raw,0x3c)[0]
    if raw[pe:pe+4]!=b"PE\0\0":raise RuntimeError("NOT_PE")
    n=struct.unpack_from("<H",raw,pe+6)[0];optsize=struct.unpack_from("<H",raw,pe+20)[0];opt=pe+24
    magic=struct.unpack_from("<H",raw,opt)[0]
    if magic not in (0x10b,0x20b):raise RuntimeError("PE_OPTIONAL_HEADER")
    data=opt+(112 if magic==0x20b else 96)
    rva,size=struct.unpack_from("<II",raw,data+8)
    sections=[struct.unpack_from("<IIII",raw,opt+optsize+i*40+8) for i in range(n)]
    def offset(r):
        for virtual_size,start,raw_size,pointer in sections:
            if start<=r<start+max(virtual_size,raw_size):return pointer+r-start
        raise RuntimeError("PE_RVA")
    if not rva:return []
    p=offset(rva);names=[]
    while any(raw[p:p+20]):
        name_rva=struct.unpack_from("<I",raw,p+12)[0];q=offset(name_rva);end=raw.index(b"\0",q)
        names.append(raw[q:end].decode("ascii").lower());p+=20
    return names
if digest(archive)!=runtime_sha:raise RuntimeError("RUNTIME_ARCHIVE_HASH")
with zipfile.ZipFile(archive) as z:
    members={e.filename.lower():e for e in z.infolist() if not e.is_dir()}
    selected=set(); pending=["llama-server.exe","llama-server-impl.dll","ggml-cpu-x64.dll","ggml-cpu-haswell.dll"]
    while pending:
        name=pending.pop()
        if name in selected:continue
        if name not in members:raise RuntimeError("REQUIRED_RUNTIME_MEMBER_MISSING")
        selected.add(name)
        for dep in imports(z.read(members[name])):
            if dep in members and dep not in selected:pending.append(dep)
    selected.update(name for name in members if "license" in name)
    expanded=sum(members[n].file_size for n in selected)
    print(json.dumps({"selection_bytes":expanded,"files":sorted(selected),"free":shutil.disk_usage(ROOT).free}),flush=True)
    guard(415182688+expanded)
    target=ROOT/"runtime";target.mkdir(exist_ok=False)
    for name in sorted(selected):
        e=members[name]
        if pathlib.PurePosixPath(e.filename).name!=e.filename:raise RuntimeError("UNSAFE_RUNTIME_PATH")
        (target/e.filename).write_bytes(z.read(e))
    (ROOT/"RUNTIME-SELECTION.json").write_text(json.dumps({"expanded_bytes":expanded,"files":[members[n].filename for n in sorted(selected)],"method":"PE_IMPORT_CLOSURE_PLUS_X64_HASWELL_DYNAMIC_CPU"},indent=2),encoding="utf-8")
result=subprocess.run([str(target/"llama-server.exe"),"--version"],cwd=target,capture_output=True,timeout=30)
(ROOT/"RUNTIME-VERSION.log").write_bytes(result.stdout+result.stderr)
if result.returncode:raise RuntimeError("RUNTIME_VERSION_FAILED")
model=ROOT/"qwen2.5-0.5b-instruct-q2_k.gguf";partial=model.with_suffix(".gguf.partial")
guard(415182688)
started=time.monotonic();last=started;h=hashlib.sha256();n=0
with urllib.request.urlopen(urllib.request.Request(model_url,headers={"User-Agent":"Rhodium-Isolated-Research/1.0"}),timeout=30) as r,partial.open("xb") as f:
    if r.status!=200 or not r.geturl().startswith("https://"):raise RuntimeError("MODEL_RESPONSE")
    while b:=r.read(1048576):
        n+=len(b)
        if n>415182688:raise RuntimeError("MODEL_TOO_LARGE")
        guard();f.write(b);h.update(b)
        if time.monotonic()-last>20:
            print(json.dumps({"model_bytes":n,"expected":415182688}),flush=True);last=time.monotonic()
        if time.monotonic()-started>900:raise RuntimeError("DOWNLOAD_DEADLINE")
if n!=415182688 or h.hexdigest()!=model_sha:raise RuntimeError("MODEL_HASH")
partial.rename(model)
receipt={"schema":"RHODIUM_OFFICIAL_LOCAL_MODEL_INPUTS_V1","runtime_url":"https://github.com/ggml-org/llama.cpp/releases/download/b12125/llama-b12125-bin-win-cpu-x64.zip","runtime_sha256":runtime_sha,"model_url":model_url,"model_sha256":model_sha,"model_revision":"9217f5db79a29953eb74d5343926648285ec7e67","model_bytes":n,"runtime_extracted_bytes":expanded,"status":"HASH_VERIFIED_MODEL_NOT_EXECUTED","runtime_version_exit":result.returncode,"inference":False}
(ROOT/"INPUT-RECEIPT.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
print(json.dumps(receipt),flush=True)
