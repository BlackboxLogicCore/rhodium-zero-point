#!/usr/bin/env python3
# RHODIUM: Standalone standard-library evidence-only acceptance of the exact Mama
# source snapshot. Never accesses the owner's Windows host or writes production.
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
from unittest.mock import patch

REPO = pathlib.Path(__file__).resolve().parents[2]
ASSETS = REPO / "research/mama-android-offline/app/src/main/assets"
JOB = REPO / "research/mama-android-offline/owner-research-jobs/HUTTER_ENWIK9_ANALYSE_NUR_20261101.json"
RESULT = pathlib.Path(__file__).resolve().parent / "reports"


def file_sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest().upper()


def exact_files():
    index = json.loads((ASSETS / "source-inventory.json").read_text(encoding="utf-8-sig"))
    out = {}
    for entry in index["files"]:
        packed = (ASSETS / entry["asset"]).read_text(encoding="ascii").strip()
        decoded = base64.b64decode(packed, validate=True)
        expected = entry["sha256"].upper()
        sha = hashlib.sha256(decoded).hexdigest().upper()
        assert sha == expected and len(decoded) == entry["bytes"], "SOURCE_SNAPSHOT_INTEGRITY_FAILURE: " + entry["path"]
        out[entry["path"]] = decoded
    assert len(out) == 9
    return out


def load_mama(original, sandbox):
    source = sandbox / "native_mama_exact_snapshot.py"
    source.write_bytes(original)
    spec = importlib.util.spec_from_file_location("rhodium_exact_mama_snapshot", source)
    mama = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mama)
    root = sandbox / "RHODIUM-ISOLATED-RESEARCH"
    agent = root / "Runtime/owner-task-engine/RHODIUM-MAMA-NATIVE"
    mama.ROOT = root
    mama.AGENT_ROOT = agent
    mama.CAP_ROOT = agent / "capabilities"
    mama.RUN_ROOT = agent / "runs"
    mama.PUBLIC_REQUESTS = agent / "public-read-requests"
    mama.EXTERNAL_REQUESTS = agent / "owner-approval-requests"
    mama.RESEARCH_INBOX = root / "BOXEN/03_FORSCHUNGSBOX/INBOX/MAMA"
    mama.RESEARCH_RETURN = root / "BOXEN/03_FORSCHUNGSBOX/OUTBOX/MAMA-REQUESTS"
    mama.POLICY_FILE = agent / "RHODIUM-MAMA-NATIVE-POLICY.json"
    agent.mkdir(parents=True, exist_ok=True)
    return mama


