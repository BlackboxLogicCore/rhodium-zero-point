#!/usr/bin/env python3
"""Generate a research-only Mama candidate with bounded self-creation of a known,
SHA256-verified internal executor when a small P0 task encounters a missing module.
Original Mama byte-for-byte snapshot remains untouched. No third-party model.
"""
import base64
import hashlib
import json
import pathlib

HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[1]
ASSETS=REPO/"research/mama-android-offline/app/src/main/assets"


def build(path):
    idx=json.loads((ASSETS/"source-inventory.json").read_text(encoding="utf-8-sig"))
    row=next(x for x in idx["files"] if x["path"]=="original/rhodium_mama_native_agent.py")
    original=base64.b64decode((ASSETS/row["asset"]).read_text(encoding="ascii").strip(),validate=True)
    h=hashlib.sha256(original).hexdigest().upper()
    assert h==row["sha256"]
    code=original.decode("utf-8-sig")
    insertion=StringSource
    marker="def main():"
    assert code.count(marker)==1
    code=code.replace(marker,insertion+"\n\n"+marker,1)
    old="""        try:
            proc = subprocess.run(
                [sys.executable, str(executor), "--run-id", run_id],"""
    new="""        try:
            # Candidate feature: reconstruct only a known internal research
            # worker from pre-verified owner-local templates, never production.
            if "P0-MIKROFORSCHUNG" in goal.upper():
                ensure_small_p0_worker_from_verified_templates()
            proc = subprocess.run(
                [sys.executable, str(executor), "--run-id", run_id],"""
    assert code.count(old)==1, "BOOTSTRAP_ANCHOR_NOT_UNIQUE"
    code=code.replace(old,new,1)
    output=pathlib.Path(path)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(code,encoding="utf-8")
    return {"exact_original_sha256":h,"research_candidate_sha256":hashlib.sha256(output.read_bytes()).hexdigest().upper()}


StringSource = '''
def ensure_small_p0_worker_from_verified_templates():
    """
    Fail-closed local self-reconstitution of *preverified code only*.
    Not an unrestricted self-writing AI; no installation on Windows Mama
    unless explicit Owner-Agent promotion after research acceptance.
    """
    templates = AGENT_ROOT / "_internal_signed_templates"
    manifest_path = templates / "TEMPLATE-INVENTORY.json"
    if not inside_rhodium(manifest_path):
        raise RuntimeError("P0_TEMPLATE_OUTSIDE_RHODIUM")
    if not manifest_path.is_file():
        raise RuntimeError("P0_MISSING_INTERNAL_RESEARCH_TEMPLATE")
    inventory = json.loads(manifest_path.read_text(encoding="utf-8"))
    allowed = [
        "HEBEL-REGISTER-V1.json",
        "mama_p0_microresearch.py",
        "rhodium_research_executor.py"
    ]
    if inventory.get("schema") != "RHODIUM_MAMA_INTERNAL_VERIFIED_TEMPLATES_V1":
        raise RuntimeError("P0_TEMPLATE_SCHEMA_NOT_ALLOWED")
    if sorted(inventory.get("files", {}).keys()) != sorted(allowed):
        raise RuntimeError("P0_TEMPLATE_FILESET_MISMATCH")
    destination = ROOT / "BOXEN" / "03_FORSCHUNGSBOX" / "RUNTIME" / "RHODIUM-NATIVE-RESEARCH-EXECUTOR"
    if not inside_rhodium(destination):
        raise RuntimeError("P0_RESEARCH_DESTINATION_OUTSIDE_RHODIUM")
    # Complete verification before creating any output file.
    payloads = {}
    for name in allowed:
        p = templates / name
        if not p.is_file() or not inside_rhodium(p):
            raise RuntimeError("P0_TEMPLATE_MISSING")
        blob = p.read_bytes()
        expected = inventory["files"][name]
        if hashlib.sha256(blob).hexdigest().upper() != expected:
            raise RuntimeError("P0_TEMPLATE_SHA256_MISMATCH")
        payloads[name] = blob
    # Never overwrite a different existing component.
    for name in allowed:
        target = destination / name
        if target.exists() and (not inside_rhodium(target) or
            hashlib.sha256(target.read_bytes()).hexdigest().upper() != inventory["files"][name]):
            raise RuntimeError("P0_EXISTING_EXECUTOR_HASH_MISMATCH")
    destination.mkdir(parents=True, exist_ok=True)
    for name in allowed:
        target = destination / name
        if not target.exists():
            target.write_bytes(payloads[name])
            if hashlib.sha256(target.read_bytes()).hexdigest().upper() != inventory["files"][name]:
                raise RuntimeError("P0_BOOTSTRAP_POST_WRITE_SHA_MISMATCH")
    return destination
'''


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True)
    args=p.parse_args()
    print(json.dumps(build(args.output),ensure_ascii=False))
