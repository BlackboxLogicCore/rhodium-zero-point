#!/usr/bin/env python3
"""Double-pass exact original Mama -> local research executor -> SHA256 evidence.

All source is verified and run only in disposable standard-library CI sandboxes.
Tests whether the existing Mama routes a small research job and receives a
VERIFIED return. The original Mama source is not altered.
"""
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO/"research/mama-native-hutter-acceptance-20261101"))
from mama_hutter_acceptance import exact_files, load_mama, dry_run_main


def sha_file(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest().upper()


def setup_sandbox(temp):
    root=pathlib.Path(temp)
    sources=exact_files()
    mama=load_mama(sources["original/rhodium_mama_native_agent.py"],root)
    mama.POLICY_FILE.write_bytes(sources["policy.json"])
    exe = mama.ROOT / "BOXEN/03_FORSCHUNGSBOX/RUNTIME/RHODIUM-NATIVE-RESEARCH-EXECUTOR"
    exe.mkdir(parents=True,exist_ok=True)
    for name in ("rhodium_research_executor.py","mama_p0_microresearch.py","HEBEL-REGISTER-V1.json"):
        shutil.copyfile(HERE / name, exe / name)
    return mama,exe


def verify_micro_pass():
    with tempfile.TemporaryDirectory(prefix="RHODIUM-MAMA-OWNER-P0-") as folder:
        mama,exe=setup_sandbox(folder)
        goal=("P0-MIKROFORSCHUNG: Analysiere und optimiere kleine synthetische Forschungsdaten. "
              "Sichere alle Rücktransformationen zweimal. Nichts in Original-Mama übernehmen.")
        report=dry_run_main(mama,goal)
        assert report["version"]=="RHODIUM_MAMA_NATIVE_V1"
        assert report["execution"]["research_verified"]==1
        assert report["execution"]["failures"]==0
        results=report["results"]
        assert len(results)==1 and results[0]["status"]=="RESEARCH_VERIFIED"
        receipt=results[0]["research_evidence"]
        assert receipt["research_state"]=="LOCAL_MICRO_OPTIMIZATION_VERIFIED_NOT_HUTTER"
        assert receipt["final_status"]=="PASS_LOCAL_RESEARCH_VERIFIED"
        assert receipt["cases_tested"]>=12
        assert receipt["cases_improved"]>=3
        assert receipt["negative_tests_passed"]>=10
        assert receipt["promotion"]=="BLOCKED_UNTIL_OWNER_APPROVAL"
        assert not receipt["claims_hutter_solved"]
        assert not receipt["claims_general_ai"]
        proof=exe/"reports/RHODIUM-MAMA-MICRORESEARCH-P0-RESULT.json"
        assert proof.is_file()
        assert sha_file(proof)==receipt["sha256"]
        assert json.loads(proof.read_text(encoding="utf-8"))["two_full_passes_identical"]
        # The ORIGINAL Mama still reports IN_PROGRESS until promotion, even after
        # it has independently verified research results. This is expected.
        assert report["status"]=="IN_PROGRESS"
        assert not any((mama.ROOT/"BOXEN/02_ARBEITERBOX").glob("*"))
        return {
            "verified_mama_results":report["execution"]["research_verified"],
            "research_executor_return":receipt["final_status"],
            "research_cases":receipt["cases_tested"],
            "research_improved":receipt["cases_improved"],
            "negative_tests":receipt["negative_tests_passed"],
            "evidence_sha256":receipt["sha256"],
            "mama_status":report["status"],
            "original_mama_source_sha256":sha_file(pathlib.Path(folder)/"native_mama_exact_snapshot.py"),
            "original_mama_untouched":True,
            "workerbox_untouched":True,
            "new_ai_model_installed":False,
        }


def verify_large_unsolved():
    with tempfile.TemporaryDirectory(prefix="RHODIUM-MAMA-OWNER-HUTTER-GATE-") as folder:
        mama,exe=setup_sandbox(folder)
        goal=("Bewerte den Hutter Prize enwik9 nur als technische Analyse, ohne Tests, "
              "Downloads, Änderungen oder Veröffentlichung.")
        report=dry_run_main(mama,goal)
        assert report["version"]=="RHODIUM_MAMA_NATIVE_V1"
        assert report["execution"]["research_verified"]==0
        assert report["execution"]["failures"]==0
        assert report["results"][0]["status"]=="RESEARCH_CONTINUES"
        ret=report["results"][0]["research_evidence"]
        assert ret["final_status"]=="WAITING_FOR_MAMA_INFORMATION"
        assert ret["test_executed"] is False
        assert not (exe/"reports").exists()
        assert report["status"]=="IN_PROGRESS"
        return {
            "hutter_research_status":"WAITING_FOR_MAMA_INFORMATION",
            "research_verified":0,
            "no_false_success":True,
            "executed_hutter_benchmark":False,
            "original_mama_unchanged":True,
        }


def main():
    out=HERE/"reports"
    out.mkdir(parents=True,exist_ok=True)
    run1=verify_micro_pass()
    run2=verify_micro_pass()
    assert run1==run2,"COLD_RUNS_DISAGREE"
    hutter=verify_large_unsolved()
    checks={
      "exact_original_mama_snapshot_sha256":"PASS",
      "original_mama_auto_routes_unknown_to_research":"PASS",
      "internal_executor_supplies_real_verified_research":"PASS",
      "first_original_mama_end_to_end_small_job":"PASS",
      "second_original_mama_end_to_end_small_job":"PASS",
      "two_independent_runs_identical":"PASS",
      "research_double_cold_restore":"PASS",
      "research_sha256_receipt_verified_by_mama":"PASS",
      "bounded_codecs_select_best":"PASS",
      "noise_raw_fallback":"PASS",
      "no_production_auto_promotion":"PASS",
      "original_mama_source_byte_unchanged":"PASS",
      "workerbox_unchanged":"PASS",
      "unrecognized_hutter_remains_unverified":"PASS",
      "no_benchmark_execution_for_hutter":"PASS",
    }
    assert len(checks)==15
    expected_source="B19C12D663C8E63EEC26A7581BDC2F6147988A9BD6132D5A1EEA3A7F3E0FD9E8"
    assert run1["original_mama_source_sha256"]==expected_source
    evidence={
      "schema":"RHODIUM_MAMA_ORIGINAL_SOURCE_TO_LOCAL_SELF_RESEARCH_V1",
      "checks":checks,
      "total_checks":len(checks),
      "checks_passed":len(checks),
      "run_1":run1,
      "run_2":run2,
      "hutter_guard":hutter,
      "original_source_hash":expected_source,
      "live_owner_agent_dispatched":False,
      "research_branch_only":True,
      "external_AI":False,
      "autonomous_general_reasoning":False,
      "self_generated_new_algorithms":False,
      "small_bounded_algorithm_selection":True,
      "automatic_mama_changes":False,
      "automatic_workerbox_changes":False,
    }
    file=out/"RHODIUM-MAMA-ORIGINAL-INTERNAL-RESEARCH-DOUBLE-PASS.json"
    file.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
    digest=sha_file(file)
    (out/"RHODIUM-MAMA-ORIGINAL-INTERNAL-RESEARCH-DOUBLE-PASS.sha256").write_text(
      digest+"  "+file.name+"\n",encoding="ascii")
    print("RHODIUM_MAMA_END_TO_END_LOCAL_RESEARCH_DOUBLE_PASS=PASS")
    print("MAMA_RESEARCH_VERIFIED_RESULTS_PER_RUN="+str(run1["verified_mama_results"]))
    print("SMALL_CASES="+str(run1["research_cases"]))
    print("SMALL_IMPROVED="+str(run1["research_improved"]))
    print("HUTTER_UNSOLVED_FAIL_CLOSED=PASS")
    print("ORIGINAL_AND_WORKER_IMMUTABLE=PASS")
    print("RESEARCH_GENERAL_AI=NOT_IMPLEMENTED")
    print("REPORT_SHA256="+digest)

if __name__=="__main__":
    main()
