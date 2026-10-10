#!/usr/bin/env python3
import hashlib, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = Path(os.environ.get("BOSS_ORIGINAL", ROOT / "testdata" / "original.bin"))
RESTORED = Path(os.environ.get("BOSS_RESTORED", ROOT / "artifacts" / "boss-9bit" / "restored.bin"))
EVIDENCE = ROOT / "artifacts" / "boss-9bit" / "evidence.json"
EXPECTED_RECEIVER_KEY = Path(os.environ.get("BOSS_EXPECTED_RECEIVER_KEY", ROOT / "testdata" / "receiver_key_expected.bin"))
ACTUAL_RECEIVER_KEY = Path(os.environ.get("BOSS_ACTUAL_RECEIVER_KEY", ROOT / "artifacts" / "boss-9bit" / "receiver_key.bin"))
BOSS_CMD = os.environ.get("BOSS_REAL_CMD")

def sha256(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024), b""): h.update(b)
    return h.hexdigest()

def fail(reason):
    print("BOSS_9BIT_TEST=NOT_EXECUTED")
    print("PASS=NO")
    print("REASON="+reason)
    raise SystemExit(1)

if not BOSS_CMD:
    fail("BOSS_REAL_CMD is not configured")
if not ORIGINAL.is_file():
    fail(f"Original payload missing: {ORIGINAL}")

RESTORED.parent.mkdir(parents=True, exist_ok=True)
if RESTORED.exists(): RESTORED.unlink()
if ACTUAL_RECEIVER_KEY.exists(): ACTUAL_RECEIVER_KEY.unlink()
env=os.environ.copy()
env["BOSS_ORIGINAL"]=str(ORIGINAL)
env["BOSS_RESTORED"]=str(RESTORED)
env["BOSS_TRIGGER_BYTE"]="0xA7"
env["BOSS_IGNITION_BIT"]="1"
env["BOSS_MAX_WIRE_BITS"]="9"
env["BOSS_RECEIVER_KEY_OUTPUT"]=str(ACTUAL_RECEIVER_KEY)

cp=subprocess.run(BOSS_CMD, shell=True, cwd=ROOT, env=env)
if cp.returncode:
    fail(f"BOSS_REAL_CMD exited {cp.returncode}")
if not RESTORED.is_file():
    fail("BOSS command produced no restored payload")

# The external receiver-key requirement is defined by the recipient, never guessed.
# If a reference was supplied, compare the reconstructed key byte for byte
# and derive its required size from that reference (not from a hardcoded 36).
key_reference_specified = "BOSS_EXPECTED_RECEIVER_KEY" in os.environ
if key_reference_specified and not EXPECTED_RECEIVER_KEY.is_file():
    fail(f"Recipient reference key missing: {EXPECTED_RECEIVER_KEY}")
if key_reference_specified and not ACTUAL_RECEIVER_KEY.is_file():
    fail(f"Required recipient key was not reconstructed: {ACTUAL_RECEIVER_KEY}")
expected_key = EXPECTED_RECEIVER_KEY.read_bytes() if key_reference_specified else None
actual_key = ACTUAL_RECEIVER_KEY.read_bytes() if ACTUAL_RECEIVER_KEY.is_file() else None
if key_reference_specified and actual_key != expected_key:
    fail("Recipient key differs in length or bytes from supplied reference")
a=ORIGINAL.read_bytes()
b=RESTORED.read_bytes()
orig_sha=sha256(ORIGINAL); rest_sha=sha256(RESTORED)

# The real BOSS implementation must emit its own measured runtime evidence.
runtime=ROOT/"artifacts"/"boss-9bit"/"runtime.json"
if not runtime.is_file():
    fail("Missing measured runtime.json from real BOSS implementation")
r=json.loads(runtime.read_text(encoding="utf-8"))

e={
 "boss_complete": r.get("boss_complete") is True,
 "restore_key_and_knowledge": r.get("restore_key_and_knowledge") is True,
 "ignition_chain": r.get("ignition_chain") is True,
 "workers_unpack": r.get("workers_unpack") is True,
 "package_restored": True,
 "byte_identical": a==b,
 "sha256_identical": orig_sha==rest_sha,
 "cleanup_complete": r.get("cleanup_complete") is True,
 "receiver_key_length_bytes": len(actual_key) if actual_key is not None else None,
 "receiver_key_expected_length_bytes": len(expected_key) if expected_key is not None else None,
 "receiver_key_reference_provided": key_reference_specified,
 "receiver_key_exactly_identical": (actual_key == expected_key) if key_reference_specified else None,
 "wire_bits": r.get("wire_bits"),
 "trigger_byte": r.get("trigger_byte"),
 "ignition_bit": r.get("ignition_bit"),
 "additional_transmitted_bytes": r.get("additional_transmitted_bytes"),
 "original_size": len(a), "restored_size": len(b),
 "original_sha256": orig_sha, "restored_sha256": rest_sha
}
EVIDENCE.write_text(json.dumps(e,indent=2)+"\n",encoding="utf-8")
print(json.dumps(e,indent=2))
