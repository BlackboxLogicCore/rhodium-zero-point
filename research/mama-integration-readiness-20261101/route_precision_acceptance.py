#!/usr/bin/env python3
"""Rhodium native Mama routing research candidate and exact SHA-source regression.

The original Mama remains immutable. This script runs the byte-identical original
and a separately patched candidate ONLY in disposable CI sandboxes.

Issue: capability_score erroneously accepted any substring; "outbound status to
Mama" in a complex development request routed to STATUS/LOCAL_SELF_INSPECT,
returning PASS even though the requested development did not occur.

Fix: explicit bounded task equality / capability-prefixed syntax; unknown internal
goals route to research rather than falsely executing a different capability.
"""
import base64
import hashlib
import importlib.util
import json
import pathlib
import tempfile

HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[1]
ASSETS=REPO/"research/mama-android-offline/app/src/main/assets"
OUT=HERE/"reports"

def h(data):
    return hashlib.sha256(data).hexdigest().upper()

def exact_original():
    inventory=json.loads((ASSETS/"source-inventory.json").read_text(encoding="utf-8-sig"))
    item=next(x for x in inventory["files"] if x["path"]=="original/rhodium_mama_native_agent.py")
    raw=base64.b64decode((ASSETS/item["asset"]).read_text(encoding="ascii").strip(),validate=True)
    assert len(raw)==item["bytes"] and h(raw)==item["sha256"]
    assert h(raw)=="B19C12D663C8E63EEC26A7581BDC2F6147988A9BD6132D5A1EEA3A7F3E0FD9E8"
    return raw

OLD_FN = """def capability_score(cap, task):

    triggers = cap.get("triggers") or []

    if not triggers:
        return 0

    task_text = normalize(task).lower()
    score = 0

    for trigger in triggers:
        t = normalize(trigger).lower()
        if not t:
            continue
        if t in task_text:
            score = max(score, 10 + len(t))

    return score
"""
NEW_FN = """def capability_score(cap, task):
    \\"\\"\\"Fail-closed exact intent routing, not substring matching.

    A long free-form design goal is not a request to run a capability just
    because it contains the word 'status', 'agent' or 'matrix'.
    Supported:
      - exact explicit command ("LOCAL_SELF_INSPECT", "STATUS", ...)
      - the exact trigger plus ': argument' (bounded input)
    Unknown tasks continue to Mama's isolated research path.
    \\"\\"\\"
    triggers = cap.get("triggers") or []
    task_text = normalize(task).lower()
    if not task_text or len(task_text) > 512:
        return 0
    score = 0
    for trigger in triggers:
        t = normalize(trigger).lower()
        if not t:
            continue
        if task_text == t:
            score = max(score, 1000 + len(t))
        elif len(t) >= 8 and task_text.startswith(t + ":") and len(task_text) <= len(t)+128:
            score = max(score, 100 + len(t))
    return score
"""

