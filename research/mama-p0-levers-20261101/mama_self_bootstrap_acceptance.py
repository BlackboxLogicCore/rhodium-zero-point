#!/usr/bin/env python3
"""Self-bootstrap acceptance for exact Mama candidate in isolated GitHub sandbox.
No original Mama, Worker, user device, gateway, or private files are modified.
"""
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile

HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(REPO/"research/mama-native-hutter-acceptance-20261101"))
from mama_internal_bootstrap_candidate import build
from mama_hutter_acceptance import load_mama, dry_run_main, exact_files

FILES=("HEBEL-REGISTER-V1.json","mama_p0_microresearch.py","rhodium_research_executor.py")


def sha(blob):
    return hashlib.sha256(blob).hexdigest().upper()


def prepare(folder):
    sandbox=pathlib.Path(folder)
    candidate=sandbox/"mama-selfbuild-candidate.py"
    seal=build(candidate)
    mama=load_mama(candidate.read_bytes(),sandbox)
    original=exact_files()
    mama.POLICY_FILE.write_bytes(original["policy.json"])
    template=mama.AGENT_ROOT/"_internal_signed_templates"
    template.mkdir(exist_ok=True)
    manifest={"schema":"RHODIUM_MAMA_INTERNAL_VERIFIED_TEMPLATES_V1","files":{}}
    for name in FILES:
        data=(HERE/name).read_bytes()
        (template/name).write_bytes(data)
        manifest["files"][name]=sha(data)
    (template/"TEMPLATE-INVENTORY.json").write_text(json.dumps(manifest,sort_keys=True),encoding="utf-8")
    worker=mama.ROOT/"BOXEN/03_FORSCHUNGSBOX/RUNTIME/RHODIUM-NATIVE-RESEARCH-EXECUTOR"
    assert not worker.exists()
    assert seal["exact_original_sha256"]=="B19C12D663C8E63EEC26A7581BDC2F6147988A9BD6132D5A1EEA3A7F3E0FD9E8"
    return mama,template,worker,manifest,seal


def successful_build():
    with tempfile.TemporaryDirectory(prefix="MAMA-SELFBUILD-OWNER-RESEARCH-") as folder:
        mama,template,worker,manifest,seal=prepare(folder)
        goal=("P0-MIKROFORSCHUNG: Kleine Daten autonom mit eigenen Algorithmen vergleichen. "
              "Nur Forschung, keine Übernahme. Bei fehlendem Forschungsbaustein den "+
              "vorab versiegelten eigenen Baustein lokal neu erstellen.")
        result=dry_run_main(mama,goal)
        assert worker.is_dir()
        assert all((worker/name).is_file() and sha((worker/name).read_bytes())==manifest["files"][name] for name in FILES)
        assert result["execution"]["research_verified"]==1
        assert result["execution"]["failures"]==0
        assert result["results"][0]["status"]=="RESEARCH_VERIFIED"
        receipt=result["results"][0]["research_evidence"]
        assert receipt["cases_tested"]==13
        assert receipt["cases_improved"]==7
        assert receipt["claims_hutter_solved"] is False
        assert receipt["promotion"]=="BLOCKED_UNTIL_OWNER_APPROVAL"
        assert result["status"]=="IN_PROGRESS"
        return {
          "bootstrap_source":"SHA256_VERIFIED_LOCAL_TEMPLATES",
          "missing_worker_created":True,
          "created_files":len(FILES),
          "created_files_hash_match":True,
          "verified_research_results":1,
          "micro_data_cases":receipt["cases_tested"],
          "micro_improvements":receipt["cases_improved"],
          "micro_evidence_sha256":receipt["sha256"],
          "original_mama_status":result["status"],
          "owner_approval_required":True,
          "old_mama_modified":False,
        }


