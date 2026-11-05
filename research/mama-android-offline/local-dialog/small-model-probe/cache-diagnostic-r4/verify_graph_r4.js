// Independent read-only wire walk and SHA validation; no neural math rerun.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const root = __dirname, out = path.join(root, 'probe-r4');
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
function integer(b, p, end) {
  let value = 0n;
  for (let j=0; j<10; j++) {
    if (p>=end) throw Error('TRUNCATED_VARINT');
    const v=b[p++];
    if (j===9 && v>1) throw Error('VARINT_OVERFLOW');
    value |= BigInt(v&127)<<BigInt(j*7);
    if (!(v&128)) return [value,p];
  }
  throw Error('VARINT_OVERFLOW');
}
function* fields(b, start, end) {
  let p=start;
  while(p<end) {
    let key; [key,p]=integer(b,p,end);
    const n=Number(key>>3n), w=Number(key&7n);
    if(n<1 || n>=2**29) throw Error('FIELD_NUMBER');
    let next;
    if(w===0) [,next]=integer(b,p,end);
    else if(w===1 || w===5) next=p+(w===1?8:4);
    else if(w===2) { let length; [length,p]=integer(b,p,end); if(length>BigInt(end-p))throw Error('TRUNCATED_LENGTH'); next=p+Number(length); }
    else throw Error('WIRE_TYPE');
    if(next>end)throw Error('TRUNCATED_FIELD');
    yield [n,w,p,next];p=next;
  }
}
const bytes=fs.readFileSync(path.join(root,'model','model_int8.onnx'));
const pin='a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc';
if(sha(bytes)!==pin)throw Error('MODEL_HASH');
const graphs=[...fields(bytes,0,bytes.length)].filter(([n,w])=>n===7&&w===2);
if(graphs.length!==1)throw Error('ONE_GRAPH_REQUIRED');
const ops={};
for(const [n,w,a,b] of fields(bytes,graphs[0][2],graphs[0][3])) {
  if(n!==1||w!==2)continue;
  let op,domain='';
  for(const [k,v,x,y] of fields(bytes,a,b))if(v===2){if(k===4)op=bytes.toString('utf8',x,y);if(k===7)domain=bytes.toString('utf8',x,y);}
  if(!op)throw Error('MISSING_OP');
  const key=domain+':'+op;ops[key]=(ops[key]||0)+1;
}
const reportPath=path.join(out,'CACHE-DIAGNOSTIC.json'), reportBytes=fs.readFileSync(reportPath);
const report=JSON.parse(reportBytes), watcher=JSON.parse(fs.readFileSync(path.join(out,'WATCHDOG-VERIFICATION.json')));
const sorted = o => JSON.stringify(Object.fromEntries(Object.entries(o).sort()));
if(sorted(ops)!==sorted(report.model_main_graph_ops))throw Error('GRAPH_COUNTS');
if(report.model_sha256!==pin)throw Error('REPORT_MODEL_PIN');
if(sha(fs.readFileSync(path.join(root,'probe_cache_r4.py')))!==report.source_sha256)throw Error('WORKER_HASH');
if(watcher.exit!==0 || watcher.guard_stop!==null || watcher.child_stopped!==true)throw Error('CHILD_EXIT');
const rows=[report.repeated_identical_full_input,report.no_cache_future_token_prefix,...report.cache_prefix_by_tensor,...report.same_input_partitioned_cache];
for(const r of rows){
  if(r.byte_equal!==(r.left_sha256===r.right_sha256))throw Error('HASH_EQUALITY_CONSISTENCY');
  if(!Number.isFinite(r.max_abs)||r.max_abs<0)throw Error('FINITE_DIFFERENCE');
}
const result={schema:'RHODIUM_R4_INDEPENDENT_GRAPH_CHECK',status:'PASS_HASH_GRAPH_AND_REPORT_CONSISTENCY_ONLY',
  model_sha256:pin,report_sha256:sha(reportBytes),node_count:Object.values(ops).reduce((a,b)=>a+b,0),
  dynamic_quantize_nodes:ops[':DynamicQuantizeLinear'],attention_nodes:ops['com.microsoft:GroupQueryAttention'],
  compared_report_rows:rows.length,neural_arithmetic_independently_recomputed:false,
  source_sha256:sha(fs.readFileSync(__filename))};
fs.writeFileSync(path.join(out,'INDEPENDENT-GRAPH-VERIFICATION.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
process.stdout.write(JSON.stringify(result)+'\n');
