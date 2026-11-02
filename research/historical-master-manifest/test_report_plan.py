"""Real ZIP/CSV boundary tests for the historical-register read plan."""
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
REPORTS = 'Historische-Nachweisregister/05-Aktuell-gelesene-Berichte-711.csv'
COLD = 'Historische-Nachweisregister/06-Cold-Warm-Berichte-581.csv'
BEST = 'Best-of-25-Originalregister.csv'


class ReportPlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.row = dict(id='R0001', path=r'C:\Rhodium\report.json', sha256='a'*64,
                        bytes='123', reported_status='FAIL', source_bytes='1048576',
                        cold_wire='17', warm_wire='2', data_profile='FIXTURE')

    def module(self):
        file = HERE / 'report_plan.py'
        self.assertTrue(file.exists(), 'report-plan builder is not implemented')
        spec = importlib.util.spec_from_file_location('report_plan', file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def archive(self, rows=None, cold=None, tamper=False):
        def csv_bytes(items):
            s = io.StringIO(newline='')
            writer = csv.DictWriter(s, fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)
            return s.getvalue().encode('utf-8')
        members = {REPORTS: csv_bytes(rows or [self.row]),
                   COLD: csv_bytes(cold or [self.row]),
                   BEST: csv_bytes([dict(test_case='fixture', report_sha256='a'*64)])}
        sums = ''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in members.items())
        if tamper:
            members[REPORTS] += b'\n'
        file = self.base / 'inventory.zip'
        with zipfile.ZipFile(file, 'w') as z:
            for k,v in members.items():
                z.writestr(k, v)
            z.writestr('SHA256SUMS.txt', sums)
        return file, hashlib.sha256(file.read_bytes()).hexdigest()

    def build(self, rows=None, cold=None, name='out'):
        archive, expected = self.archive(rows, cold)
        return self.module().build_plan(archive, expected, self.base / name)

    def test_fail_and_context_are_preserved_without_original_read_claim(self):
        r = self.build()
        seed = json.loads((self.base/'out'/'TARGETED-REPORT-SEED.json').read_bytes())
        self.assertEqual(seed['files'][0]['reported_status'], 'FAIL')
        self.assertEqual(seed['files'][0]['path'], r'C:\Rhodium\report.json')
        self.assertEqual(seed['files'][0]['bytes'], 123)
        self.assertEqual(r['originals_read'], 0)
        link = json.loads(next((self.base/'out'/'links').glob('*.json')).read_bytes())
        self.assertEqual(link['reported_metadata']['warm_wire'], '2')
        self.assertFalse(link['best_ever_eligible'])

    def test_cold_join_requires_hash_and_path_not_only_same_id(self):
        altered = dict(self.row, sha256='b'*64)
        r = self.build(cold=[altered])
        self.assertEqual(r['cold_exact_links'], 0)
        self.assertEqual(r['cold_conflicting_rows'], 1)

    def test_unreferenced_cold_row_is_retained_as_unresolved(self):
        r = self.build(cold=[dict(self.row, id='R0002')])
        self.assertEqual(r['cold_unresolved_rows'], 1)

    def test_bad_archive_anchor_is_rejected_before_output(self):
        archive, _ = self.archive()
        with self.assertRaisesRegex(ValueError, 'ARCHIVE_DIGEST_MISMATCH'):
            self.module().build_plan(archive, '0'*64, self.base/'out')
        self.assertFalse((self.base/'out').exists())

    def test_member_corruption_is_rejected(self):
        archive, expected = self.archive(tamper=True)
        with self.assertRaisesRegex(ValueError, 'MEMBER_DIGEST_MISMATCH'):
            self.module().build_plan(archive, expected, self.base/'out')

    def test_duplicate_report_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'DUPLICATE_REPORT_ID'):
            self.build(rows=[self.row, dict(self.row, path=r'D:\other.json')])

    def test_network_and_secret_targets_are_never_in_read_seed(self):
        r = self.build(rows=[self.row, dict(self.row, id='R0002', path=r'\\host\share\report.json'),
                             dict(self.row, id='R0003', path=r'C:\Rhodium\Security\report.json')])
        self.assertEqual(r['read_targets'], 1)
        self.assertEqual(r['excluded_targets'], 2)

    def test_invalid_hash_is_not_silently_unpinned(self):
        with self.assertRaisesRegex(ValueError, 'INVALID_REPORT_HASH'):
            self.build(rows=[dict(self.row, sha256='unknown')])

    def test_existing_output_is_not_changed(self):
        self.build()
        marker = self.base/'out'/'keep.txt'
        marker.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            self.build()
        self.assertEqual(marker.read_bytes(), b'keep')

    def test_same_archive_produces_identical_chain_and_private_public_extract(self):
        archive, expected = self.archive()
        a = self.module().build_plan(archive, expected, self.base/'out')
        b = self.module().build_plan(archive, expected, self.base/'out2')
        self.assertEqual(a['root_sha256'], b['root_sha256'])
        public = (self.base/'out'/'PUBLIC-SAFE-PLAN.json').read_bytes()
        self.assertNotIn(b'Rhodium', public)
        self.assertNotIn(b'C:', public)
        root = self.base/'out'/'REPORT-PLAN-ROOT.json'
        self.assertEqual(hashlib.sha256(root.read_bytes()).hexdigest(), a['root_sha256'])
        value = json.loads(root.read_bytes())
        for ref in value['links']:
            self.assertEqual(hashlib.sha256((root.parent/ref['path']).read_bytes()).hexdigest(), ref['sha256'])

    def test_independent_node_accepts_plan_without_claiming_original_verification(self):
        r = self.build()
        verifier = HERE/'verify_report_plan.js'
        self.assertTrue(verifier.exists(), 'independent plan verifier is not implemented')
        p = subprocess.run(['node', str(verifier), str(self.base/'out'/'REPORT-PLAN-ROOT.json'),
                            r['root_sha256']], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], 'PASS_PLAN_HASH_CHAIN_ONLY')
        self.assertEqual(result['originals_read'], 0)

    def test_independent_node_rejects_modified_context_child(self):
        r = self.build()
        verifier = HERE/'verify_report_plan.js'
        self.assertTrue(verifier.exists(), 'independent plan verifier is not implemented')
        leaf = next((self.base/'out'/'links').glob('*.json'))
        leaf.write_bytes(leaf.read_bytes()+b' ')
        p = subprocess.run(['node', str(verifier), str(self.base/'out'/'REPORT-PLAN-ROOT.json'),
                            r['root_sha256']], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('CHILD_DIGEST_MISMATCH', p.stderr)


if __name__ == '__main__':
    unittest.main()
