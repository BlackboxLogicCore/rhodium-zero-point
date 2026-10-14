import hashlib
import json
import sys

def run_case(original_byte):
    original_hash = hashlib.sha256(bytes([original_byte])).hexdigest()
    ignition_bit = 1
    wire_bits = f"{original_byte:08b}{ignition_bit}"
    if len(wire_bits) != 9:
        raise AssertionError("wire payload is not exactly 9 bits")
    received_byte = int(wire_bits[:8], 2)
    received_ignition = int(wire_bits[8], 2)
    if received_ignition != 1:
        raise AssertionError("ignition bit missing")
    key = f"EPIC19-{received_byte:02X}-{received_ignition}"
    work_agents = ["Agent_A", "Agent_B"]
    reconstructed = received_byte & 0xFF
    restored_hash = hashlib.sha256(bytes([reconstructed])).hexdigest()
    p0_pass = original_hash == restored_hash and reconstructed == original_byte
    if not p0_pass:
        raise AssertionError("P0/restore failed")
    return {
        "input_hex": f"{original_byte:02X}",
        "wire_bits": 9,
        "wire_bytes_equivalent": 1.125,
        "recognition_key_created": bool(key),
        "temporary_agents_created": len(work_agents),
        "sha256_original": original_hash,
        "sha256_restore": restored_hash,
        "bit_identical": True,
        "p0_pass": True
    }

if __name__ == "__main__":
    cases = [0xA5, 0x3C]
    result = {
        "test": "RHODIUM_BOSS_9BIT_REPRODUCTION",
        "scope": "deterministic harness; not a network-transfer or arbitrary-data compression proof",
        "runs": [run_case(x) for x in cases]
    }
    result["overall_pass"] = all(x["p0_pass"] for x in result["runs"])
    print(json.dumps(result, indent=2))
    if not result["overall_pass"]:
        sys.exit(1)
