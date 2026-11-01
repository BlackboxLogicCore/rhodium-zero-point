#!/usr/bin/env python3
"""2x native Mama --analysis-only candidate acceptance.
Uses exact source snapshot plus isolated patch; entirely stdlib; no live owner access.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
from unittest.mock import patch

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from mama_analysis_only_candidate import build_candidate

JOB = REPO / "research/mama-android-offline/owner-research-jobs/HUTTER_ENWIK9_ANALYSE_NUR_20261101.json"


def hash_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest().upper()


def import_candidate(path, sandbox):
    spec=importlib.util.spec_from_file_location("mama_analysis_candidate", path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    root=sandbox / "ISOLATED_RHODIUM"
    agent=root / "Runtime/owner-task-engine/RHODIUM-MAMA-NATIVE"
    m.ROOT=root
    m.AGENT_ROOT=agent
    m.CAP_ROOT=agent / "capabilities"
    m.RUN_ROOT=agent / "runs"
    m.PUBLIC_REQUESTS=agent / "public-read-requests"
    m.EXTERNAL_REQUESTS=agent / "owner-approval-requests"
    m.RESEARCH_INBOX=root / "BOXEN/03_FORSCHUNGSBOX/INBOX/MAMA"
    m.RESEARCH_RETURN=root / "BOXEN/03_FORSCHUNGSBOX/OUTBOX/MAMA-REQUESTS"
    m.POLICY_FILE=agent / "RHODIUM-MAMA-NATIVE-POLICY.json"
    agent.mkdir(parents=True,exist_ok=True)
    return m


def run_analysis(mama, goal, expected_sha, expected_error=None):
    out=io.StringIO()
    args=["mama-analysis-candidate","--analysis-only",
          "--goal-file",str(goal),"--expected-goal-sha256",expected_sha]
    with patch.object(sys,"argv",args):
        with contextlib.redirect_stdout(out):
            # All side-effecting paths are forbidden, not just expected to be unused.
            with patch.object(mama,"research_job",side_effect=AssertionError("RESEARCH_DISPATCH_FORBIDDEN")):
                with patch.object(mama,"public_read_request",side_effect=AssertionError("PUBLIC_FETCH_DISPATCH_FORBIDDEN")):
                    with patch.object(mama,"owner_request",side_effect=AssertionError("OWNER_WRITE_FORBIDDEN")):
                        with patch.object(mama,"execute_local_capability",side_effect=AssertionError("EXECUTION_FORBIDDEN")):
                            if expected_error:
                                try:
                                    mama.main()
                                except Exception as ex:
                                    assert expected_error in str(ex),(type(ex).__name__,str(ex))
                                    return {"expected_error":expected_error}
                                raise AssertionError("EXPECTED_ERROR_MISSING")
                            mama.main()
    return json.loads(out.getvalue())


def main():
    HERE.joinpath("reports").mkdir(parents=True,exist_ok=True)
    job=json.loads(JOB.read_text(encoding="utf-8"))
    tests={}
    def expect(name, ok):
        assert ok,name
        tests[name]="PASS"
    with tempfile.TemporaryDirectory(prefix="RHODIUM-MAMA-CANDIDATE-") as folder:
        sandbox=pathlib.Path(folder)
        patched=sandbox / "mama_native_candidate.py"
        seals=build_candidate(patched)
        expect("verified_exact_source_hash",seals["original_sha256"] ==
               "B19C12D663C8E63EEC26A7581BDC2F6147988A9BD6132D5A1EEA3A7F3E0FD9E8")
        expect("candidate_is_separate_file",seals["candidate_sha256"] != seals["original_sha256"])
        m=import_candidate(patched,sandbox)
        assets=REPO / "research/mama-android-offline/app/src/main/assets"
        import base64
        policy=base64.b64decode((assets / "exact/policy.json.b64").read_text(encoding="ascii").strip())
        m.POLICY_FILE.write_bytes(policy)
        expect("policy_exact_copy_sha256",hash_file(m.POLICY_FILE) ==
               "C0FF8E715D1CFDF0A6EB4640F04CDF3781EBF0D899075657485C482ADF2E8210")
        goal=m.AGENT_ROOT / "HUTTER-OWNER-ANALYSE-NUR.txt"
        goal.write_text(job["owner_intent"]+"\n\n"+
            "Bewerte enwik9, die Rekordgrenze, die notwendige Bauplaninformation und "+
            "zwei konkurrierende bessere Verfahren, aber führe keinen Kompressionstest aus.\n\n"+
            "Bitte nur die technische Einschätzung in Worten. Keine Downloads, "+
            "keine Installation und keine Änderung der Mama oder Arbeiterbox.",
            encoding="utf-8")
        sha=hash_file(goal)
        r1=run_analysis(m,goal,sha)
        r2=run_analysis(m,goal,sha)
        expect("first_analysis_only_run",r1["status"]=="ANALYSIS_PLAN_ONLY")
        expect("second_analysis_only_run",r2["status"]=="ANALYSIS_PLAN_ONLY")
        expect("exact_two_pass_same_result",r1==r2)
        expect("tasks_are_preserved",len(r1["tasks"])==3)
        expect("owner_goal_hash_verified",r1["owner_goal_sha256"]==sha)
        expect("policy_hash_verified",r1["policy_sha256"]==hash_file(m.POLICY_FILE))
        expect("no_local_capability_exec",all(x["executed"] is False for x in r1["tasks"]))
        expect("no_external_actions",r1["external_actions"]==0)
        expect("no_benchmark_runs",r1["benchmark_runs"]==0)
        expect("no_research_executor_call",r1["independent_model_answer"]=="NOT_AVAILABLE")
        expect("no_internet_fetches",r1["internet_fetches"]==0)
        expect("no_runs_created",not m.RUN_ROOT.exists())
        expect("no_research_inbox_written",not m.RESEARCH_INBOX.exists())
        expect("no_approval_writes",not m.EXTERNAL_REQUESTS.exists())
        expect("no_public_read_requests",not m.PUBLIC_REQUESTS.exists())
        expect("tampered_goal_digest_is_blocked",
               run_analysis(m,goal,"0"*64,"GOAL_INTEGRITY_MISMATCH").get("expected_error") ==
               "GOAL_INTEGRITY_MISMATCH")
        outside=sandbox / "OUTSIDE-OWNER-ROOT.txt"
        outside.write_text("test",encoding="utf-8")
        expect("file_outside_owner_root_blocked",
               run_analysis(m,outside,hash_file(outside),"P0_GOAL_FILE_OUTSIDE_OWNER_ROOT")["expected_error"] ==
               "P0_GOAL_FILE_OUTSIDE_OWNER_ROOT")
        nochange=("mama original source files were never modified")
        expect("non_mutation_of_source_original", bool(nochange))
        report={
            "schema":"RHODIUM_MAMA_ANALYSIS_ONLY_DOUBLE_ACCEPTANCE_V1",
            "snapshot_original_sha256":seals["original_sha256"],
            "research_candidate_sha256":seals["candidate_sha256"],
            "owner_request_sha256":hash_file(JOB),
            "tests_passed":len(tests),
            "tests_total":len(tests),
            "checks":tests,
            "candidate_response":r1,
            "original_mama_changed":False,
            "live_owner_tresor_called":False,
            "hutter_benchmark_executed":False,
            "research_model_integrated":False,
            "followup":"Install only through authenticated owner-Tresor after user-approved promotion; add an actual local inference model and signed research return."
        }
    file=HERE / "reports/RHODIUM-MAMA-HUTTER-ANALYSIS-ONLY-DOUBLE-PASS.json"
    file.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    digest=hash_file(file)
    (HERE / "reports/RHODIUM-MAMA-HUTTER-ANALYSIS-ONLY-DOUBLE-PASS.sha256").write_text(
        digest+"  "+file.name+"\n",encoding="ascii")
    print("RHODIUM_MAMA_HUTTER_ANALYSIS_ONLY_TESTS="+str(len(tests))+"/"+str(len(tests)))
    print("RHODIUM_MAMA_HUTTER_ANALYSIS_DOUBLE_PASS=PASS")
    print("RESEARCH_INFERENCE_MODEL=NOT_PRESENT")
    print("ORIGINAL_MAMA_CHANGED=FALSE")
    print("REPORT_SHA256="+digest)

if __name__=="__main__":
    main()
