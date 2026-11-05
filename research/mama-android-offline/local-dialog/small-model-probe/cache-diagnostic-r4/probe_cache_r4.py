"""Finite public-token differential diagnostic; no service or model mutation."""
import ast, collections, hashlib, json, mmap, pathlib, time

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "probe-r4"
source = (ROOT / "probe_neural_control_r3.py").read_bytes()
if hashlib.sha256(source).hexdigest() != "5044d5baa7176eecc9ef9c36792b4d32b1f27a39ac6047b8a8ab64ca438cea67":
    raise RuntimeError("R3_SOURCE_CHANGED")
tree = ast.parse(source.decode("utf-8"))
prefix = []
for node in tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "messages" for t in node.targets):
        break
    prefix.append(node)
# R3's literal output redirection is replaced before its nested setup executes.
for node in ast.walk(ast.Module(body=prefix, type_ignores=[])):
    if isinstance(node, ast.Constant) and node.value == 'OUT=ROOT/"probe-r3"':
        node.value = 'OUT=ROOT/"probe-r4"'
scope = {"__file__": str(ROOT / "probe_neural_control_r3.py"), "__name__": "r4_setup"}
exec(compile(ast.Module(body=prefix, type_ignores=[]), "pinned_r3_setup", "exec"), scope)
np, model, tokenizer = scope["np"], scope["model"], scope["tokenizer"]
inputs, names = scope["inputs"], scope["names"]


def varint(buf, pos, end):
    value = 0
    for shift in range(0, 70, 7):
        if pos >= end:
            raise ValueError("TRUNCATED_VARINT")
        byte = buf[pos]
        pos += 1
        if shift == 63 and byte > 1:
            raise ValueError("OVERSIZED_VARINT")
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
    raise ValueError("OVERSIZED_VARINT")


def fields(buf, start, end):
    """Bounded protobuf wire framing only; skips tensor payloads without copying."""
    pos = start
    while pos < end:
        key, pos = varint(buf, pos, end)
        number, wire = key >> 3, key & 7
        if not 1 <= number < (1 << 29):
            raise ValueError("FIELD_NUMBER")
        if wire == 0:
            _, following = varint(buf, pos, end)
            yield number, wire, pos, following
        elif wire in (1, 5):
            following = pos + (8 if wire == 1 else 4)
            if following > end:
                raise ValueError("TRUNCATED_FIXED")
            yield number, wire, pos, following
        elif wire == 2:
            length, pos = varint(buf, pos, end)
            following = pos + length
            if following > end:
                raise ValueError("TRUNCATED_LENGTH")
            yield number, wire, pos, following
        else:
            raise ValueError("UNSUPPORTED_WIRE_TYPE")
        pos = following


def graph_ops(path):
    ops = collections.Counter()
    with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as buf:
        graphs = [(a, b) for n, w, a, b in fields(buf, 0, len(buf)) if n == 7 and w == 2]
        if len(graphs) != 1:
            raise ValueError("EXPECTED_ONE_GRAPH")
        for n, w, a, b in fields(buf, *graphs[0]):
            if n != 1 or w != 2:
                continue
            attrs = {n2: bytes(buf[a2:b2]).decode("utf-8") for n2, w2, a2, b2 in fields(buf, a, b) if w2 == 2 and n2 in (4, 7)}
            ops[attrs.get(7, "") + ":" + attrs[4]] += 1
    return dict(sorted(ops.items()))


def run(ids, caches=None, past=0):
    caches = scope["blank_cache"]() if caches is None else caches
    feeds = dict(caches)
    for i in inputs:
        if i.name == "input_ids":
            feeds[i.name] = np.array([ids], dtype=np.int64)
        elif i.name == "attention_mask":
            feeds[i.name] = np.ones((1, past + len(ids)), dtype=np.int64)
        elif i.name == "position_ids":
            feeds[i.name] = np.arange(past, past + len(ids), dtype=np.int64)[None, :]
        elif i.name not in feeds:
            raise RuntimeError("GRAPH_INPUT")
    out = dict(zip(names, model.run(None, feeds)))
    cache = {k: out[k.replace("past_key_values.", "present.", 1)] for k in caches}
    return out["logits"], cache


def compare(a, b):
    if a.shape != b.shape:
        raise ValueError("DIFFERENT_SHAPES")
    x, y = a.astype(np.float64), b.astype(np.float64)
    return {"shape": list(a.shape), "byte_equal": a.tobytes() == b.tobytes(),
            "left_sha256": hashlib.sha256(a.tobytes()).hexdigest(),
            "right_sha256": hashlib.sha256(b.tobytes()).hexdigest(),
            "max_abs": float(np.max(np.abs(x-y))), "mean_abs": float(np.mean(np.abs(x-y))),
            "cosine": float(np.sum(x*y) / (np.linalg.norm(x)*np.linalg.norm(y))),
            "same_top1_count": int(np.sum(np.argmax(a, axis=-1) == np.argmax(b, axis=-1)))}


def main():
    started = time.perf_counter()
    messages = [{"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "What is gravity? Answer in one short sentence."}]
    prompt = "".join("<|im_start|>" + m["role"] + "\n" + m["content"] + "<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n"
    ids = tokenizer.encode(prompt, add_special_tokens=False).ids
    token = tokenizer.encode("The", add_special_tokens=False).ids[0]
    ops = graph_ops(ROOT / "model/model_int8.onnx")
    baseline, cache = run(ids)
    repeat, _ = run(ids)
    extended, extended_cache = run(ids + [token])
    repeat_check = compare(baseline, repeat)
    del repeat
    # Every prefix logit has the same causal context, position and attention mask
    # values. Only the extra future token / total tensor extent changes.
    prefix_check = compare(baseline, extended[:, :len(ids), :])
    layers = []
    for name in sorted(cache):
        sliced = extended_cache[name][:, :, :len(ids), :]
        layers.append({"name": name, **compare(cache[name], sliced)})
    del cache, extended_cache
    partitions = []
    for split in sorted({1, len(ids)//2, len(ids)-1}):
        _, left_cache = run(ids[:split])
        right, _ = run(ids[split:], left_cache, split)
        partitions.append({"split": split, **compare(baseline[:, -1:, :], right[:, -1:, :])})
    report = {"schema": "RHODIUM_CACHE_DIAGNOSTIC_R4", "status": "DIFFERENTIAL_DIAGNOSIS_NOT_ACCEPTANCE",
              "model_sha256": scope["scope"]["receipt"]["model_objects"]["onnx/model_int8.onnx"]["sha256"],
              "model_main_graph_ops": ops, "messages": messages, "input_token_ids": ids, "appended_token": token,
              "repeated_identical_full_input": repeat_check, "no_cache_future_token_prefix": prefix_check,
              "cache_prefix_by_tensor": layers, "same_input_partitioned_cache": partitions,
              "elapsed_seconds": time.perf_counter()-started, "http_test": False, "generated_response_test": False,
              "owner_data_used": False, "core_access": False, "model_mutated": False,
              "source_sha256": hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()}
    (OUT/"CACHE-DIAGNOSTIC.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "seconds": report["elapsed_seconds"], "repeat": repeat_check,
                      "prefix": prefix_check, "dynamic_quantize_nodes": ops.get(":DynamicQuantizeLinear", 0)}), flush=True)


if __name__ == "__main__":
    main()
