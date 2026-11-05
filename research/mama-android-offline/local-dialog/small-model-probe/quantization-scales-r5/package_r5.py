"""Package only own public-fixture diagnostics, never model/runtime payloads."""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/'probe-r5'
def canonical(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
names=['probe_scales_r5.py','run_guarded_probe_r5.py','test_instrumentation.py','verify_scales_r5.js','package_r5.py',
       'probe-r5/SCALE-DIAGNOSTIC.json','probe-r5/WATCHDOG-VERIFICATION.json','probe-r5/PROBE-PROCESS.log',
       'probe-r5/INDEPENDENT-VERIFICATION.json']
objects=[]
for name in names:
    p=ROOT/pathlib.PurePosixPath(name);b=p.read_bytes()
    objects.append({'path':name,'original_path':str(p),'bytes':len(b),'sha256':sha(b)})
body={'schema':'RHODIUM_QUANTIZATION_SCALES_R5_MANIFEST','scope':'PARTIAL_MODEL_DIAGNOSTIC_NOT_DEVICE_OR_FULL_MASTER_ACCEPTANCE',
      'signature':'UNSIGNED','parent':{'root_sha256':'d44e459ee18e776bc015227250c40b435c3c50718be278b47a8d2e6b0926efed',
      'archive_sha256':'df482de8a9b4576d63f0345b1ec358aca86ebd28bc1ec452cd3721970aceebef'},'objects':objects}
manifest={**body,'root_sha256':sha(canonical(body))}
archive=ROOT/'RHODIUM-SCALE-DIAGNOSTIC-R5-20261105.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr('MANIFEST.json',canonical(manifest))
    for o in objects:z.writestr(o['path'],(ROOT/pathlib.PurePosixPath(o['path'])).read_bytes())
with zipfile.ZipFile(archive) as z:
    for o in objects:
        b=z.read(o['path'])
        if len(b)!=o['bytes'] or sha(b)!=o['sha256']:raise RuntimeError('ZIP_READBACK')
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'root_sha256':manifest['root_sha256'],'objects':len(objects)}))
