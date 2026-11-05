"""Read-only APK release checks, plus one intentionally damaged temporary copy."""
import hashlib, io, json, os, pathlib, re, struct, subprocess, tempfile, time, zipfile

ROOT = pathlib.Path(r"D:\Rhodium-Tests\ANDROID-BUILD-TOOLS-20261102")
BUILD = ROOT / "ANDROID-BUILD-17dc82f-RUN1"
SIGNED = BUILD / "rhodium-ownerchat-v5-owner-signed.apk"
UNSIGNED = BUILD / "rhodium-ownerchat-unsigned.apk"
REFERENCE = ROOT.parent / "RHODIUM-MAMA-MOBILE-20261101" / "Rhodium-Mama-Chat-Offline-Sprache-Owner-Signed.apk"
OUT = ROOT / "OWNER-APK-RELEASE-GATE-20261105-R2"
PIN_SIGNED = "c5c3befda84383e5328136bbfdc76532e8845176de77a20bf731b0ce4bf68dd5"
PIN_UNSIGNED = "a4fd7423b7045f36e61dfb5de5ba1ffafbb47ee3436374707f0d2b1ec5ebbeea"
CERT = "077a1c0f2b5aaba0a58e84e134945e5d6f77027ed7fec888bd0e284dfbb30e2f"
APP = "de.rhodiumgermany.mama.ownerchat"
JDK = ROOT / "jdk.zip.extracted" / "jdk-17.0.20+8"
SDK = ROOT / "build-tools_r35_windows.zip.extracted" / "android-15"
JAVA = JDK / "bin/java.exe"
SIGNER = SDK / "lib/apksigner.jar"
ENV = {k:v for k,v in os.environ.items() if k.upper() not in {"JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH"}}
def require(ok, reason):
    if not ok: raise ValueError(reason)
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def run(cmd):
    return subprocess.run([str(x) for x in cmd], cwd=OUT, env=ENV, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=25)
def validate_archive(name, pin, members):
    p=ROOT/name
    require(digest(p)==pin, "TOOL_ARCHIVE_HASH:"+name)
    result={}
    with zipfile.ZipFile(p) as z:
        for suffix, f in members:
            hits=[n for n in z.namelist() if n.endswith("/"+suffix)]
            require(len(hits)==1, "TOOL_MEMBER_COUNT:"+suffix)
            with z.open(hits[0]) as a: expected=hashlib.file_digest(a,"sha256").hexdigest()
            require(digest(f)==expected, "EXTRACTED_TOOL_HASH:"+suffix)
            result[suffix]=expected
    return result
def sig(p):
    return run([JAVA, "-jar", SIGNER, "verify", "--verbose", "--print-certs", p])
def identity(p):
    r=sig(p)
    require(r.returncode==0,"SIGNATURE_INVALID")
    certs=re.findall(r"(?mi)^Signer #\d+ certificate SHA-256 digest:\s*([a-f0-9]{64})\s*$",r.stdout)
    require([x.lower() for x in certs]==[CERT],"SIGNER_CERTIFICATE")
    v2=bool(re.search(r"(?m)^Verified using v2 scheme .*: true\s*$",r.stdout))
    v3=bool(re.search(r"(?m)^Verified using v3 scheme .*: true\s*$",r.stdout))
    return {"certificate_sha256":certs[0].lower(),"signers":len(certs),"v2":v2,"v3":v3}
def badging(p):
    r=run([SDK/"aapt2.exe","dump","badging",p])
    require(r.returncode==0,"BADGING")
    m=re.search(r"(?m)^package: name='([^']+)' versionCode='(\d+)' versionName='([^']*)'",r.stdout)
    require(m is not None,"PACKAGE_METADATA")
    data=dict(package=m[1],version_code=int(m[2]),version_name=m[3])
    for k in ("minSdkVersion","targetSdkVersion"):
        m=re.search(r"(?m)^"+k+r":'(\d+)'",r.stdout)
        require(m is not None,"MISSING_"+k)
        data[k]=int(m[1])
    launch=re.search(r"(?m)^launchable-activity: name=\x27([^\x27]+)\x27",r.stdout)
    require(launch is not None,"NO_LAUNCHER")
    data["launcher"]=launch[1]
    return data
def apk_entries(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and len(names)<128,"ZIP_ENTRIES")
        require(sum(e.file_size for e in z.infolist())<4*1024*1024,"ZIP_PAYLOAD_BOUND")
        return {n:z.read(n) for n in names}
