# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy>=2"]
# ///
"""Static, CPU-only Inkling router probe. Run with Python + NumPy or uv run.
Only /tokenize is used. No inference, attention or expert weights are needed.
"""
import json
import keyword
import os
import re
import struct
import sys
from pathlib import Path
import urllib.request
from functools import lru_cache
from statistics import correlation

os.environ.setdefault("OPENBLAS_NUM_THREADS", "6")
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/Inkling-2-Mini-UD-Q4_K_XL.gguf"


def directory():
    """Read the GGUF v3 header only. Tensor offsets are absolute bytes."""
    with MODEL.open("rb") as f:
        def num(code):
            return struct.unpack("<" + code, f.read(struct.calcsize("<" + code)))[0]

        def string():
            return f.read(num("Q")).decode("utf-8")

        def value(t):
            if t == 8:
                return string()
            if t == 9:
                subtype, count = num("I"), num("Q")
                return [value(subtype) for _ in range(count)]
            return num("BbHhIif?xxQqd"[t])

        if f.read(4) != b"GGUF" or num("I") != 3:
            raise ValueError("Expected GGUF v3")
        nt, nk = num("Q"), num("Q")
        meta = {}
        for _ in range(nk):
            key = string()
            meta[key] = value(num("I"))
        tensors = {}
        for _ in range(nt):
            name = string()
            dims = [num("Q") for _ in range(num("I"))]
            tensors[name] = dict(shape=dims, type_id=num("I"), offset=num("Q"))
        align = meta.get("general.alignment", 32)
        start = (f.tell()+align-1)//align*align
        for info in tensors.values():
            info["offset"] += start
        return meta, tensors

sys.path.insert(0, str(ROOT))
from formats.renderers import FORMAT_REGISTRY

URL = "http://127.0.0.1:8099/tokenize"
LAYERS = [0, *range(6, 18)]
KEYWORDS = set(keyword.kwlist + keyword.softkwlist) | set("""
AND OR IF THEN ELSE NOT TRUE FALSE NULL WHERE WHEN REQUIRE ENSURE PRE POST
IN OUT INV EDGE RULE CASE EX EXAMPLE TEST GIVEN FORBID GOAL COST SIG BASE
TASK KIND INPUT OUTPUT INPUTS OUTPUTS COMPLEXITY FORBIDDEN WITNESS SPEC CRIT
SHAPE TARGET META BEGIN END NEW FIX RETURN ASSERT MATCH WITH LET DO FAIL
rules sig spec goal kind signature cond act id examples example inputs outputs
invariants invariant edge edges cost bound forbidden forbid complexity
crit witness base test rule input output inv case task pre post require ensure
xml html div code python json sql select from join insert update delete
int float str bool list tuple dict set append print len range map filter sum
void public static const var function async await import export default
class struct union enum template switch while break continue try catch throw
""".split())