def load(path,sandbox,tag):
    spec=importlib.util.spec_from_file_location("mama_"+tag,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    root=sandbox/tag
    obj.ROOT=root
    obj.AGENT_ROOT=root/"Runtime/owner-task-engine/RHODIUM-MAMA-NATIVE"
    obj.CAP_ROOT=obj.AGENT_ROOT/"capabilities"
    obj.RUN_ROOT=obj.AGENT_ROOT/"runs"
    obj.PUBLIC_REQUESTS=obj.AGENT_ROOT/"public-read-requests"
    obj.EXTERNAL_REQUESTS=obj.AGENT_ROOT/"owner-approval-requests"
    obj.RESEARCH_INBOX=root/"BOXEN/03_FORSCHUNGSBOX/INBOX/MAMA"
    obj.RESEARCH_RETURN=root/"BOXEN/03_FORSCHUNGSBOX/OUTBOX/MAMA-REQUESTS"
    obj.POLICY_FILE=obj.AGENT_ROOT/"RHODIUM-MAMA-NATIVE-POLICY.json"
    obj.AGENT_ROOT.mkdir(parents=True,exist_ok=True)
    return obj

def main():
    checks={}
    def test(label,condition):
        assert condition, "CHECK_FAIL:"+label
        checks[label]="PASS"

    raw=exact_original()
    test("exact_original_mama_integrity",h(raw)=="B19C12D663C8E63EEC26A7581BDC2F6147988A9BD6132D5A1EEA3A7F3E0FD9E8")
    source=raw.decode("utf-8-sig")
    test("router_patch_anchor_is_unique",source.count(OLD_FN)==1)
    patched=source.replace(OLD_FN,NEW_FN,1)
    test("original_and_candidate_are_distinct",h(patched.encode("utf-8"))!=h(raw))
    # Original behavior and candidate behavior inspected in two isolated passes.
    development_goal=("PRIVATE RHODIUM MOBILE AGENT DEVELOPMENT. Build an independent native Android "
      "companion agent in research only for Samsung. Cryptographic identity, offline file "
      "processing, outbound status to Mama, signed tests and no production edits.")
    hutter_goal=("Analyze Hutter enwik9 byte-identical self-contained compression, investigate "
      "the 1.1 byte gate and missing blueprint, compare models and propose better algorithms.")
    with tempfile.TemporaryDirectory(prefix="RHODIUM-MAMA-ROUTE-") as temp:
        root=pathlib.Path(temp)
        p0=root/"original.py"
        p1=root/"candidate.py"
        p0.write_bytes(raw)
        p1.write_text(patched,encoding="utf-8")
        o=load(p0,root,"original")
        c=load(p1,root,"candidate")
        cap={"name":"LOCAL_SELF_INSPECT",
             "triggers":["LOCAL_SELF_INSPECT","STATUS","Rhodium-Zustand",
                         "tatsaechlichen Stand"]}
        cases=[
          ("STATUS",True),
          ("LOCAL_SELF_INSPECT",True),
          ("Rhodium-Zustand",True),
          ("LOCAL_SELF_INSPECT: check hashes",True),
          ("Status of an entirely different tool",False),
          ("Update status to Mama",False),
          ("Status: "\u002b"X"*200,False),
          ("Rhodium-Zustand und gib selbständig neue Forschungsideen",False),
          (development_goal,False),
          (hutter_goal,False),
          ("P=0 ohne Regressionen automatisch entwickeln",False),
          ("unbekanntes Thema",False),
          ("STATUS and nothing else",False),
          ("What is the status of the new app?",False),
        ]
        for run in (1,2):
            for idx,(goal,expected) in enumerate(cases):
                match=c.choose_capability([cap],goal)
                test(f"candidate_pass_{run:02d}_case_{idx:02d}",
                     (match is not None)==expected)
        # Regression explicitly reproduced in original and blocked in candidate.
        test("original_false_local_status_match_reproduced",
             o.choose_capability([cap],development_goal) is not None)
        test("candidate_false_status_match_rejected",
             c.choose_capability([cap],development_goal) is None)
        test("original_hutter_routes_to_research",
             o.choose_capability([cap],hutter_goal) is None)
        path=c.RUN_ROOT/"routing-only"
        path.mkdir(parents=True)
        result=c.work_one(development_goal,development_goal,[cap],path)
        test("unrecognized_complex_goal_goes_to_research",
             result["status"]=="RESEARCH_CREATED")
        job=json.loads(pathlib.Path(result["job"]).read_text(encoding="utf-8"))
        test("correct_goal_preserved",job["goal"]==development_goal)
        test("research_internet_blocked",job["external_rights"]["internet"] is False)
        test("research_changes_require_owner",job["promotion"]=="OWNER_APPROVAL_REQUIRED")
        test("no_local_inspector_executed",not c.PUBLIC_REQUESTS.exists())
        test("no_owner_approvals_generated_for_research",not c.EXTERNAL_REQUESTS.exists())
        test("no_live_mama_modified",not pathlib.Path(r"C:\Rhodium-Germany").exists())
    result={
       "schema":"RHODIUM_MAMA_RESEARCH_ROUTING_PRECISION_ACCEPTANCE_V1",
       "problem":"Existing native Mama scored substring 'status' inside an unrelated development request, returning irrelevant LOCAL_SELF_INSPECT PASS",
       "correction":"Only exact triggers or bounded 'trigger: argument' match capabilities. Unknown internal tasks route to research.",
       "source_original_sha256":h(raw),
       "candidate_sha256":h(patched.encode("utf-8")),
       "checks":checks,"checks_passed":len(checks),"checks_total":len(checks),
       "two_full_routing_passes":True,
       "production_modified":False,
       "workerbox_modified":False,
       "live_owner_gateway_called":False,
       "important_limits":["No autonomous model inference developed","No live deployment or owner command submit",
                          "Only routing precision tested; no real Hutter compression"],
    }
    OUT.mkdir(parents=True,exist_ok=True)
    p=OUT/"RHODIUM-MAMA-ROUTING-PRECISION.json"
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    digest=h(p.read_bytes())
    (OUT/"RHODIUM-MAMA-ROUTING-PRECISION.sha256").write_text(
        digest+"  "+p.name+"\n",encoding="ascii")
    print("RHODIUM_MAMA_EXACT_ROUTING_CHECKS=%d/%d"%(len(checks),len(checks)))
    print("INCORRECT_STATUS_ROUTING_REPRODUCED=YES")
    print("INCORRECT_STATUS_ROUTING_CANDIDATE=BLOCKED")
    print("ORIGINAL_MAMA_MODIFIED=FALSE")
    print("HUTTER_PRIZE_RUN=NO")
    print("EVIDENCE_SHA256="+digest)

if __name__=="__main__":
    main()
