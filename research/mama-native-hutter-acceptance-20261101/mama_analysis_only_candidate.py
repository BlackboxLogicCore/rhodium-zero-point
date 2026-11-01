#!/usr/bin/env python3
# Research-only *patch builder*. It keeps the exact Mama original byte-for-byte;
# generates a candidate with an additional --analysis-only entry mode.
# Original continues to be verified independently by SHA-256. Never auto-promote.
import base64
import hashlib
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
ASSETS = REPO / "research/mama-android-offline/app/src/main/assets"
INVENTORY = ASSETS / "source-inventory.json"
EXACT_REL = "original/rhodium_mama_native_agent.py"


def build_candidate(dest):
    index = json.loads(INVENTORY.read_text(encoding="utf-8-sig"))
    entry = next(i for i in index["files"] if i["path"] == EXACT_REL)
    original = base64.b64decode((ASSETS / entry["asset"]).read_text(encoding="ascii").strip(), validate=True)
    sha = hashlib.sha256(original).hexdigest().upper()
    assert sha == entry["sha256"] and len(original) == entry["bytes"]
    source = original.decode("utf-8-sig")

    original_arg = "    parser.add_argument('--expected-goal-sha256')\n"
    revised_arg = original_arg + "    parser.add_argument('--analysis-only', action='store_true')\n"
    original_goal = "    goal_file = pathlib.Path(\n        args.goal_file\n    )\n"
    revised_goal = original_goal + """
    # Fail-closed BEFORE reading any owner-supplied goal path.
    if args.analysis_only and not inside_rhodium(goal_file):
        raise RuntimeError("P0_GOAL_FILE_OUTSIDE_OWNER_ROOT")
"""

    original_insertion = """    policy = json.loads(
        POLICY_FILE.read_text(
            encoding="utf-8-sig"
        )
    )

    run_id = ("""
    candidate_insertion = """    policy = json.loads(
        POLICY_FILE.read_text(
            encoding="utf-8-sig"
        )
    )

    # OWNER RESEARCH CANDIDATE: explicit non-executing analysis-only entry.
    # No research executor, files, external writes, or benchmark processes.
    if args.analysis_only:
        if not inside_rhodium(goal_file):
            raise RuntimeError("P0_GOAL_FILE_OUTSIDE_OWNER_ROOT")
        planned = []
        for item in split_goal(goal):
            action = classify_external(item)
            if action == "OWNER":
                route = "OWNER_APPROVAL_NEEDED_NOT_EXECUTED"
            elif action == "PUBLIC_READ":
                route = "PUBLIC_READ_NOT_FETCHED"
            else:
                route = "RESEARCH_ANALYSIS_PENDING_NO_AI_MODEL"
            planned.append({
                "task": item,
                "class": action,
                "route": route,
                "executed": False,
            })
        report = {
            "version": "RHODIUM_MAMA_NATIVE_ANALYSIS_ONLY_CANDIDATE_V1",
            "owner_goal_sha256": sha256_file(goal_file),
            "source_candidate_sha256": sha256_file(pathlib.Path(__file__)),
            "policy_sha256": sha256_file(POLICY_FILE),
            "status": "ANALYSIS_PLAN_ONLY",
            "tasks": planned,
            "live_independent_research": False,
            "independent_model_answer": "NOT_AVAILABLE",
            "internet_fetches": 0,
            "benchmark_runs": 0,
            "external_actions": 0,
            "promotion": "BLOCKED_PENDING_DOUBLE_PASS_AND_OWNER",
            "explicit_warning": "No LLM or research executor was invoked. This is a planning-only acceptance, not a solution.",
        }
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return

    run_id = ("""

    for a,b in ((original_arg,revised_arg),(original_goal,revised_goal),(original_insertion,candidate_insertion)):
        assert source.count(a)==1, "PATCH_ANCHOR_MISMATCH"
        source=source.replace(a,b,1)

    dst=pathlib.Path(dest)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(source,encoding="utf-8")
    return {"original_sha256":sha, "candidate_sha256":hashlib.sha256(dst.read_bytes()).hexdigest().upper()}


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True)
    args=p.parse_args()
    print(json.dumps(build_candidate(args.output),indent=2))
