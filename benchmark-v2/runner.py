#!/usr/bin/env python3
"""GitHub runner self-test only; NOT a Rhodium engine benchmark."""
import hashlib, json, os, platform, sys, time
from pathlib import Path

def data_chunks(size, chunk_size=65536):
    # Deterministic synthetic data, no external dependency or persistent payload.
    remaining = size
    counter = 0
    while remaining:
        n = min(chunk_size, remaining)
        block = bytearray()
        while len(block) < n:
            block.extend(hashlib.sha256(counter.to_bytes(8, "little")).digest())
            counter += 1
        yield bytes(block[:n])
        remaining -= n

def run_case(size):
    start = time.perf_counter_ns()
    original = hashlib.sha256()
    restored = hashlib.sha256()
    byte_equal = True
    count = 0
    for chunk in data_chunks(size):
        original.update(chunk)
        # Identity path is deliberately only a runner control, not Rhodium restoration.
        output = bytes(chunk)
        restored.update(output)
        byte_equal &= chunk == output
        count += len(output)
    return {"bytes": size, "processed_bytes": count,
            "input_sha256": original.hexdigest(),
            "output_sha256": restored.hexdigest(),
            "byte_equal": byte_equal,
            "duration_ms": round((time.perf_counter_ns() - start) / 1e6, 3),
            "status": "PASS" if byte_equal and original.digest() == restored.digest() and count == size else "FAIL"}

def main():
    sizes = [1048576, 10485760]
    if os.environ.get("RHODIUM_INCLUDE_100M") == "1":
        sizes.append(104857600)
    cases = []
    for size in sizes:
        for attempt in (1, 2):
            cases.append({"run": attempt, **run_case(size)})
    report = {"schema": "RHODIUM-GITHUB-INFRA-CONTROL-V1",
              "scope": "synthetic identity streaming only; no Rhodium engine tested",
              "utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
              "python": sys.version.split()[0], "platform": platform.platform(),
              "cases": cases}
    out = Path("benchmark-v2/results")
    out.mkdir(parents=True, exist_ok=True)
    path = out / "infrastructure-control.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"scope": report["scope"], "cases": [{"bytes": x["bytes"], "run": x["run"], "status": x["status"]} for x in cases]}))
    if any(x["status"] != "PASS" for x in cases):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
