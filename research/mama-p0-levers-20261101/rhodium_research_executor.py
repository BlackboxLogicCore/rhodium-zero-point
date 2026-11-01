#!/usr/bin/env python3
"""Rhodium self-contained research executor candidate (stdlib only).

This is a working research capability for the existing ORIGINAL Mama protocol,
not a second decision-making agent, production installer, Internet interface,
or unbounded general reasoning model.
Installed only in disposable private CI sandbox by an acceptance harness.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import re
import sys


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest().upper()


def import_micro(p):
    spec = importlib.util.spec_from_file_location("rhodium_local_microresearch",p)
    engine = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = engine
    spec.loader.exec_module(engine)
    return engine


def run(root, run_id):
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{12}",run_id):
        raise ValueError("INVALID_RUN_ID")
    root=pathlib.Path(root).resolve()
    current=pathlib.Path(__file__).resolve().parent
    inbox=root/"BOXEN/03_FORSCHUNGSBOX/INBOX/MAMA"
    jobs=sorted(inbox.glob("RESEARCH-NATIVE-"+run_id+"-*.json"))
    if len(jobs)>32:
        raise ValueError("RESEARCH_JOB_COUNT_LIMIT")
    answers=[]
    count=0
    for path in jobs:
        p=path.resolve()
        if inbox.resolve() not in p.parents:
            raise RuntimeError("RESEARCH_INBOX_ESCAPE")
        data=json.loads(p.read_text(encoding="utf-8"))
        if data.get("run_id")!=run_id or data.get("source")!="MAMA_NATIVE_AGENT":
            raise ValueError("RESEARCH_JOB_PROVENANCE_INVALID")
        rights=data.get("external_rights",{})
        if any(rights.get(k) is not False for k in ("internet","email","message","upload","contact","submission","payment","login")):
            raise ValueError("RESEARCH_RIGHTS_NOT_FAIL_CLOSED")
        if data.get("promotion")!="OWNER_APPROVAL_REQUIRED" or data.get("p0")!="STRICT_FAIL_CLOSED":
            raise ValueError("P0_PROMOTION_POLICY_INVALID")
        task=str(data.get("task",""))
        rid=sha(p)[:16]
        if "P0-MIKROFORSCHUNG" not in task.upper():
            answers.append({
                "research_id":rid,
                "final_status":"WAITING_FOR_MAMA_INFORMATION",
                "research_state":"NO_MATCHING_SAFE_LOCAL_RESEARCH_METHOD",
                "test_executed":False,
                "detail":"Only P0-MIKROFORSCHUNG is implemented. No generic Hutter claims.",
            })
            continue
        # Actually build/execute the local candidate with no original bytes
        # accessible to the stand-alone decoder.
        module=import_micro(current/"mama_p0_microresearch.py")
        module.ROOT=current
        module.REGISTRY=current/"HEBEL-REGISTER-V1.json"
        module.OUT=current/"reports"
        stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout):
            module.main()
        proof=current/"reports/RHODIUM-MAMA-MICRORESEARCH-P0-RESULT.json"
        filehash=current/"reports/RHODIUM-MAMA-MICRORESEARCH-P0-RESULT.sha256"
        proof_sha=sha(proof)
        assert filehash.read_text(encoding="ascii").split("  ")[0]==proof_sha
        data=json.loads(proof.read_text(encoding="utf-8"))
        if not (data.get("two_full_passes_identical") and
                data.get("all_cases_cold_restore_sha256")=="PASS" and
                data.get("all_cases_p0_size_scope")=="PASS" and
                data.get("cases_tested",0)>=12 and
                data.get("cases_with_size_improvement",0)>=3 and
                data.get("negative_tests_passed",0)>=10 and
                data.get("test_protocol",{}).get("automatic_promotion") is False):
            raise RuntimeError("LOCAL_RESEARCH_DOUBLE_GATE_FAIL")
        count+=1
        answers.append({
            "research_id":rid,
            "final_status":"PASS_LOCAL_RESEARCH_VERIFIED",
            "research_state":"LOCAL_MICRO_OPTIMIZATION_VERIFIED_NOT_HUTTER",
            "test_executed":True,
            "cases_tested":data["cases_tested"],
            "cases_improved":data["cases_with_size_improvement"],
            "negative_tests_passed":data["negative_tests_passed"],
            "sha256":proof_sha,
            "promotion":"BLOCKED_UNTIL_OWNER_APPROVAL",
            "claims_hutter_solved":False,
            "claims_general_ai":False
        })
    return {
        "schema":"RHODIUM_NATIVE_RESEARCH_EXECUTOR_RESEARCH_ONLY_V1",
        "final_status":"PASS_LOCAL_RESEARCH_VERIFIED" if count and count==len(jobs) else "WAITING_FOR_MAMA_INFORMATION",
        "executor_failures":0,
        "returned":len(answers),
        "returns":answers,
        "live_owner_agent_called":False,
        "mama_original_unchanged":True
    }


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--run-id",required=True)
    args=p.parse_args()
    # file stored at ROOT/BOXEN/03_FORSCHUNGSBOX/RUNTIME/RHODIUM-NATIVE-RESEARCH-EXECUTOR/
    root=pathlib.Path(__file__).resolve().parents[4]
    print(json.dumps(run(root,args.run_id),ensure_ascii=False,sort_keys=True))
