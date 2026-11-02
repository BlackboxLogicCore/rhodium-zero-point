"""Read-only, index-seeded original-evidence manifest. No box execution.

Uses Python's standard library only. Output is new, private research material.
The seed's historical PASS/FAIL fields are observations, never fresh test verdicts.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

SCHEMA = 'RHODIUM_MASTER_SLICE_V1'
CANONICAL = 'SORTED_ASCII_JSON_INTEGER_V1'
SECRET = re.compile(
    r'(?:^|[\\/])(?:security|credentials|secrets|private[-_]keys|\.ssh|\.aws|\.kaggle)(?:[\\/]|$)'
    r'|\.(?:p12|pfx|pem|key|dpapi|jks|keystore)$'
    r'|(?:^|[\\/])(?:auth|tokens?|credentials|kaggle)\.json$'
    r'|(?:^|[\\/])\.env(?:[.]|$)', re.I)
HASH = re.compile(r'^[0-9a-fA-F]{64}$')


class UnstableFile(OSError):
    pass


def canonical(value):
    def validate(item):
        if item is None or isinstance(item, (str, bool)):
            return
        if isinstance(item, int):
            if abs(item) > 9007199254740991:
                raise ValueError('UNSAFE_JSON_INTEGER')
            return
        if isinstance(item, list):
            for entry in item:
                validate(entry)
            return
        if isinstance(item, dict):
            for key, entry in item.items():
                if not isinstance(key, str) or not key.isascii():
                    raise ValueError('NON_ASCII_PROPERTY_NAME')
                validate(entry)
            return
        raise ValueError('UNSUPPORTED_CANONICAL_TYPE')
    validate(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(',', ':'), allow_nan=False).encode('ascii')


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('DUPLICATE_JSON_PROPERTY')
        result[key] = value
    return result


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def hash_stable_file(path):
    before = os.stat(path)
    if not stat.S_ISREG(before.st_mode):
        raise OSError('NOT_REGULAR_FILE')
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if identity(before) != identity(opened):
            raise UnstableFile('REPLACED_BEFORE_READ')
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
        after_read = os.fstat(stream.fileno())
    after_path = os.stat(path)
    if identity(before) != identity(after_read) or identity(before) != identity(after_path):
        raise UnstableFile('CHANGED_DURING_READ')
    return dict(sha256=digest.hexdigest(), bytes=before.st_size,
                modified_ns=str(before.st_mtime_ns))


def write_new(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def put(output, relative, value):
    data = canonical(value)
    write_new(output / relative, data)
    return dict(path=relative, sha256=sha(data))


def text_field(entry, key, default=''):
    value = entry.get(key, default)
    if not isinstance(value, str):
        raise ValueError('INVALID_SEED_FIELD_' + key)
    return value


def measure(entry, position):
    path = text_field(entry, 'path')
    if not path or '\x00' in path or path.startswith(('\\\\', '//')) or not os.path.isabs(path):
        raise ValueError('INVALID_ORIGINAL_PATH')
    group = text_field(entry, 'test_group', 'UNCLASSIFIED') or 'UNCLASSIFIED'
    reported = text_field(entry, 'reported_status', 'UNASSESSED')
    expected = entry.get('sha256')
    expected = expected.lower() if isinstance(expected, str) and HASH.fullmatch(expected) else None
    expected_bytes = entry.get('bytes')
    if type(expected_bytes) is not int or expected_bytes < 0:
        expected_bytes = None
    record = dict(schema='RHODIUM_ORIGINAL_OBJECT_V1', seed_position=position,
                  original_path=path, test_group=group, reported_status=reported,
                  historical_sha256=expected, historical_bytes=expected_bytes,
                  content_sha256=None, bytes=None, modified_ns=None,
                  status='UNASSESSED', fresh_test_executed=False)
    if SECRET.search(path):
        record['status'] = 'EXCLUDED_SECRET'
        record['historical_sha256'] = None
        return record
    try:
        info = os.lstat(path)
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024:
            record['status'] = 'REPARSE_REFERENCE'
            return record
        actual = hash_stable_file(path)
        record.update(content_sha256=actual['sha256'], bytes=actual['bytes'], modified_ns=actual['modified_ns'])
        record['status'] = ('HASHED_UNPINNED' if expected is None else
                            'CHANGED' if expected != actual['sha256'] else
                            'METADATA_MISMATCH' if expected_bytes is not None and expected_bytes != actual['bytes'] else 'MATCH')
    except FileNotFoundError:
        record['status'] = 'MISSING'
    except UnstableFile:
        record['status'] = 'UNSTABLE'
    except OSError as error:
        record['status'] = 'READ_ERROR'
        record['error_type'] = type(error).__name__
    return record


def build(index_file, output_dir):
    started = time.perf_counter_ns()
    index_file, output = Path(index_file).resolve(), Path(output_dir).absolute()
    # Refuse replacement, including an existing but empty directory or symlink.
    if os.path.lexists(output):
        raise FileExistsError(str(output))
    seed_stat = index_file.stat()
    if seed_stat.st_size > 32 * 1024 * 1024:
        raise ValueError('INDEX_CAPACITY_EXCEEDED')
    seed_bytes = index_file.read_bytes()
    if identity(seed_stat) != identity(index_file.stat()):
        raise UnstableFile('INDEX_CHANGED_DURING_READ')
    seed = json.loads(seed_bytes.decode('utf-8-sig'), object_pairs_hook=no_duplicate_keys)
    if not isinstance(seed, dict) or not isinstance(seed.get('files'), list):
        raise ValueError('INVALID_INDEX_SCHEMA')
    if len(seed['files']) > 1000000:
        raise ValueError('INDEX_RECORD_CAPACITY_EXCEEDED')
    output.mkdir(parents=True, exist_ok=False)
    write_new(output / 'SOURCE-INDEX.json', seed_bytes)
    builder_bytes = Path(__file__).read_bytes()
    write_new(output / 'BUILDER-SOURCE.py', builder_bytes)
    counts, groups, contents = Counter(), defaultdict(list), defaultdict(list)
    for position, entry in enumerate(seed['files']):
        if not isinstance(entry, dict):
            raise ValueError('INVALID_INDEX_RECORD')
        record = measure(entry, position)
        data = canonical(record)
        digest = sha(data)
        reference = dict(path='objects/' + digest + '.json', sha256=digest)
        write_new(output / reference['path'], data)
        groups[record['test_group']].append(reference)
        counts[record['status']] += 1
        if record['content_sha256'] is not None:
            contents[(record['content_sha256'], record['bytes'])].append(reference)
    family_refs = []
    for group, references in groups.items():
        family = dict(schema='RHODIUM_FAMILY_SUBMANIFEST_V1', test_group=group,
                      classification='HISTORICAL_SEED_GROUP_NOT_NEW_TEST',
                      objects=sorted(references, key=lambda row: row['sha256']))
        digest = sha(canonical(family))
        reference = put(output, 'families/' + digest + '.json', family)
        reference['object_count'] = len(references)
        family_refs.append(reference)
    duplicates = dict(schema='RHODIUM_DUPLICATE_REFERENCE_V1',
                      meaning='EQUAL_SIZE_AND_SHA256_CANDIDATES_NO_DELETION_APPROVAL',
                      originals_deleted=False, groups=[])
    for (digest, size), refs in sorted(contents.items()):
        if len(refs) > 1:
            duplicates['groups'].append(dict(content_sha256=digest, bytes=size,
                                              references=sorted(refs, key=lambda row: row['sha256'])))
    duplicate_ref = put(output, 'DUPLICATE-MAP.json', duplicates)
    root = dict(
        schema=SCHEMA, canonicalization=CANONICAL,
        coverage=dict(status='PARTIAL_INDEX_SEEDED', seed_records=len(seed['files']),
                      historical_path_coverage='ONLY_PATHS_PRESENT_IN_THIS_SEED',
                      requested_history_from='2026-01-01', january_completeness='NOT_ESTABLISHED',
                      consistency='PER_FILE_STABILITY_NOT_ATOMIC_GLOBAL_SNAPSHOT',
                      archive_members='NOT_EXPANDED', best_ever_comparison='NOT_COMPUTED',
                      combined_endrun='NOT_EXECUTED'),
        source_index=dict(path='SOURCE-INDEX.json', original_path=str(index_file), sha256=sha(seed_bytes)),
        builder_source=dict(path='BUILDER-SOURCE.py', sha256=sha(builder_bytes)),
        counts=dict(sorted(counts.items())), object_count=len(seed['files']),
        family_count=len(groups), families=sorted(family_refs, key=lambda row: row['sha256']),
        duplicate_map=duplicate_ref, distinct_hashed_contents=len(contents),
        signature=dict(status='UNSIGNED', mechanism='NO_AUTHORIZED_GENERIC_MANIFEST_SIGNER_USED'),
        test_execution='NONE', originals_modified=False,
        claim_limits=['Matching an old file hash does not execute its reported test.',
                      'Missing, changed, unstable and protected objects are not silently omitted.',
                      'Seed groups may overlap and are not independent benchmark counts.',
                      'No complete system restoration, mobile acceptance or universal P=0 is established.'])
    root_ref = put(output, 'MASTER-MANIFEST.partial.json', root)
    write_new(output / 'MASTER-MANIFEST.partial.sha256', (root_ref['sha256'] + '  MASTER-MANIFEST.partial.json\n').encode('ascii'))
    public = dict(schema='RHODIUM_PUBLIC_SAFE_INTEGRITY_EXTRACT_V1',
                  publication_status='PRIVATE_DRAFT_NOT_APPROVED_FOR_PUBLICATION',
                  scope='HASH_REVALIDATION_OF_AN_EXPLICIT_HISTORICAL_INDEX_SUBSET',
                  root_sha256=root_ref['sha256'], signature_status='UNSIGNED',
                  objects_recorded=len(seed['files']), objects_matching_historical_sha256=counts['MATCH'],
                  new_benchmarks_executed=0, proof_of_complete_product=False)
    put(output, 'PUBLIC-SAFE.json', public)
    receipt = dict(status='MANIFEST_CREATED_NOT_PRODUCT_ACCEPTANCE',
                   output_dir=str(output), root_file=str(output / root_ref['path']),
                   root_sha256=root_ref['sha256'], counts=dict(sorted(counts.items())),
                   object_count=len(seed['files']), family_count=len(groups),
                   duplicate_groups=len(duplicates['groups']),
                   elapsed_ms=(time.perf_counter_ns() - started) // 1000000)
    put(output, 'BUILD-RECEIPT.json', receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.index, args.output), ensure_ascii=True))
