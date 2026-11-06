import hashlib,json,struct,pathlib,math
root=pathlib.Path(__file__).resolve().parent
paths=[root/'probe-r9',root/'probe-r10']
reports=[json.loads((p/'HELD-OUT-VALIDATION.json').read_bytes()) for p in paths]
a,b=reports
assert all(a[k]==b[k] for k in ('fixtures','models','runtime','original_model_sha256'))
assert b['graph_optimization']=='ORT_DISABLE_ALL'
rows=[]
assert len(a['records'])==len(b['records'])==6
for x,y in zip(a['records'],b['records']):
    assert (x['model'],x['case'])==(y['model'],y['case'])
    assert x['outputs'].keys()==y['outputs'].keys()
    for mode in x['outputs']:
        values=[]
        for p,r in zip(paths,(x,y)):
            info=r['outputs'][mode]
            data=(p/info['path']).read_bytes()
            assert len(data)==196608 and hashlib.sha256(data).hexdigest()==info['sha256']
            logits=struct.unpack('<49152f',data)
            assert all(map(math.isfinite,logits))
            top=max(range(len(logits)),key=logits.__getitem__)
            assert top==info['argmax']
            values.append((data,logits,top))
        (raw1,logits1,top1),(raw2,logits2,top2)=values
        rows.append(dict(model=x['model'],case=x['case'],mode=mode,byte_equal=raw1==raw2,top1_equal=top1==top2,max_abs=max(abs(i-j) for i,j in zip(logits1,logits2)),sha256_r9=x['outputs'][mode]['sha256'],sha256_r10=y['outputs'][mode]['sha256']))
assert len(rows)==30
out=dict(scope='WINDOWS_CPU_FIXTURE_ONLY',comparison='ORT_ENABLE_BASIC versus ORT_DISABLE_ALL',r10_report_sha256=hashlib.sha256((paths[1]/'HELD-OUT-VALIDATION.json').read_bytes()).hexdigest(),r10_worker_sha256=b['source_sha256'],r10_watchdog=json.loads((paths[1]/'WATCHDOG-VERIFICATION.json').read_bytes()),byte_equal=sum(r['byte_equal'] for r in rows),top1_equal=sum(r['top1_equal'] for r in rows),max_abs=max(r['max_abs'] for r in rows),r10_cache=[dict(model=r['model'],case=r['case'],comparisons=r['cache_comparisons']) for r in b['records']],arrays=rows)
with (paths[1]/'OPTIMIZATION-COMPARISON.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
print(json.dumps({k:v for k,v in out.items() if k!='arrays'}))
