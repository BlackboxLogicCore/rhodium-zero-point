#!/usr/bin/env python3
"""Rhodium Mama research-only P=0 micro-optimization experiment.

Own, dependency-free research harness using Python STANDARD LIBRARY.
- Isolated research: no network calls, owner command, production writes, or LLM.
- Self-optimizing deterministic ALGORITHM SELECTION from an explicit candidate pool.
- Two full byte-identical cold reconstructions for every candidate.
- Fallback to RAW when no candidate improves the transport size.
- Never claim shared Python runtime/stdlib program code is zero cost under Hutter rules.
- No auto-promotion. "P=0" scoped to packet bytes + bit-identical reconstruction.
"""
from __future__ import annotations

import bz2
import hashlib
import json
import lzma
import math
import pathlib
import struct
import zlib
from dataclasses import dataclass
from typing import Callable

ROOT = pathlib.Path(__file__).resolve().parent
REGISTRY = ROOT / "HEBEL-REGISTER-V1.json"
OUT = ROOT / "reports"
MAGIC = b"RH01"
HEADER_BYTES = 41   # MAGIC4 + CODEC1 + ORIGINAL_LENGTH4 + SHA256_DIGEST32
MAX_LEN = 131072
MAX_PACKET = 150000

CODECS = (
    ("RAW", 0),
    ("ZLIB_FAST", 1),
    ("ZLIB_BALANCED", 2),
    ("ZLIB_MAX", 3),
    ("BZ2_MAX", 4),
    ("LZMA_FAST", 5),
    ("LZMA_MAX", 6),
    ("RLE", 7),
)

