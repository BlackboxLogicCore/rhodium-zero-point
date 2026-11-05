// Independent read-only wire walk and SHA validation; no neural math rerun.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const root = __dirname, out = path.join(root, 'probe-r8');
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

const source=fs.readFileSync(path.join(root,'model/rhodium-weight-view-r7-r3.onnx'));
const fixed=fs.readFileSync(path.join(root,'model/rhodium-fixed-quant-control-r8.onnx'));
const instrumented=fs.readFileSync(path.join(root,'model/rhodium-quant-instrument-r8.onnx'));
const report=JSON.parse(fs.readFileSync(path.join(out,'COUNTEREXPERIMENT.json')));
const calibration=JSON.parse(fs.readFileSync(path.join(out,'CALIBRATION.json'))).parameters;
if(sha(source)!==report.source_view_sha256||sha(fixed)!==report.fixed_model_sha256||sha(instrumented)!==report.instrumented_model_sha256)throw Error('MODEL_PINS');
function entries(b,a=0,z=b.length){return [...fields(b,a,z)];}
function graph(b){const g=entries(b).filter(x=>x[0]===7&&x[1]===2);if(g.length!==1)throw Error('ONE_GRAPH');return g[0];}
function str(b,e,n){return e.filter(x=>x[0]===n&&x[1]===2).map(x=>b.toString('utf8',x[2],x[3]));}
function node(b,e){const r=entries(b,e[2],e[3]);return{entries:r,op:str(b,r,4)[0],inputs:str(b,r,1),outputs:str(b,r,2),domain:str(b,r,7)};}
function constantRaw(b,n,output,dtype,expected){
 if(n.op!=='Constant'||JSON.stringify(n.outputs)!==JSON.stringify([output])||n.inputs.length)throw Error('CONSTANT_SIGNATURE');
 const attrs=n.entries.filter(x=>x[0]===5&&x[1]===2);if(attrs.length!==1)throw Error('ATTRIBUTE_COUNT');
 const ar=entries(b,attrs[0][2],attrs[0][3]);
 if(str(b,ar,1)[0]!=='value')throw Error('VALUE_ATTRIBUTE');
 const ts=ar.filter(x=>x[0]===5&&x[1]===2);if(ts.length!==1)throw Error('TENSOR');
 const tr=entries(b,ts[0][2],ts[0][3]);if(tr.some(x=>x[0]===1))throw Error('SCALAR');
 const type=tr.filter(x=>x[0]===2&&x[1]===0);if(type.length!==1||integer(b,type[0][2],type[0][3])[0]!==BigInt(dtype))throw Error('DTYPE');
 const raw=tr.filter(x=>x[0]===9&&x[1]===2);if(raw.length!==1||b.subarray(raw[0][2],raw[0][3]).toString('hex')!==expected)throw Error('CALIBRATION_BYTES');
}
const gs=graph(source),gf=graph(fixed),gi=graph(instrumented);
const sr=entries(source,gs[2],gs[3]),fr=entries(fixed,gf[2],gf[3]);
let cursor=0,replaced=0;
for(const e of sr){
 const n=e[0]===1&&e[1]===2?node(source,e):null;
 if(n&&n.op==='DynamicQuantizeLinear'){
  const three=fr.slice(cursor,cursor+3);if(three.length!==3||three.some(t=>t[0]!==1||t[1]!==2))throw Error('TRIPLE');
  const [a,b,c]=three.map(t=>node(fixed,t)),[y,ys,yz]=n.outputs,cal=calibration[ys];if(!cal)throw Error('CALIBRATION_KEY');
  constantRaw(fixed,a,ys,1,cal.scale_f32le);constantRaw(fixed,b,yz,2,cal.zero_u8);
  if(c.op!=='QuantizeLinear'||JSON.stringify(c.inputs)!==JSON.stringify([n.inputs[0],ys,yz])||JSON.stringify(c.outputs)!==JSON.stringify([y]))throw Error('QUANTIZE_SIGNATURE');
  cursor+=3;replaced++;
 }else{
  const t=fr[cursor++];if(!t||e[0]!==t[0]||e[1]!==t[1]||!source.subarray(e[2],e[3]).equals(fixed.subarray(t[2],t[3])))throw Error('UNCHANGED_GRAPH_FIELD');
 }
}
if(cursor!==fr.length||replaced!==120||Object.keys(calibration).length!==120)throw Error('REPLACEMENT_COUNT');
const other=(b,g)=>entries(b).filter(e=>e!==g&&e[0]!==7).map(e=>[e[0],e[1],b.subarray(e[2],e[3]).toString('hex')]);
if(JSON.stringify(other(source,gs))!==JSON.stringify(other(fixed,gf))||JSON.stringify(other(source,gs))!==JSON.stringify(other(instrumented,gi)))throw Error('OTHER_MODEL_FIELDS');
if(!source.subarray(gs[2],gs[3]).equals(instrumented.subarray(gi[2],gi[2]+gs[3]-gs[2])))throw Error('INSTRUMENTATION_GRAPH_PREFIX');
if(entries(instrumented,gi[2]+gs[3]-gs[2],gi[3]).length!==240)throw Error('240_INSTRUMENTED_OUTPUTS');
const originalBase=fs.readFileSync(path.join(root,'probe-r7-r3/PREFIX-30-LOGITS.f32le'));
const originalExtended=fs.readFileSync(path.join(root,'probe-r7-r3/EXTENDED-PREFIX-LOGITS.f32le'));
const fixedBase=fs.readFileSync(path.join(out,'FIXED-BASE.f32le')),fixedExtended=fs.readFileSync(path.join(out,'FIXED-EXTENDED-PREFIX.f32le'));
if(!fixedBase.equals(originalBase)||!fixedBase.equals(fixedExtended)||sha(fixedBase)!==report.fixed_hashes.base||sha(fixedExtended)!==report.fixed_hashes.extended)throw Error('DIRECT_BYTE_COMPARISON');
if(sha(originalBase)!==report.instrumented_original_hashes.base||sha(originalExtended)!==report.instrumented_original_hashes.extended)throw Error('REFERENCE_HASHES');
let beforeMax=0,afterMax=0,beforeChanged=0,afterChanged=0;
for(let t=0;t<30;t++){const best=[-Infinity,-Infinity,-Infinity,-Infinity],where=[-1,-1,-1,-1];
 for(let k=0;k<49152;k++){const p=(t*49152+k)*4,v=[originalBase.readFloatLE(p),originalExtended.readFloatLE(p),fixedBase.readFloatLE(p),fixedExtended.readFloatLE(p)];
  if(v.some(x=>!Number.isFinite(x)))throw Error('FINITE');beforeMax=Math.max(beforeMax,Math.abs(v[0]-v[1]));afterMax=Math.max(afterMax,Math.abs(v[2]-v[3]));
  for(let j=0;j<4;j++)if(v[j]>best[j]){best[j]=v[j];where[j]=k;}
 }if(where[0]!==where[1])beforeChanged++;if(where[2]!==where[3])afterChanged++;
}
const result={schema:'RHODIUM_QUANT_CONTROL_ORACLE_R8',status:'PASS_SINGLE_PREFIX_INTERVENTION_STRUCTURE_AND_BYTES_ONLY',replacement_nodes:replaced,constants:240,other_graph_fields_byte_preserved:true,baseline_directly_byte_equal:true,fixed_prefix_directly_byte_equal:true,before_max_abs:beforeMax,after_max_abs:afterMax,before_changed_top1_positions:beforeChanged,after_changed_top1_positions:afterChanged,neural_arithmetic_independently_recomputed:false,source_sha256:sha(fs.readFileSync(__filename))};
fs.writeFileSync(path.join(out,'INDEPENDENT-VERIFICATION.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result));
