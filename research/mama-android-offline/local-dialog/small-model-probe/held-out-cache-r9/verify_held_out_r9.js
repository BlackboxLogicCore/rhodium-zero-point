"use strict";
const fs=require("fs"),path=require("path"),crypto=require("crypto");
const R=__dirname,O=path.join(R,"probe-r9");
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const assert=(x,msg)=>{if(!x)throw Error(msg);};
function stats(a,b){
 assert(a.length===196608&&b.length===a.length,"ARRAY_LENGTH");
 let maximum=0,ai=0,bi=0,av=-Infinity,bv=-Infinity;
 for(let i=0;i<49152;i++){
  const x=a.readFloatLE(i*4),y=b.readFloatLE(i*4);
  assert(Number.isFinite(x)&&Number.isFinite(y),"NONFINITE");
  maximum=Math.max(maximum,Math.abs(x-y));
  if(x>av){av=x;ai=i;}if(y>bv){bv=y;bi=i;}
 }
 return {max_abs:maximum,direct_byte_equal:a.equals(b),same_top1:ai===bi};
}
const report=JSON.parse(fs.readFileSync(path.join(O,"HELD-OUT-VALIDATION.json"),"utf8"));
assert(report.records.length===6&&report.fixtures.length===3&&report.cache_absolute_tolerance===1e-4,"REPORT_COUNTS");
assert(!report.owner_data_used&&!report.generated_response_test&&!report.device_acceptance,"SCOPE");
const verified=[],arrays=new Map(),seen=new Set();
for(const r of report.records){
 const fixture=report.fixtures.find(x=>x.name===r.case);
 assert(fixture&&fixture.token_ids.length===r.tokens&&r.tokens<=96,"FIXTURE");
 assert(["dynamic","fixed_r8"].includes(r.model),"MODEL");
 const key=r.model+"/"+r.case;assert(!seen.has(key),"DUPLICATE");seen.add(key);
 const bs={};
 for(const kind of ["base","extended_prefix","split_first","split_half","tokenwise"]){
  const p=r.outputs[kind];assert(p.path===r.model+"--"+r.case+"--"+kind+".f32le","PATH");
  const b=fs.readFileSync(path.join(O,p.path));assert(b.length===p.bytes&&sha(b)===p.sha256,"OUTPUT_HASH");
  bs[kind]=b;
 }
 const prefix=stats(bs.base,bs.extended_prefix);
 assert(JSON.stringify(prefix)===JSON.stringify(r.prefix),"PREFIX_METRIC");
 const cache=[];
 for(const c of r.cache_comparisons){
  assert(["split_first","split_half","tokenwise"].includes(c.kind),"CACHE_KIND");
  const expected=c.kind==="split_first"?[1,r.tokens-1]:c.kind==="split_half"?[Math.floor(r.tokens/2),r.tokens-Math.floor(r.tokens/2)]:Array(r.tokens).fill(1);
  assert(JSON.stringify(c.partition)===JSON.stringify(expected),"PARTITION");
  const s=stats(bs.base,bs[c.kind]);
  for(const k of ["max_abs","direct_byte_equal","same_top1"])assert(s[k]===c[k],"CACHE_METRIC");
  assert(c.within_1e_4===(s.max_abs<=1e-4),"TOLERANCE");
  cache.push({kind:c.kind,...s,within_1e_4:s.max_abs<=1e-4});
 }
 assert(cache.length===3&&new Set(cache.map(x=>x.kind)).size===3,"PARTITION_COUNT");
 arrays.set(key,bs.base);verified.push({model:r.model,case:r.case,prefix,cache});
}
const cross_model=report.fixtures.map(f=>({case:f.name,...stats(arrays.get("dynamic/"+f.name),arrays.get("fixed_r8/"+f.name))}));
const summary={schema:"RHODIUM_R9_INDEPENDENT_NUMERIC_VERIFICATION",status:"PASS_RECORDED_BYTES_AND_METRICS_ONLY",verified_records:verified.length,verified_arrays:30,verified,cross_model,
 fixed_prefix_byte_equal_cases:verified.filter(r=>r.model==="fixed_r8"&&r.prefix.direct_byte_equal).length,
 fixed_cache_comparisons_within_1e_4:verified.filter(r=>r.model==="fixed_r8").flatMap(r=>r.cache).filter(c=>c.within_1e_4).length,
 fixed_cache_same_top1:verified.filter(r=>r.model==="fixed_r8").flatMap(r=>r.cache).filter(c=>c.same_top1).length,
 report_sha256:sha(fs.readFileSync(path.join(O,"HELD-OUT-VALIDATION.json"))),source_sha256:sha(fs.readFileSync(__filename)),neural_arithmetic_independently_recomputed:false};
fs.writeFileSync(path.join(O,"INDEPENDENT-VERIFICATION.json"),JSON.stringify(summary,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify(summary));
