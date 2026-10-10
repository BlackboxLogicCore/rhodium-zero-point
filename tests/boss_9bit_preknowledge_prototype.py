#!/usr/bin/env python3
"""Private, reproducible 9-bit BOSS-concept trial with preinstalled gatekeeper knowledge.

Proof scope: a known generator installed at the receiver can be triggered by
one byte + one ignition bit to reconstruct a source it did NOT preload.
Not a claim that the actual Rhodium BOSS core is executed or that arbitrary
new data can be represented in 9 bits.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DOMAIN = b"RHODIUM-NINE-BIT-GATEKEEPER-PROTOTYPE-20261010"
TOTAL_BYTES = 1_048_576
CHUNK_BYTES = 65_536
TRIGGER_BYTE = 0xA7
IGNITION_BIT = 1


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def generate_chunk(index, trigger):
    """Pre-agreed knowledge: receiver derives chunks, not from a preloaded file."""
    seed = DOMAIN + bytes([trigger]) + index.to_bytes(4, "big")
    return hashlib.shake_256(seed).digest(CHUNK_BYTES)


def receive(packet_path, receiver_dir):
    """Simulates receiver process with only preinstalled program knowledge."""
    receiver_dir = Path(receiver_dir)
    knowledge = json.loads((receiver_dir / "gatekeeper_knowledge.json").read_text())
    assert knowledge == {"knowledge_id": "SHAKE256-GATEKEEPER-V1",
                         "size_bytes": TOTAL_BYTES, "chunk_bytes": CHUNK_BYTES}
    assert not (receiver_dir / "restored.bin").exists(), "Receiver must not preload the file"

    packet = Path(packet_path).read_bytes()
    if len(packet) != 2:
        raise ValueError("Expected exactly two physical bytes (9 protocol bits plus 7 padding bits)")
    packet_bits = f"{int.from_bytes(packet, 'big'):016b}"
    trigger = int(packet_bits[:8], 2)
    ignition = int(packet_bits[8], 2)
    if any(bit != "0" for bit in packet_bits[9:]):
        raise ValueError("Nonzero padding rejected")
    if trigger != TRIGGER_BYTE or ignition != IGNITION_BIT:
        raise ValueError("Door guardian rejected unauthorized trigger or ignition")

    # The gatekeeper KNOWLEDGE already exists on receiver side, and is reused.
    # The trigger activates a temporary worker chain, no source file is provided.
    worker_count = (TOTAL_BYTES + CHUNK_BYTES - 1) // CHUNK_BYTES
    with tempfile.TemporaryDirectory(prefix="gatekeeper_ephemeral_", dir=receiver_dir) as scratch:
        scratch_path = Path(scratch)
        (scratch_path / "door_guardian.active").write_text("ignited\n")
        with ThreadPoolExecutor(max_workers=8, thread_name_prefix="RhodiumTrialWorker") as pool:
            chunks = list(pool.map(lambda i: generate_chunk(i, trigger), range(worker_count)))
        restored = b"".join(chunks)[:TOTAL_BYTES]
        (receiver_dir / "restored.bin").write_bytes(restored)
        (receiver_dir / "fingerprint_sha256.txt").write_text(sha256(restored) + "\n")
        scratch_parent = scratch_path
    # Scratch marker, workers and ignition artifacts must have disappeared.
    cleanup = (not scratch_parent.exists()
               and not any(receiver_dir.glob("gatekeeper_ephemeral_*")))
    return {
        "door_guardian_knowledge_already_installed": True,
        "receiver_original_file_preloaded": False,
        "door_guardian_activated_by_trigger": True,
        "chain_reaction_workers": worker_count,
        "sha256_fingerprint_generated_at_receiver": sha256(restored),
        "temporary_workers_and_ignition_removed": cleanup,
        "retained_file_bytes": len(restored),
        "actual_rhodium_boss_core_executed": False,
    }


def trial():
    knowledge = {"knowledge_id": "SHAKE256-GATEKEEPER-V1",
                 "size_bytes": TOTAL_BYTES, "chunk_bytes": CHUNK_BYTES}
    original = b"".join(
        generate_chunk(i, TRIGGER_BYTE)
        for i in range((TOTAL_BYTES + CHUNK_BYTES - 1) // CHUNK_BYTES)
    )[:TOTAL_BYTES]
    with tempfile.TemporaryDirectory(prefix="rhodium_9bit_trial_") as tmp:
        root = Path(tmp)
        sender = root / "sender"
        receiver = root / "receiver"
        sender.mkdir()
        receiver.mkdir()
        (sender / "original.bin").write_bytes(original)
        (receiver / "gatekeeper_knowledge.json").write_text(json.dumps(knowledge))
        knowledge_bytes = (receiver / "gatekeeper_knowledge.json").stat().st_size

        bits = f"{TRIGGER_BYTE:08b}{IGNITION_BIT:b}"
        assert len(bits) == 9
        transport = int(bits.ljust(16, "0"), 2).to_bytes(2, "big")
        (receiver / "wire_packet.bin").write_bytes(transport)
        no_preloaded_original = not (receiver / "restored.bin").exists()
        # Actual independent receiver process: only packet path and receiver directory,
        # never sender path, sender SHA or original file content as an argument.
        cmd = [sys.executable, str(Path(__file__).resolve()),
               "--receive", str(receiver / "wire_packet.bin"), str(receiver)]
        cp = subprocess.run(cmd, cwd=str(receiver), text=True, capture_output=True,
                            timeout=90, check=False)
        if cp.returncode:
            raise RuntimeError(f"Receiver failed (exit={cp.returncode}): {cp.stderr[-1000:]}")
        status = json.loads(cp.stdout.strip().splitlines()[-1])
        restored = (receiver / "restored.bin").read_bytes()
        sender_hash = sha256(original)
        receiver_hash = sha256(restored)

        # P=0 and proof gate: no PASS without actual restored bytes and full cleanup.
        checks = {
            "original_not_preloaded": no_preloaded_original,
            "receiver_had_own_knowledge": status["door_guardian_knowledge_already_installed"],
            "gatekeeper_triggered": status["door_guardian_activated_by_trigger"],
            "chain_reaction_started": status["chain_reaction_workers"] == 16,
            "restored_byte_identical": restored == original,
            "sha256_equal": sender_hash == receiver_hash,
            "receiver_fingerprint_matches": (
                (receiver / "fingerprint_sha256.txt").read_text().strip() == receiver_hash
            ),
            "ephemeral_cleanup": status["temporary_workers_and_ignition_removed"],
            "protocol_bits_exactly_9": len(bits) == 9,
        }
        result = {
            "test_name": "Rhodium 9-bit preknowledge gatekeeper concept prototype",
            "classification": "PROTOTYPE_NOT_REAL_RHODIUM_BOSS",
            "receiver_source_file_preloaded": False,
            "receiver_preinstalled_knowledge_bytes": knowledge_bytes,
            "receiver_preinstalled_algorithm": "SHAKE256-GATEKEEPER-V1 (script available before signal)",
            "preprovisioned_knowledge_not_counted_as_wire": True,
            "original_bytes": len(original),
            "restored_bytes": len(restored),
            "protocol_signal_bits": len(bits),
            "physical_packet_bytes": len(transport),
            "network_overhead_measured": False,
            "original_sha256": sender_hash,
            "restored_sha256": receiver_hash,
            "checks": checks,
            "all_prototype_checks_pass": all(checks.values()),
            "actual_rhodium_boss_core_executed": False,
            "actual_boss_9bit_end_to_end_proven": False,
            "scope_limit": "No proof of 9-bit encoding for an arbitrary previously unknown file; receiver had preinstalled generative knowledge."
        }
        print(json.dumps(result, indent=2))
        if not all(checks.values()):
            sys.exit(1)
        print("GATEKEEPER_PREKNOWLEDGE_PROTOTYPE=PASS")
        print("REAL_RHODIUM_BOSS=NOT_EXECUTED")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--receive":
        try:
            print(json.dumps(receive(sys.argv[2], sys.argv[3])))
        except Exception as exc:
            print(f"RECEIVER_FAIL={type(exc).__name__}: {exc}", file=sys.stderr)
            sys.exit(2)
    elif len(sys.argv) == 1:
        trial()
    else:
        print("Invalid invocation", file=sys.stderr)
        sys.exit(2)
