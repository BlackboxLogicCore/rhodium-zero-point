from pathlib import Path
from hashlib import sha256,file_digest
import json,sys,time
root=Path(sys.argv[1])
start=time.perf_counter()
raw=(root/'PAYLOAD-EVIDENCE.json').read_bytes()
pin=sha256(raw).hexdigest()
assert pin=='69825641fccbe62f297ab080959b722db0ebd94194d69e783b1c9bb75fc8e501'
cache={}
rows=[]
for r in json.loads(raw)['findings']:
    if r['result']!='MISSING' or r.get('same_run_source_status')!='READ_BUDGET':
        continue
    target=Path(r['restore_path'])
    chain_pin=r['chain_sha256']
    chain_bytes=(root.parent/'CHAIN-AUDIT-V1-3-RUN1'/'chains'/(chain_pin+'.json')).read_bytes()
    if sha256(chain_bytes).hexdigest()!=chain_pin:
        raise ValueError('chain mismatch')
    parent=json.loads(chain_bytes)['parent']
    if parent['sha256']!=r['parent_sha256']:
        raise ValueError('parent mismatch')
    run=Path(parent['path']).resolve(strict=True).parent
    source=(run/'source'/'input.bin').resolve(strict=True)
    source.relative_to(run.resolve(strict=True))
    key=(source,r['expected_bytes'],r['expected_sha256'])
    if key not in cache:
        old=source.stat()
        if old.st_size!=key[1] or old.st_size>134217728:
            raise ValueError('source size')
        with source.open('rb') as f:
            observed=file_digest(f,'sha256').hexdigest()
        new=source.stat()
        if (old.st_mtime_ns,old.st_size)!=(new.st_mtime_ns,new.st_size):
            raise ValueError('source changed')
        cache[key]=observed
    rows.append(dict(restore_path=str(target),source_path=str(source),sha256=cache[key],
        match=cache[key]==key[2],size=key[1],phase=r['phase'],parent_sha256=r['parent_sha256']))
assert len(rows)==6
report=dict(schema='rhodium.historical.missing-restore-source-check.r1',upstream_sha256=pin,
    matching_phases=sum(r['match'] for r in rows),unique_sources=len(cache),bytes_read=sum(k[1] for k in cache),
    new_restores=0,elapsed_ms=round((time.perf_counter()-start)*1000),findings=rows)
data=(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n').encode()
with (root/'MISSING-RESTORE-SOURCE-CHECK.json').open('xb') as f:
    f.write(data)
print(json.dumps({k:v for k,v in report.items() if k!='findings'}))
print(sha256(data).hexdigest())
