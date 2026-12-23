"""Run live 48-layer (pre + 3 loop passes + post) MoE router tracing on Inkling 2 Mini and analyze pass-by-pass dynamics."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from formats.renderers import FORMAT_REGISTRY

ROOT = Path(__file__).resolve().parents[1]
STAGES = {
    "pre": list(range(0, 6)),
    "pass0": list(range(6, 18)),
    "pass1": list(range(24, 36)),
    "pass2": list(range(36, 48)),
    "post": list(range(18, 24)),
}


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na > 0 and nb > 0 else 0.0


def jaccard(a: list[int], b: list[int]) -> float:
    sa, sb = set(a), set(b)
    return len(sa & sb) / len(sa | sb) if (sa or sb) else 0.0


def tv(a: list[float], b: list[float]) -> float:
    return 0.5 * sum(abs(x - y) for x, y in zip(a, b))


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (dx * dy) if dx * dy > 0 else 0.0


def build_prompts() -> list[dict]:
    tasks = {t["id"]: t for t in json.loads((ROOT / "bench/tasks.json").read_text())}
    rust_tasks = {t["id"]: t for t in json.loads((ROOT / "bench/rust_tasks.json").read_text())}
    extra = json.loads((ROOT / "bench/extra_formats.json").read_text())

    prompts = []
    # Live reference manifolds (keep comfortably < 1500 tokens)
    ref_py = "\n\n".join(tasks[tid]["reference_solution"] for tid in ["algo_01", "bugfix_01", "refactor_02", "agent_01"])
    ref_rs = "\n\n".join(rust_tasks[tid]["reference_solution"] for tid in ["rs_algo_01", "rs_bugfix_01", "rs_refactor_01"])
    ref_prose = "\n\n".join(
        extra[tid]["prose"].split("```")[0].strip() for tid in ["algo_01", "algo_02", "bugfix_01"]
    )
    prompts.append({"id": "REF_PYTHON", "text": ref_py})
    prompts.append({"id": "REF_RUST", "text": ref_rs})
    prompts.append({"id": "REF_PROSE", "text": ref_prose})

    fmts = [
        "F0_EN_PROSE",
        "F0_EN",
        "F14_TRS_REWRITE",
        "F14_PLUS_XML_CLEAN",
        "F23_ROUTER_OPT_TRS",
        "F25_TRS_CLEAN_SYS",
        "F26_TRS_SEMANTIC_ROUTER",
        "F3_HOARE_FORMAL",
        "F5_MINJSON_NATIVE",
        "F8_ALGEBRA_IR",
        "F9_MICROCODE_IR",
    ]
    for tid in ["algo_01", "agent_01"]:
        task = tasks[tid]
        for fmt in fmts:
            sp, up = FORMAT_REGISTRY[fmt](task)
            text = f"{sp}\n\n{up}"
            prompts.append({"id": f"{fmt}::{tid}", "text": text})
    return prompts


def main():
    prompts = build_prompts()
    in_path = ROOT / "probe/live_prompts_in.json"
    out_path = ROOT / "probe/live_router_trace_out.json"
    in_path.write_text(json.dumps(prompts, indent=2))
    print(f"Tracing {len(prompts)} prompts across all 48 logical Inkling layers...", flush=True)

    cmd = [
        str(ROOT / "probe/live_router_trace"),
        str(ROOT / "models/Inkling-2-Mini-UD-Q4_K_XL.gguf"),
        str(in_path),
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    trace = json.loads(out_path.read_text())
    by_id = {p["id"]: p for p in trace["prompts"]}

    ref_py = by_id["REF_PYTHON"]["layers"]
    ref_rs = by_id["REF_RUST"]["layers"]
    ref_pr = by_id["REF_PROSE"]["layers"]

    # Helper to extract stage-averaged metrics
    def stage_metrics(layers: list[dict], stage_ils: list[int]) -> dict:
        cos_py = sum(cosine(layers[i]["expert_freq"], ref_py[i]["expert_freq"]) for i in stage_ils) / len(stage_ils)
        cos_rs = sum(cosine(layers[i]["expert_freq"], ref_rs[i]["expert_freq"]) for i in stage_ils) / len(stage_ils)
        cos_pr = sum(cosine(layers[i]["expert_freq"], ref_pr[i]["expert_freq"]) for i in stage_ils) / len(stage_ils)
        jac_py = sum(jaccard(layers[i]["top8_experts"], ref_py[i]["top8_experts"]) for i in stage_ils) / len(stage_ils)
        h128 = sum(layers[i]["mean_entropy_bits"] for i in stage_ils) / len(stage_ils)
        h8 = sum(layers[i]["mean_selected_entropy_bits"] for i in stage_ils) / len(stage_ils)
        return {
            "cos_py": round(cos_py, 4),
            "cos_rs": round(cos_rs, 4),
            "cos_pr": round(cos_pr, 4),
            "margin_py_pr": round(cos_py - cos_pr, 4),
            "jac_py": round(jac_py, 4),
            "h128": round(h128, 4),
            "h8": round(h8, 4),
        }

    print("\n=== LIVE 3-LOOP MANIFOLD: REF_PYTHON vs REF_RUST vs REF_PROSE ===")
    for st, ils in STAGES.items():
        py_rs = sum(cosine(ref_py[i]["expert_freq"], ref_rs[i]["expert_freq"]) for i in ils) / len(ils)
        py_pr = sum(cosine(ref_py[i]["expert_freq"], ref_pr[i]["expert_freq"]) for i in ils) / len(ils)
        rs_pr = sum(cosine(ref_rs[i]["expert_freq"], ref_pr[i]["expert_freq"]) for i in ils) / len(ils)
        j_py_rs = sum(jaccard(ref_py[i]["top8_experts"], ref_rs[i]["top8_experts"]) for i in ils) / len(ils)
        j_py_pr = sum(jaccard(ref_py[i]["top8_experts"], ref_pr[i]["top8_experts"]) for i in ils) / len(ils)
        print(f"  {st:6s}: cos(Py,Rs)={py_rs:.4f} (J={j_py_rs:.3f})  cos(Py,Prose)={py_pr:.4f} (J={j_py_pr:.3f})  cos(Rs,Prose)={rs_pr:.4f}")

    summary = {"refs": {}, "formats": {}}
    for tid in ["algo_01", "agent_01"]:
        print(f"\n=== LIVE ROUTING BY FORMAT ON {tid} (margin = cos_py - cos_prose; H8 = top-8 selected entropy) ===")
        print(f"{'FORMAT':24s} {'P0_mrg':7s} {'P1_mrg':7s} {'P2_mrg':7s} {'P0->P2':7s} {'P2_cosP':7s} {'P2_Jpy':7s} {'P0_H8':6s} {'P2_H8':6s} {'TV01':6s} {'TV12':6s}")
        print("-" * 100)
        for pid, pdata in by_id.items():
            if not pid.endswith(f"::{tid}"):
                continue
            fmt = pid.split("::")[0]
            ls = pdata["layers"]
            m = {st: stage_metrics(ls, ils) for st, ils in STAGES.items()}
            tv01 = sum(tv(ls[6 + k]["expert_freq"], ls[24 + k]["expert_freq"]) for k in range(12)) / 12
            tv12 = sum(tv(ls[24 + k]["expert_freq"], ls[36 + k]["expert_freq"]) for k in range(12)) / 12
            drift = m["pass2"]["margin_py_pr"] - m["pass0"]["margin_py_pr"]
            summary["formats"].setdefault(fmt, {})[tid] = {"stages": m, "tv01": round(tv01, 4), "tv12": round(tv12, 4)}
            print(
                f"{fmt:24s} {m['pass0']['margin_py_pr']:+7.4f} {m['pass1']['margin_py_pr']:+7.4f} {m['pass2']['margin_py_pr']:+7.4f} "
                f"{drift:+7.4f} {m['pass2']['cos_py']:7.4f} {m['pass2']['jac_py']:7.4f} "
                f"{m['pass0']['h8']:6.3f} {m['pass2']['h8']:6.3f} {tv01:6.4f} {tv12:6.4f}"
            )

    (ROOT / "probe/live_router_analysis.json").write_text(json.dumps(summary, indent=2))
    print("\nSaved -> probe/live_router_analysis.json")


if __name__ == "__main__":
    main()
