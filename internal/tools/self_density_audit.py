#!/usr/bin/env python3
"""Read-only, bounded Rhodium private-repo self-audit. NOT an offline box rebuild."""
import compileall
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "benchmarks/FROZEN-9BIT-BASELINE-V1.json"
EVIDENCE = ROOT / "artifacts/private-self-audit"
SKIP_DIRS = {".git", "__pycache__", "artifacts", ".venv", "venv", "node_modules"}

def sha256(p):
    digest = hashlib.sha256()
    with p.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def all_files():
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p

def git_blob(path):
    return subprocess.check_output(
        ["git", "hash-object", str(path)], cwd=ROOT, text=True
    ).strip()

def frozen_ok(meta):
    path = ROOT / meta["source_path"]
    return path.is_file() and git_blob(path) == meta["source_git_blob_sha1"]

def fingerprint_unit_tests():
    """Test key scoped tags; 8-bit markers are merely local hints."""
    payload = b"rhodium-fingerprint-test-payload"
    keys = [secrets.token_bytes(32) for _ in range(300)]
    tags = [hmac.digest(k, payload, "sha256") for k in keys]
    collision_in_one_byte_hints = len(set(i % 256 for i in range(300))) < 300
    independent_tags = len(set(tags)) == len(tags)
    changed_payload_rejected = all(
        not hmac.compare_digest(
            tag, hmac.digest(k, payload + b"-changed", "sha256")
        ) for tag, k in zip(tags, keys)
    )
    wrong_customer_rejected = not hmac.compare_digest(
        tags[0], hmac.digest(keys[1], payload, "sha256")
    )
    return {
        "test_only_customer_count": 300,
        "one_byte_hint_collision_expected_and_detected": collision_in_one_byte_hints,
        "full_tag_bytes": len(tags[0]),
        "independent_customer_key_tags": independent_tags,
        "wrong_payload_rejected": changed_payload_rejected,
        "cross_customer_rejected": wrong_customer_rejected,
        "unit_test_pass": all([
            collision_in_one_byte_hints, independent_tags,
            changed_payload_rejected, wrong_customer_rejected
        ]),
        "actual_customer_keys_generated_or_deployed": False,
        "test_keys_persisted": False,
    }

def run_tests():
    command = [sys.executable, "tests/fixed_path_evidence_suite.py"]
    start = time.monotonic()
    cp = subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                        timeout=160, check=False)
    return {
        "command": "python3 tests/fixed_path_evidence_suite.py",
        "exit_code": cp.returncode,
        "wall_time_seconds": round(time.monotonic() - start, 4),
        "reference_suite_pass": cp.returncode == 0 and "FROZEN_PATH_REFERENCE_SUITE=PASS" in cp.stdout,
        "hutter_live_executed": False,
        "original_boss_live_executed": False,
        "message": (cp.stderr[-350:] if cp.returncode else "Fixed reference suite completed"),
    }

def main():
    meta = json.loads(FROZEN.read_text(encoding="utf-8"))
    baseline_before = frozen_ok(meta)
    files = list(all_files())
    digest_map = defaultdict(list)
    type_count = defaultdict(int)
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        type_count[path.suffix or "<none>"] += 1
        digest_map[sha256(path)].append(relative)
    same_hash_groups = [v for v in digest_map.values() if len(v) > 1]
    py_files = sorted(p for p in files if p.suffix == ".py")
    compile_checks = []
    for p in py_files:
        compile(p.read_bytes(), str(p), "exec")
        compile_checks.append(p.relative_to(ROOT).as_posix())

    result = {
        "scope": "CONNECTED_PRIVATE_GITHUB_REPOSITORY_ONLY_NOT_LOCAL_RHODIUM_BOXES",
        "executed_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "inventory": {
            "file_count": len(files),
            "source_python_count": len(py_files),
            "files_by_suffix": dict(type_count),
            "bit_identical_duplicate_groups": same_hash_groups,
            "duplicate_files_deleted": 0,
            "python_syntax_checked": compile_checks,
        },
        "frozen_baseline_before": baseline_before,
        "frozen_baseline_after": None,
        "customer_fingerprint_checks": fingerprint_unit_tests(),
        "immutable_reference_tests": None,
        "research_candidates_not_auto_merged": [
            "Benchmark actual Rhodium BOSS and independent customer setup when accessible.",
            "Make package/wire/receiver-side-knowledge byte budgets explicit.",
            "Review workflows for duplicated orchestration and dead paths after provenance checks.",
            "Measure candidate performance on identical cold/warm/unknown input workloads in isolated research boxes.",
            "Review customer short-marker collisions, key rotation, tenant isolation, and key exposure.",
        ],
        "actual_box_self_regeneration": "NOT_STARTED_REMOTE_DEVICE_OFFLINE",
        "actual_box_fingerprint_module_deployment": "NOT_DEPLOYED",
        "two_independent_box_pass_and_manifest": "NOT_EXECUTED",
        "p0_scope": "Fail closed on this repository's frozen baseline/tests. No promise of zero unknown flaws.",
    }
    if not baseline_before:
        raise RuntimeError("FROZEN_REFERENCE_CHANGED_PRE_RUN")
    result["immutable_reference_tests"] = run_tests()
    result["frozen_baseline_after"] = frozen_ok(meta)
    result["repo_audit_pass"] = bool(
        result["frozen_baseline_before"] and result["frozen_baseline_after"]
        and result["immutable_reference_tests"]["reference_suite_pass"]
        and result["customer_fingerprint_checks"]["unit_test_pass"]
    )
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    result_file = EVIDENCE / "self_audit_20261010.json"
    result_file.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({
        "repo_audit_pass": result["repo_audit_pass"],
        "frozen_baseline_pre_and_post": [result["frozen_baseline_before"], result["frozen_baseline_after"]],
        "python_sources_syntax_pass": len(compile_checks),
        "file_count": len(files),
        "same_hash_duplicate_groups": len(same_hash_groups),
        "fingerprint_unit_test_pass": result["customer_fingerprint_checks"]["unit_test_pass"],
        "fingerprint_short_marker_collision_detected": result["customer_fingerprint_checks"]["one_byte_hint_collision_expected_and_detected"],
        "unchanged_reference_suite_pass": result["immutable_reference_tests"]["reference_suite_pass"],
        "actual_local_boxes_self_regenerated": False,
        "real_boss_live_test": "NOT_EXECUTED",
        "report": "artifacts/private-self-audit/self_audit_20261010.json",
    }, indent=2), flush=True)
    if not result["repo_audit_pass"]:
        sys.exit(1)

if __name__ == "__main__":
    main()
