"""Verify retained historical restore bytes against pinned historical reports."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter
import json
import re
import stat
import sys

ROOT_PIN = "6cbcc467ca97321562eb4eb55e7f4ec083c15b09d5fd7d8043ae914bb27d4c54"
FILE_CAP = 16 * 1024**2
TOTAL_CAP = 512 * 1024**2
DIGEST = re.compile("[0-9a-f]{64}")


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",",":"), ensure_ascii=True)+"\n").encode()


def read_pinned(path, expected):
    with path.open("rb") as stream:
        data = stream.read(FILE_CAP+1)
    if len(data) > FILE_CAP or sha256(data).hexdigest() != expected:
        raise ValueError("evidence pin mismatch")
    return json.loads(data)


def read_payload(path, run, size, remaining):
    try:
        actual = path.resolve(strict=True)
        actual.relative_to(run)
        info = actual.stat()
    except FileNotFoundError:
        return "MISSING", None
    except (OSError, ValueError):
        return "PATH_UNVERIFIED", None
    if not stat.S_ISREG(info.st_mode):
        return "NOT_REGULAR", None
    if info.st_size != size:
        return "SIZE_MISMATCH", None
    if size>FILE_CAP or size>remaining:
        return "READ_BUDGET", None
    try:
        with actual.open("rb") as f:
            data = f.read(size+1)
        fresh = actual.stat()
    except OSError:
        return "READ_ERROR", None
    if len(data)!=size or (fresh.st_size,fresh.st_mtime_ns)!=(info.st_size,info.st_mtime_ns):
        return "CHANGED_DURING_READ", None
    return "READ",data


def main(root, out):
    begin=perf_counter()
    ledger=read_pinned(root/"CHAIN-AUDIT-ROOT.json",ROOT_PIN)
    if ledger["schema"]!="RHODIUM_HISTORICAL_CHAIN_AUDIT_V1":
        raise ValueError("unexpected historical root schema")
    findings=[]
    bytes_read=0
    for item in ledger["chains"]:
        pin=item["sha256"]
        if not DIGEST.fullmatch(pin) or item["path"]!=f"chains/{pin}.json":
            raise ValueError("unexpected chain path")
        chain=read_pinned(root/item["path"],pin)
        phases=[p for p in chain.get("phases",[]) if p.get("restore_path")]
        if not phases:
            continue
        parent=chain["parent"]
        try:
            path=Path(parent["path"])
            report=read_pinned(path,parent["sha256"])
            run=path.resolve(strict=True).parent
        except (OSError, ValueError):
            findings.extend(dict(chain_sha256=pin,phase=p["phase"],restore_path=p["restore_path"],
                                 prior_status=p["restore_status"],result="PARENT_UNVERIFIED") for p in phases)
            continue
        source_cache={}
        for p in phases:
            name=p["phase"]
            phase=report.get(name,{})
            result=dict(chain_sha256=pin,parent_sha256=parent["sha256"],phase=name,
                        restore_path=p["restore_path"],prior_status=p["restore_status"])
            findings.append(result)
            if not isinstance(phase,dict):
                result["result"]="UNSUPPORTED_PHASE"
                continue
            size=phase.get("source_bytes",report.get("source_bytes"))
            expected=phase.get("source_sha256",report.get("source_sha256"))
            declared=phase.get("restored_sha256")
            if (type(size) is not int or size<0 or not isinstance(expected,str)
                    or not DIGEST.fullmatch(expected.lower()) or phase.get("restore_file")!=p["restore_path"]):
                result["result"]="UNVERIFIED_PAYLOAD_REFERENCE"
                continue
            if declared is not None and (not isinstance(declared,str) or declared.lower()!=expected.lower()):
                result["result"]="CONFLICTING_REPORTED_DIGEST"
                continue
            result.update(expected_sha256=expected.lower(),expected_bytes=size)
            target=Path(p["restore_path"])
            if target.name.lower()!="input.bin":
                result["result"]="OUTSIDE_INPUT_BIN_SCOPE"
                continue
            status,data=read_payload(target,run,size,TOTAL_CAP-bytes_read)
            result["result"]=status
            if data is not None:
                bytes_read+=len(data)
                result["observed_sha256"]=sha256(data).hexdigest()
                result["result"]="HASH_MATCH" if result["observed_sha256"]==expected.lower() else "HASH_MISMATCH"
            if result["result"] not in ("MISSING","HASH_MATCH"):
                continue
            key=(size,expected.lower())
            if key not in source_cache:
                source=run/"source"/"input.bin"
                source_status,source_data=read_payload(source,run,size,TOTAL_CAP-bytes_read)
                if source_data is not None:
                    bytes_read+=len(source_data)
                    source_status="HASH_MATCH" if sha256(source_data).hexdigest()==expected.lower() else "HASH_MISMATCH"
                source_cache[key]=(source_status,source_data)
            source_status,source_data=source_cache[key]
            result["same_run_source_status"]=source_status
            if source_status=="HASH_MATCH" and result["result"]=="HASH_MATCH":
                result["source_byte_equal"]=source_data==data
                result["result"]="BYTE_AND_HASH_MATCH" if result["source_byte_equal"] else "BYTE_MISMATCH"
    counts=Counter(r["result"] for r in findings)
    transitions=Counter(r["result"] for r in findings if r["prior_status"]=="MISSING")
    report=dict(schema="rhodium.historical.restore-payload-evidence.r1",signature_status="UNSIGNED",
                upstream_root_sha256=ROOT_PIN,scope="Pinned prior report paths and same-run source/input.bin",
                new_restore_tests=0,full_wire_proven=False,source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                payload_bytes_read=bytes_read,result_counts=dict(counts),
                prior_missing_result_counts=dict(transitions),findings=findings)
    raw=canonical(report)
    out.mkdir()
    (out/"PAYLOAD-EVIDENCE.json").write_bytes(raw)
    if (out/"PAYLOAD-EVIDENCE.json").read_bytes()!=raw:
        raise ValueError("report readback mismatch")
    elapsed=round((perf_counter()-begin)*1000)
    receipt=dict(report_sha256=sha256(raw).hexdigest(),elapsed_ms=elapsed,entries=len(findings),
                 result_counts=dict(counts),prior_missing_result_counts=dict(transitions),
                 payload_bytes_read=bytes_read)
    (out/"RECEIPT.json").write_bytes(canonical(receipt))
    print(json.dumps(receipt))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
