"""Derive the bounded R12 generation comparison from the verified R11 worker."""
import hashlib
from pathlib import Path
import sys


def read_pinned(path, pin):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f"source SHA mismatch: {path.name}")
    return data.decode()


def write_new(path, source):
    with path.open("xb") as handle:
        handle.write(source.encode())
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(root):
    worker = read_pinned(root / "probe_held_out_r11.py",
                         "e3c2087f8343838bb9ba0d64d75e77847c0345d8f2a7134da21952499adb654e")
    guard = read_pinned(root / "run_guarded_probe_r11.py",
                        "7ea101047c90daf1fb7d5d473e1fa21d32933d916eaa4d053dc1612120b9094d")
    start = worker.index("        def run_chunks")
    stop = worker.index('    with (OUT/"HELD-OUT-VALIDATION.json")', start)
    worker = worker[:start] + GENERATION + worker[stop:]
    worker = worker.replace("probe-r11", "probe-r12").replace(
        'prefixes=len(records)', 'cases=len(records)')
    worker_pin = write_new(root / "probe_generation_r12.py", worker)
    guard = guard.replace("probe-r11", "probe-r12").replace("probe_held_out_r11.py", "probe_generation_r12.py")
    guard = guard.replace("e3c2087f8343838bb9ba0d64d75e77847c0345d8f2a7134da21952499adb654e", worker_pin)
    guard = guard.replace("if available()<384*1024*1024", "if available()<1024*1024*1024")
    print("worker_sha256", worker_pin)
    print("guard_sha256", write_new(root / "run_guarded_generation_r12.py", guard))


GENERATION = '''
        eos = ns["generation"].get("eos_token_id", config.get("eos_token_id"))
        stop_tokens = set(eos if isinstance(eos, list) else [eos])
        stop_tokens.add(tok.token_to_id("<|im_end|>"))
        expected = {"de_codeword": {"birke"}, "en_arithmetic": {"5", "five"}, "de_history": {"wolke"}}

        def generate(ids, reuse_cache):
            generated = []
            caches = empty()
            timings = []
            for step in range(6):
                prefix = ids + generated
                if reuse_cache and step:
                    tokens, previous = [prefix[-1]], len(prefix)-1
                else:
                    tokens, previous = prefix, 0
                    caches = empty()
                t = time.perf_counter()
                logits, caches = call(tokens, caches, previous)
                token = int(logits[0,-1].argmax())
                timings.append(round((time.perf_counter()-t)*1000, 3))
                if token in stop_tokens:
                    return generated, token, timings
                generated.append(token)
            return generated, None, timings

        for case in cases:
            row = dict(name=case["name"], prompt_tokens=len(case["token_ids"]))
            for name, cached in (("prefill_each_step", False), ("cached_decode", True)):
                tokens, stop, ms = generate(case["token_ids"], cached)
                text = tok.decode(tokens, skip_special_tokens=True)
                exact = text.strip().strip(".!").casefold() in expected[case["name"]]
                row[name] = dict(tokens=tokens, stop_token=stop, text=text, expected_answer=exact,
                                 stopped=stop is not None, step_ms=ms)
            left, right = row["prefill_each_step"], row["cached_decode"]
            row["same_tokens_and_stop"] = (left["tokens"], left["stop_token"]) == (right["tokens"], right["stop_token"])
            records.append(row)
    report=dict(schema="RHODIUM_GENERATION_COMPARISON_R12", scope="WINDOWS_CPU_PUBLIC_FIXTURE_ONLY",
                fixtures=cases, records=records, model_sha256=models[1][2], runtime=ort.__version__,
                optimization="ORT_DISABLE_ALL", selection="greedy", max_new_tokens=6,
                elapsed_seconds=time.perf_counter()-start, source_sha256=digest(pathlib.Path(__file__)))
'''


if __name__ == "__main__":
    main(Path(sys.argv[1]))