@lru_cache(maxsize=1024)
def tokenize(text):
    req = urllib.request.Request(URL, json.dumps(dict(content=text, add_special=False,
                                                      parse_special=False)).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return tuple(json.load(response)["tokens"])


def strip_starter(text, task):
    starter = task["starter_code"].strip()
    if not starter:
        return text
    for version in (starter, json.dumps(starter)[1:-1]):
        if version in text:
            return text.replace(version, "", 1)
    raise ValueError("Missing starter for " + task["id"])


def byte_decoder():
    # GGUF GPT-2 byte-to-Unicode alphabet. Keep split UTF-8 fragments distinct by ID.
    raw = [*range(33, 127), *range(161, 173), *range(174, 256)]
    table = {chr(i): i for i in raw}
    table.update({chr(256+j): i for j, i in enumerate(i for i in range(256) if i not in raw)})
    return lambda s: bytes(table[c] for c in s).decode("utf-8", "replace")


def samples(tasks, pieces):
    python, prose = [], []
    for task in tasks:
        python.extend(tokenize(task["reference_solution"]))
        text = strip_starter(FORMAT_REGISTRY["F0_EN_PROSE"](task)[1], task)
        prose.extend(tokenize(text.replace("```python", "").replace("```", "").strip()))
    refs = {"REF_PYTHON": python, "REF_PROSE": prose}
    formats = {}
    for name, render in FORMAT_REGISTRY.items():
        full, structural, headers = [], set(), {}
        for task in tasks[:8]:
            system, user = render(task)
            headers[system] = tokenize(system)
            full.extend(headers[system])
            full.extend(tokenize(user))
            for tid in tokenize(strip_starter(user, task)):
                word = pieces[tid].strip()
                if word and (not word.isalnum() or word in KEYWORDS or
                             (word.isascii() and word.isupper() and len(word) <= 12)):
                    structural.add(tid)
        sys_ids = [i for ids in headers.values() for i in ids]
        formats[name] = dict(FULL=full, SCAFFOLD=sys_ids + sorted(structural))
    return refs, formats


def project(tensors, ids):
    # All tensor data access is bounded here. Keep expert banks entirely out of the mapping.
    emb = tensors["token_embd.weight"]
    assert emb["type_id"] == 8 and emb["shape"] == [2304, 201024]
    width, rows = emb["shape"]
    block = np.dtype([("d", "<f2"), ("q", "i1", 32)])
    assert block.itemsize == 34
    mapped = np.memmap(MODEL, mode="r", dtype=block, offset=emb["offset"],
                       shape=(rows, width // 32))
    weights = []
    with MODEL.open("rb", buffering=0) as f:
        os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_RANDOM)

        def read(name):
            if not re.fullmatch(r"blk\.\d+\.ffn_(gate_inp|norm)\.weight", name):
                raise ValueError(name)
            info = tensors[name]
            assert info["type_id"] == 0
            shape = info["shape"][::-1]
            data = os.pread(f.fileno(), int(np.prod(shape))*4, info["offset"])
            return np.frombuffer(data, "<f4").reshape(shape)

        for layer in LAYERS:
            gate = read(f"blk.{layer}.ffn_gate_inp.weight")
            norm = read(f"blk.{layer}.ffn_norm.weight")
            assert gate.shape == (128, width) and norm.shape == (width,)
            weights.append(gate * norm)
    # RMS division is a positive scalar per token, so it cannot affect top-k order.
    matrix = np.ascontiguousarray(np.concatenate(weights).T)
    routes = np.zeros((rows, len(LAYERS), 8), dtype=np.uint8)
    assert min(ids) >= 0 and max(ids) < rows
    for start in range(0, len(ids), 2048):
        idx = ids[start:start+2048]
        packed = mapped[idx]
        x = (packed["d"].astype("f4")[..., None] * packed["q"]).reshape(-1, width)
        score = (x @ matrix).reshape(-1, len(LAYERS), 128)
        if not np.isfinite(score).all():
            raise ValueError("Non-finite router projection")
        routes[idx] = np.argsort(-score, axis=2, kind="stable")[:, :, :8]
    return routes

def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def top8(x):
    return np.argsort(-x, kind="stable")[:8].tolist()


def distribution(ids, routes):
    # Equal votes for each of eight selected experts per token occurrence.
    selected = routes[ids]
    return np.stack([np.bincount(s.ravel(), minlength=128)
                     for s in selected.swapaxes(0, 1)]) / (8 * len(ids))


def summary(d):
    return dict(probabilities=d.tolist(), top8=top8(d))


def views(d):
    return dict(layer0=summary(d[0]), loop_mean=summary(d[1:].mean(axis=0)))


def compare(d, ref):
    a, b = set(top8(d)), set(top8(ref))
    return dict(cosine=float(unit(d) @ unit(ref)), jaccard=len(a & b) / len(a | b))


def metrics(d, reference):
    stats = views(d)
    stats["layer0"].update(compare(d[0], reference[0]))
    stats["loop_mean"].update(compare(d[1:].mean(axis=0), reference[1:].mean(axis=0)))
    # Expert #j in different layers need not represent the same function.
    pairs = [compare(a, b) for a, b in zip(d[1:], reference[1:])]
    stats["loop_layerwise"] = {key: sum(p[key] for p in pairs)/len(pairs)
                               for key in ("cosine", "jaccard")}
    return stats


def pass_rates(tasks):
    data = {name: {} for name in FORMAT_REGISTRY}
    path = ROOT / "results/round1_direct.jsonl"
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["format"] not in data:
            continue
        by_task = data[row["format"]]
        assert row["task_id"] not in by_task
        by_task[row["task_id"]] = int(row["passed"])
    all_ids = [t["id"] for t in tasks]
    screen = [tid for tid in all_ids if all(tid in rows for rows in data.values())]
    assert len(screen) == 8 and len(all_ids) == 20
    panels = dict(pass8=screen, pass20=all_ids)
    rates = {fmt: {label: sum(rows[i] for i in ids)/len(ids)
                   if rows.keys() >= set(ids) else None for label, ids in panels.items()}
             for fmt, rows in data.items()}
    return panels, rates


def correlations(formats):
    out = {}
    for panel in ("pass8", "pass20"):
        subset = [v for v in formats.values() if v[panel] is not None]
        y = [v[panel] for v in subset]
        out[panel] = {"n": len(y)}
        for style in ("FULL", "SCAFFOLD"):
            for layer in ("layer0", "loop_mean", "loop_layerwise"):
                for metric in ("cosine", "jaccard"):
                    x = [v[style][layer][metric] for v in subset]
                    ok = len(set(x)) > 1 and len(set(y)) > 1
                    out[panel][f"{style}.{layer}.{metric}"] = dict(
                        pearson=correlation(x, y) if ok else None,
                        spearman=correlation(x, y, method="ranked") if ok else None)
    return out


def marker(text):
    s = text.strip()
    return (s in KEYWORDS or bool(re.fullmatch(
        r"[^A-Za-z0-9 ]+|</?[A-Za-z][\w:-]*>?|[A-Za-z][\w:-]*/?>", s)))


def mine(candidates, pieces, routes, py, prose):
    # Compute both pooled-ID and same-layer cosine contrasts for each candidate.
    py, prose = py[1:], prose[1:]
    pooled = np.stack([unit(py.mean(0)), unit(prose.mean(0))], axis=1)
    per_layer = np.stack([unit(py), unit(prose)], axis=2)
    scores = np.empty((len(candidates), 4))
    for start in range(0, len(candidates), 4096):
        ids = candidates[start:start+4096]
        selected = routes[ids, 1:]
        hist = np.zeros((len(ids), 128))
        np.add.at(hist, (np.arange(len(ids))[:, None], selected.reshape(len(ids), -1)), 1)
        chunk = scores[start:start+len(ids)]
        chunk[:, :2] = unit(hist) @ pooled
        aligned = per_layer[np.arange(len(py))[None, :, None], selected]
        chunk[:, 2:] = aligned.sum(axis=2).mean(axis=1) / np.sqrt(8)
    structural = np.array([marker(pieces[i]) for i in candidates])

    def rank(start, only_markers):
        delta = scores[:, start] - scores[:, start+1]
        order = np.argsort(delta, kind="stable")
        if only_markers:
            order = order[structural[order]]

        def pick(indices, n):
            records = []
            for index in indices:
                tid = int(candidates[index])
                piece = pieces[tid]
                if tokenize(piece) != (tid,):
                    continue
                records.append(dict(id=tid, marker=piece, delta=float(delta[index]),
                                    code_cosine=float(scores[index, start]),
                                    prose_cosine=float(scores[index, start+1])))
                if len(records) == n:
                    return records
            raise ValueError("Insufficient verified markers")
        return dict(top35=pick(order[::-1], 35), bottom15=pick(order, 15))

    return dict(printable_ascii_count=len(candidates), marker_count=int(structural.sum()),
                loop_mean=rank(0, True), loop_layerwise=rank(2, True),
                all_ascii_loop_mean=rank(0, False))

def write_summary(result):
    refs, formats = result["references"], result["formats"]
    vocab = result["vocabulary"]
    lines = [
        "Inkling-2-Mini UD-Q4_K_XL static router probe",
        "GGUF dimensions: token_embd.weight Q8_0 [2304,201024], blk.0..23.ffn_gate_inp.weight F32 [2304,128].",
        "Each embedding votes for 8/128 via FFN norm gain and router weights. No expert FFNs read.",
        "Static estimates omit attention, residuals, routing bias and loop updates. They cannot measure live routing.",
        "Loop mean pools expert IDs over blocks 6-17 (3 passes). Layerwise scores compare within each block first.",
    ]
    for label, ref in refs.items():
        lines.append(f"{label} {ref['tokens']} tokens. L0 top 8 {ref['layer0']['top8']}, "
                     f"loop top 8 {ref['loop_mean']['top8']}.")
    comparison = result["prose_vs_python"]
    lines.append("Python vs starter-free prose, cosine/Jaccard: " + ", ".join(
        f"{k} {v['cosine']:.4f}/{v['jaccard']:.4f}" for k, v in comparison.items()))
    lines.append("Prompts use tasks 0-7. Pass8 uses two tasks per category. Pass20 excludes incomplete formats.")
    lines.append("Pass-rate correlations below are Pearson/Spearman vs Python cosine and top-8 Jaccard.")
    for panel, values in result["correlations"].items():
        for kind in ("FULL", "SCAFFOLD"):
            def pair(view, metric):
                entry = values[f"{kind}.{view}.{metric}"]
                return "/".join(f"{x:+.3f}" if x is not None else "NA" for x in entry.values())
            lines.append(f"{panel} n={values['n']} {kind} | " + " | ".join(
                f"{view} cos {pair(view, 'cosine')} J {pair(view, 'jaccard')}"
                for view in ("layer0", "loop_mean", "loop_layerwise")))
    for kind in ("FULL", "SCAFFOLD"):
        best = max(formats, key=lambda name: formats[name][kind]["loop_mean"]["cosine"])
        row = formats[best]
        lines.append(f"Highest {kind} loop cosine: {best} {row[kind]['loop_mean']['cosine']:.5f}, "
                     f"{round(8*row['pass8'])}/8 passed.")
    lines.append(f"Scored {vocab['printable_ascii_count']} printable ASCII tokens, "
                 f"including {vocab['marker_count']} markers. JSON lists 35 highest and 15 lowest per ranking.")
    for label, key in (("Code", "top35"), ("Prose", "bottom15")):
        lines.append(label + " markers by pooled cosine difference: " + ", ".join(
            f"{r['marker']!r} {r['delta']:+.4f}" for r in vocab["loop_mean"][key][:5]))
    lines.append("Small, different cohorts. Router similarity alone does not establish a format advantage.")
    (ROOT / "logs/codex_router_probe.txt").write_text("\n".join(lines) + "\n")



def main():
    meta, tensors = directory()
    arch = meta["general.architecture"]
    config = {k: meta[arch+"."+k] for k in ("block_count", "loop.start", "loop.end",
                                            "loop.count", "expert_count", "expert_used_count")}
    assert config == {"block_count": 24, "loop.start": 6, "loop.end": 18,
                      "loop.count": 3, "expert_count": 128, "expert_used_count": 8}
    inventory = {}
    for name in ["token_embd.weight"] + [f"blk.{i}.ffn_gate_inp.weight" for i in range(24)]:
        info = tensors[name]
        inventory[name] = dict(**info, type={0: "F32", 8: "Q8_0"}[info["type_id"]])
    assert all(v["shape"] == [2304, 128] and v["type"] == "F32"
               for k, v in inventory.items() if k.startswith("blk."))
    decode = byte_decoder()
    pieces = [decode(s) if typ == 1 else "" for s, typ in
              zip(meta["tokenizer.ggml.tokens"], meta["tokenizer.ggml.token_type"], strict=True)]
    tasks = json.loads((ROOT / "bench/tasks.json").read_text())
    refs, formats = samples(tasks, pieces)
    assert len(formats) == 22
    panels, rates = pass_rates(tasks)
    candidates = [i for i, s in enumerate(pieces) if s.strip() and re.fullmatch("[ -~]{1,12}", s)]
    used = set(candidates)
    for sample in [refs, *formats.values()]:
        for seq in sample.values():
            used.update(seq)
    print(f"Projecting {len(used)} distinct rows, {len(candidates)} ASCII candidates", flush=True)
    routes = project(tensors, sorted(used))
    ref_d = {key: distribution(seq, routes) for key, seq in refs.items()}
    py, prose = ref_d["REF_PYTHON"], ref_d["REF_PROSE"]
    references = {key: dict(tokens=len(refs[key]), unique_tokens=len(set(refs[key])),
                            **views(d), loop_by_layer={str(i): summary(row)
                            for i, row in zip(LAYERS[1:], d[1:])})
                  for key, d in ref_d.items()}
    for fmt, samples_by_type in formats.items():
        for style, seq in samples_by_type.items():
            rates[fmt][style] = dict(tokens=len(seq), unique_tokens=len(set(seq)),
                                     **metrics(distribution(seq, routes), py))
            if style == "SCAFFOLD":
                rates[fmt][style]["ids"] = seq
    print("Verifying vocabulary rankings with /tokenize", flush=True)
    vocab = mine(candidates, pieces, routes, py, prose)
    method = dict(
        tokenizer=URL, add_special=False, parse_special=False,
        projection="Static top 8 of gate @ (ffn_norm.weight * dequantized token embedding). "
                   "Common RMS divisor omitted because positive. Zero-based IDs, ties by lower ID. "
                   "No runtime states, token norm, attention, residuals, loop updates, "
                   "expert correction biases or expert FFNs. Does not measure live activations.",
        distribution="Each occurrence gives 1/8 to each selected expert. Normalize by token count.",
        loop_mean="Mean 128-bin distribution over physical layers 6..17. Equal repeated passes "
                  "cancel. IDs may have unrelated meanings across layers.",
        loop_layerwise="Average of 12 within-layer similarities, avoiding cross-layer ID pooling.",
        similarities="Cosine of distributions and Jaccard of their eight most frequent experts vs REF_PYTHON.",
        REF_PYTHON="All 20 reference_solution strings.",
        REF_PROSE="All 20 F0_EN_PROSE user specs without fenced starter code.",
        prompt_task_ids=[t["id"] for t in tasks[:8]],
        FULL="Per task concatenate separately tokenized system and user IDs including starter. No chat wrapper.",
        SCAFFOLD="One copy of each distinct system prompt plus the union of unique user token IDs "
                 "after removing starter. Keep nonblank pieces with non-alphanumeric characters "
                 "after stripping whitespace, uppercase ASCII labels up to 12 characters, or keywords. "
                 "Task punctuation can remain. Split UTF-8 fragments count as non-alphanumeric.",
        keywords=sorted(KEYWORDS),
        evaluation="results/round1_direct.jsonl. Complete panels only, missing pass20 null. "
                   "Pass rates are fractions. Screen differs from first 8 prompts.",
        correlation="Across eligible formats. Spearman uses average tied ranks. Undefined is null.",
        mining="Normal GPT-2 byte-decoded tokens of 1..12 printable ASCII characters, nonblank. "
               "Keep spaces verbatim. Marker subset: punctuation, keywords or tag-like pieces. "
               "Delta = cosine to Python minus cosine to prose. Each reported token verified "
               "standalone with /tokenize. Also report unrestricted ASCII pooled rankings.")
    result = dict(model=MODEL.name, architecture=arch, config=config, tensors=inventory,
                  shape_order="GGUF, fastest dimension first", method=method, pass_panels=panels,
                  projected_token_count=len(used), references=references,
                  prose_vs_python=metrics(prose, py), formats=rates,
                  correlations=correlations(rates), vocabulary=vocab)
    path = ROOT / "probe/router_probe_results.json"
    path.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    write_summary(result)
    print(path)


if __name__ == "__main__":
    main()

