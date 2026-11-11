"""Derive R13's single-variable prompt comparison from the pinned R12 probe."""
from hashlib import sha256
from pathlib import Path
import ast
import sys

WORKER = "5c5b941c94a728201ff776e2f3fb4e78ae7b7719e5a161a25fc993cacf86f2a5"
GUARD = "0a46614b14df3026d277848ec328b0dc3d31259a41b94e1ac95616ef55a1d2f8"
ADAPTER = "5fc636f51a9cf8b86e9c4162b550c9e3c1563c39e085fda33b5393b739dce4bd"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"source mismatch: {path.name}")
    return raw.decode()


def create(path, source):
    data = source.encode()
    compile(source, path.name, "exec")
    with path.open("xb") as file:
        file.write(data)
    return sha256(data).hexdigest()


def main(root):
    worker = read(root / "probe_generation_r12.py", WORKER)
    guard = read(root / "run_guarded_generation_r12.py", GUARD)
    adapter = read(root / "candidate-r3" / "local_model_dialog.py", ADAPTER)
    system = next(ast.literal_eval(node.value) for node in ast.parse(adapter).body
                  if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SYSTEM" for t in node.targets))
    a = worker.index('        for case in cases:')
    b = worker.index('    with (OUT/"HELD-OUT-VALIDATION.json")', a)
    worker = worker[:a] + f"        system = {system!r}\n" + COMPARISON + worker[b:]
    worker = worker.replace("probe-r12", "probe-r13")
    worker_pin = create(root / "probe_system_prompt_r13.py", worker)
    guard = guard.replace("probe-r12", "probe-r13").replace("probe_generation_r12.py", "probe_system_prompt_r13.py")
    guard_pin = create(root / "run_guarded_system_prompt_r13.py", guard.replace(WORKER, worker_pin))
    print("worker_sha256", worker_pin, "guard_sha256", guard_pin, flush=True)


COMPARISON = '''
        for case in cases:
            row = dict(name=case["name"])
            with_system = "<|im_start|>system\\n" + system + "<|im_end|>\\n" + case["rendered_prompt"]
            for mode, ids in (("bare", case["token_ids"]),
                              ("adapter_system", tok.encode(with_system, add_special_tokens=False).ids)):
                if len(ids) > 128:
                    raise RuntimeError("CONTEXT_BOUND")
                tokens, stop, ms = generate(ids, True)
                text = tok.decode(tokens, skip_special_tokens=True)
                exact = text.strip().strip(".!").casefold() in expected[case["name"]]
                row[mode] = dict(prompt_tokens=len(ids), tokens=tokens, stop_token=stop, text=text,
                                 expected_answer=exact, stopped=stop is not None, step_ms=ms)
            records.append(row)
    report=dict(schema="RHODIUM_SYSTEM_PROMPT_COMPARISON_R13", scope="WINDOWS_CPU_PUBLIC_FIXTURE_ONLY",
                fixtures=cases, records=records, model_sha256=models[1][2], runtime=ort.__version__,
                adapter_sha256="5fc636f51a9cf8b86e9c4162b550c9e3c1563c39e085fda33b5393b739dce4bd",
                system_prompt=system, optimization="ORT_DISABLE_ALL", selection="greedy", max_new_tokens=6,
                elapsed_seconds=time.perf_counter()-start, source_sha256=digest(pathlib.Path(__file__)))
'''


if __name__ == "__main__":
    main(Path(sys.argv[1]))
