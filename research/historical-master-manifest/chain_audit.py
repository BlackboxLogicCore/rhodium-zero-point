"""Read historical report dependencies; never execute engines or restore payloads."""
import argparse
from collections import Counter
from decimal import Decimal
import json
import os
from pathlib import Path
import stat
import time

from master_slice import SECRET, canonical, hash_stable_file, no_duplicate_keys, put, sha, write_new


def local_allowed(path):
    return isinstance(path, str) and bool(path) and '\x00' not in path and os.path.isabs(path) and not path.startswith(('\\\\', '//')) and not SECRET.search(path)


def metadata(path):
    if path is None or path == '':
        return 'NO_REFERENCE'
    if not local_allowed(path):
        return 'EXCLUDED_SECRET_OR_NONLOCAL'
    try:
        info = os.lstat(path)
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024:
            return 'REPARSE_REFERENCE'
        return 'PRESENT_FILE' if stat.S_ISREG(info.st_mode) else 'NOT_REGULAR_FILE'
    except FileNotFoundError:
        return 'MISSING'
    except OSError:
        return 'READ_ERROR'


def read_report(path):
    state = metadata(path)
    if state != 'PRESENT_FILE':
        return dict(path=path, read_status=state), None
    try:
        if os.stat(path).st_size > 4*1024*1024:
            return dict(path=path, read_status='CAPACITY_EXCEEDED'), None
        identity = hash_stable_file(path)
        data = Path(path).read_bytes()
        if sha(data) != identity['sha256']:
            return dict(path=path, read_status='UNSTABLE'), None
        evidence = dict(path=path, read_status='HASHED', sha256=sha(data), bytes=len(data))
        try:
            value = json.loads(data.decode('utf-8-sig'), parse_float=Decimal, object_pairs_hook=no_duplicate_keys)
            if not isinstance(value, dict):
                raise ValueError('NOT_OBJECT')
        except (UnicodeError, ValueError):
            evidence['read_status'] = 'HASHED_INVALID_JSON'
            return evidence, None
        return evidence, value
    except OSError:
        return dict(path=path, read_status='READ_ERROR'), None


