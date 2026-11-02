'use strict';
// Independent implementation: Node standard fs/crypto, no Python imports.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
function assert(condition, message) { if (!condition) throw Error(message); }
const digest = data => crypto.createHash('sha256').update(data).digest('hex');
function canonical(value) {
  if (value === null || typeof value === 'boolean') return JSON.stringify(value);
  if (typeof value === 'string') return JSON.stringify(value).replace(/[^\x20-\x7e]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
  if (typeof value === 'number') { assert(Number.isSafeInteger(value), 'UNSAFE_NUMBER'); return String(value); }
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  assert(value && typeof value === 'object', 'INVALID_TYPE');
  const keys = Object.keys(value).sort();
  assert(keys.every(k => /^[\x00-\x7f]*$/.test(k)), 'NON_ASCII_PROPERTY');
  return '{' + keys.map(k => canonical(k) + ':' + canonical(value[k])).join(',') + '}';
}
function verify(rootFile, expected) {
  assert(/^[a-f0-9]{64}$/.test(expected), 'EXPECTED_ROOT_REQUIRED');
  const base = path.dirname(path.resolve(rootFile));
  const realBase = fs.realpathSync(base);
  const bytes = fs.readFileSync(rootFile);
  assert(digest(bytes) === expected, 'ROOT_DIGEST_MISMATCH');
  const root = JSON.parse(bytes);
  assert(Buffer.from(canonical(root), 'ascii').equals(bytes), 'ROOT_NOT_CANONICAL');
  assert(root.schema === 'RHODIUM_MASTER_SLICE_V1', 'ROOT_SCHEMA');
  assert(root.coverage.status === 'PARTIAL_INDEX_SEEDED' && root.test_execution === 'NONE', 'FALSE_SCOPE_CLAIM');
  function child(ref, role, canonicalRequired = true) {
    assert(typeof ref.path === 'string' && ref.path.length < 200, 'CHILD_PATH');
    const allowed = role === 'object' ? /^objects\/[a-f0-9]{64}\.json$/ :
      role === 'family' ? /^families\/[a-f0-9]{64}\.json$/ :
      role === 'seed' ? /^SOURCE-INDEX\.json$/ :
      role === 'builder' ? /^BUILDER-SOURCE\.py$/ : /^DUPLICATE-MAP\.json$/;
    assert(allowed.test(ref.path), 'CHILD_PATH_NOT_ALLOWED');
    const full = path.join(base, ref.path);
    assert(!fs.lstatSync(full).isSymbolicLink(), 'CHILD_SYMLINK');
    assert(fs.realpathSync(full).startsWith(realBase + path.sep), 'CHILD_OUTSIDE_MANIFEST');
    const data = fs.readFileSync(full);
    assert(digest(data) === ref.sha256, 'CHILD_DIGEST_MISMATCH');
    if (!canonicalRequired) return data;
    const value = JSON.parse(data);
    assert(Buffer.from(canonical(value), 'ascii').equals(data), 'CHILD_NOT_CANONICAL');
    return value;
  }
  const seed = JSON.parse(child(root.source_index, 'seed', false).toString('utf8').replace(/^\uFEFF/, ''));
  child(root.builder_source, 'builder', false);
  assert(Array.isArray(seed.files), 'SEED_FILES');
  assert(root.object_count === seed.files.length, 'SEED_COUNT');
  const seen = new Set(), refsByHash = new Map(), counts = {};
  let originals = 0, families = 0;
  for (const ref of root.families) {
    const family = child(ref, 'family'); families++;
    assert(family.objects.length === ref.object_count, 'FAMILY_COUNT');
    for (const objectRef of family.objects) {
      const object = child(objectRef, 'object');
      assert(Number.isSafeInteger(object.seed_position) && !seen.has(object.seed_position), 'DUPLICATE_SEED_POSITION');
      const original = seed.files[object.seed_position];
      assert(original && object.original_path === original.path, 'SOURCE_PATH_MISMATCH');
      assert(object.test_group === (original.test_group || 'UNCLASSIFIED') && family.test_group === object.test_group, 'GROUP_MISMATCH');
      assert(object.reported_status === (original.reported_status === undefined ? 'UNASSESSED' : original.reported_status), 'HISTORICAL_STATUS_MISMATCH');
      assert(object.fresh_test_executed === false, 'FALSE_TEST_CLAIM');
      seen.add(object.seed_position); refsByHash.set(objectRef.sha256, object);
      counts[object.status] = (counts[object.status] || 0) + 1;
      if (object.content_sha256 !== null) {
        assert(['MATCH','CHANGED','HASHED_UNPINNED','METADATA_MISMATCH'].includes(object.status), 'INVALID_HASH_STATUS');
        assert(path.isAbsolute(object.original_path), 'RELATIVE_ORIGINAL_PATH');
        assert(!fs.lstatSync(object.original_path).isSymbolicLink(), 'ORIGINAL_BECAME_REPARSE_REFERENCE');
        const before = fs.statSync(object.original_path, { bigint: true });
        const hash = crypto.createHash('sha256'), fd = fs.openSync(object.original_path, 'r');
        try {
          const block = Buffer.alloc(1024 * 1024); let n;
          while ((n = fs.readSync(fd, block, 0, block.length, null)) > 0) hash.update(block.subarray(0, n));
          const after = fs.fstatSync(fd, { bigint: true });
          assert(before.ino === after.ino && before.size === after.size && before.mtimeNs === after.mtimeNs, 'ORIGINAL_UNSTABLE');
        } finally { fs.closeSync(fd); }
        assert(hash.digest('hex') === object.content_sha256, 'ORIGINAL_CONTENT_CHANGED');
        assert(Number(before.size) === object.bytes, 'ORIGINAL_SIZE_CHANGED');
        const historical = /^[a-fA-F0-9]{64}$/.test(original.sha256 || '') ? original.sha256.toLowerCase() : null;
        const expectedStatus = historical === null ? 'HASHED_UNPINNED' : historical !== object.content_sha256 ? 'CHANGED' :
          Number.isSafeInteger(original.bytes) && original.bytes >= 0 && original.bytes !== object.bytes ? 'METADATA_MISMATCH' : 'MATCH';
        assert(object.status === expectedStatus, 'FALSE_MATCH_CLAIM');
        originals++;
      } else assert(['MISSING','EXCLUDED_SECRET','UNSTABLE','READ_ERROR','REPARSE_REFERENCE'].includes(object.status), 'UNSUPPORTED_UNHASHED_STATUS');
    }
  }
  assert(seen.size === root.object_count && families === root.family_count, 'COVERAGE_COUNT_MISMATCH');
  assert(canonical(counts) === canonical(root.counts), 'ROOT_COUNT_MISMATCH');
  const duplicates = child(root.duplicate_map, 'duplicates');
  for (const group of duplicates.groups) for (const ref of group.references) {
    const record = refsByHash.get(ref.sha256);
    assert(record && record.content_sha256 === group.content_sha256 && record.bytes === group.bytes, 'DUPLICATE_REFERENCE_MISMATCH');
  }
  return {status:'PASS_HASH_CHAIN_ONLY', root_sha256:expected, objects:seen.size, families,
    originals_rehashed:originals, counts, signature_status:root.signature.status,
    complete_history_proven:false, new_box_tests_executed:0};
}
try {
  if (process.argv.length !== 4) throw Error('USAGE: node verify_master_slice.js ROOT_FILE EXPECTED_ROOT_SHA256');
  process.stdout.write(JSON.stringify(verify(process.argv[2], process.argv[3])) + '\n');
} catch (error) { process.stderr.write('VERIFY_FAILED: ' + error.message + '\n'); process.exitCode = 1; }