def main():
    start=time.perf_counter()
    OUT.mkdir(exist_ok=False)
    pinned_tools=validate_archive("jdk.zip","418497be5cf585bdd2203d6486a565d66d3f5e992d5630d45104cb873fab8122",
        [("bin/java.exe",JAVA),("bin/server/jvm.dll",JDK/"bin/server/jvm.dll"),("lib/modules",JDK/"lib/modules")])
    pinned_tools.update(validate_archive("build-tools_r35_windows.zip","5753c679a1b90bcf6fbc9945a2ce39dfb9e74f1df0831a1e1866ae5b594326f0",
        [("lib/apksigner.jar",SIGNER),("aapt2.exe",SDK/"aapt2.exe"),("zipalign.exe",SDK/"zipalign.exe")]))
    b=SIGNED.read_bytes();u=UNSIGNED.read_bytes();ref_hash=digest(REFERENCE)
    require(sha(b)==PIN_SIGNED and sha(u)==PIN_UNSIGNED,"APK_PIN")
    old=badging(REFERENCE);new=badging(SIGNED);unsigned=badging(UNSIGNED)
    require(old["package"]==new["package"]==APP and old["version_code"]==3 and new["version_code"]==5 and new==unsigned,"RELEASE_IDENTITY")
    require(new["minSdkVersion"]==26 and new["targetSdkVersion"]==35 and new["launcher"]=="de.rhodiumgermany.mamamobile.MainActivity","RELEASE_SDK_LAUNCHER")
    signer=identity(SIGNED);previous=identity(REFERENCE)
    require(signer["v2"] and signer["v3"],"EXPECTED_SIGNATURE_SCHEMES")
    require(run([SDK/"zipalign.exe","-c","4",SIGNED]).returncode==0,"ZIPALIGN_4_BYTE")
    payload=apk_entries(u);signed=apk_entries(b)
    require(all(signed.get(n)==raw for n,raw in payload.items()),"SIGNED_PAYLOAD_CHANGE")
    extra=sorted(set(signed)-set(payload))
    require(all(re.fullmatch(r"META-INF/(?:MANIFEST\.MF|[A-Za-z0-9_-]+\.(?:SF|RSA|DSA|EC))",n) for n in extra),"UNEXPECTED_ADDED_ENTRY")
    require(sig(UNSIGNED).returncode!=0,"UNSIGNED_NOT_REJECTED")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        dex=z.getinfo("classes.dex")
        require(dex.compress_size>100 and b[dex.header_offset:dex.header_offset+4]==b"PK\x03\x04","DEX_LOCAL_HEADER")
        name_len,extra_len=struct.unpack_from("<HH",b,dex.header_offset+26)
        offset=dex.header_offset+30+name_len+extra_len+dex.compress_size//2
    changed=bytearray(b);changed[offset]^=1
    require(sum(a!=c for a,c in zip(b,changed))==1,"CONTROL_MUTATION")
    with tempfile.TemporaryDirectory(prefix="tamper-",dir=OUT) as folder:
        p=pathlib.Path(folder)/"INTENTIONALLY-INVALID.apk"
        p.write_bytes(changed)
        r=sig(p)
        require(r.returncode!=0 and "DOES NOT VERIFY" in r.stdout+r.stderr,"TAMPER_NOT_REJECTED_AS_SIGNATURE_FAILURE")
        tamper_exit=r.returncode
    require(digest(SIGNED)==PIN_SIGNED and digest(UNSIGNED)==PIN_UNSIGNED and digest(REFERENCE)==ref_hash,"ORIGINAL_CHANGED")
    report=dict(schema="RHODIUM_ANDROID_OWNER_APK_RELEASE_GATE_V1",status="PASS_FILE_RELEASE_GATE_NOT_DEVICE_ACCEPTANCE",
        build_commit="17dc82f839dad580327cb69c84608942e322a8e1",signed_sha256=PIN_SIGNED,unsigned_sha256=PIN_UNSIGNED,
        signed_bytes=len(b),reference_v3_sha256=ref_hash,reference_v3_metadata=old,candidate_v5_metadata=new,
        candidate_signer=signer,reference_signer=previous,aligned_4_bytes=True,byte_equal_unsigned_entries=len(payload),
        signed_only_entries=extra,unsigned_rejected=True,one_bit_tamper_rejected=True,tamper_exit=tamper_exit,
        original_files_preserved=True,tool_members_sha256=pinned_tools,source_sha256=digest(pathlib.Path(__file__)),
        elapsed_seconds=time.perf_counter()-start,installation_attempted=False,device_runtime_tested=False,key_material_accessed=False)
    with (OUT/"RELEASE-GATE-VERIFICATION.json").open("x",encoding="utf-8") as f: json.dump(report,f,indent=2,sort_keys=True)
    print(json.dumps(report),flush=True)
if __name__=="__main__":
    main()