def audit_parent(path, expected_sha256, relocations=None):
    evidence, parent = read_report(str(path))
    result = dict(parent=evidence, status='PARENT_UNREADABLE', phases=[], new_box_test=False)
    if evidence.get('sha256') != expected_sha256:
        result['status'] = 'PARENT_CHANGED' if evidence.get('sha256') else 'PARENT_UNREADABLE'
        return result
    if parent is None:
        result['status'] = 'PARENT_INVALID_JSON'
        return result
    result.update(status='PARENT_HASH_MATCHED', reported_status=str(parent.get('status', 'UNASSESSED')))
    for phase_name in ('cold', 'warm'):
        phase = parent.get(phase_name)
        if not isinstance(phase, dict):
            continue
        record = dict(phase=phase_name, reported_status=str(phase.get('status', 'UNASSESSED')),
                      children=[], counter_consistency='INCOMPLETE', application_wire_both_directions=None,
                      wire_scope='APPLICATION_COUNTERS_ONLY_EXCLUDES_TCP_IP_AND_LOWER_LAYER_OVERHEAD',
                      restore_path=phase.get('restore_file'), restore_status=metadata(phase.get('restore_file')),
                      new_restore_test=False, historical_hardware='NOT_LINKED', times_as_reported={})
        record['location_status'] = 'DECLARED_PATHS_ONLY'
        if (parent.get('schema') == 'RHODIUM-NATIVE-TWO-RUNNER-STORE-AND-FORWARD-V1'
                and parent.get('not_simultaneous_live_tcp') is True):
            sent, received = phase.get('wire_sent_bytes'), phase.get('receiver_read_bytes')
            record.update(counter_consistency='NOT_APPLICABLE_STORE_FORWARD_REPLAY',
                          reported_replay_byte_count_match=(type(sent) is int and type(received) is int and sent >= 0 and sent == received),
                          replay_scope='REPORTED_STORE_FORWARD_NOT_SIMULTANEOUS_LIVE_TCP',
                          reported_sender_runner=str(parent.get('sender_runner_name', 'UNSPECIFIED')),
                          reported_receiver_runner=str(parent.get('receiver_runner_name', 'UNSPECIFIED')))
            result['phases'].append(record)
            continue
        reports = {}
        for role in ('sender', 'receiver', 'proxy'):
            reference = phase.get(role+'_report')
            if not isinstance(reference, str):
                child, data = dict(path=None, read_status='NO_REFERENCE'), None
            else:
                child, data = read_report(reference)
                if child['read_status'] == 'MISSING':
                    candidate = Path(path).parent/'reports'/Path(reference).name
                    if str(candidate) != reference and metadata(str(candidate)) == 'PRESENT_FILE':
                        alternative, alternative_data = read_report(str(candidate))
                        if alternative_data is not None:
                            child, data = alternative, alternative_data
                            child.update(declared_path=reference,
                                         resolution='SIBLING_CANDIDATE_NOT_HISTORICAL_IDENTITY_PROOF')
                            record['location_status'] = 'HAS_SIBLING_CANDIDATES'
                if child['read_status'] == 'MISSING' and relocations and reference in relocations:
                    indexed = relocations[reference]
                    alternative, alternative_data = read_report(indexed['path'])
                    if alternative_data is not None and alternative.get('sha256') == indexed.get('sha256'):
                        child, data = alternative, alternative_data
                        child.update(declared_path=reference,
                                     resolution='INDEXED_CANDIDATE_HASH_MATCHES_HISTORICAL_REGISTER')
                        record['location_status'] = 'HAS_INDEXED_CANDIDATES'
                    else:
                        child['indexed_candidate_status'] = 'HASH_MISMATCH_OR_UNREADABLE'
            child['expected_role'] = role
            if data is not None:
                child.update(reported_role=str(data.get('role', 'UNSPECIFIED')),
                             reported_session=str(data.get('session', 'UNSPECIFIED')),
                             reported_status=str(data.get('status', 'UNASSESSED')))
                reports[role] = data
            record['children'].append(child)
        for key in ('scan_seconds', 'transfer_seconds', 'receiver_seconds', 'time_to_first_reconstructed_byte_ms'):
            value = phase.get(key)
            if type(value) is int or isinstance(value, Decimal):
                record['times_as_reported'][key] = str(value)
        if len(reports) == 3:
            sender, receiver, proxy = (reports[r] for r in ('sender', 'receiver', 'proxy'))
            counters = [sender.get('wire_sent_bytes'), receiver.get('wire_received_bytes'), proxy.get('up_bytes'),
                        sender.get('wire_received_bytes'), receiver.get('wire_sent_bytes'), proxy.get('down_bytes'), phase.get('wire_sent_bytes')]
            session = phase.get('session')
            if all(type(n) is int and 0 <= n <= 9007199254740991 for n in counters) and isinstance(session, str) and session:
                consistent = (counters[0] == counters[1] == counters[2] == counters[6] and
                              counters[3] == counters[4] == counters[5] and
                              all(v.get('session') == session and v.get('role') == k for k,v in reports.items()))
                record['counter_consistency'] = 'CONSISTENT_HISTORICAL_COUNTERS' if consistent else 'CONFLICTING_HISTORICAL_COUNTERS'
                if consistent and counters[0]+counters[3] <= 9007199254740991:
                    record['application_wire_both_directions'] = counters[0]+counters[3]
                    record['application_forward_bytes'], record['application_return_bytes'] = counters[0], counters[3]
        result['phases'].append(record)
    return result