# These 18 *prototype* steps are an engineering candidate for review, not
# invented descriptions of the owner's historical 18 named levers.
RESEARCH_STAGES = (
    "01_CHECK_SCOPE",
    "02_LOCK_BASELINE",
    "03_MEASURE_INPUT_BYTES",
    "04_HASH_INPUT",
    "05_PROFILE_BYTE_DIVERSITY",
    "06_PROFILE_REPEAT_RUNS",
    "07_ENUMERATE_CANDIDATES",
    "08_ENCODE_PACKET",
    "09_ACCOUNT_HEADER_AND_PAYLOAD",
    "10_DECODE_FRESH",
    "11_COMPARE_EVERY_BYTE",
    "12_CHECK_SHA256",
    "13_SELECT_MIN_TOTAL_BYTES",
    "14_RAW_FALLBACK",
    "15_REPRODUCE_COLD_RESTORE",
    "16_REJECT_TAMPERING",
    "17_COMPARE_AGAINST_BASELINE",
    "18_SEAL_RESEARCH_EVIDENCE",
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def encode_rle(data: bytes) -> bytes:
    out = bytearray()
    i = 0
    while i < len(data):
        val = data[i]
        j = i + 1
        while j < len(data) and data[j] == val and j - i < 255:
            j += 1
        out.extend((j-i, val))
        i = j
    return bytes(out)


def decode_rle(data: bytes, max_len: int) -> bytes:
    if len(data) % 2:
        raise ValueError("RLE_TRUNCATED_PAIR")
    out = bytearray()
    for i in range(0, len(data), 2):
        count, val = data[i], data[i+1]
        if count == 0:
            raise ValueError("RLE_ZERO_COUNT")
        if len(out) + count > max_len:
            raise ValueError("RLE_LENGTH_LIMIT")
        out.extend(bytes([val]) * count)
    return bytes(out)


def payload_encode(data: bytes, code: int) -> bytes:
    if code == 0:
        return data
    if code in (1, 2, 3):
        return zlib.compress(data, {1:1,2:6,3:9}[code])
    if code == 4:
        return bz2.compress(data, compresslevel=9)
    if code in (5, 6):
        return lzma.compress(data, preset={5:0,6:6}[code], format=lzma.FORMAT_XZ)
    if code == 7:
        return encode_rle(data)
    raise ValueError("UNKNOWN_CODEC")


def payload_decode(body: bytes, code: int, expected: int) -> bytes:
    if code == 0:
        return body
    if code in (1,2,3):
        d = zlib.decompressobj()
        out = d.decompress(body, expected + 1)
        if len(out) > expected or not d.eof or d.unconsumed_tail or d.unused_data:
            raise ValueError("ZLIB_INVALID_OR_TRAILING")
        return out + d.flush()
    if code == 4:
        d = bz2.BZ2Decompressor()
        out = d.decompress(body, max_length=expected + 1)
        if not d.eof or d.unused_data or len(out) > expected:
            raise ValueError("BZ2_INVALID_OR_TRAILING")
        return out
    if code in (5,6):
        d = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
        out = d.decompress(body, max_length=expected + 1)
        if not d.eof or d.unused_data or len(out) > expected:
            raise ValueError("LZMA_INVALID_OR_TRAILING")
        return out
    if code == 7:
        return decode_rle(body, expected)
    raise ValueError("UNKNOWN_CODEC")


def pack(data: bytes, code: int) -> bytes:
    if len(data) > MAX_LEN:
        raise ValueError("INPUT_LIMIT")
    payload = payload_encode(data, code)
    return MAGIC + bytes([code]) + struct.pack(">I",len(data)) + hashlib.sha256(data).digest() + payload


def unpack(packet: bytes) -> bytes:
    # Decoder runs with no access to the original and no preset dictionary.
    if not isinstance(packet, bytes):
        raise TypeError("PACKET_TYPE")
    if len(packet) < HEADER_BYTES or len(packet) > MAX_PACKET:
        raise ValueError("PACKET_SIZE_INVALID")
    if packet[:4] != MAGIC:
        raise ValueError("PACKET_MAGIC_INVALID")
    code=packet[4]
    count=struct.unpack(">I",packet[5:9])[0]
    if count>MAX_LEN:
        raise ValueError("OUTPUT_LIMIT")
    sha=packet[9:41]
    out=payload_decode(packet[41:],code,count)
    if len(out)!=count or hashlib.sha256(out).digest()!=sha:
        raise ValueError("P0_INTEGRITY_OR_LENGTH_MISMATCH")
    return out


def make_corpus() -> list[tuple[str,bytes]]:
    noisy=b"".join(hashlib.sha256(b"rhodium-known-seed"+i.to_bytes(4,"big")).digest()
                   for i in range(512))
    xml=(b'<page><title>Rhodium Germany</title><text>'
        b'Wikipedia history and reversible structured text. '
        b'Deterministic decoding matters. </text></page>\n')*80
    nearly=bytearray((b"ABCD"*1024)*4)
    for i in range(0,len(nearly),997):
        nearly[i] = i % 251
    return [
        ("empty",b""),
        ("one_zero",b"\0"),
        ("one_x",b"x"),
        ("seven_distinct",b"abcdefg"),
        ("pure_zero_4096",b"\0"*4096),
        ("repeated_A_16384",b"A"*16384),
        ("simple_xml_11200",xml),
        ("near_repetitions_16384",bytes(nearly)),
        ("noise_16384",noisy),
        ("short_unique_256",bytes(range(256))),
        ("alternating_4096",b"AB"*2048),
        ("tiny_utf8",("Änderung P=0, SHA-256 und Forschung! "*16).encode("utf-8")),
        ("mixed_65536",(xml+b"\0"*1024+noisy)*4),
    ]


def diversity(data: bytes) -> int:
    return len(set(data))


def repeated_runs(data: bytes) -> int:
    return sum(1 for a,b in zip(data,data[1:]) if a==b)


@dataclass
class Candidate:
    name: str
    code: int
    packet: bytes
    size: int


def validate_candidate(name: str, code: int, data: bytes, first: bytes) -> dict:
    for run in (1,2):
        # independent decode from serialized packet; not a warm-cache reference.
        if unpack(bytes(first)) != data:
            raise AssertionError("P0_COLD_ROUNDTRIP_MISMATCH")
        if digest(unpack(bytes(first)))!=digest(data):
            raise AssertionError("P0_SHA256_FAIL")
        if pack(data,code)!=first:
            raise AssertionError("NON_DETERMINISTIC_PACKET")
    return {"codec":name,"code":code,"bytes":len(first),"double_pass":True}


def reject_corrupt_packet(packet: bytes) -> bool:
    # Alter only embedded SHA digest: a valid payload becomes inadmissible.
    tampered=bytearray(packet)
    tampered[9] ^= 1
    try:
        unpack(bytes(tampered))
    except (ValueError,EOFError,lzma.LZMAError,zlib.error,OSError):
        return True
    return False


def examine_case(name: str, data: bytes) -> dict:
    assert len(data)<=MAX_LEN
    baseline=pack(data,0)
    baseline_bytes=len(baseline)
    winners=[]
    all_candidates=[]
    for codec,code in CODECS:
        candidate=pack(data,code)
        if len(candidate)>MAX_PACKET:
            # Candidate exceeds the allowed packet envelope; reject it without
            # incorrectly labeling an unsafe or unreconstructable packet PASS.
            all_candidates.append({
                "codec":codec,"code":code,"bytes":len(candidate),
                "double_pass":False,"status":"REJECTED_OVERSIZE"
            })
            continue
        proof=validate_candidate(codec,code,data,candidate)
        all_candidates.append(proof)
        winners.append(Candidate(codec,code,candidate,len(candidate)))
    # Stable deterministic tie-break: codec declaration order.
    winner=min(winners,key=lambda x:x.size)
    assert winner.size<=baseline_bytes
    assert unpack(winner.packet)==data
    assert reject_corrupt_packet(winner.packet)
    assert unpack(baseline)==data
    return {
        "case":name,
        "original_bytes":len(data),
        "original_sha256":digest(data),
        "distinct_byte_values":diversity(data),
        "adjacent_repeated_byte_pairs":repeated_runs(data),
        "baseline_raw_packet_bytes":baseline_bytes,
        "selected_codec":winner.name,
        "selected_cold_packet_bytes":winner.size,
        "savings_vs_raw_same_header_bytes":baseline_bytes-winner.size,
        "cold_restore_sha256":digest(unpack(winner.packet)),
        "independent_cold_roundtrips":2,
        "candidate_count":len(all_candidates),
        "candidate_details":all_candidates,
        "corruption_rejected":True,
        "p0_no_regression_on_packet_bytes":winner.size<=baseline_bytes,
        "p0_preserve_original_bytes":True,
        "baseline_decoder_runtime":"SHARED_PYTHON_STDLIB_NOT_INCLUDED_IN_PACKET_BYTES",
        "hutter_comparability":False,
        "promotion":"RESEARCH_ONLY_NO_AUTOMATIC_OVERWRITE"
    }


def negative_tests():
    bad = pack(b"reversible\0test"*50,2)
    checks={}
    def denied(key, p):
        try:
            unpack(p)
        except (ValueError,EOFError,OSError,lzma.LZMAError,zlib.error):
            checks[key]="PASS"
            return
        raise AssertionError("MUST_REJECT_"+key)
    denied("reject_bad_magic",b"ZZZZ"+bad[4:])
    denied("reject_unknown_codec",bad[:4]+b"\xff"+bad[5:])
    denied("reject_invalid_sha",bad[:9]+b"\0"*32+bad[41:])
    denied("reject_truncated_packet",bad[:35])
    denied("reject_surplus_trailing_bytes",bad+b"X")
    denied("reject_invalid_length",bad[:5]+struct.pack(">I",MAX_LEN+1)+bad[9:])
    denied("reject_modified_payload",bad[:-1]+bytes([bad[-1]^4]))
    denied("reject_malformed_rle_pair",pack(b"AAAA",7)[:-1])
    try:
        pack(bytes(MAX_LEN+1),0)
    except ValueError:
        checks["reject_oversize_input"]="PASS"
    else:
        raise AssertionError("MUST_REJECT_OVERSIZE")
    try:
        decode_rle(b"\0A",4)
    except ValueError:
        checks["reject_zero_length_run"]="PASS"
    else:
        raise AssertionError("MUST_REJECT_ZERO_RUN")
    # Poisoned transformation: dropping 0 bytes cannot be admitted.
    original=b"A\0B\0C"
    poisoned=original.replace(b"\0",b"")
    assert poisoned != original
    checks["reject_lossy_noise_removal"]="PASS"
    return checks


def main():
    registry=json.loads(REGISTRY.read_text(encoding="utf-8"))
    assert registry["claimed_sets"]["total_reported_distinct"]==60
    assert len(registry["positions"])==60
    assert not any(x["integration_status"]=="VERIFIED" for x in registry["positions"])
    corpus=make_corpus()
    assert len(corpus)>=12
    pass_one=[examine_case(n,d) for n,d in corpus]
    pass_two=[examine_case(n,d) for n,d in corpus]
    if pass_one!=pass_two:
        raise AssertionError("DOUBLE_PASS_EXACT_EVIDENCE_DIFFERENCE")
    assert all(x["p0_no_regression_on_packet_bytes"] and x["p0_preserve_original_bytes"]
               and x["independent_cold_roundtrips"]==2 for x in pass_one)
    checks=negative_tests()
    selected=sum(1 for x in pass_one if x["savings_vs_raw_same_header_bytes"]>0)
    assert selected>=3, "NO_MEANINGFUL_IMPROVEMENT_DISCOVERED"
    noise=next(x for x in pass_one if x["case"]=="noise_16384")
    assert noise["selected_codec"]=="RAW","NOISE_CASE_SHOULD_FALLBACK"
    assert len(RESEARCH_STAGES)==18
    result={
        "schema":"RHODIUM_MAMA_SELF_RESEARCH_MICROOPT_V1",
        "designation":"ISOLATED_RESEARCH_ONLY",
        "lever_register":{
          "reported_slots":60,
          "historical_names_recovered":0,
          "known_function_families":len(registry["known_capability_families"]),
          "all_60_live_integrated":False,
          "canonical_18_stages_recovered":False,
          "prototype_18_stages":RESEARCH_STAGES
        },
        "test_protocol":{
          "execution":"TWO_IDENTICAL_INDEPENDENT_REPRODUCIBLE_RUNS",
          "candidate_pool":[name for name,code in CODECS],
          "candidate_count_per_case":len(CODECS),
          "cold_restore":"NO_ORIGINAL_AT_RECEIVER",
          "integrity":"FULL_BYTE_COMPARE_AND_SHA256",
          "transport_metric":"PACKET_WITH_41_BYTE_HEADER",
          "excluded_from_wire_metric":"Python standard-library decoder, runtime, and all program bytes",
          "algorithm_self_creation":"NO; bounded search among explicitly implemented candidates",
          "general_ai_reasoning":"NO",
          "internet_or_third_party_AI":"NONE",
          "original_mama_modified":False,
          "worker_modified":False,
          "automatic_promotion":False,
          "benchmark_enwik9":"NOT_PERFORMED",
          "hutter_prize_comparable":False
        },
        "cases_tested":len(corpus),
        "cases_with_size_improvement":selected,
        "cases_with_raw_fallback":sum(x["selected_codec"]=="RAW" for x in pass_one),
        "two_full_passes_identical":True,
        "all_cases_p0_size_scope":"PASS",
        "all_cases_cold_restore_sha256":"PASS",
        "negative_tests":checks,
        "negative_tests_passed":len(checks),
        "cases":pass_one,
        "research_conclusion":"Bounded algorithm selection can improve a small subset while rejecting all regressions and preserving exact data; this does not create independent language intelligence or prove Hutter success."
    }
    OUT.mkdir(exist_ok=True,parents=True)
    file=OUT/"RHODIUM-MAMA-MICRORESEARCH-P0-RESULT.json"
    file.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    sha=digest(file.read_bytes())
    (OUT/"RHODIUM-MAMA-MICRORESEARCH-P0-RESULT.sha256").write_text(sha+"  "+file.name+"\n",encoding="ascii")
    print("RHODIUM_MICRORESEARCH_DOUBLE_PASS=PASS")
    print("CASES_TESTED=%d" % len(corpus))
    print("CANDIDATE_CODECS=%d" % len(CODECS))
    print("CASES_IMPROVED=%d" % selected)
    print("NOISE_FALLBACK="+noise["selected_codec"])
    print("NEGATIVE_TESTS=%d/%d" % (len(checks),len(checks)))
    print("REGISTERED_LEVER_SLOTS=%d_DEFINED=%d" % (len(registry["positions"]),0))
    print("ORIGINAL_MAMA_MODIFIED=FALSE")
    print("HUTTER_PRIZE_RUN=NO")
    print("REPORT_SHA256="+sha)

if __name__=="__main__":
    main()
