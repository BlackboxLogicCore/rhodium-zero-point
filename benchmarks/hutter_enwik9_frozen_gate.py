#!/usr/bin/env python3
"""Hutter/enwik9 independent evidence gate; frozen Rhodium 9-bit reference UNCHANGED.

PREPARE mode never claims the actual Hutter Prize has been passed.
EXECUTE mode requires the REAL enwik9 input and an executable compressor/decoder.
There is no substitute generative fixture in Hutter mode.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmarks" / "FROZEN-9BIT-BASELINE-V1.json"
EXPECTED_ENWIK9_BYTES = 1_000_000_000

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def gate_blob():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    baseline = manifest["source_path"]
    cp = subprocess.run(["git", "hash-object", baseline], cwd=ROOT,
                        capture_output=True, text=True, check=True)
    actual = cp.stdout.strip()
    target = manifest["source_git_blob_sha1"]
    if actual != target:
        raise RuntimeError("Frozen reference path/hash changed: BLOCK")
    return baseline, target

def inventory_size(path):
    p = Path(path)
    if not p.exists():
        raise ValueError(f"Missing decoder/receiver knowledge inventory: {p}")
    if p.is_file():
        return p.stat().st_size
    return sum(x.stat().st_size for x in p.rglob("*") if x.is_file())

def load_codec(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for name in ("compress", "decompress"):
        if not isinstance(data.get(name), list) or not data[name] or not all(
            isinstance(arg, str) and arg for arg in data[name]
        ):
            raise ValueError(f"codec config must contain argument-vector {name}")
    if not isinstance(data.get("preinstalled_receiver_paths"), list):
        raise ValueError("codec config must inventory preinstalled_receiver_paths")
    return data

def call(args, mapping, cwd):
    argv = [part.format_map(mapping) for part in args]
    start = time.perf_counter()
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=3600)
    elapsed_s = time.perf_counter() - start
    return {"return_code": proc.returncode, "seconds": round(elapsed_s, 3),
            "stdout_tail": proc.stdout[-500:], "stderr_tail": proc.stderr[-500:]}

def execute(data_path, codec_path):
    baseline, blob = gate_blob()
    original = Path(data_path).resolve()
    if not original.is_file():
        raise ValueError("Hutter source file is missing")
    if original.stat().st_size != EXPECTED_ENWIK9_BYTES:
        raise ValueError(f"Not enwik9 size: got {original.stat().st_size}, expected {EXPECTED_ENWIK9_BYTES}")
    config = load_codec(codec_path)
    # Inventory code / preinstalled information, never silently exclude it.
    inventory = []
    for item in config["preinstalled_receiver_paths"]:
        p = Path(item).resolve()
        inventory.append({"path": str(p), "bytes": inventory_size(p)})
    codec_path_resolved = Path(codec_path).resolve()
    inventory.append({"path": str(codec_path_resolved), "bytes": codec_path_resolved.stat().st_size})
    with tempfile.TemporaryDirectory(prefix="rhodium_hutter_cold_") as td:
        root = Path(td)
        encoder_dir = root / "sender"
        receiver_dir = root / "receiver"
        encoder_dir.mkdir()
        receiver_dir.mkdir()
        encoded = encoder_dir / "transmitted_package.bin"
        reconstructed = receiver_dir / "restored_enwik9"
        mapping = {"input": str(original), "package": str(encoded),
                   "output": str(reconstructed), "receiver_dir": str(receiver_dir)}
        encode = call(config["compress"], mapping, encoder_dir)
        if encode["return_code"] != 0 or not encoded.is_file():
            raise RuntimeError("Encoder failed or did not create the declared transmitted file")
        package_bytes = encoded.stat().st_size
        # A real cold decoder is a separate invocation. It is given the
        # transmitted artifact, and declared pre-existing program/knowledge.
        # It is NOT given the source path as an argument.
        decoder_mapping = {k: v for k, v in mapping.items() if k != "input"}
        decode = call(config["decompress"], decoder_mapping, receiver_dir)
        if decode["return_code"] != 0 or not reconstructed.is_file():
            raise RuntimeError("Decoder failed or did not produce original file")
        restored_bytes = reconstructed.stat().st_size
        source_sha = sha256_file(original)
        restore_sha = sha256_file(reconstructed)
        byte_identical = (
            restored_bytes == EXPECTED_ENWIK9_BYTES and source_sha == restore_sha
        )
        # A two-byte packet is at least 16 bits physically when the 9-bit
        # logical signal is placed into the documented byte-aligned transport.
        nine_bit_physical_limit = package_bytes <= 2
        declared_preknowledge = sum(x["bytes"] for x in inventory)
        score_bytes = package_bytes + declared_preknowledge
        report = {
            "test_type": "GENUINE_ENWIK9_CODEC_ROUNDTRIP_NOT_OFFICIAL_HUTTER_SUBMISSION",
            "baseline_path": baseline,
            "baseline_git_blob_sha1": blob,
            "source_bytes": original.stat().st_size,
            "restored_bytes": restored_bytes,
            "source_sha256": source_sha,
            "restored_sha256": restore_sha,
            "byte_identical": byte_identical,
            "encoded_file_bytes": package_bytes,
            "nine_logical_bits_only_proven": False,
            "two_byte_transport_limit_met": nine_bit_physical_limit,
            "declared_receiver_inventory": inventory,
            "declared_receiver_inventory_bytes": declared_preknowledge,
            "raw_sum_transmitted_and_inventory_bytes": score_bytes,
            "official_hutter_score": None,
            "encode": encode,
            "decode": decode,
            "real_enwik9_roundtrip_pass": byte_identical,
            "nine_bit_physical_limit_pass": nine_bit_physical_limit,
            "overall_target_pass": byte_identical and nine_bit_physical_limit,
            "limitations": [
                "This is an independent engineering gate, not the official Hutter Prize evaluation.",
                "Preinstalled receiver knowledge must be audited and counted under official rules.",
                "No claim that 9 bits convey arbitrary unseen 1GB data without other information.",
            ],
        }
        print(json.dumps(report, indent=2), flush=True)
        print("ENWIK9_ROUNDTRIP=" + ("PASS" if byte_identical else "FAIL"))
        print("TWO_BYTE_TRANSMISSION=" + ("PASS" if nine_bit_physical_limit else "FAIL"))
        if not report["overall_target_pass"]:
            raise SystemExit(1)

def preflight(input_arg, config_arg):
    baseline, blob = gate_blob()
    source = Path(input_arg).expanduser() if input_arg else None
    codec = Path(config_arg).expanduser() if config_arg else None
    source_ready = source is not None and source.is_file() and source.stat().st_size == EXPECTED_ENWIK9_BYTES
    codec_ready = codec is not None and codec.is_file()
    readiness = {
        "mode": "HUTTER_READINESS_ONLY_NOT_A_COMPRESSION_TEST",
        "fixed_reference_code_unchanged": True,
        "fixed_reference_path": baseline,
        "git_blob_sha1": blob,
        "enwik9_size_required_bytes": EXPECTED_ENWIK9_BYTES,
        "enwik9_available_in_runner": bool(source_ready),
        "independent_real_encoder_decoder_config_available": bool(codec_ready),
        "test_status": "READY" if source_ready and codec_ready else "NOT_EXECUTED",
        "actual_prize_result": "NOT_TESTED",
        "note": "Only the real enwik9 file and the real BOSS encoder/decoder are valid inputs; synthetic files or generated knowledge cannot replace them."
    }
    print(json.dumps(readiness, indent=2))
    print("FROZEN_9BIT_PATH=PASS")
    print("HUTTER_ENWIK9_TEST=" + readiness["test_status"])

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("preflight", "execute"), default="preflight")
    p.add_argument("--input", default=os.environ.get("RHODIUM_HUTTER_ENWIK9_PATH", ""))
    p.add_argument("--codec", default=os.environ.get("RHODIUM_HUTTER_CODEC_CONFIG", ""))
    opts = p.parse_args()
    if opts.mode == "preflight":
        preflight(opts.input, opts.codec)
    else:
        execute(opts.input, opts.codec)