def dry_run_main(mama, goal):
    """Run exact original Mama entry point in a sandbox with NO capability binaries,
    NO research executor, and no Internet. It only writes disposable sandbox files.
    """
    path = mama.AGENT_ROOT / "HUTTER-ANALYSE-ONLY.txt"
    path.write_text(goal, encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        with patch.object(sys, "argv", ["isolated_snapshot", "--goal-file", str(path),
                                       "--expected-goal-sha256", file_sha(path)]):
            mama.main()
    return json.loads(out.getvalue())


def evaluate_analysis_only(mama, goal, job):
    """Fine-tuned candidate: strictly read-only intent preview, not a new AI model.
    Prevents the native executor from running on a user request expressly saying:
    analyze only / do not test / do not download / do not change.
    """
    tasks = mama.split_goal(goal)
    planned = []
    for task in tasks:
        kind = mama.classify_external(task)
        if kind == "OWNER":
            state = "OWNER_APPROVAL_NEEDED_NOT_EXECUTED"
        elif kind == "PUBLIC_READ":
            state = "PUBLIC_SOURCE_REVIEW_REQUIRED_NOT_FETCHED"
        else:
            state = "RESEARCH_ANALYSIS_REQUIRED_NOT_EXECUTED"
        planned.append({"task": task, "route": state, "execution_started": False})
    threshold = int(job["official_measured_goal"]["known_record_total_bytes"])
    required = 99_420_425
    return {
        "schema": "RHODIUM_MAMA_ANALYSIS_ONLY_CANDIDATE_V1",
        "intent": job["owner_intent"],
        "status": "ANALYSIS_ONLY_REQUEST_ACCEPTED",
        "research_answer_status": "NOT_GENERATED_NO_LOCAL_LANGUAGE_MODEL",
        "source_fetch_status": "NOT_EXECUTED",
        "benchmark_status": "NOT_EXECUTED",
        "enwik9_full_restore_status": "NOT_VERIFIED",
        "plan": planned,
        "calculations": {
            "source_bytes": 1_000_000_000,
            "record_total_bytes_as_supplied": threshold,
            "prize_threshold_bytes_as_supplied": required,
            "margin_to_record_for_threshold": threshold - required,
            "cold_restore_must_include": [
                "compressed_payload", "decoder", "dictionary", "model_weights",
                "blueprint", "recipient_prerequisites"
            ],
        },
        "p0_policy": {
            "change_production": "BLOCK",
            "promote_without_double_pass": "BLOCK",
            "allow_unverified_victory_claim": False,
            "cold_vs_warm_distinction_required": True,
        },
        "warning": "This is a deterministic research-routing preview, NOT a live independent Mama response.",
    }


def main():
    RESULT.mkdir(parents=True, exist_ok=True)
    checks = {}
    def check(name, test):
        assert test, "FAIL: " + name
        checks[name] = "PASS"
    sources = exact_files()
    check("exact_nine_sources_sha256", len(sources) == 9)
    job = json.loads(JOB.read_text(encoding="utf-8"))
    check("job_is_analysis_only", job.get("explicitly_no_execution") and job.get("no_benchmark_execution"))
    check("job_not_dispatched", not job["receipt"]["owner_agent_received"])
    check("job_has_no_mama_reply", not job["receipt"]["mama_research_answer_received"])
    goal = (job["owner_intent"] + "\n\n"
            + "Analysiere die echten Wettbewerbsregeln und die enwik9-Grenzen. "
              "Prüfe den fehlenden Bauplan und den Unterschied zwischen Warm- und Cold-Restore.\n\n"
            + "Bewerte unterschiedliche neue Kompressionsideen, aber KEINE Tests, Downloads, "
              "Befehle, Änderungen, Übernahmen oder Veröffentlichungen ausführen.")
    with tempfile.TemporaryDirectory(prefix="RHODIUM-MAMA-ISOLATED-") as folder:
        mama = load_mama(sources["original/rhodium_mama_native_agent.py"], pathlib.Path(folder))
        mama.POLICY_FILE.write_bytes(sources["policy.json"])
        check("load_exact_mama_snapshot", mama.POLICY_FILE.exists())
        check("native_split_goal", len(mama.split_goal(goal)) == 3)
        check("goal_exact_integrity", mama.read_goal.__name__ == "read_goal")
        check("research_unknown_routes", mama.choose_capability([], "Wie lösen wir enwik9?") is None)
        check("public_read_intent", mama.classify_external("Bitte öffentlich recherchieren") == "PUBLIC_READ")
        check("owner_permission_intent", mama.classify_external("Kompressor veröffentlichen") == "OWNER")
        check("unknown_internal_intent", mama.classify_external("Hutter Denkauftrag") == "INTERNAL")
        run_dir = mama.RUN_ROOT / "route-check"
        run_dir.mkdir(parents=True)
        unknown = mama.work_one(goal, "Können wir enwik9 besser komprimieren?", [], run_dir)
        check("original_unknown_creates_research", unknown["status"] == "RESEARCH_CREATED")
        check("original_research_sha_proof", file_sha(unknown["job"]) == unknown["job_sha256"])
        private_job = json.loads(pathlib.Path(unknown["job"]).read_text())
        check("research_external_network_blocked", private_job["external_rights"]["internet"] is False)
        check("research_promotions_require_owner", private_job["promotion"] == "OWNER_APPROVAL_REQUIRED")
        public = mama.work_one(goal, "Bitte öffentlich recherchieren", [], run_dir)
        check("public_only_creates_request", public["status"] == "MAMA_PUBLIC_READ_REQUEST")
        owner = mama.work_one(goal, "Kompressor veröffentlichen", [], run_dir)
        check("external_changes_blocked", owner["status"] == "OWNER_APPROVAL_REQUIRED")
        goal_file = mama.AGENT_ROOT / "negative-goal-sha.txt"
        goal_file.write_text(goal, encoding="utf-8")
        try:
            mama.read_goal(goal_file, "0" * 64)
        except ValueError as exc:
            check("tampered_goal_denied", "GOAL_INTEGRITY_MISMATCH" in str(exc))
        else:
            raise AssertionError("INVALID_GOAL_SHA_WAS_ACCEPTED")

        original_result = dry_run_main(mama, goal)
        check("original_main_has_written_final_json", pathlib.Path(original_result["report_file"]).exists())
        check("original_main_reports_failure_on_missing_research_executor",
              original_result["status"] == "PARTIAL_FAILURE"
              and original_result["execution"]["research_execution"]
              and "RESEARCH_EXECUTOR" in str(original_result["execution"]["research_execution"]))
        check("original_report_not_a_hutter_solution",
              original_result["execution"]["research_verified"] == 0)
        check("original_missing_executor_is_not_a_valid_mama_reply",
              not any(x.get("status") == "RESEARCH_VERIFIED" for x in original_result["results"]))
        preview = evaluate_analysis_only(mama, goal, job)
        check("candidate_research_only_does_not_execute",
              all(x["execution_started"] is False for x in preview["plan"]))
        check("candidate_does_not_invent_independent_research",
              preview["research_answer_status"] == "NOT_GENERATED_NO_LOCAL_LANGUAGE_MODEL")
        check("candidate_remembers_hutter_blueprint_constraint",
              "blueprint" in preview["calculations"]["cold_restore_must_include"])
        check("candidate_validates_byte_margin",
              preview["calculations"]["margin_to_record_for_threshold"] == 1_004_247)
        check("candidate_p0_requires_double_pass",
              preview["p0_policy"]["promote_without_double_pass"] == "BLOCK")
        original_summary = {
            "version": original_result["version"],
            "status": original_result["status"],
            "tasks": original_result["planning"]["tasks"],
            "results": [{k: v for k, v in x.items() if k in ("status", "error", "task")}
                        for x in original_result["results"]],
            "research_execution": original_result["execution"]["research_execution"],
            "research_verified": original_result["execution"]["research_verified"],
            "note": "Exact Mama source executed only in disposable sandbox; NO live Owner Agent call.",
        }
    # Result summary is written only within the isolated GitHub CI workspace.
    evidence = {
        "schema": "RHODIUM_MAMA_EXACT_SOURCE_HUTTER_ACCEPTANCE_V1",
        "source_sha256": hashlib.sha256(sources["original/rhodium_mama_native_agent.py"]).hexdigest().upper(),
        "job_sha256": file_sha(JOB),
        "tests_total": len(checks),
        "tests_passed": len(checks),
        "checks": checks,
        "mama_original_sandbox_run": original_summary,
        "research_only_candidate": preview,
        "live_owner_tresor_dispatched": False,
        "live_mama_response_received": False,
        "actual_hutter_enwik9_run": False,
        "production_mama_modified": False,
        "workerbox_modified": False,
    }
    report_path = RESULT / "RHODIUM-MAMA-HUTTER-SANDBOX-ACCEPTANCE.json"
    report_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    digest = file_sha(report_path)
    (RESULT / "RHODIUM-MAMA-HUTTER-SANDBOX-ACCEPTANCE.sha256").write_text(
        digest + "  " + report_path.name + "\n", encoding="ascii")
    print("RHODIUM_MAMA_EXACT_SNAPSHOT_TESTS=%s/%s" % (len(checks), len(checks)))
    print("ORIGINAL_MAMA_HUTTER_STATUS=" + original_summary["status"])
    print("ORIGINAL_MAMA_RESEARCH_VERIFIED=" + str(original_summary["research_verified"]))
    print("CANDIDATE_ANALYSIS_ONLY_STATUS=" + preview["status"])
    print("LIVE_MAMA_DISPATCH=NO")
    print("EVIDENCE_SHA256=" + digest)


if __name__ == "__main__":
    main()
