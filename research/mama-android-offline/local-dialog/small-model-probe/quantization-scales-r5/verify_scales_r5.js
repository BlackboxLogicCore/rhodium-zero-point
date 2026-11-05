// Independent read-only wire walk and SHA validation; no neural math rerun.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const root = __dirname, out = path.join(root, 'probe-r5');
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

const a=fs.readFileSync(path.join(root,'model','model_int8.onnx'));
const b=fs.readFileSync(path.join(out,'model-with-scale-outputs.onnx'));
const raw=fs.readFileSync(path.join(out,'SCALE-DIAGNOSTIC.json')),r=JSON.parse(raw);
if(sha(a)!==r.model_sha256 || sha(b)!==r.derivative_sha256)throw Error('MODEL_HASH');
const pa=[...fields(a,0,a.length)],pb=[...fields(b,0,b.length)];
if(pa.length!==pb.length)throw Error('TOP_FIELDS');
const additions=[];
for(let i=0;i<pa.length;i++){
 const [n,w,x,y]=pa[i],[nn,ww,u,v]=pb[i];if(n!==nn||w!==ww)throw Error('FIELD_ID');
 if(n!==7){if(!a.subarray(x,y).equals(b.subarray(u,v)))throw Error('TOP_FIELD_CHANGED');continue;}
 if(!a.subarray(x,y).equals(b.subarray(u,u+y-x)))throw Error('ORIGINAL_GRAPH_CHANGED');
 for(const [k,t,p,q] of fields(b,u+y-x,v)){
  if(k!==12||t!==2)throw Error('ONLY_OUTPUTS_MAY_BE_ADDED');
  const vi=[...fields(b,p,q)];if(vi.length!==2||vi[0][0]!==1||vi[1][0]!==2)throw Error('VALUE_INFO');
  additions.push(b.toString('utf8',vi[0][2],vi[0][3]));
  const expected=Buffer.from('0a0408011200','hex');if(!b.subarray(vi[1][2],vi[1][3]).equals(expected))throw Error('FLOAT_SCALAR_TYPE');
 }
}
if(additions.length!==120||new Set(additions).size!==120)throw Error('120_OUTPUTS');
let changed=0;
for(let i=0;i<r.scales.length;i++){
 const row=r.scales[i];if(row.name!==additions[i])throw Error('SCALE_NAME');
 for(const side of ['base','extended']){const q=row[side],buf=Buffer.from(q.float32_le_hex,'hex');if(buf.length!==4||buf.readFloatLE(0)!==q.value||!Number.isFinite(q.value)||q.value<=0)throw Error('FLOAT_BYTES');}
 const equal=row.base.float32_le_hex===row.extended.float32_le_hex;if(equal!==row.same_bytes)throw Error('EQUALITY');if(!equal)changed++;
}
if(changed!==r.changed_scales||r.scales.length!==120)throw Error('COUNT');
const priorBytes=fs.readFileSync(path.join(root,'probe-r4','CACHE-DIAGNOSTIC.json'));
if(sha(priorBytes)!=='1989287067f88d555eb8b0bc9099d17914faab350e4bbcd9d523d47bc5101004')throw Error('R4_REPORT_PIN');
const prior=JSON.parse(priorBytes);
if(r.base_logits_sha256!==prior.repeated_identical_full_input.left_sha256 || r.extended_prefix_logits_sha256!==prior.no_cache_future_token_prefix.right_sha256 || !r.original_logits_byte_exact_to_r4)throw Error('INSTRUMENTATION_LOGITS');
const watch=JSON.parse(fs.readFileSync(path.join(out,'WATCHDOG-VERIFICATION.json')));
if(watch.exit!==0||watch.guard_stop!==null||!watch.child_stopped)throw Error('WATCHDOG');
if(sha(fs.readFileSync(path.join(root,'probe_scales_r5.py')))!==r.source_sha256)throw Error('SOURCE_PIN');
const result={schema:'RHODIUM_SCALE_INDEPENDENT_R5',status:'PASS_MODEL_DERIVATION_FLOAT_BYTES_AND_RECORDED_LOGIT_BINDING_ONLY',report_sha256:sha(raw),model_sha256:sha(a),derivative_sha256:sha(b),original_graph_and_weights_bytes_preserved:true,appended_float_scalar_outputs:additions.length,changed_scales:changed,neural_arithmetic_independently_recomputed:false,source_sha256:sha(fs.readFileSync(__filename))};
fs.writeFileSync(path.join(out,'INDEPENDENT-VERIFICATION.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});process.stdout.write(JSON.stringify(result)+'\n');
