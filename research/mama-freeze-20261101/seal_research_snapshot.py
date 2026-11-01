#!/usr/bin/env python3
"""RHODIUM private research snapshot freezer.

All content comes from THREE pinned Git commit objects.
Produces a SHA-256 file manifest + a deterministic ZIP for offline staging.
Never writes Mama/Arbeiterbox; never deploys, contacts Tresor or executes
untrusted research documents. The output SHA-256 is NOT an Owner signature.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTROL = pathlib.Path(__file__).resolve().parent / "RHODIUM-MAMA-RESEARCH-FREEZE-V1.json"
OUT = pathlib.Path(__file__).resolve().parent / "sealed-output"
BUNDLE = "RHODIUM-MAMA-FORSCHUNG-EINGEFROREN-20261101.zip"
MANIFEST = "RHODIUM-MAMA-FORSCHUNG-SHA256-MANIFEST.json"
SHA256SUMS = "RHODIUM-MAMA-FORSCHUNG-SHA256SUMS.txt"

def run(*args):
    return subprocess.check_output(args, cwd=ROOT, stderr=subprocess.PIPE)

def sha256(data):
    return hashlib.sha256(data).hexdigest().upper()

def tracked_paths(sha, prefix):
    blob = run("git", "ls-tree", "-r", "--name-only", sha, "--", prefix)
    names = blob.decode("utf-8").splitlines()
    assert names and all(x.startswith(prefix) and ".." not in pathlib.PurePosixPath(x).parts
                         for x in names), "FROZEN_SOURCE_SCOPE_EMPTY_OR_INVALID"
    return sorted(names)

def check_snapshot(source):
    sha = source["commit"]
    assert len(sha) == 40 and sha.isalnum(), "PINNED_GIT_SHA_INVALID"
    actual_tree = run("git", "rev-parse", sha + "^{tree}").decode("ascii").strip()
    assert actual_tree == source["tree"], "PINNED_GIT_TREE_MISMATCH_" + source["component"]
    reference = "refs/remotes/origin/freeze-audit-" + (
        "p0" if "P0_MICRO" in source["component"] else
        "hutter" if "HUTTER" in source["component"] else "android"
    )
    if "ANDROID_" not in source["component"]:
        assert run("git", "rev-parse", reference).decode().strip() == sha, (
            "REMOTE_RESEARCH_SOURCE_MOVED_" + source["component"]
        )
    if "ANDROID_" in source["component"]:
        # The freeze branch may only add freeze reports/CI, never change source bytes.
        assert subprocess.run(
            ["git", "diff", "--quiet", sha, "HEAD", "--", source["source_prefix"]],
            cwd=ROOT
        ).returncode == 0, "FROZEN_ANDROID_ORIGINAL_SOURCE_CHANGED"
    return sha

def zip_write(zf, path, content):
    zi = zipfile.ZipInfo(path, date_time=(2020, 1, 1, 0, 0, 0))
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o100644 << 16
    zf.writestr(zi, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--android-debug-apk", default="")
    p.add_argument("--p0-evidence", default="")
    p.add_argument("--hutter-evidence", default="")
    args = p.parse_args()

    control_bytes = CONTROL.read_bytes()
    control = json.loads(control_bytes)
    assert control["schema"] == "RHODIUM_MAMA_RESEARCH_FREEZE_V1"
    assert control["readiness"]["production_windows_mama_integration"].startswith("BLOCKED")
    assert control["readiness"]["hutter_enwik9_cold_restore"] == "NOT_PROVEN"
    assert control["policy"]["no_automatic_live_install"] is True
    assert control["policy"]["no_desktop_commander_for_mama"] is True
    assert len(control["frozen_source_refs"]) == 3

    entries = {}
    component_counts = {}
    for component in control["frozen_source_refs"]:
        sha = check_snapshot(component)
        prefix = component["source_prefix"]
        names = tracked_paths(sha, prefix)
        component_counts[component["component"]] = len(names)
        for name in names:
            body = run("git", "show", sha + ":" + name)
            # Store only publicly traced source path, no device state or keys.
            archive_path = "tracked-snapshots/" + component["component"] + "/" + name
            assert archive_path not in entries, "DUPLICATED_ARCHIVE_PATH"
            entries[archive_path] = body

    entries["control/RHODIUM-MAMA-RESEARCH-FREEZE-V1.json"] = control_bytes
    if args.android_debug_apk:
        apk = pathlib.Path(args.android_debug_apk)
        assert apk.is_file() and apk.stat().st_size > 10_000, "ANDROID_BUILD_ARTIFACT_MISSING"
        entries["debug-only/ANDROID-NOT-OWNER-SIGNED.apk"] = apk.read_bytes()
    if args.p0_evidence:
        evidence = pathlib.Path(args.p0_evidence)
        assert evidence.is_dir()
        files = sorted(evidence.glob("*.json")) + sorted(evidence.glob("*.sha256"))
        assert len(files) >= 6, "P0_PASS_EVIDENCE_MISSING"
        for item in files:
            entries["ci-evidence/microresearch/" + item.name] = item.read_bytes()
    if args.hutter_evidence:
        evidence = pathlib.Path(args.hutter_evidence)
        assert evidence.is_dir()
        files = sorted(evidence.glob("*.json")) + sorted(evidence.glob("*.sha256"))
        assert len(files) >= 4, "HUTTER_DIAGNOSTIC_EVIDENCE_MISSING"
        for item in files:
            entries["ci-evidence/hutter-diagnostic/" + item.name] = item.read_bytes()

    assert sum(component_counts.values()) >= 35, "NOT_ENOUGH_TRACKED_SOURCES"
    per_file = [{
        "path": name,
        "bytes": len(body),
        "sha256": sha256(body)
    } for name, body in sorted(entries.items())]
    sealed = {
        "schema": "RHODIUM_MAMA_PRIVATE_RESEARCH_SHA256_FREEZE_V1",
        "scope": "RESEARCH_SOURCES_ONLY_NO_PRODUCTION_PROMOTION",
        "p0": "NEVER_DEGRADE",
        "frozen_source_refs": control["frozen_source_refs"],
        "source_component_file_counts": component_counts,
        "included_entries": len(entries),
        "manifest_sha256": sha256(control_bytes),
        "all_file_sha256": per_file,
        "owner_signed": False,
        "original_windows_mama_modified": False,
        "workerbox_modified": False,
        "signed_android_apk_installed": False,
        "all_60_historical_levers_confirmed": False,
        "hutter_record_proven": False,
        "promotion": "BLOCKED_UNTIL_AUTHENTICATED_OWNER_TRESOR_AND_TARGET_DOUBLE_PASS",
        "notes": [
            "This is a sealed research snapshot, not an authentication signature.",
            "The exact SHA-256 of the ZIP must be verified from a trusted manifest.",
            "Owner-Agent through Tresor is the only valid Windows Mama control plane.",
            "No research-only test result is equivalent to a production deployment."
        ]
    }
    body = (json.dumps(sealed, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    entries["control/" + MANIFEST] = body
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / MANIFEST
    manifest_path.write_bytes(body)
    zip_path = OUT / BUNDLE
    with zipfile.ZipFile(zip_path, "w", allowZip64=True) as zf:
        for name in sorted(entries):
            zip_write(zf, name, entries[name])
    # Deterministic round trip and SHA validation, every single content file.
    with zipfile.ZipFile(zip_path, "r") as zf:
        expected = {x["path"]: x for x in per_file}
        assert set(zf.namelist()) == set(entries), "ZIP_PATH_SET_MISMATCH"
        for path, e in expected.items():
            restored = zf.read(path)
            assert len(restored) == e["bytes"] and sha256(restored) == e["sha256"], (
                "SHA256_ROUNDTRIP_MISMATCH_" + path)
        assert zf.read("control/" + MANIFEST) == body
    checks = {
        MANIFEST: sha256(manifest_path.read_bytes()),
        BUNDLE: sha256(zip_path.read_bytes()),
    }
    (OUT / SHA256SUMS).write_text(
        "".join(digest + "  " + name + "\n" for name, digest in sorted(checks.items())),
        encoding="ascii"
    )
    print("RHODIUM_PRIVATE_RESEARCH_SNAPSHOT_FILES=" + str(len(entries)))
    print("RHODIUM_PRIVATE_RESEARCH_ARCHIVE_SHA256=" + checks[BUNDLE])
    print("RHODIUM_PRIVATE_RESEARCH_MANIFEST_SHA256=" + checks[MANIFEST])
    print("RHODIUM_RESEARCH_FREEZE_NO_MAMA_MODIFICATION=PASS")
    print("RHODIUM_RESEARCH_P0_FULL_PRODUCTION_GATE=BLOCKED")
    return sealed

if __name__ == "__main__":
    main()
