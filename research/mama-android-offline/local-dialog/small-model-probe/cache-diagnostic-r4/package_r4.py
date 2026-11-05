"""Package only own public-fixture diagnostics, never model/runtime payloads."""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
OUT=ROOT/'probe-r4'
def canonical(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
names=['probe_cache_r4.py','run_guarded_probe_r4.py','inspect_graph_r4.py','test_wire_reader.py','verify_graph_r4.js','package_r4.py',
       'probe-r4/CACHE-DIAGNOSTIC.json','probe-r4/GRAPH-INTERFACE.json','probe-r4/GRAPH-STRUCTURE.json',
       'probe-r4/WATCHDOG-VERIFICATION.json','probe-r4/PROBE-PROCESS.log','probe-r4/INDEPENDENT-GRAPH-VERIFICATION.json']
objects=[]
for name in names:
    p=ROOT/pathlib.PurePosixPath(name);b=p.read_bytes()
    objects.append({'path':name,'original_path':str(p),'bytes':len(b),'sha256':sha(b)})
body={'schema':'RHODIUM_MODEL_CACHE_R4_MANIFEST','scope':'PARTIAL_MODEL_DIAGNOSTIC_NOT_DEVICE_OR_FULL_MASTER_ACCEPTANCE',
      'signature':'UNSIGNED','parent':{'root_sha256':'2ac951f8c943cd45fcaa75e968bb71a95a6365f56859ec3dda64187156e9b0c8',
      'archive_sha256':'7cd2fa81e5e8e708fe1ba2490fbddf3ba9bf9063346e49bdc9962ab38e6d45a4'},'objects':objects}
manifest={**body,'root_sha256':sha(canonical(body))}
archive=ROOT/'RHODIUM-CACHE-DIAGNOSTIC-R4-20261105.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr('MANIFEST.json',canonical(manifest))
    for o in objects:z.writestr(o['path'],(ROOT/pathlib.PurePosixPath(o['path'])).read_bytes())
with zipfile.ZipFile(archive) as z:
    for o in objects:
        b=z.read(o['path'])
        if len(b)!=o['bytes'] or sha(b)!=o['sha256']:raise RuntimeError('ZIP_READBACK')
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'root_sha256':manifest['root_sha256'],'objects':len(objects)}))
