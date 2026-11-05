"""Finite isolated-toolkit maintenance; logical bytes preserved; no deletions."""
import ctypes, hashlib, json, os, pathlib, shutil, subprocess, time, zipfile
ROOT=pathlib.Path(r"D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102")
OUT=pathlib.Path(r"D:\Rhodium-Tests\TOOLKIT-NTFS-COMPRESSION-20261105-R1")
PINS=[("jdk.zip","sha256","418497be5cf585bdd2203d6486a565d66d3f5e992d5630d45104cb873fab8122",190818901),("platform-35_r02.zip","sha1","0bb560a90a7a2cbd0dd8348224d518b638fe7949",64273788),("build-tools_r35_windows.zip","sha1","af059bb67cf7786f45ee0db85e2d24985df1b4b6",59878107)]
def hashfile(p,alg="sha256"):
    h=hashlib.new(alg)
    with p.open("rb") as f:
        while b:=f.read(1048576): h.update(b)
    return h.hexdigest()
def checkpath(p):
    for q in [p,*p.parents]:
        if q.stat().st_file_attributes & 1024: raise RuntimeError("REPARSE_POINT")
def inspect():
    rows=[]
    for name,alg,pin,size in PINS:
        archive=ROOT/name; target=ROOT/(name+".extracted"); checkpath(target)
        if archive.stat().st_size!=size or hashfile(archive,alg)!=pin: raise RuntimeError("ARCHIVE_PIN_MISMATCH")
        actual_files={p.relative_to(target).as_posix():p for p in target.rglob("*") if p.is_file()}
        for p in target.rglob("*"):
            if p.stat().st_file_attributes & 1024: raise RuntimeError("REPARSE_POINT")
        with zipfile.ZipFile(archive) as z:
            infos=[e for e in z.infolist() if not e.is_dir()]
            if set(actual_files)!=set(e.filename for e in infos): raise RuntimeError("FILE_SET_MISMATCH")
            for e in infos:
                p=actual_files[e.filename]; h=hashlib.sha256()
                with z.open(e) as original,p.open("rb") as installed:
                    while True:
                        b=original.read(1048576); c=installed.read(len(b))
                        if b!=c: raise RuntimeError("BYTE_MISMATCH")
                        if not b:
                            if installed.read(1): raise RuntimeError("TRAILING_BYTES")
                            break
                        h.update(c)
                rows.append({"path":str(p),"bytes":p.stat().st_size,"sha256":h.hexdigest()})
    return rows
start=time.perf_counter(); OUT.mkdir()
before=inspect()
before_raw=json.dumps(before,sort_keys=True,separators=(",",":")).encode()
(OUT/"BEFORE.json").write_bytes(before_raw)
free_before=shutil.disk_usage(ROOT).free
commands=[]
for name,_,_,_ in PINS:
    target=ROOT/(name+".extracted")
    p=subprocess.run([r"C:\Windows\System32\compact.exe","/C","/S:"+str(target),"/A","/Q"],capture_output=True,timeout=120)
    commands.append({"target":str(target),"exit":p.returncode,"stdout":p.stdout.decode("oem",errors="replace"),"stderr":p.stderr.decode("oem",errors="replace")})
    (OUT/"COMMANDS.json").write_text(json.dumps(commands,indent=2),encoding="utf-8")
    if p.returncode: raise RuntimeError("COMPACT_FAILED_REQUIRES_INSPECTION")
after=inspect()
after_raw=json.dumps(after,sort_keys=True,separators=(",",":")).encode()
(OUT/"AFTER.json").write_bytes(after_raw)
if before_raw!=after_raw: raise RuntimeError("LOGICAL_INVENTORY_CHANGED")
result={"schema":"RHODIUM_ISOLATED_TOOLKIT_NTFS_COMPRESSION_V1","status":"PASS_LOGICAL_BYTES_PRESERVED","files":len(before),"logical_bytes":sum(x["bytes"] for x in before),"inventory_sha256":hashlib.sha256(before_raw).hexdigest(),"free_before":free_before,"free_after":shutil.disk_usage(ROOT).free,"elapsed_seconds":time.perf_counter()-start,"original_archives_unchanged":True,"deletions":False,"productive_core_modified":False,"model_installed":False,"rollback":"compact.exe /U /S:<each exact extracted-tool directory> /A /Q; then verify bytes against retained pinned ZIPs"}
(OUT/"VERIFICATION.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(json.dumps(result),flush=True)
