"""Finite watchdog. It may terminate only its own research child."""
import ctypes,hashlib,json,os,pathlib,shutil,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/"probe-r7-r3"
OUT.mkdir(exist_ok=False)
class Memory(ctypes.Structure):
    _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ("totalPhys","availPhys","totalPage","availPage","totalVirtual","availVirtual","availExtended")]
def available():
    m=Memory();m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise RuntimeError("MEMORY_QUERY")
    return m.availPhys
if not (ROOT/"INPUT-RECEIPT.json").is_file():raise RuntimeError("INPUTS_NOT_COMPLETE")
if (OUT/"WATCHDOG-VERIFICATION.json").exists():raise RuntimeError("OUTPUT_EXISTS")
if available()<384*1024*1024:raise RuntimeError("RAM_BEFORE_START")
if shutil.disk_usage("C:\\").free<256*1024*1024:raise RuntimeError("C_BEFORE_START")
env=os.environ.copy()
env.update({"PYTHONIOENCODING":"utf-8","HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1","TOKENIZERS_PARALLELISM":"false","OPENBLAS_NUM_THREADS":"1"})
temp=OUT/"process-temp";temp.mkdir(exist_ok=True);env["TEMP"]=env["TMP"]=str(temp)
if hashlib.sha256((ROOT/"probe_weight_view_r7_r3.py").read_bytes()).hexdigest()!="cc5fd6b8add1981e8bf79431d94d0bf7520d3189767b0f95cf929419227e70cb":raise RuntimeError("WORKER_SOURCE_HASH")
start=time.perf_counter();reason=None;minimum=available()
with (OUT/"PROBE-PROCESS.log").open("xb") as log:
    process=subprocess.Popen([sys.executable,"-I","-B",str(ROOT/"probe_weight_view_r7_r3.py")],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    while process.poll() is None:
        free=available();minimum=min(minimum,free)
        if free<256*1024*1024:reason="RAM_RESERVE"
        elif shutil.disk_usage("C:\\").free<256*1024*1024:reason="C_RESERVE"
        elif shutil.disk_usage(ROOT).free<256*1024*1024:reason="D_RESERVE"
        elif time.perf_counter()-start>120:reason="PROBE_DEADLINE"
        if reason:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10)
            break
        time.sleep(.1)
report={"schema":"RHODIUM_SMALL_MODEL_WATCHDOG_V1","pid":process.pid,"exit":process.returncode,"guard_stop":reason,"minimum_free_physical_bytes":minimum,"elapsed_seconds":time.perf_counter()-start,"child_stopped":process.poll() is not None,"only_owned_child_targeted":True,"model_report_exists":(OUT/"REAL-MODEL-VERIFICATION.json").is_file(),"shared_services_modified":False}
(OUT/"WATCHDOG-VERIFICATION.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report),flush=True)
raise SystemExit(0 if process.returncode==0 and reason is None else 1)
