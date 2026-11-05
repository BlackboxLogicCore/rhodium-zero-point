// Independent direct payload/offset comparison. Not an ONNX runtime/checker.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function integer(b,p,end){let n=0n;for(let i=0;i<10;i++){if(p>=end)throw Error('VARINT');const v=b[p++];if(i===9&&v>1)throw Error('OVERFLOW');n|=BigInt(v&127)<<BigInt(i*7);if(v<128)return[n,p];}throw Error('OVERFLOW');}
function fields(b,start=0,end=b.length){const rows=[];let p=start;while(p<end){const begin=p;let tag;[tag,p]=integer(b,p,end);const n=Number(tag>>3n),w=Number(tag&7n);let q;
 if(n<1||n>=2**29)throw Error('FIELD');if(w===0)[,q]=integer(b,p,end);else if(w===1||w===5)q=p+(w===1?8:4);else if(w===2){let len;[len,p]=integer(b,p,end);if(len>BigInt(end-p))throw Error('LENGTH');q=p+Number(len);}else throw Error('WIRE');if(q>end)throw Error('TRUNCATED');rows.push({n,w,begin,p,q});p=q;}return rows;}
function graph(b){const a=fields(b).filter(x=>x.n===7&&x.w===2);if(a.length!==1)throw Error('GRAPH');return fields(b,a[0].p,a[0].q);}
function tensorName(b,row){const names=fields(b,row.p,row.q).filter(x=>x.n===8&&x.w===2);if(names.length!==1)throw Error('NAME');return b.toString('utf8',names[0].p,names[0].q);}
const [source,view,receipt]=process.argv.slice(2);if(!receipt)throw Error('ARGS');
const a=fs.readFileSync(source),b=fs.readFileSync(view),r=JSON.parse(fs.readFileSync(receipt));
if(sha(a)!==r.source_sha256||sha(b)!==r.view_sha256)throw Error('FILE_HASH');
const ga=graph(a),gb=graph(b);if(ga.length!==gb.length)throw Error('GRAPH_FIELDS');
let count=0,total=0;
for(let i=0;i<ga.length;i++){
 const x=ga[i],y=gb[i];if(x.n!==y.n||x.w!==y.w)throw Error('FIELD_ORDER');
 if(x.n!==5){if(!a.subarray(x.begin,x.q).equals(b.subarray(y.begin,y.q)))throw Error('NON_INITIALIZER_CHANGED');continue;}
 const na=tensorName(a,x),nb=tensorName(b,y);if(na!==nb)throw Error('NAME_CHANGED');
 const ra=fields(a,x.p,x.q),rb=fields(b,y.p,y.q),raw=ra.filter(t=>t.n===9&&t.w===2);
 if(!raw.length||rb.some(t=>t.n===9)){if(!a.subarray(x.p,x.q).equals(b.subarray(y.p,y.q)))throw Error('RETAINED_TENSOR_CHANGED');continue;}
 const meta={};for(const f of rb.filter(t=>t.n===13)){const kv=fields(b,f.p,f.q),k=kv.find(v=>v.n===1),v=kv.find(v=>v.n===2);meta[b.toString('utf8',k.p,k.q)]=b.toString('utf8',v.p,v.q);}
 if(meta.location!==path.basename(source)||!/^[0-9]+$/.test(meta.offset)||!/^[0-9]+$/.test(meta.length))throw Error('METADATA');
 const offset=Number(meta.offset),length=Number(meta.length),entry=r.tensors.find(t=>t.name===na);
 if(!Number.isSafeInteger(offset)||!Number.isSafeInteger(length)||offset<0||offset+length>a.length)throw Error('BOUNDS');
 const original=a.subarray(raw[0].p,raw[0].q),pointed=a.subarray(offset,offset+length);
 if(!pointed.equals(original)||!entry||entry.offset!==offset||entry.bytes!==length||entry.sha256!==sha(pointed))throw Error('WEIGHT_BYTES');
 for(const loc0 of ra.filter(t=>t.n===14)){if(loc0.w!==0||integer(a,loc0.p,loc0.q)[0]!==0n)throw Error('ORIGINAL_NOT_INTERNAL');}
 const before=ra.filter(t=>t.n!==9&&t.n!==14).map(t=>a.subarray(t.begin,t.q)),after=rb.filter(t=>t.n!==13&&t.n!==14).map(t=>b.subarray(t.begin,t.q));
 if(!Buffer.concat(before).equals(Buffer.concat(after)))throw Error('TENSOR_METADATA_CHANGED');
 const loc=rb.filter(t=>t.n===14&&t.w===0);if(loc.length!==1||integer(b,loc[0].p,loc[0].q)[0]!==1n||rb.some(t=>t.n===9))throw Error('EXTERNAL_LOCATION');
 count++;total+=length;
}
const ta=fields(a).filter(t=>t.n!==7).map(t=>a.subarray(t.begin,t.q)),tb=fields(b).filter(t=>t.n!==7).map(t=>b.subarray(t.begin,t.q));
if(!Buffer.concat(ta).equals(Buffer.concat(tb))||count!==r.tensors.length)throw Error('MODEL_FIELDS');

const dir=path.dirname(receipt), report=JSON.parse(fs.readFileSync(path.join(dir,'REAL-MODEL-VERIFICATION.json')));
const arrays=report.logits.map(row=>{const bytes=fs.readFileSync(path.join(dir,row.path));if(bytes.length!==row.bytes||sha(bytes)!==row.sha256||row.sha256!==row.expected_r4_sha256)throw Error('LOGIT_BYTES');return bytes;});
let maximum=0,sameTop1=0;
for(let t=0;t<30;t++){let bestA=-Infinity,bestB=-Infinity,ia=-1,ib=-1;
 for(let k=0;k<49152;k++){const p=(t*49152+k)*4,x=arrays[0].readFloatLE(p),y=arrays[1].readFloatLE(p);if(!Number.isFinite(x)||!Number.isFinite(y))throw Error('FINITE');maximum=Math.max(maximum,Math.abs(x-y));if(x>bestA){bestA=x;ia=k;}if(y>bestB){bestB=y;ib=k;}}
 if(ia===ib)sameTop1++;
}
const result={schema:'RHODIUM_REAL_WEIGHT_VIEW_ORACLE_R7',status:'PASS_WEIGHT_BYTES_OFFSETS_AND_TWO_LOGIT_BUFFERS_ONLY',model_sha256:sha(a),view_sha256:sha(b),tensors:count,weight_bytes:total,logit_buffers:2,prefix_max_absolute_difference:maximum,prefix_same_top1_positions:sameTop1,neural_arithmetic_independently_recomputed:false,source_sha256:sha(fs.readFileSync(__filename))};
fs.writeFileSync(path.join(dir,'INDEPENDENT-VERIFICATION.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result));
