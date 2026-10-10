#!/usr/bin/env python3
"""Benchmark three distinct datasets on ONE immutable nine-bit prototype path.

The successful reference source stays frozen; the varying-data source also
stays byte-for-byte unchanged. Different case inputs are passed to one_case().
Neither this benchmark nor the reference constitutes real BOSS / Hutter proof.
"""
import importlib.util
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks" / "FROZEN-9BIT-BASELINE-V1.json"
REFERENCE_PATH = "tests/boss_9bit_preknowledge_prototype.py"
CASE_PATH = "tests/boss_9bit_new_data_trial.py"
CASE_GIT_BLOB_SHA = "66e08161fc947480620d957addb33a9d6a31667a"
OUT = ROOT / "artifacts" / "frozen-9bit" / "three_distinct_inputs.json"


def blob_sha(path):
    cp = subprocess.run(
        ["git", "hash-object", path],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    return cp.stdout.strip()


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expected_baseline_blob = manifest["source_git_blob_sha1"]
    assert manifest["source_path"] == REFERENCE_PATH
    if blob_sha(REFERENCE_PATH) != expected_baseline_blob:
        raise RuntimeError("FROZEN_BASELINE=FAIL: original passing source changed")
    if blob_sha(CASE_PATH) != CASE_GIT_BLOB_SHA:
        raise RuntimeError("FROZEN_VARIANT_PATH=FAIL: shared variant source changed")

    spec = importlib.util.spec_from_file_location(
        "fixed_9bit_variant_pipeline", ROOT / CASE_PATH,
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not (module.TRIGGER == 0xA7 and module.IGNITION == 1):
        raise RuntimeError("FROZEN_9BIT_PROTOCOL=FAIL")
    if len(module.CASES) != 3:
        raise RuntimeError("DATASET_COUNT=FAIL")

    results = []
    for cfg in module.CASES:
        started = time.perf_counter_ns()
        # This is the EXACT same one_case() path for all three inputs:
        # sender generation -> preinstalled receiver knowledge -> 0xA7/1
        # -> subprocess receiver -> workers -> SHA256 -> cleanup.
        result = module.one_case(cfg)
        elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
        required = (
            result["pass"] is True
            and result["original_bytes"] == result["restored_bytes"]
            and result["logical_protocol_bits"] == 9
            and result["padded_packet_bytes"] == 2
            and result["receiver_preloaded_original_bytes"] == 0
            and all(result["checks"].values())
            and result["original_sha256"] == result["restored_sha256"]
        )
        result["elapsed_ms"] = round(elapsed_ms, 3)
        result["benchmark_pass"] = required
        results.append(result)
        print(
            f"CASE={cfg['id']} TYPE={cfg['mode']} "
            f"BYTES={result['original_bytes']} "
            f"PROTOCOL_BITS={result['logical_protocol_bits']} "
            f"SHA256_EQUAL={result['checks']['sha256_identical']} "
            f"PATH=one_case/receive STATUS={'PASS' if required else 'FAIL'} "
            f"TIME_MS={elapsed_ms:.3f}",
            flush=True,
        )

    different_inputs = (
        len({row["original_sha256"] for row in results}) == 3
        and len({row["data_type"] for row in results}) == 3
    )
    passed = different_inputs and all(row["benchmark_pass"] for row in results)
    evidence = {
        "schema": "RHODIUM_FROZEN_9BIT_THREE_DIFFERENT_INPUTS_V1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "INTERNAL_SYNTHETIC_KNOWN_GENERATOR_PROTOTYPE",
        "same_fixed_execution_path": "tests/boss_9bit_new_data_trial.py::one_case -> receive",
        "reference_file_unchanged": True,
        "reference_git_blob_sha1": expected_baseline_blob,
        "variable_input_handler_unchanged": True,
        "variable_handler_git_blob_sha1": CASE_GIT_BLOB_SHA,
        "original_boss_core_executed": False,
        "hutter_enwik9_test_executed": False,
        "preinstalled_receiver_generators_and_seeds": True,
        "actual_wire_payload_bits_measured": False,
        "protocol_bits_per_case": 9,
        "padded_bytes_per_case": 2,
        "cases_distinct": different_inputs,
        "number_of_cases": len(results),
        "prototype_benchmark_pass": passed,
        "cases": results,
        "limits": "Reference concept with preinstalled receiver knowledge and separate receiver processes, not a lossless nine-bit encoding for arbitrary previously unknown input.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(
        f"DATASETS_DISTINCT={str(different_inputs).upper()} "
        f"FROZEN_PATH_UNCHANGED=TRUE "
        f"RESULT={'PASS' if passed else 'FAIL'} "
        f"RESULT_JSON={OUT.relative_to(ROOT)}"
    )
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
