import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
ABC = 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'


class MasterSliceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='rhodium-manifest-fixture-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.alpha = self.root / 'alpha.bin'
        self.copy = self.root / 'copy.bin'
        self.changed = self.root / 'changed.bin'
        self.missing = self.root / 'missing.bin'
        self.secret = self.root / 'credentials' / 'secret.key'
        self.unicode = self.root / 'quelle-ä.json'
        self.alpha.write_bytes(b'abc')
        self.copy.write_bytes(b'abc')
        self.changed.write_bytes(b'xyz')
        self.secret.parent.mkdir()
        self.secret.write_bytes(b'DO_NOT_EXPORT_SECRET_CONTENT')
        self.unicode.write_bytes(b'{}')
        self.entries = [
            self.entry(self.alpha, 'warm', 'PASS'),
            self.entry(self.copy, 'failed', 'FAIL'),
            self.entry(self.changed, 'warm', 'PASS'),
            self.entry(self.missing, 'missing', 'CANCELLED'),
            self.entry(self.secret, 'protected', 'UNASSESSED'),
            self.entry(self.unicode, 'warm', 'PASS', hashlib.sha256(b'{}').hexdigest(), 2),
        ]
        self.index = self.root / 'original-index.json'
        self.index.write_text(json.dumps({'schema': 'FIXTURE_V1', 'files': self.entries}), encoding='utf-8')

    @staticmethod
    def entry(path, group, status, digest=ABC, size=3):
        return dict(path=str(path), test_group=group, reported_status=status, sha256=digest, bytes=size)

    def builder(self):
        source = HERE / 'master_slice.py'
        self.assertTrue(source.is_file(), 'manifest builder is not implemented')
        spec = importlib.util.spec_from_file_location('master_slice', source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def build(self, name='run-1'):
        return self.builder().build(self.index, self.root / name)

    def leaves(self, result):
        return [json.loads(p.read_bytes()) for p in (Path(result['output_dir']) / 'objects').glob('*.json')]

    def test_canonical_bytes_have_hand_checked_order_and_unicode(self):
        self.assertEqual(self.builder().canonical({'z': 'ä', 'a': 1}), b'{"a":1,"z":"\\u00e4"}')

    def test_same_source_snapshot_has_same_root(self):
        self.assertEqual(self.build()['root_sha256'], self.build('run-2')['root_sha256'])

    def test_matching_changed_missing_and_secret_are_distinct(self):
        self.assertEqual(self.build()['counts'], dict(MATCH=3, CHANGED=1, MISSING=1, EXCLUDED_SECRET=1))

    def test_historical_fail_and_cancelled_are_never_promoted(self):
        leaves = {r['original_path']: r for r in self.leaves(self.build())}
        self.assertEqual(leaves[str(self.copy)]['reported_status'], 'FAIL')
        self.assertEqual(leaves[str(self.missing)]['reported_status'], 'CANCELLED')

    def test_secret_is_not_opened(self):
        module = self.builder()
        original = module.hash_stable_file
        def guard(path):
            if Path(path) == self.secret:
                self.fail('secret file was opened')
            return original(path)
        module.hash_stable_file = guard
        result = module.build(self.index, self.root / 'run-1')
        secret = next(r for r in self.leaves(result) if r['original_path'] == str(self.secret))
        self.assertIsNone(secret['content_sha256'])

    def test_duplicate_paths_are_referenced_without_deletion(self):
        result = self.build()
        duplicates = json.loads((Path(result['output_dir']) / 'DUPLICATE-MAP.json').read_bytes())
        self.assertEqual(len(duplicates['groups']), 1)
        self.assertEqual(len(duplicates['groups'][0]['references']), 2)
        self.assertEqual(self.alpha.read_bytes(), b'abc')
        self.assertEqual(self.copy.read_bytes(), b'abc')
        self.assertEqual(self.changed.read_bytes(), b'xyz')

    def test_scope_unsigned_and_no_new_test_are_explicit(self):
        result = self.build()
        root = json.loads(Path(result['root_file']).read_bytes())
        self.assertEqual(root['coverage']['status'], 'PARTIAL_INDEX_SEEDED')
        self.assertEqual(root['signature']['status'], 'UNSIGNED')
        self.assertEqual(root['test_execution'], 'NONE')

    def test_historical_unicode_path_is_preserved(self):
        self.assertIn(str(self.unicode), [r['original_path'] for r in self.leaves(self.build())])

    def test_public_extract_omits_internal_paths_and_secret(self):
        result = self.build()
        public = (Path(result['output_dir']) / 'PUBLIC-SAFE.json').read_text()
        self.assertNotIn(str(self.root), public)
        self.assertNotIn('DO_NOT_EXPORT_SECRET_CONTENT', public)

    def test_root_checksum_is_of_exact_file_bytes(self):
        result = self.build()
        self.assertEqual(hashlib.sha256(Path(result['root_file']).read_bytes()).hexdigest(), result['root_sha256'])

    def test_existing_output_is_not_overwritten(self):
        result = self.build()
        before = Path(result['root_file']).read_bytes()
        with self.assertRaises(FileExistsError):
            self.build()
        self.assertEqual(Path(result['root_file']).read_bytes(), before)

    def test_unstable_original_is_not_counted_as_match(self):
        module = self.builder()
        original = module.hash_stable_file
        def changed_during_read(path):
            if Path(path) == self.alpha:
                raise module.UnstableFile('changed during hashing')
            return original(path)
        module.hash_stable_file = changed_during_read
        result = module.build(self.index, self.root / 'run-1')
        record = next(r for r in self.leaves(result) if r['original_path'] == str(self.alpha))
        self.assertEqual(record['status'], 'UNSTABLE')
        self.assertIsNone(record['content_sha256'])

    def test_independent_node_verifier_accepts_real_chain(self):
        result = self.build()
        verifier = HERE / 'verify_master_slice.js'
        self.assertTrue(verifier.is_file(), 'independent verifier is not implemented')
        process = subprocess.run(['node', str(verifier), result['root_file'], result['root_sha256']], capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout)['originals_rehashed'], 4)

    def test_independent_node_verifier_detects_modified_child(self):
        result = self.build()
        verifier = HERE / 'verify_master_slice.js'
        self.assertTrue(verifier.is_file(), 'independent verifier is not implemented')
        leaf = next((Path(result['output_dir']) / 'objects').glob('*.json'))
        leaf.write_bytes(leaf.read_bytes() + b' ')
        process = subprocess.run(['node', str(verifier), result['root_file'], result['root_sha256']], capture_output=True, text=True)
        self.assertNotEqual(process.returncode, 0, 'changed child accepted')

    def test_duplicate_json_keys_in_seed_are_rejected(self):
        self.index.write_bytes(b'{"files":[],"files":[]}')
        with self.assertRaises(ValueError):
            self.build()

    def test_relative_original_path_is_rejected(self):
        self.entries[0]['path'] = 'alpha.bin'
        self.index.write_text(json.dumps({'files': self.entries}), encoding='utf-8')
        with self.assertRaises(ValueError):
            self.build()

    def test_verifier_refuses_original_replaced_by_symlink(self):
        result = self.build()
        self.alpha.unlink()
        try:
            self.alpha.symlink_to(self.copy)
        except OSError:
            self.skipTest('OS does not permit this fixture symlink')
        process = subprocess.run(['node', str(HERE / 'verify_master_slice.js'), result['root_file'], result['root_sha256']], capture_output=True, text=True)
        self.assertNotEqual(process.returncode, 0, 'replaced original symlink accepted')


if __name__ == '__main__':
    unittest.main(verbosity=2)
