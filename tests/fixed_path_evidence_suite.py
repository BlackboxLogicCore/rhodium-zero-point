#!/usr/bin/env python3
"""Immutable-path private benchmark orchestrator. Does not modify either executable."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
BASELINE_META = ROOT / "benchmarks/FROZEN-9BIT-BASELINE-V1.json"
FROZEN_REFERENCE = ROOT / "tests/boss_9bit_preknowledge_prototype.py"
FROZEN_THREE_CASES = ROOT / "tests/boss_9bit_new_data_trial.py"
THREE_CASES_BLOB = "66e08161fc947480620d957addb33a9d6a31667a"
ARTIFACT_DIR = ROOT / "artifacts/fixed-path-9bit"
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

def json_from_output(output):
    start = output.find("{")
    if start < 0:
        raise ValueError("No JSON result from real execution")
    value, _ = json.JSONDecoder().raw_decode(output[start:])
    if not isinstance(value, dict):
        raise ValueError("Result JSON is not an object")
    return value

def invoke_fixed(path):
    t0 = time.perf_counter()
    cp = subprocess.run([sys.executable, str(path)], cwd=ROOT,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        text=True, timeout=150, check=False)
    secs = time.perf_counter() - t0
    (ARTIFACT_DIR / (path.stem + ".stdout.txt")).write_text(cp.stdout, encoding="utf-8")
    (ARTIFACT_DIR / (path.stem + ".stderr.txt")).write_text(cp.stderr, encoding="utf-8")
    if cp.returncode:
        raise RuntimeError(f"Fixed test {path.name} exited {cp.returncode}: {cp.stderr[-800:]}")
    return json_from_output(cp.stdout), secs

def file_blob(path):
    cp = subprocess.run(["git", "hash-object", str(path)], cwd=ROOT,
                        capture_output=True, text=True, check=True)
    return cp.stdout.strip()

def hutter_readiness():
    # No replacement, tiny generated "enwik" file, or simulated competition execution.
    requested = os.environ.get("RHODIUM_HUTTER_SOURCE", "benchmarks/enwik9")
    file = Path(requested)
    if not file.is_absolute():
        file = ROOT / file
    runner_set = bool(os.environ.get("BOSS_REAL_CMD"))
    source_exists = file.is_file()
    return {
        "competition": "Hutter Prize / enwik9 target",
        "requested_file": requested,
        "actual_input_file_exists": source_exists,
        "actual_input_size_bytes": file.stat().st_size if source_exists else None,
        "real_boss_command_configured": runner_set,
        "official_hutter_test_executed": False,
        "status": "READY_FOR_REAL_GATE" if source_exists and runner_set else "NOT_EXECUTED",
        "missing": [name for name, missing in (
            ("original enwik9 source", not source_exists),
            ("real BOSS encoder/decoder execution command", not runner_set)
        ) if missing],
        "note": "This is an input/runner preflight; source presence is not official prize eligibility.",
    }

def main():
    meta = json.loads(BASELINE_META.read_text(encoding="utf-8"))
    expected = meta["source_git_blob_sha1"]
    reference_hash = file_blob(FROZEN_REFERENCE)
    three_case_hash = file_blob(FROZEN_THREE_CASES)
    locks_ok = reference_hash == expected and three_case_hash == THREE_CASES_BLOB
    if not locks_ok:
        raise RuntimeError(
            "Frozen path/source hash mismatch: reference=" + reference_hash +
            " expected=" + expected + " cases=" + three_case_hash +
            " expected_cases=" + THREE_CASES_BLOB
        )

    baseline, baseline_seconds = invoke_fixed(FROZEN_REFERENCE)
    second, three_seconds = invoke_fixed(FROZEN_THREE_CASES)
    cases = second["cases"]
    data_sha = [x["original_sha256"] for x in cases]
    modes = [x["data_type"] for x in cases]
    three_distinct = len(cases) == len(set(data_sha)) == len(set(modes)) == 3
    baseline_pass = baseline.get("all_prototype_checks_pass") is True
    other_pass = second.get("all_cases_pass") is True
    no_executable_modified = (file_blob(FROZEN_REFERENCE) == reference_hash
                              and file_blob(FROZEN_THREE_CASES) == three_case_hash)
    accepted = (locks_ok and no_executable_modified and baseline_pass
                and other_pass and three_distinct and
                all(x["pass"] and all(x["checks"].values()) for x in cases))
    report = {
        "schema": "RHODIUM_FIXED_PATH_NINE_BIT_EVIDENCE_V1",
        "scope": "KNOWN-GENERATIVE-KNOWLEDGE PROTOTYPE, NOT ORIGINAL BOSS OR PRIZE PROOF",
        "frozen_reference_entry": meta["entry_command"],
        "reference_source_git_blob_sha": reference_hash,
        "reference_blob_matches_frozen_manifest": reference_hash == expected,
        "frozen_three_datasets_entry": "python3 tests/boss_9bit_new_data_trial.py",
        "three_dataset_source_git_blob_sha": three_case_hash,
        "source_code_modified_during_run": not no_executable_modified,
        "original_unchanged_frozen_reference_pass": baseline_pass,
        "original_reference_wall_time_seconds": round(baseline_seconds, 5),
        "three_case_suite_wall_time_seconds": round(three_seconds, 5),
        "three_input_types_different": three_distinct,
        "cases": [{
            "type": x["data_type"], "name": x["case"],
            "original_bytes": x["original_bytes"],
            "restored_bytes": x["restored_bytes"],
            "original_sha256": x["original_sha256"],
            "restored_sha256": x["restored_sha256"],
            "protocol_bits": x["logical_protocol_bits"],
            "physical_packet_bytes": x["padded_packet_bytes"],
            "receiver_knowledge_bytes_preinstalled": x["receiver_knowledge_bytes_preinstalled"],
            "bit_identical": x["checks"]["bit_identical"],
            "sha256_identical": x["checks"]["sha256_identical"],
            "cleanup": x["checks"]["temporary_workers_removed"],
            "pass": x["pass"]
        } for x in cases],
        "total_distinct_input_bytes": sum(x["original_bytes"] for x in cases),
        "total_test_cases": len(cases),
        "protocol_bits_per_case": 9,
        "padded_packet_bytes_per_case": 2,
        "preinstalled_knowledge_and_generators": True,
        "downloaded_laptop_benchmark_files_tested": False,
        "original_boss_core_executed": False,
        "unknown_input_true_9bit_restore_proven": False,
        "hutter": hutter_readiness(),
        "overall_reference_suite_pass": accepted
    }
    path = ARTIFACT_DIR / "evidence.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("FROZEN_PATH_REFERENCE_SUITE=" + ("PASS" if accepted else "FAIL"))
    print("HUTTER_OFFICIAL=NOT_EXECUTED")
    if not accepted:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
