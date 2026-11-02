import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import master_slice

HERE = Path(__file__).resolve().parent


class ChainAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.parent = self.base/'report.json'
        self.phase = dict(session='session-1', wire_sent_bytes=100,
                          restore_file=str(self.base/'missing.bin'), status='PASS')
        for role, counters in [('sender', dict(wire_sent_bytes=100, wire_received_bytes=7)),
                               ('receiver', dict(wire_received_bytes=100, wire_sent_bytes=7)),
                               ('proxy', dict(up_bytes=100, down_bytes=7))]:
            file = self.base/(role+'.json')
            file.write_text(json.dumps(dict(role=role,session='session-1',status='PASS',**counters)))
            self.phase[role+'_report'] = str(file)

    def module(self):
        file = HERE/'chain_audit.py'
        self.assertTrue(file.exists(), 'chain auditor is not implemented')
        spec = importlib.util.spec_from_file_location('chain_audit', file)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m

    def run_audit(self):
        self.parent.write_text(json.dumps(dict(status='PASS_REAL_ROUNDTRIP',cold=self.phase)))
        expected = hashlib.sha256(self.parent.read_bytes()).hexdigest()
        return self.module().audit_parent(self.parent, expected)

    def test_three_reports_count_wire_once_including_return_direction(self):
        result = self.run_audit()
        phase = result['phases'][0]
        self.assertEqual(phase['counter_consistency'], 'CONSISTENT_HISTORICAL_COUNTERS')
        self.assertEqual(phase['application_wire_both_directions'], 107)
        self.assertFalse(phase['new_restore_test'])
        self.assertEqual(phase['restore_status'], 'MISSING')
        self.assertEqual(len(phase['children']), 3)

    def test_wrong_session_is_conflicting_even_when_counters_match(self):
        p = self.base/'proxy.json'
        value = json.loads(p.read_text()); value['session']='other'; p.write_text(json.dumps(value))
        phase = self.run_audit()['phases'][0]
        self.assertEqual(phase['counter_consistency'], 'CONFLICTING_HISTORICAL_COUNTERS')

    def test_missing_child_is_not_consistent(self):
        (self.base/'sender.json').unlink()
        phase = self.run_audit()['phases'][0]
        self.assertEqual(phase['counter_consistency'], 'INCOMPLETE')
        self.assertIsNone(phase['application_wire_both_directions'])

    def test_absent_restore_reference_is_explicitly_unreferenced(self):
        del self.phase['restore_file']
        self.assertEqual(self.run_audit()['phases'][0]['restore_status'],'NO_REFERENCE')

    def test_missing_archived_report_can_link_only_exact_sibling_basename(self):
        reports=self.base/'reports';reports.mkdir()
        original=self.base/'sender.json';candidate=reports/'sender.json'
        original.rename(candidate)
        result=self.run_audit()['phases'][0]
        child=result['children'][0]
        self.assertEqual(child['path'],str(candidate))
        self.assertEqual(child['declared_path'],str(original))
        self.assertEqual(child['resolution'],'SIBLING_CANDIDATE_NOT_HISTORICAL_IDENTITY_PROOF')
        self.assertEqual(result['location_status'],'HAS_SIBLING_CANDIDATES')

    def test_protected_missing_reference_does_not_fall_back_to_sibling(self):
        reports=self.base/'reports';reports.mkdir()
        (reports/'token.json').write_text('{}')
        self.phase['sender_report']=str(self.base/'Security'/'token.json')
        child=self.run_audit()['phases'][0]['children'][0]
        self.assertEqual(child['read_status'],'EXCLUDED_SECRET_OR_NONLOCAL')
        self.assertNotIn('resolution',child)

    def test_declared_store_forward_replay_is_not_live_tcp_missing_evidence(self):
        self.parent.write_text(json.dumps(dict(schema='RHODIUM-NATIVE-TWO-RUNNER-STORE-AND-FORWARD-V1',
            not_simultaneous_live_tcp=True,cold=dict(wire_sent_bytes=100,receiver_read_bytes=100))))
        expected=hashlib.sha256(self.parent.read_bytes()).hexdigest()
        phase=self.module().audit_parent(self.parent,expected)['phases'][0]
        self.assertEqual(phase['counter_consistency'],'NOT_APPLICABLE_STORE_FORWARD_REPLAY')
        self.assertTrue(phase['reported_replay_byte_count_match'])
        self.assertFalse(phase['new_restore_test'])

    def test_explicit_index_candidate_requires_exact_historical_hash(self):
        original=self.base/'sender.json';candidate=self.base/'archived-sender.json';original.rename(candidate)
        self.parent.write_text(json.dumps(dict(cold=self.phase)))
        expected=hashlib.sha256(self.parent.read_bytes()).hexdigest()
        mapping={str(original):{'path':str(candidate),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest()}}
        phase=self.module().audit_parent(self.parent,expected,mapping)['phases'][0]
        self.assertEqual(phase['children'][0]['resolution'],'INDEXED_CANDIDATE_HASH_MATCHES_HISTORICAL_REGISTER')
        mapping[str(original)]['sha256']='0'*64
        rejected=self.module().audit_parent(self.parent,expected,mapping)['phases'][0]
        self.assertEqual(rejected['children'][0]['read_status'],'MISSING')
        self.assertEqual(rejected['children'][0]['indexed_candidate_status'],'HASH_MISMATCH_OR_UNREADABLE')

    def test_protected_reference_is_excluded_before_json_read(self):
        protected = self.base/'Security'/'token.json'
        protected.parent.mkdir(); protected.write_bytes(b'not-json-secret')
        self.phase['sender_report']=str(protected)
        phase = self.run_audit()['phases'][0]
        self.assertEqual(phase['children'][0]['read_status'], 'EXCLUDED_SECRET_OR_NONLOCAL')

    def test_parent_hash_mismatch_prevents_following_references(self):
        self.parent.write_text('{}')
        result = self.module().audit_parent(self.parent, 'a'*64)
        self.assertEqual(result['status'], 'PARENT_CHANGED')
        self.assertEqual(result['phases'], [])

    def test_counter_mismatch_does_not_produce_total(self):
        self.phase['wire_sent_bytes']=99
        phase = self.run_audit()['phases'][0]
        self.assertEqual(phase['counter_consistency'], 'CONFLICTING_HISTORICAL_COUNTERS')
        self.assertIsNone(phase['application_wire_both_directions'])

    def test_snapshot_seed_and_root_are_linked_to_actual_child_bytes(self):
        self.run_audit()
        data = self.parent.read_bytes()
        seed = self.base/'seed.json'
        seed.write_text(json.dumps(dict(files=[dict(path=str(self.parent),
            sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),reported_status='PASS')])) )
        upstream = master_slice.build(seed,self.base/'upstream')
        result = self.module().build_audit(upstream['root_file'],upstream['root_sha256'],self.base/'audit')
        self.assertEqual(result['child_references'],3)
        self.assertEqual(result['phases'],{'CONSISTENT_HISTORICAL_COUNTERS':1})
        child_seed = json.loads((self.base/'audit'/'CHAIN-CHILD-SEED.json').read_bytes())
        for entry in child_seed['files']:
            self.assertEqual(hashlib.sha256(Path(entry['path']).read_bytes()).hexdigest(),entry['sha256'])
        raw = (self.base/'audit'/'CHAIN-AUDIT-ROOT.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),result['root_sha256'])
        with self.assertRaises(FileExistsError):
            self.module().build_audit(upstream['root_file'],upstream['root_sha256'],self.base/'audit')

    def test_modified_upstream_root_does_not_create_output(self):
        file=self.base/'root.json';file.write_text('{}')
        with self.assertRaisesRegex(ValueError,'UPSTREAM_ROOT_DIGEST_MISMATCH'):
            self.module().build_audit(file,'a'*64,self.base/'audit')
        self.assertFalse((self.base/'audit').exists())


if __name__ == '__main__':
    unittest.main()
