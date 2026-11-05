const fs=require('fs'),crypto=require('crypto'),assert=require('assert/strict'),path=require('path');
const root=__dirname;
const report=JSON.parse(fs.readFileSync(path.join(root,'probe-r2','MODEL-PROBE.json'),'utf8'));
assert.equal(report.model_sha256,'a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc');
assert.equal(report.real_inference_completed,true);
assert.equal(report.answers.length,4);assert.equal(report.generation_trace.length,4);
const checks=report.answers.map((row,i)=>{
  assert.equal(row.http_status,200);assert.equal(row.reply.status,'MODEL_RESPONSE_UNVERIFIED');
  assert.equal(row.reply.actions_executed,false);
  const output=Buffer.from(row.reply.text,'utf8'),generated=Buffer.from(report.generation_trace[i].text,'utf8');
  assert(output.equals(generated),'GENERATED_AND_DELIVERED_TEXT_DIFFER');
  return {case:row.case,utf8_bytes:output.length,sha256:crypto.createHash('sha256').update(output).digest('hex'),generated_delivered_byte_equal:true};
});
const quality={remember_exact_MAPLE:report.answers[0].reply.text.trim()==='MAPLE',recall_contains_MAPLE:report.answers[1].reply.text.includes('MAPLE'),explain_only_echoes_question:report.answers[2].reply.text.trim()===report.answers[2].prompt.trim(),german_repeated_paragraphs:report.answers[3].reply.text.split('\n\n').filter(Boolean).length>1&&new Set(report.answers[3].reply.text.split('\n\n').filter(Boolean)).size===1,acceptance:'NOT_PASSED',scope:'EXACT_TEXT_CHECKS_PLUS_SEPARATE_HUMAN_REVIEW_REQUIRED'};
assert.equal(quality.remember_exact_MAPLE,false);assert.equal(quality.recall_contains_MAPLE,false);assert.equal(quality.explain_only_echoes_question,true);
const result={schema:'RHODIUM_REAL_PROBE_INDEPENDENT_BYTECHECK_V1',status:'PASS_TRANSPORT_BYTES_ONLY_QUALITY_NOT_ACCEPTED',checks,quality,real_owner_identity:false,android_tested:false};
fs.writeFileSync(path.join(root,'INDEPENDENT-VERIFICATION.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result));
