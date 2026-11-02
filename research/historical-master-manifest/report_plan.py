"""Hash-linked historical register read plan. Does not open target originals.

ZIP members are read in memory, never extracted or executed. Historical CSV
observations cannot establish an original hash, benchmark PASS or Best-Ever.
"""
import argparse
from collections import Counter
import csv
import io
import json
import os
from pathlib import Path
import re
import time
import zipfile

from master_slice import canonical, hash_stable_file, put, sha, write_new, SECRET

REPORTS = 'Historische-Nachweisregister/05-Aktuell-gelesene-Berichte-711.csv'
COLD = 'Historische-Nachweisregister/06-Cold-Warm-Berichte-581.csv'
BEST = 'Best-of-25-Originalregister.csv'
HASH = re.compile(r'^[a-fA-F0-9]{64}$')


def csv_rows(data):
    reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline=''))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError('INVALID_CSV_HEADERS')
    rows = list(reader)
    if len(rows) > 100000 or any(None in row or None in row.values() for row in rows):
        raise ValueError('INVALID_CSV_ROWS')
    return rows


def build_plan(archive, expected_sha256, output_dir):
    started = time.perf_counter_ns()
    output = Path(output_dir).absolute()
    if os.path.lexists(output):
        raise FileExistsError(str(output))
    if not HASH.fullmatch(expected_sha256):
        raise ValueError('INVALID_ARCHIVE_ANCHOR')
    archive = Path(archive)
    if archive.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('ARCHIVE_CAPACITY_EXCEEDED')
    before = hash_stable_file(archive)
    if before['sha256'] != expected_sha256.lower():
        raise ValueError('ARCHIVE_DIGEST_MISMATCH')
    members = {}
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        for name in ('SHA256SUMS.txt', REPORTS, COLD, BEST):
            if names.count(name) != 1:
                raise ValueError('MEMBER_MISSING_OR_DUPLICATE')
            if z.getinfo(name).file_size > 4 * 1024 * 1024:
                raise ValueError('MEMBER_CAPACITY_EXCEEDED')
            members[name] = z.read(name)
    if hash_stable_file(archive) != before:
        raise ValueError('ARCHIVE_CHANGED_DURING_READ')
    sums = {}
    for line in members['SHA256SUMS.txt'].decode('utf-8-sig').splitlines():
        fields = line.split(maxsplit=1)
        if len(fields) != 2 or not HASH.fullmatch(fields[0]):
            raise ValueError('INVALID_MEMBER_MANIFEST')
        name = fields[1].lstrip('*')
        if name in sums:
            raise ValueError('DUPLICATE_MEMBER_MANIFEST_ENTRY')
        sums[name] = fields[0].lower()
    for name in (REPORTS, COLD, BEST):
        if sums.get(name) != sha(members[name]):
            raise ValueError('MEMBER_DIGEST_MISMATCH')
    reports, cold, best = (csv_rows(members[n]) for n in (REPORTS, COLD, BEST))
    by_id = {}
    for row in reports:
        identifier = row.get('id')
        if not identifier or identifier in by_id:
            raise ValueError('DUPLICATE_REPORT_ID')
        if not HASH.fullmatch(row.get('sha256', '')):
            raise ValueError('INVALID_REPORT_HASH')
        if not re.fullmatch(r'[0-9]+', row.get('bytes', '')) or int(row['bytes']) > 9007199254740991:
            raise ValueError('INVALID_REPORT_SIZE')
        by_id[identifier] = row
    cold_links = {identifier: [] for identifier in by_id}
    unresolved, conflicts = [], []
    for position, row in enumerate(cold):
        source = by_id.get(row.get('id'))
        ref = dict(position=position, row_sha256=sha(canonical(row)), reported_metadata=row)
        if source is None:
            unresolved.append(ref)
        elif (source['path'], source['sha256'].lower()) != (row.get('path'), row.get('sha256', '').lower()):
            conflicts.append(ref)
        else:
            cold_links[row['id']].append(ref)
    output.mkdir(parents=True, exist_ok=False)
    member_refs = []
    for position, (name, data) in enumerate(members.items()):
        relative = 'registers/' + str(position) + '.csv' if name != 'SHA256SUMS.txt' else 'registers/SHA256SUMS.txt'
        write_new(output/relative, data)
        member_refs.append(dict(path=relative, archive_member=name, sha256=sha(data)))
    links, targets, excluded = [], [], 0
    statuses = Counter()
    for position, row in enumerate(reports):
        path = row['path']
        local = bool(re.match(r'^[A-Za-z]:[\\/]', path)) and not path.startswith(('\\\\', '//'))
        allowed = local and not SECRET.search(path) and '\x00' not in path
        statuses[row.get('reported_status', 'UNASSESSED')] += 1
        link = dict(schema='RHODIUM_HISTORICAL_REGISTER_LINK_V1', report_id=row['id'],
                    source_row=position, source_member=REPORTS,
                    source_member_sha256=sha(members[REPORTS]),
                    reported_metadata=row, reported_row_sha256=sha(canonical(row)),
                    cold_register_links=cold_links[row['id']],
                    original_verification='NOT_READ_IN_THIS_RUN',
                    target_status='READ_PLANNED' if allowed else 'EXCLUDED_SECRET_OR_NONLOCAL',
                    best_ever_eligible=False,
                    pending=['ORIGINAL_NOT_REVALIDATED', 'HARDWARE_NOT_LINKED',
                             'TIMING_NOT_LINKED', 'FULL_WIRE_BOUNDARY_NOT_LINKED'])
        digest = sha(canonical(link))
        ref = put(output, 'links/' + digest + '.json', link)
        links.append(ref)
        if allowed:
            targets.append(dict(path=path, sha256=row['sha256'].lower(), bytes=int(row['bytes']),
                                test_group='HISTORICAL_REPORT_PROFILE / ' + (row.get('data_profile') or 'UNSPECIFIED'),
                                reported_status=row.get('reported_status', 'UNASSESSED'),
                                source_report_id=row['id'], metadata_link=ref))
        else:
            excluded += 1
    seed = put(output, 'TARGETED-REPORT-SEED.json', dict(
        schema='RHODIUM_HISTORICAL_REPORT_READ_SEED_V1',
        scope='HISTORICAL_REGISTER_TARGETS_NOT_FRESH_ORIGINAL_EVIDENCE', files=targets))
    unresolved_ref = put(output, 'UNRESOLVED-COLD-ROWS.json', dict(unresolved=unresolved, conflicts=conflicts))
    best_ref = put(output, 'HISTORICAL-BEST-CLAIMS.json', dict(
        rows=best, classification='HISTORICAL_REPORTED_SELECTION_NOT_NEW_BEST_EVER',
        fresh_ranking_performed=False))
    root = put(output, 'REPORT-PLAN-ROOT.json', dict(
        schema='RHODIUM_HISTORICAL_REPORT_PLAN_V1', canonicalization='SORTED_ASCII_JSON_INTEGER_V1',
        scope='HISTORICAL_REGISTER_READ_PLAN_NOT_ORIGINAL_EVIDENCE',
        archive_sha256=before['sha256'], archive_bytes=before['bytes'], members=member_refs,
        links=links, targeted_seed=seed, unresolved_cold_rows=unresolved_ref, historical_best_claims=best_ref,
        signature_status='UNSIGNED', originals_read=0, new_box_tests=0,
        fresh_best_ever_count=0, historical_report_status_counts=dict(statuses),
        archives_expanded=False, note='Only three named CSV members read; no archived program executed.'))
    put(output, 'PUBLIC-SAFE-PLAN.json', dict(scope='REGISTER_READ_PLAN_ONLY',
        root_sha256=root['sha256'], publication='PRIVATE_DRAFT_NOT_APPROVED',
        original_verification=False, fresh_benchmark_count=0, signature='UNSIGNED'))
    receipt = dict(root_sha256=root['sha256'], reports=len(reports), read_targets=len(targets),
                   excluded_targets=excluded, cold_rows=len(cold),
                   cold_exact_links=sum(map(len, cold_links.values())),
                   cold_conflicting_rows=len(conflicts), cold_unresolved_rows=len(unresolved),
                   historical_best_claims=len(best), originals_read=0, fresh_best_ever_count=0,
                   elapsed_ms=(time.perf_counter_ns()-started)//1000000)
    put(output, 'PLAN-RECEIPT.json', receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True)
    parser.add_argument('--expected-archive-sha256', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    print(json.dumps(build_plan(args.archive, args.expected_archive_sha256, args.output)))