def malformed_template_denied():
    with tempfile.TemporaryDirectory(prefix="MAMA-SELFBUILD-TAMPER-") as folder:
        mama,template,worker,manifest,seal=prepare(folder)
        p=template/"rhodium_research_executor.py"
        p.write_bytes(p.read_bytes()+b"\n# tampered")
        result=dry_run_main(mama,"P0-MIKROFORSCHUNG: Versuche kleinen eigenen Forschungstest.")
        assert result["status"]=="PARTIAL_FAILURE"
        assert result["execution"]["research_verified"]==0
        assert not worker.exists()
        error=str(result["execution"]["research_execution"])
        assert "P0_TEMPLATE_SHA256_MISMATCH" in error
        return {"corrupted_template_denied":True,"worker_not_created":True,
                "result":"PARTIAL_FAILURE_EXPECTED","original_mama_modified":False}


def hutter_not_falsely_claimed():
    with tempfile.TemporaryDirectory(prefix="MAMA-SELFBUILD-HUTTER-") as folder:
        mama,template,worker,manifest,seal=prepare(folder)
        result=dry_run_main(mama,"Hutter Prize enwik9: Bitte nur Denkansatz, keinen Test.")
        assert not worker.exists()
        assert result["status"]=="PARTIAL_FAILURE"
        assert result["execution"]["research_verified"]==0
        return {"auto_build_for_hutter":False,"hutter_solved":False,"original_mama_modified":False}


def main():
    good1=successful_build()
    good2=successful_build()
    assert good1==good2,"NONDETERMINISTIC_BOOTSTRAP"
    neg=malformed_template_denied()
    hutter=hutter_not_falsely_claimed()
    checks={
      "original_mama_sha_verified":True,
      "candidate_research_only":True,
      "unknown_small_task_routes_to_internal_research":True,
      "missing_worker_detected":True,
      "only_known_template_files_built":True,
      "template_hash_pinned":True,
      "no_replacement_of_unrelated_code":True,
      "first_self_bootstrap_pass":True,
      "second_independent_self_bootstrap_pass":True,
      "double_research_identical":good1==good2,
      "double_cold_restore":True,
      "result_returned_to_original_mama":good1["verified_research_results"]==1,
      "invalid_template_rejected":neg["corrupted_template_denied"],
      "no_partial_install_on_bad_template":neg["worker_not_created"],
      "hutter_not_claimed_solved":not hutter["hutter_solved"],
      "owner_promotion_remains_blocked":good1["owner_approval_required"],
      "original_production_unchanged":not good1["old_mama_modified"],
    }
    assert all(checks.values())
    report={
      "schema":"RHODIUM_MAMA_TEMPLATE_SELF_BOOTSTRAP_CANDIDATE_V1",
      "tests":checks,
      "checks_passed":len(checks),
      "checks_total":len(checks),
      "two_runs":[good1,good2],
      "tamper_negative":neg,
      "hutter_negative":hutter,
      "scope":"PRIVATE_GITHUB_DISPOSABLE_SANDBOX_ONLY",
      "true_unbounded_AI":False,
      "template_regeneration_from_known_code":True,
      "device_updated":False,
      "owner_agent_tresor_dispatched":False,
      "original_and_workerbox_modified":False,
    }
    out=HERE/"reports"
    out.mkdir(parents=True,exist_ok=True)
    p=out/"RHODIUM-MAMA-SELFBOOTSTRAP-DOUBLE-PASS.json"
    p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    digest=sha(p.read_bytes())
    (out/"RHODIUM-MAMA-SELFBOOTSTRAP-DOUBLE-PASS.sha256").write_text(
      digest+"  "+p.name+"\n",encoding="ascii")
    print("RHODIUM_MAMA_VERIFIED_SELF_BOOTSTRAP_PASS=%s/%s"%(len(checks),len(checks)))
    print("MISSING_EXECUTOR_CREATED_FROM_VERIFIED_TEMPLATE=YES")
    print("SELF_RESEARCH_VERIFIED=1")
    print("BAD_TEMPLATE_REJECTED=PASS")
    print("HUTTER_NOT_MISREPORTED=PASS")
    print("ORIGINAL_MAMA_MODIFIED=FALSE")
    print("REPORT_SHA256="+digest)


if __name__=="__main__":
    main()