def build_audit(root_file, expected_root, output_dir, relocations_file=None):
    start = time.perf_counter_ns()
    root_file, output = Path(root_file), Path(output_dir)
    if os.path.lexists(output):
        raise FileExistsError(str(output))
    raw = root_file.read_bytes()
    if sha(raw) != expected_root:
        raise ValueError('UPSTREAM_ROOT_DIGEST_MISMATCH')
    root = json.loads(raw, object_pairs_hook=no_duplicate_keys)
    if root.get('schema') != 'RHODIUM_MASTER_SLICE_V1':
        raise ValueError('UPSTREAM_SCHEMA')
    base = root_file.resolve().parent
    relocation_bytes, relocations = None, {}
    if relocations_file:
        relocation_bytes = Path(relocations_file).read_bytes()
        if len(relocation_bytes) > 4*1024*1024:
            raise ValueError('RELOCATION_INDEX_CAPACITY')
        index = json.loads(relocation_bytes,object_pairs_hook=no_duplicate_keys)
        if index.get('schema') != 'RHODIUM_EXPLICIT_INDEXED_CANDIDATES_V1':
            raise ValueError('RELOCATION_INDEX_SCHEMA')
        for entry in index['candidates']:
            if entry['declared_path'] in relocations:
                raise ValueError('DUPLICATE_RELOCATION_KEY')
            relocations[entry['declared_path']] = entry

    def child(ref):
        path = base/ref['path']
        if path.is_symlink() or not path.resolve().is_relative_to(base):
            raise ValueError('UPSTREAM_CHILD_OUTSIDE_MANIFEST')
        data = path.read_bytes()
        if sha(data) != ref['sha256']:
            raise ValueError('UPSTREAM_CHILD_DIGEST_MISMATCH')
        return json.loads(data, object_pairs_hook=no_duplicate_keys)

    output.mkdir(parents=True, exist_ok=False)
    write_new(output/'UPSTREAM-ROOT.json', raw)
    source = Path(__file__).read_bytes()
    write_new(output/'AUDITOR-SOURCE.py', source)
    if relocation_bytes is not None:
        write_new(output/'INDEXED-CANDIDATES.json',relocation_bytes)
    refs, targets, phases, restores, parents = [], [], Counter(), Counter(), Counter()
    for family_ref in root['families']:
        for object_ref in child(family_ref)['objects']:
            original = child(object_ref)
            if original['status'] != 'MATCH':
                record = dict(status='SKIPPED_NONMATCH_UPSTREAM', upstream_status=original['status'], phases=[], new_box_test=False)
            else:
                record = audit_parent(original['original_path'], original['content_sha256'],relocations)
            record['upstream_object'] = object_ref
            parents[record['status']] += 1
            for phase in record['phases']:
                phases[phase['counter_consistency']] += 1
                restores[phase['restore_status']] += 1
                for evidence in phase['children']:
                    if evidence.get('sha256'):
                        targets.append(dict(path=evidence['path'], sha256=evidence['sha256'], bytes=evidence['bytes'],
                            test_group='HISTORICAL_CHAIN_CHILD / '+evidence['expected_role'],
                            reported_status=evidence.get('reported_status', 'UNASSESSED'),
                            pin_origin='CURRENT_READ_ONLY_CHAIN_AUDIT_NOT_OLD_REGISTER',
                            parent_report_sha256=original['content_sha256']))
            digest = sha(canonical(record))
            refs.append(put(output, 'chains/'+digest+'.json', record))
    seed = put(output, 'CHAIN-CHILD-SEED.json', dict(
        schema='RHODIUM_CHAIN_CURRENT_SNAPSHOT_SEED_V1', pin_scope='CURRENT_AUDIT_PINS_NOT_HISTORICAL_BASELINE', files=targets))
    audit_root = put(output, 'CHAIN-AUDIT-ROOT.json', dict(
        schema='RHODIUM_HISTORICAL_CHAIN_AUDIT_V1', scope='PARTIAL_HISTORICAL_REPORT_CORRELATION_NOT_ENDRUN',
        upstream_root=dict(path='UPSTREAM-ROOT.json',sha256=expected_root),
        auditor_source=dict(path='AUDITOR-SOURCE.py',sha256=sha(source)), chains=refs, child_seed=seed,
        indexed_candidates=(dict(path='INDEXED-CANDIDATES.json',sha256=sha(relocation_bytes)) if relocation_bytes is not None else None),
        parent_status_counts=dict(parents), counter_status_counts=dict(phases), restore_metadata_counts=dict(restores),
        signature_status='UNSIGNED', new_box_tests=0, payload_bytes_read=0,
        full_wire_proven=False, best_ever_ranking=False))
    receipt = dict(root_sha256=audit_root['sha256'], parents=dict(parents), phases=dict(phases), restores=dict(restores),
                   child_references=len(targets), elapsed_ms=(time.perf_counter_ns()-start)//1000000,
                   new_box_tests=0, payload_bytes_read=0)
    put(output, 'AUDIT-RECEIPT.json', receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--expected-root', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--relocations')
    args = parser.parse_args()
    print(json.dumps(build_audit(args.root,args.expected_root,args.output,args.relocations)))
