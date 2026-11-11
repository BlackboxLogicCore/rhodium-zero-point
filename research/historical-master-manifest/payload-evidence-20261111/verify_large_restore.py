"""Compare larger historical restore files and same-run inputs with bounded memory."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys
from time import perf_counter

UPSTREAM = "69825641fccbe62f297ab080959b722db0ebd94194d69e783b1c9bb75fc8e501"
CHUNK = 1024**2
MAX_FILE = 128*CHUNK
MAX_RESTORE_TOTAL = 7*1024**3


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",",":"))+"\n").encode()


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("evidence hash mismatch")
    return json.loads(raw)


def safe_file(path, run):
    actual = path.resolve(strict=True)
    actual.relative_to(run)
    if not stat.S_ISREG(actual.stat().st_mode):
        raise ValueError("not a regular file")
    return actual


def stamp(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def compare(restore, source, size):
    target_before = stamp(restore)
    source_before = stamp(source) if source else None
    if target_before[2] != size or (source_before and source_before[2] != size):
        raise ValueError("unexpected file size")
    a, b = sha256(), sha256()
    equal = True
    with restore.open("rb") as x:
        if source:
            with source.open("rb") as y:
                for pos in range(0,size,CHUNK):
                    expected = min(CHUNK,size-pos)
                    left,right = x.read(expected),y.read(expected)
                    if len(left)!=expected or len(right)!=expected:
                        raise ValueError("short read")
                    a.update(left)
                    b.update(right)
                    equal &= left==right
                if y.read(1):
                    raise ValueError("source grew during read")
        else:
            for pos in range(0,size,CHUNK):
                expected = min(CHUNK,size-pos)
                chunk=x.read(expected)
                if len(chunk)!=expected:
                    raise ValueError("short read")
                a.update(chunk)
        if x.read(1):
            raise ValueError("restore grew during read")
    if stamp(restore)!=target_before or (source and stamp(source)!=source_before):
        raise ValueError("file changed during comparison")
    return a.hexdigest(),b.hexdigest() if source else None,equal if source else None


def main(root,output):
    begin=perf_counter()
    base=pinned(root/"PAYLOAD-EVIDENCE-20261111-RUN2"/"PAYLOAD-EVIDENCE.json",UPSTREAM)
    jobs=[row for row in base["findings"] if row["result"]=="READ_BUDGET"]
    if len(jobs)!=90 or sum(x["expected_bytes"] for x in jobs)>MAX_RESTORE_TOTAL:
        raise ValueError("unexpected work scope")
    results=[]
    read_bytes=0
    for i,row in enumerate(jobs,1):
        size=row["expected_bytes"]
        pin=row["chain_sha256"]
        expected=row["expected_sha256"]
        item={k:row[k] for k in ("chain_sha256","parent_sha256","phase","restore_path","expected_bytes","expected_sha256")}
        try:
            if not 0<=size<=MAX_FILE:
                raise ValueError("per-file cap")
            chain=pinned(root/"CHAIN-AUDIT-V1-3-RUN1"/"chains"/(pin+".json"),pin)
            parent=chain["parent"]
            if parent["sha256"]!=row["parent_sha256"]:
                raise ValueError("parent mismatch")
            report=Path(parent["path"])
            pinned(report,parent["sha256"])
            run=report.resolve(strict=True).parent
            restore=safe_file(Path(row["restore_path"]),run)
            try:
                source=safe_file(run/"source"/"input.bin",run)
            except FileNotFoundError:
                source=None
            observed,original,equal=compare(restore,source,size)
            read_bytes+=size*(2 if source else 1)
            item.update(restore_sha256=observed,source_sha256=original,source_byte_equal=equal)
            if observed!=expected:
                item["result"]="RESTORE_HASH_MISMATCH"
            elif source is None:
                item["result"]="HASH_MATCH_SOURCE_MISSING"
            elif original==expected and equal:
                item["result"]="BYTE_AND_HASH_MATCH"
            else:
                item["result"]="SOURCE_OR_BYTES_MISMATCH"
        except (OSError,ValueError) as e:
            item.update(result="UNVERIFIED",reason=type(e).__name__)
        results.append(item)
        if i%15==0:
            print(f"{i}/{len(jobs)} references checked",flush=True)
    counts=Counter(r["result"] for r in results)
    report=dict(schema="rhodium.historical.restore-stream-evidence.r1",signature_status="UNSIGNED",
                upstream_sha256=UPSTREAM,source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                new_restores=0,chunk_bytes=CHUNK,read_bytes=read_bytes,results=results,result_counts=dict(counts))
    raw=canonical(report)
    output.mkdir()
    path=output/"STREAM-EVIDENCE.json"
    with path.open("xb") as f:
        f.write(raw)
    if path.read_bytes()!=raw:
        raise ValueError("report readback mismatch")
    receipt=dict(report_sha256=sha256(raw).hexdigest(),result_counts=dict(counts),read_bytes=read_bytes,
                 elapsed_ms=round((perf_counter()-begin)*1000))
    (output/"RECEIPT.json").write_bytes(canonical(receipt))
    print(json.dumps(receipt),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
