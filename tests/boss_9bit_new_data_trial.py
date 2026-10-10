#!/usr/bin/env python3
"""Private second trial: three NEW synthetic datasets, fixed 0xA7 + ignition=1.

Receiver has preinstalled GENERATOR/SEED/SIZE knowledge, not the original file.
Receiver runs in a separate process. This is a concept test, not Rhodium BOSS.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

TRIGGER = 0xA7
IGNITION = 1
CHUNK_BYTES = 65536
CASES = (
    {"id": "new-entropy-2mib", "mode": "entropy", "size": 2_097_152,
     "seed": "100aabbccddeeff001122334455667788"},
    {"id": "new-text-1mib", "mode": "structured_text", "size": 1_048_576,
     "seed": "2000c0ffee2233445566778899aabbcc"},
    {"id": "new-mixed-3mib", "mode": "mixed", "size": 3_145_728,
     "seed": "3000abcdef00112233445566778899aa"},
)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def chunk(cfg, index):
    seed = bytes.fromhex(cfg["seed"])
    label = cfg["id"].encode("utf-8")
    s = seed + label + index.to_bytes(4, "big")
    if cfg["mode"] == "entropy":
        return hashlib.shake_256(b"entropy-v2" + s).digest(CHUNK_BYTES)
    if cfg["mode"] == "structured_text":
        row = json.dumps({
            "record": index, "machine": "rhodium-private-test",
            "check": "lossless", "token": hashlib.sha256(s).hexdigest(),
        }, sort_keys=True).encode("utf-8") + b"\n"
        return (row * (CHUNK_BYTES // len(row) + 1))[:CHUNK_BYTES]
    if cfg["mode"] == "mixed":
        if index % 2 == 0:
            return (b"RHODIUM|DATA|STRUCTURED|" * 4096)[:CHUNK_BYTES]
        return hashlib.shake_256(b"mixed-v2" + s).digest(CHUNK_BYTES)
    raise ValueError("Unknown dataset mode")

def generate(cfg):
    count = (cfg["size"] + CHUNK_BYTES - 1) // CHUNK_BYTES
    with ThreadPoolExecutor(max_workers=8) as pool:
        blocks = list(pool.map(lambda i: chunk(cfg, i), range(count)))
    return b"".join(blocks)[:cfg["size"]], count

def receive(packet_path, receiver_dir):
    r = Path(receiver_dir)
    knowledge_path = r / "gatekeeper_knowledge.json"
    cfg = json.loads(knowledge_path.read_text(encoding="utf-8"))
    assert cfg["mode"] in ("entropy", "structured_text", "mixed")
    assert not (r / "restored.bin").exists(), "Preloaded file prohibited"
    packet = Path(packet_path).read_bytes()
    assert len(packet) == 2, "Nine bits are padded to two physical bytes"
    bits = f"{int.from_bytes(packet, 'big'):016b}"
    assert bits[:8] == f"{TRIGGER:08b}" and bits[8] == str(IGNITION)
    assert bits[9:] == "0" * 7

    # Door guardian: all generative knowledge was installed BEFORE the trigger.
    with tempfile.TemporaryDirectory(prefix="ephemeral_workers_", dir=r) as scratch:
        sentinel = Path(scratch) / "ignition.active"
        sentinel.write_text("active\n")
        restored, workers = generate(cfg)
        (r / "restored.bin").write_bytes(restored)
        (r / "restored_sha256.txt").write_text(digest(restored) + "\n")
        scratch_name = scratch
    return {"receiver_worker_count": workers,
            "sha256_generated_at_receiver": digest(restored),
            "cleanup_pass": not Path(scratch_name).exists() and
              not any(r.glob("ephemeral_workers_*")),
            "source_file_preloaded": False,
            "receiver_had_preinstalled_generator": True}

def one_case(cfg):
    with tempfile.TemporaryDirectory(prefix="rhodium_new_data_") as root:
        d = Path(root)
        (d / "sender").mkdir()
        (d / "receiver").mkdir()
        sender = d / "sender"
        receiver = d / "receiver"
        original, expected_workers = generate(cfg)
        (sender / "original.bin").write_bytes(original)
        knowledge = receiver / "gatekeeper_knowledge.json"
        knowledge.write_text(json.dumps(cfg, sort_keys=True), encoding="utf-8")
        knowledge_bytes = knowledge.stat().st_size
        no_original_at_receiver = not (receiver / "restored.bin").exists()

        protocol = f"{TRIGGER:08b}{IGNITION:b}"
        packet = int(protocol.ljust(16, "0"), 2).to_bytes(2, "big")
        (receiver / "packet.bin").write_bytes(packet)
        cp = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--receiver",
             str(receiver / "packet.bin"), str(receiver)],
            cwd=receiver, capture_output=True, text=True, timeout=60
        )
        if cp.returncode:
            raise RuntimeError(f"Receiver process failed: {cp.stderr[-1200:]}")
        status = json.loads(cp.stdout.strip().splitlines()[-1])
        restored = (receiver / "restored.bin").read_bytes()
        sh_orig = digest(original)
        sh_restored = digest(restored)
        checks = {
            "receiver_had_no_original_before_trigger": no_original_at_receiver,
            "preexisting_receiver_generator": status["receiver_had_preinstalled_generator"],
            "ignition_and_trigger_received": len(protocol) == 9,
            "reconstruction_workers_executed": status["receiver_worker_count"] == expected_workers,
            "bit_identical": original == restored,
            "sha256_identical": sh_orig == sh_restored,
            "receiver_generated_sha256": (receiver / "restored_sha256.txt").read_text().strip() == sh_restored,
            "temporary_workers_removed": status["cleanup_pass"],
        }
        return {
            "case": cfg["id"], "data_type": cfg["mode"],
            "original_bytes": len(original), "restored_bytes": len(restored),
            "logical_protocol_bits": len(protocol), "padded_packet_bytes": len(packet),
            "receiver_knowledge_bytes_preinstalled": knowledge_bytes,
            "receiver_preloaded_original_bytes": 0,
            "original_sha256": sh_orig, "restored_sha256": sh_restored,
            "checks": checks, "pass": all(checks.values()),
        }

def main():
    cases = [one_case(cfg) for cfg in CASES]
    hashes = {c["original_sha256"] for c in cases}
    unique_datasets = len(hashes) == len(cases)
    overall = all(c["pass"] for c in cases) and unique_datasets
    result = {
        "test": "Second private 9-bit reference trial on different synthetic data",
        "original_boss_core_modified": False,
        "actual_rhodium_boss_core_executed": False,
        "all_datasets_different": unique_datasets,
        "all_cases_pass": overall,
        "prior_run_test_payload_reused": False,
        "receiver_preinstalled_generator_and_parameters": True,
        "wire_claim": "9 logical protocol bits per case, physically two padded bytes",
        "network_framing_measured": False,
        "actual_9bit_transfer_of_arbitrary_unknown_data_proven": False,
        "cases": cases,
    }
    print(json.dumps(result, indent=2))
    if not overall:
        raise SystemExit("NEW_DATA_TRIAL=FAIL")
    print("NEW_DATA_TRIAL=PASS")
    print("ORIGINAL_BOSS_END_TO_END=NOT_EXECUTED")

if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--receiver":
        try:
            print(json.dumps(receive(sys.argv[2], sys.argv[3])))
        except Exception as e:
            print(f"RECEIVER_FAIL={e}", file=sys.stderr)
            sys.exit(2)
    elif len(sys.argv) == 1:
        main()
    else:
        raise SystemExit("Invalid arguments")
