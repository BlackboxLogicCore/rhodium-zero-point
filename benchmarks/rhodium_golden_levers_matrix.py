#!/usr/bin/env python3
"""Independent deterministic research matrix. No BOSS source changes.

Measures actual encoded frame bytes; receiver state is explicitly preprovisioned.
Uses Python standard library only. Not a proof of real BOSS 9-bit transport.
"""
import hashlib
import json
import time
import zlib

def sha(b):
    return hashlib.sha256(b).hexdigest()

def uvar(n):
    out = bytearray()
    while n >= 128:
        out.append((n & 127) | 128)
        n >>= 7
    out.append(n)
    return bytes(out + bytes([n]))

def readvar(b, p=0):
    n = 0
    shift = 0
    while True:
        if p >= len(b) or shift > 63:
            raise ValueError("invalid varint")
        c = b[p]
        p += 1
        n |= (c & 127) << shift
        if c < 128:
            return n, p
        shift += 7

def encode(data, state, mode):
    if mode == "raw":
        return b"R" + uvar(len(data)) + data
    if mode == "zlib":
        return b"Z" + uvar(len(data)) + zlib.compress(data, 9)
    if mode == "reference":
        index = next((i for i, x in enumerate(state) if x == data), None)
        if index is None:
            return None
        return b"I" + uvar(index)
    if mode == "delta":
        if not state or len(state[0]) != len(data):
            return None
        base = state[0]
        edits = [(i, x) for i, x in enumerate(data) if x != base[i]]
        return b"D" + uvar(len(data)) + uvar(len(edits)) + b"".join(uvar(i) + bytes([x]) for i, x in edits)
    if mode == "zero":
        if not state or state[0] != data:
            return None
        return b""
    raise ValueError(mode)

def decode(frame, state, zero_enabled=False):
    if not frame:
        if not zero_enabled or not state:
            raise ValueError("zero frame without agreed state")
        return state[0]
    tag = frame[:1]
    if tag in (b"R", b"Z"):
        length, p = readvar(frame, 1)
        data = frame[p:] if tag == b"R" else zlib.decompress(frame[p:])
        if len(data) != length:
            raise ValueError("length mismatch")
        return data
    if tag == b"I":
        i, p = readvar(frame, 1)
        if p != len(frame):
            raise ValueError("trailing bytes")
        return state[i]
    if tag == b"D":
        length, p = readvar(frame, 1)
        count, p = readvar(frame, p)
        if not state or len(state[0]) != length:
            raise ValueError("missing base")
        data = bytearray(state[0])
        previous = -1
        for _ in range(count):
            i, p = readvar(frame, p)
            if i <= previous or i >= length or p >= len(frame):
                raise ValueError("invalid edit")
            data[i] = frame[p]
            p += 1
            previous = i
        if p != len(frame):
            raise ValueError("trailing bytes")
        return bytes(data)
    raise ValueError("unknown frame")

def cases():
    base = bytes((i * 73 + 19) % 256 for i in range(65536))
    edited = bytearray(base)
    for i in range(0, len(base), 8192):
        edited[i] ^= 0x5A
    # Genuine deterministic test fixtures, not claimed to be external/live data.
    return [
        ("cold", base, []),
        ("warm-identical", base, [base]),
        ("warm-delta", bytes(edited), [base]),
        ("cold-repetitive", b"ABCD" * 16384, []),
    ]

def main():
    rows = []
    for name, data, state in cases():
        candidates = []
        for mode in ("raw", "zlib", "reference", "delta", "zero"):
            frame = encode(data, state, mode)
            if frame is None:
                continue
            start = time.perf_counter_ns()
            restored = decode(frame, state, zero_enabled=(mode == "zero"))
            elapsed = time.perf_counter_ns() - start
            ok = restored == data and sha(restored) == sha(data)
            if not ok:
                raise AssertionError(name + "/" + mode)
            candidates.append({
                "mode": mode,
                "frame_bytes": len(frame),
                "frame_bits": len(frame) * 8,
                "receiver_state_bytes": sum(map(len, state)),
                "restore_ns": elapsed,
                "byte_identical": True,
                "sha256_identical": True,
            })
        winner = min(candidates, key=lambda x: (x["frame_bytes"], x["restore_ns"]))
        rows.append({"case": name, "original_bytes": len(data),
                     "original_sha256": sha(data), "winner": winner["mode"],
                     "candidates": candidates})
        print(name, "winner", winner["mode"], "frame_bytes", winner["frame_bytes"])
    report = {"schema": "RHODIUM_GOLDEN_LEVERS_RESEARCH_V1",
              "classification": "SYNTHETIC_REFERENCE_ONLY_NOT_BOSS",
              "wire_scope": "application frame bytes only; no transport/network headers",
              "zero_mode": "requires pre-agreed deterministic receiver state",
              "receiver_state_cost": "reported separately, not counted in frame",
              "all_cases_pass": True, "cases": rows}
    print(json.dumps(report, indent=2))
if __name__ == "__main__":
    main()
