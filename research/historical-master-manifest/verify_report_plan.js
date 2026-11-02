'use strict';
// Plan-file integrity only. Never opens any historical target path.
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const assert = (ok, message) => { if (!ok) throw Error(message); };
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(value) {
  if (value === null || typeof value === 'boolean') return JSON.stringify(value);
  if (typeof value === 'string') return JSON.stringify(value).replace(/[^\x20-\x7e]/g, c => '\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
  if (typeof value === 'number') { assert(Number.isSafeInteger(value),'UNSAFE_NUMBER'); return String(value); }
  if (Array.isArray(value)) return '['+value.map(canonical).join(',')+']';
  assert(value && typeof value === 'object', 'INVALID_TYPE');
  return '{'+Object.keys(value).sort().map(k => canonical(k)+':'+canonical(value[k])).join(',')+'}';
}
function verify(rootFile, expected) {
  const base = fs.realpathSync(path.dirname(path.resolve(rootFile)));
  const bytes = fs.readFileSync(rootFile);
  assert(/^[a-f0-9]{64}$/.test(expected) && sha(bytes) === expected,'ROOT_DIGEST_MISMATCH');
  const root = JSON.parse(bytes);
  assert(canonical(root) === bytes.toString('ascii'),'ROOT_NOT_CANONICAL');
  assert(root.schema === 'RHODIUM_HISTORICAL_REPORT_PLAN_V1','SCHEMA_MISMATCH');
  assert(root.originals_read === 0 && root.new_box_tests === 0 && root.fresh_best_ever_count === 0 && root.signature_status === 'UNSIGNED','FALSE_EVIDENCE_CLAIM');
  function read(ref, raw = false) {
    assert(/^(links\/[a-f0-9]{64}\.json|registers\/(?:[0-9]+\.csv|SHA256SUMS\.txt)|TARGETED-REPORT-SEED\.json|UNRESOLVED-COLD-ROWS\.json|HISTORICAL-BEST-CLAIMS\.json)$/.test(ref.path),'UNSAFE_CHILD_PATH');
    const full = path.join(base, ref.path);
    assert(!fs.lstatSync(full).isSymbolicLink() && fs.realpathSync(full).startsWith(base+path.sep),'CHILD_OUTSIDE_PLAN');
    const data = fs.readFileSync(full);
    assert(sha(data) === ref.sha256,'CHILD_DIGEST_MISMATCH');
    if (raw) return;
    const value = JSON.parse(data);
    assert(canonical(value) === data.toString('ascii'),'CHILD_NOT_CANONICAL');
    return value;
  }
  for (const ref of root.members) read(ref, true);
  const ids = new Set(), byHash = new Map();
  for (const ref of root.links) {
    const link = read(ref);
    assert(!ids.has(link.report_id),'DUPLICATE_REPORT_ID'); ids.add(link.report_id);
    assert(link.original_verification === 'NOT_READ_IN_THIS_RUN' && link.best_ever_eligible === false,'FALSE_ORIGINAL_CLAIM');
    assert(sha(Buffer.from(canonical(link.reported_metadata),'ascii')) === link.reported_row_sha256,'REPORTED_ROW_MISMATCH');
    for (const cold of link.cold_register_links) {
      assert(sha(Buffer.from(canonical(cold.reported_metadata),'ascii')) === cold.row_sha256,'COLD_ROW_MISMATCH');
      const row = cold.reported_metadata, original = link.reported_metadata;
      assert(row.id === original.id && row.path === original.path && row.sha256.toLowerCase() === original.sha256.toLowerCase(),'FALSE_COLD_JOIN');
    }
    byHash.set(ref.sha256,link);
  }
  const seed = read(root.targeted_seed);
  for (const target of seed.files) {
    const link = byHash.get(target.metadata_link.sha256);
    assert(link && link.target_status === 'READ_PLANNED','UNLINKED_TARGET');
    const row = link.reported_metadata;
    assert(target.path === row.path && target.sha256 === row.sha256.toLowerCase() && target.bytes === Number(row.bytes) && target.reported_status === (row.reported_status ?? 'UNASSESSED'),'TARGET_MISMATCH');
  }
  const cold = read(root.unresolved_cold_rows), best = read(root.historical_best_claims);
  assert(best.fresh_ranking_performed === false,'FALSE_RANKING_CLAIM');
  return {status:'PASS_PLAN_HASH_CHAIN_ONLY',root_sha256:expected,reports:ids.size,
    targets:seed.files.length,unresolved_cold_rows:cold.unresolved.length,
    conflicting_cold_rows:cold.conflicts.length,historical_best_claims:best.rows.length,
    originals_read:0,new_benchmarks:0};
}
try {
  assert(process.argv.length === 4,'USAGE: node verify_report_plan.js ROOT EXPECTED_SHA256');
  process.stdout.write(JSON.stringify(verify(process.argv[2],process.argv[3]))+'\n');
} catch (error) { process.stderr.write('VERIFY_FAILED: '+error.message+'\n'); process.exitCode=1; }
