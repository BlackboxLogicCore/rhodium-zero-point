from pathlib import Path
import hashlib,importlib.util,json,sys,time
base=Path(sys.argv[1])
script=base/'verify_large_restore_20261111.py'
assert hashlib.sha256(script.read_bytes()).hexdigest()=='02548da432e5b7c42dd2009ef3fd0fb4b50d303bbec637fbe4dcd771416f122d'
spec=importlib.util.spec_from_file_location('stream_check',script)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
root=base/'PAYLOAD-STREAM-EVIDENCE-20261111-RUN1'
digest='6a420843403071955210338ee559a0cc06ff20d49bb618edfd65014618b213f9'
rows=module.pinned(root/'STREAM-EVIDENCE.json',digest)['results']
targets=[r for r in rows if r['result']=='HASH_MATCH_SOURCE_MISSING']
assert len(targets)==2 and targets[0]['expected_sha256']==targets[1]['expected_sha256']
expected=targets[0]['expected_sha256']
same_digest=[r for r in rows if r['result']=='BYTE_AND_HASH_MATCH' and r['source_sha256']==expected]
def run_path(row):
    pin=row['chain_sha256']
    parent=module.pinned(base/'CHAIN-AUDIT-V1-3-RUN1'/'chains'/(pin+'.json'),pin)['parent']
    assert parent['sha256']==row['parent_sha256']
    path=Path(parent['path'])
    module.pinned(path,parent['sha256'])
    return path.resolve(strict=True).parent
paths=[module.safe_file(Path(r['restore_path']),run_path(r)) for r in targets]
begin=time.perf_counter()
candidate=same_digest[0] if same_digest else None
if candidate:
    run=run_path(candidate)
    comparison=module.safe_file(run/'source'/'input.bin',run)
    jobs=[(p,comparison) for p in paths]
else:
    jobs=[tuple(paths)]
size=targets[0]['expected_bytes']
for a,b in jobs:
    assert module.compare(a,b,size)==(expected,expected,True)
report=dict(schema='rhodium.historical.restore-peer-bytecheck.r1',upstream_sha256=digest,
            comparison='DIFFERENT_RUN_SOURCE' if candidate else 'RESTORE_PEER_ONLY',
            byte_equal=True,sha256=expected,bytes_per_file=size,comparison_count=len(jobs),
            comparisons=[dict(left=str(a),right=str(b)) for a,b in jobs],
            new_restores=0,elapsed_ms=round((time.perf_counter()-begin)*1000))
data=module.canonical(report)
with (root/'PEER-BYTECHECK.json').open('xb') as f:
    f.write(data)
print(json.dumps({k:v for k,v in report.items() if k!='comparisons'}))
print(hashlib.sha256(data).hexdigest())
