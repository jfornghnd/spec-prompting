"""Trace Inkling variants or compare saved live router studies side by side."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from formats.renderers import FORMAT_REGISTRY
from probe.run_live_router_study import STAGES, cosine, jaccard, tv

DEFAULT_BINARY = ROOT / "probe/live_router_trace"
DEFAULT_FORMATS = ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER",
                   "F27_TRS_POLYGLOT_V3", "F28_LANG_NATIVE_SPEC", "F30_ULTRA_COMPACT_DENSE"]
TASKS = ("algo_01", "agent_01")
REFS = ("REF_PYTHON", "REF_RUST", "REF_PROSE")


def build_prompts(formats):
    def load(name):
        return json.loads((ROOT / "bench" / name).read_text())

    tasks = {t["id"]: t for t in load("tasks.json")}
    rust = {t["id"]: t for t in load("rust_tasks.json")}
    extra = load("extra_formats.json")
    refs = [
        [tasks[k]["reference_solution"] for k in ("algo_01", "bugfix_01", "refactor_02", "agent_01")],
        [rust[k]["reference_solution"] for k in ("rs_algo_01", "rs_bugfix_01", "rs_refactor_01")],
        [extra[k]["prose"].split("```")[0].strip() for k in ("algo_01", "algo_02", "bugfix_01")],
    ]
    prompts = [dict(id=name, text="\n\n".join(parts)) for name, parts in zip(REFS, refs)]
    for tid in TASKS:
        for fmt in formats:
            parts = FORMAT_REGISTRY[fmt](tasks[tid])
            prompts.append(dict(id=f"{fmt}::{tid}", text="\n\n".join(parts)))
    return prompts


def analyze(trace, formats):
    by_id = {}
    for prompt in trace["prompts"]:
        layers = {row["il"]: row for row in prompt["layers"]}
        if len(prompt["layers"]) != 48 or set(layers) != set(range(48)):
            raise ValueError(f"Incomplete logical layers for {prompt['id']}")
        by_id[prompt["id"]] = layers

    def summarize(layers):
        stages = {}
        for stage, indices in STAGES.items():
            def mean(fn):
                return sum(fn(i) for i in indices) / len(indices)

            def similarity(ref):
                return mean(lambda i: cosine(layers[i]["expert_freq"], by_id[ref][i]["expert_freq"]))

            py, rs, pr = map(similarity, REFS)
            values = dict(cos_py=py, cos_rs=rs, cos_pr=pr, margin_py_pr=py-pr,
                          jac_py=mean(lambda i: jaccard(layers[i]["top8_experts"],
                                                        by_id["REF_PYTHON"][i]["top8_experts"])),
                          h8=mean(lambda i: layers[i]["mean_selected_entropy_bits"]),
                          h128=mean(lambda i: layers[i]["mean_entropy_bits"]))
            stages[stage] = {k: round(v, 4) for k, v in values.items()}

        def shift(a, b):
            pairs = zip(STAGES[a], STAGES[b], strict=True)
            total = sum(tv(layers[i]["expert_freq"], layers[j]["expert_freq"]) for i, j in pairs)
            return round(total / len(STAGES[a]), 4)

        return dict(stages=stages, tv01=shift("pass0", "pass1"), tv12=shift("pass1", "pass2"))

    return dict(refs={ref: summarize(by_id[ref]) for ref in REFS},
                formats={fmt: {tid: summarize(by_id[f"{fmt}::{tid}"]) for tid in TASKS}
                         for fmt in formats})


def trace_variant(args):
    formats = list(dict.fromkeys(args.formats))
    prompts = build_prompts(formats)
    # The stock three-argument tracer explicitly requests 16 OpenMP workers.
    # OMP_NUM_THREADS alone cannot override its num_threads clause.
    env = dict(os.environ, OMP_THREAD_LIMIT=str(args.threads), OMP_NUM_THREADS=str(args.threads))
    if args.binary.resolve() == DEFAULT_BINARY and args.threads > 16:
        print("Stock tracer is limited to 16 threads.", file=sys.stderr)
    with tempfile.TemporaryDirectory(prefix="router-") as tmp:
        src, dst = Path(tmp, "prompts.json"), Path(tmp, "trace.json")
        src.write_text(json.dumps(prompts))
        subprocess.run([args.binary.resolve(), args.model, src, dst], env=env, check=True)
        trace = json.loads(dst.read_text())
    result = analyze(trace, formats)
    result.update(tag=args.tag, model=str(args.model), binary=str(args.binary),
                  threads=args.threads, tracer_threads=trace.get("n_threads"),
                  thread_limit=min(args.threads, trace.get("n_threads", args.threads)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"{args.tag} saved {len(prompts)} prompt summaries to {args.out}")


def compare(paths):
    studies = [json.loads(p.read_text()) for p in paths]
    names = [s.get("tag") or p.stem for s, p in zip(studies, paths)]
    labels = [f"{n} [{i+1}]" if names.count(n) > 1 else n for i, n in enumerate(names)]
    pairs = dict.fromkeys((fmt, tid) for s in studies for fmt, tasks in s["formats"].items()
                          for tid in tasks)
    widths = [max(9, len(n)) for n in labels]

    def row(label, cells):
        print(f"{label:<22} " + "  ".join(str(v).rjust(w) for w, v in zip(widths, cells)))

    for fmt, tid in pairs:
        entries = [s["formats"].get(fmt, {}).get(tid) for s in studies]
        print(f"\n{fmt} / {tid}")
        row("metric", labels)
        for stage in STAGES:
            for metric in ("margin_py_pr", "h8", "h128"):
                values = [f"{e['stages'][stage][metric]:.4f}" if e else "-" for e in entries]
                row(f"{stage.replace('pass', 'p')}.{metric}", values)
        for metric in ("tv01", "tv12"):
            row(metric, [f"{e[metric]:.4f}" if e else "-" for e in entries])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=DEFAULT_BINARY)
    parser.add_argument("--model", type=Path, metavar="GGUF")
    parser.add_argument("--tag")
    parser.add_argument("--threads", type=int, default=16, help="OpenMP cap (stock tracer maximum 16)")
    parser.add_argument("--formats", nargs="+", default=DEFAULT_FORMATS)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--compare", nargs="+", type=Path, metavar="JSON")
    args = parser.parse_args()
    if args.compare:
        if len(args.compare) < 2:
            parser.error("--compare requires at least two analysis files")
        compare(args.compare)
        return
    if not (args.model and args.tag and args.out):
        parser.error("tracing requires --model, --tag and --out")
    if args.threads < 1:
        parser.error("--threads must be positive")
    if unknown := set(args.formats) - FORMAT_REGISTRY.keys():
        parser.error(f"Unknown formats {sorted(unknown)}")
    trace_variant(args)


if __name__ == "__main__":
    main()
