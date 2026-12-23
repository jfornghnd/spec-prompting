"""Master 13-Language, Multi-Cluster, Multi-Model Statistical Audit.

Reads all harvested JSONL files in results/, strictly filters finish_reason != 'error',
deduplicates cleanly by (model_tag, format, task_id, seed/trial), and produces:
  - results/master_13lang_audit.md
  - results/master_13lang_audit.json

Covers:
  1. Flagship + Frontier + Small-Dense 13-Language Cross-Model Matrix
  2. Frontier Cloud (Helium-Low/Med, Neon-Low/Med) Accuracy + Thinking-Token + Latency Pareto Scaling
  3. Local 30B Reasoning-Effort Curve (Muse-Glimmer-1.5-30B Laptop low vs medium)
  4. 4B -> 35B Small-to-Flagship Capacity-Inversion Scaling Law (CL-62 Py, Poly8, Tauri v2)
  5. Architecture & Quantization Ablations (Base vs Coder 27B, Ternary 1.76-bit Recovery, GPT-OSS-20B, Nemotron Mamba-2 SSM)
  6. 4-Lab Optical Pixel-Prompting (PNG vs BMP)
  7. Exact Task-Cluster Permutation Tests & 95% Bootstrap CIs
"""
from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS = REPO_ROOT / "results"


def load_rows(paths: List[str], suite_filter: Optional[str] = None,
              lang_prefix: Optional[str] = None,
              exclude_lang_prefix: Optional[str] = None) -> List[Dict[str, Any]]:
    seen: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    for rel in paths:
        p = RESULTS / rel
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("finish_reason") == "error":
                continue
            if suite_filter and r.get("suite") != suite_filter:
                continue
            tid = r.get("task_id", "")
            if lang_prefix and not tid.startswith(lang_prefix):
                continue
            if exclude_lang_prefix and tid.startswith(exclude_lang_prefix):
                continue
            k = (
                r.get("model_tag", ""),
                r.get("reasoning_effort", r.get("effort", "")),
                r.get("img_format", r.get("image_format", "")),
                r.get("format", ""),
                tid,
                r.get("seed", r.get("trial", 0)),
            )
            seen[k] = r
    return list(seen.values())


def fmt_stats(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    by_f: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_f[r["format"]].append(r)
    out: Dict[str, Dict[str, Any]] = {}
    for f, rs in sorted(by_f.items()):
        n = len(rs)
        p = sum(1 for r in rs if r.get("passed"))
        th = [r.get("thinking_tokens", r.get("reasoning_chars", 0)) or 0 for r in rs]
        ot = [r.get("output_tokens", r.get("completion_tokens", 0)) or 0 for r in rs]
        el = [r.get("elapsed_s", 0) or 0 for r in rs]
        out[f] = {
            "passed": p,
            "n": n,
            "rate": round(100.0 * p / n, 2) if n else 0.0,
            "avg_think": round(sum(th) / n, 1) if n else 0.0,
            "avg_out": round(sum(ot) / n, 1) if n else 0.0,
            "avg_s": round(sum(el) / n, 2) if n else 0.0,
        }
    return out


def cluster_permutation_test(
    rows: List[Dict[str, Any]], fmt_a: str, fmt_b: str = "F0_EN_PROSE", n_perm: int = 10000, seed: int = 42
) -> Dict[str, Any]:
    """Paired task-cluster sign-flip permutation test + bootstrap 95% CI on per-task pass-rate diffs."""
    by_task_a: Dict[str, List[int]] = defaultdict(list)
    by_task_b: Dict[str, List[int]] = defaultdict(list)
    for r in rows:
        tid = r["task_id"]
        if r["format"] == fmt_a:
            by_task_a[tid].append(1 if r.get("passed") else 0)
        elif r["format"] == fmt_b:
            by_task_b[tid].append(1 if r.get("passed") else 0)
    common = sorted(set(by_task_a) & set(by_task_b))
    if not common:
        return {"n_tasks": 0, "delta_pp": 0.0, "p_two_sided": 1.0, "ci95": [0.0, 0.0]}
    diffs = [
        100.0 * (sum(by_task_a[t]) / len(by_task_a[t]) - sum(by_task_b[t]) / len(by_task_b[t]))
        for t in common
    ]
    obs = sum(diffs) / len(diffs)
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_perm):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)
        if abs(s) >= abs(obs) - 1e-12:
            ge += 1
    p_val = (ge + 1) / (n_perm + 1)
    # Cluster bootstrap CI
    boots = []
    m = len(diffs)
    for _ in range(4000):
        boots.append(sum(diffs[rng.randrange(m)] for _ in range(m)) / m)
    boots.sort()
    ci = [round(boots[int(0.025 * len(boots))], 2), round(boots[int(0.975 * len(boots))], 2)]
    return {
        "n_tasks": m,
        "delta_pp": round(obs, 2),
        "p_two_sided": round(p_val, 4),
        "ci95": ci,
    }


def cluster_metric_permutation_test(
    rows: List[Dict[str, Any]], fmt_a: str, metric: str = "thinking_tokens", fmt_b: str = "F0_EN_PROSE", n_perm: int = 10000, seed: int = 42
) -> Dict[str, Any]:
    """Paired task-cluster sign-flip permutation test on a continuous metric (thinking tokens, latency, reasoning chars)."""
    by_task_a: Dict[str, List[float]] = defaultdict(list)
    by_task_b: Dict[str, List[float]] = defaultdict(list)
    for r in rows:
        tid = r["task_id"]
        v = r.get(metric)
        if v is None:
            continue
        if r["format"] == fmt_a:
            by_task_a[tid].append(float(v))
        elif r["format"] == fmt_b:
            by_task_b[tid].append(float(v))
    common = sorted(set(by_task_a) & set(by_task_b))
    if not common:
        return {"n_tasks": 0, "mean_a": 0.0, "mean_b": 0.0, "pct_change": 0.0, "p_two_sided": 1.0}
    means_a = [sum(by_task_a[t]) / len(by_task_a[t]) for t in common]
    means_b = [sum(by_task_b[t]) / len(by_task_b[t]) for t in common]
    diffs = [a - b for a, b in zip(means_a, means_b)]
    obs = sum(diffs) / len(diffs)
    ma = sum(means_a) / len(means_a)
    mb = sum(means_b) / len(means_b)
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_perm):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)
        if abs(s) >= abs(obs) - 1e-12:
            ge += 1
    p_val = (ge + 1) / (n_perm + 1)
    pct = 100.0 * (ma - mb) / mb if mb else 0.0
    digits = 4 if (abs(ma) < 1.0 and abs(mb) < 1.0) else 1
    return {
        "n_tasks": len(common),
        "mean_a": round(ma, digits),
        "mean_b": round(mb, digits),
        "pct_change": round(pct, 1),
        "p_two_sided": round(p_val, 4),
    }


def best_structured(stats: Dict[str, Dict[str, Any]]) -> Tuple[str, Dict[str, Any]]:
    cands = [(f, s) for f, s in stats.items() if f != "F0_EN_PROSE" and s["n"] > 0]
    if not cands:
        return ("NONE", {"rate": 0.0, "passed": 0, "n": 0})
    # Tie-break by lower avg_think, then lower avg_out
    cands.sort(key=lambda kv: (-kv[1]["rate"], kv[1]["avg_think"], kv[1]["avg_out"]))
    return cands[0]


def short_fmt(f: str) -> str:
    m = {
        "F0_EN_PROSE": "F0_Prose",
        "F3_HOARE_FORMAL": "F3_Hoare",
        "F14_TRS_REWRITE": "F14_TRS",
        "F26_TRS_SEMANTIC_ROUTER": "F26_Router",
        "F27_TYPE_STATE_CONTRACT": "F27_TypeSt",
        "F28_LANG_NATIVE_SPEC": "F28_Native",
        "F29_DIFF_PATCH_TRS": "F29_Diff",
        "F30_EBNF_AXIOM_COMPACT": "F30_EBNF",
        "F31_ASSERTION_TABLE_SPEC": "F31_Assert",
        "F32_STACK_VM_BYTECODE_SPEC": "F32_StackVM",
        "F33_GRAPH_ADJACENCY_SPEC": "F33_Graph",
        "F34_PROLOG_HORN_CLAUSES": "F34_Prolog",
        "F35_REGEX_AUTOMATA_CONTRACT": "F35_Automata",
        "F36_MATHEMATICAL_PIECEWISE": "F36_Piecewise",
        "F7_YAML_SPEC": "F7_YAML",
    }
    return m.get(f, f)


def _bh_adjust(pvals: List[float]) -> List[float]:
    m = len(pvals)
    if not m:
        return []
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [1.0] * m
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        i = order[rank_idx]
        val = min(prev, pvals[i] * m / (rank_idx + 1))
        adj[i] = round(min(1.0, val), 4)
        prev = adj[i]
    return adj


def _holm_adjust(pvals: List[float]) -> List[float]:
    m = len(pvals)
    if not m:
        return []
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [1.0] * m
    prev = 0.0
    for rank_idx, i in enumerate(order):
        val = max(prev, pvals[i] * (m - rank_idx))
        adj[i] = round(min(1.0, val), 4)
        prev = adj[i]
    return adj


def fmt_p(p: float) -> str:
    return "<0.001" if p < 0.001 else f"{p:.4f}"


def main() -> None:
    report: Dict[str, Any] = {}
    md: List[str] = []
    md.append("# Master 13-Language Statistical Audit\n")

    # ------------------------------------------------------------------
    # 1. Poly8 (8 New Languages) Full Cross-Model Matrix
    # ------------------------------------------------------------------
    poly8_models = [
        ("Neon-Medium (Frontier)", ["neon_medium_poly8.jsonl"]),
        ("Neon-Low (Frontier)", ["neon_low_poly8.jsonl"]),
        ("Helium-Medium (Frontier)", ["helium_medium_poly8.jsonl"]),
        ("Helium-Low (Frontier)", ["helium_low_poly8.jsonl"]),
        ("GPT-6.2-Sol-Medium (Frontier)", ["codex_sol_medium_poly8.jsonl"]),
        ("GPT-6.2-Sol-Low (Frontier)", ["codex_sol_low_poly8.jsonl"]),
        ("GPT-6.1-Terra-Medium (Frontier)", ["codex_terra_medium_poly8.jsonl"]),
        ("GPT-6.1-Terra-Low (Frontier)", ["codex_terra_low_poly8.jsonl"]),
        ("Grok-4.7-Medium (Frontier)", ["grok_47_medium_poly8.jsonl"]),
        ("Grok-4.7-Low (Frontier)", ["grok_47_low_poly8.jsonl"]),
        ("Grok-4.6-Medium (Frontier)", ["grok_46_medium_poly8.jsonl"]),
        ("Grok-4.6-Low (Frontier)", ["grok_46_low_poly8.jsonl"]),
        ("Claude-Opus-5.6-Medium (Frontier)", ["claude_opus56_medium_poly8.jsonl"]),
        ("Claude-Opus-5.6-Low (Frontier)", ["claude_opus56_low_poly8.jsonl"]),
        ("Claude-Sonnet-5.6-Medium (Frontier)", ["claude_sonnet56_medium_poly8.jsonl"]),
        ("Claude-Sonnet-5.6-Low (Frontier)", ["claude_sonnet56_low_poly8.jsonl"]),
        ("Claude-Opus-5.5-Medium (Frontier)", ["claude_opus55_medium_poly8.jsonl"]),
        ("Claude-Opus-5.5-Low (Frontier)", ["claude_opus55_low_poly8.jsonl"]),
        ("Claude-Sonnet-5.5-Medium (Frontier)", ["claude_sonnet55_medium_poly8.jsonl"]),
        ("Claude-Sonnet-5.5-Low (Frontier)", ["claude_sonnet55_low_poly8.jsonl"]),
        ("Muse-Glimmer-1.5-30B-Dense", ["poly8_muse_glimmer_30b_t06.jsonl"]),
        ("Qwen3.8-27B-Base", ["poly8_qwen38_27b_base_t06.jsonl"]),
        ("Qwen3.8-27B-Coder", ["poly8_qwen38_27b_coder_t06.jsonl"]),
        ("Qwen4-35B-A3B", ["poly8_qwen4_35b_t06.jsonl"]),
        ("Gemma4-26B-A4B", ["poly8_gemma4_26b_t06.jsonl"]),
        ("Swift-Inkling-2-Mini", ["poly8_swift_inkling_t06.jsonl"]),
        ("Inkling-2-Mini", ["poly8_inkling_2_mini_t06.jsonl"]),
        ("Zero-Cool-Mini", ["poly8_zero_cool_mini_t06.jsonl"]),
        ("Ternary-Bonsai-2.5-27B", ["poly8_bonsai_27b_t06.jsonl"]),
        ("GPT-OSS-20B-MoE", ["poly8_gptoss_20b_t06.jsonl"]),
        ("Gemma4-12B-Dense", ["poly8_gemma4_12b_dense_t06.jsonl"]),
        ("Qwen2.5-Coder-14B", ["poly8_qwen25_coder_14b_t06.jsonl"]),
        ("Qwen3-14B-Dense", ["poly8_qwen3_14b_dense_t06.jsonl"]),
        ("Qwen3-8B-Dense", ["poly8_qwen3_8b_dense_t06.jsonl"]),
        ("Gemma4-E4B-Dense", ["poly8_gemma4_e4b_dense_t06.jsonl"]),
        ("Qwen3-4B-Dense", ["poly8_qwen3_4b_dense_t06.jsonl"]),
        ("Nemotron-Cascade-3-30B-A3B", ["poly8_nemotron_cascade3_30b_t06.jsonl"]),
    ]
    md.append("## 1. Poly8 (8 Languages: C++20, Go, TS/Node, React, Three.js, PostgreSQL 16, Java 21, Bash 5)\n")
    md.append("| Model | N | Prose | F14 | F26 | F28 | F34 | F36 | Best Struct | Delta vs Prose | p-val (best) |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|")
    poly8_out: Dict[str, Any] = {}
    all_poly8_local_rows: List[Dict[str, Any]] = []
    all_poly8_frontier_rows: List[Dict[str, Any]] = []
    for name, files in poly8_models:
        rows = load_rows(files)
        if not rows:
            continue
        st = fmt_stats(rows)
        if "Frontier" in name:
            all_poly8_frontier_rows.extend(rows)
        else:
            all_poly8_local_rows.extend(rows)
        pr = st.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        bf, bs = best_structured(st)
        perm = cluster_permutation_test(rows, bf, "F0_EN_PROSE") if bf != "NONE" else {"p_two_sided": 1.0}
        poly8_out[name] = {"n": len(rows), "formats": st, "best_struct": bf, "delta_pp": round(bs["rate"] - pr, 2), "perm": perm}
        def _g(f: str) -> str:
            return f"{st[f]['rate']:.1f}%" if f in st else "—"
        md.append(
            f"| {name} | {len(rows)} | {_g('F0_EN_PROSE')} | {_g('F14_TRS_REWRITE')} | {_g('F26_TRS_SEMANTIC_ROUTER')} | "
            f"{_g('F28_LANG_NATIVE_SPEC')} | {_g('F34_PROLOG_HORN_CLAUSES')} | {_g('F36_MATHEMATICAL_PIECEWISE')} | "
            f"**{short_fmt(bf)} ({bs['rate']:.1f}%)** | **{bs['rate']-pr:+.1f} pp** | {perm['p_two_sided']:.4f} |"
        )
    report["poly8"] = poly8_out

    # Per-language pooled breakdown across local models on Poly8
    md.append("\n### Poly8 Per-Language Pooled Breakdown (All Local Models)\n")
    md.append("| Language | N | Prose | F14 | F26 | F28 | F34 | F36 | Best vs Prose |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    poly8_langs = sorted({r.get("lang", r["task_id"].split("_")[0]) for r in all_poly8_local_rows})
    poly8_lang_out: Dict[str, Any] = {}
    for lg in poly8_langs:
        lrows = [r for r in all_poly8_local_rows if r.get("lang", r["task_id"].split("_")[0]) == lg]
        st = fmt_stats(lrows)
        pr = st.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        bf, bs = best_structured(st)
        poly8_lang_out[lg] = {"n": len(lrows), "formats": st, "best_struct": bf, "delta_pp": round(bs["rate"] - pr, 2)}
        def _gl(f: str) -> str:
            return f"{st[f]['rate']:.1f}%" if f in st else "—"
        md.append(
            f"| {lg} | {len(lrows)} | {_gl('F0_EN_PROSE')} | {_gl('F14_TRS_REWRITE')} | {_gl('F26_TRS_SEMANTIC_ROUTER')} | "
            f"{_gl('F28_LANG_NATIVE_SPEC')} | {_gl('F34_PROLOG_HORN_CLAUSES')} | {_gl('F36_MATHEMATICAL_PIECEWISE')} | "
            f"**{short_fmt(bf)} ({bs['rate']-pr:+.1f} pp)** |"
        )
    report["poly8_by_lang_local"] = poly8_lang_out

    # ------------------------------------------------------------------
    # 2. Tauri v2 (Poly9: Rust <-> TS IPC) Cross-Model Matrix
    # ------------------------------------------------------------------
    tauri_models = [
        ("Neon-Medium (Frontier)", ["neon_medium_tauri_v2.jsonl"]),
        ("Neon-Low (Frontier)", ["neon_low_tauri_v2.jsonl"]),
        ("Helium-Medium (Frontier)", ["helium_medium_tauri_v2_v2.jsonl"]),
        ("Helium-Low (Frontier)", ["helium_low_tauri_v2_v2.jsonl"]),
        ("GPT-6.2-Sol-Medium (Frontier)", ["codex_sol_medium_tauri_v2.jsonl"]),
        ("GPT-6.2-Sol-Low (Frontier)", ["codex_sol_low_tauri_v2.jsonl"]),
        ("GPT-6.1-Terra-Medium (Frontier)", ["codex_terra_medium_tauri_v2.jsonl"]),
        ("GPT-6.1-Terra-Low (Frontier)", ["codex_terra_low_tauri_v2.jsonl"]),
        ("Grok-4.7-Medium (Frontier)", ["grok_47_medium_tauri_v2.jsonl"]),
        ("Grok-4.7-Low (Frontier)", ["grok_47_low_tauri_v2.jsonl"]),
        ("Grok-4.6-Medium (Frontier)", ["grok_46_medium_tauri_v2.jsonl"]),
        ("Grok-4.6-Low (Frontier)", ["grok_46_low_tauri_v2.jsonl"]),
        ("Claude-Opus-5.6-Medium (Frontier)", ["claude_opus56_medium_tauri_v2.jsonl"]),
        ("Claude-Opus-5.6-Low (Frontier)", ["claude_opus56_low_tauri_v2.jsonl"]),
        ("Claude-Sonnet-5.6-Medium (Frontier)", ["claude_sonnet56_medium_tauri_v2.jsonl"]),
        ("Claude-Sonnet-5.6-Low (Frontier)", ["claude_sonnet56_low_tauri_v2.jsonl"]),
        ("Claude-Opus-5.5-Medium (Frontier)", ["claude_opus55_medium_tauri_v2.jsonl"]),
        ("Claude-Opus-5.5-Low (Frontier)", ["claude_opus55_low_tauri_v2.jsonl"]),
        ("Claude-Sonnet-5.5-Medium (Frontier)", ["claude_sonnet55_medium_tauri_v2.jsonl"]),
        ("Claude-Sonnet-5.5-Low (Frontier)", ["claude_sonnet55_low_tauri_v2.jsonl"]),
        ("Muse-Glimmer-1.5-30B-Dense", ["poly9_tauri_muse_glimmer_30b_t06.jsonl"]),
        ("Qwen3.8-27B-Base", ["poly9_tauri_qwen38_27b_base_t06.jsonl"]),
        ("Qwen3.8-27B-Coder", ["poly9_tauri_qwen38_27b_coder_t06.jsonl"]),
        ("Qwen4-35B-A3B", ["poly9_tauri_qwen4_35b_t06.jsonl"]),
        ("Gemma4-26B-A4B", ["poly9_tauri_gemma4_26b_t06.jsonl"]),
        ("Swift-Inkling-2-Mini", ["poly9_tauri_swift_inkling_t06.jsonl"]),
        ("Inkling-2-Mini", ["poly9_tauri_inkling_2_mini_t06.jsonl"]),
        ("Zero-Cool-Mini", ["poly9_tauri_zero_cool_mini_t06.jsonl"]),
        ("Ternary-Bonsai-2.5-27B", ["poly9_tauri_bonsai_27b_t06.jsonl"]),
        ("GPT-OSS-20B-MoE", ["poly9_tauri_gptoss_20b_t06.jsonl"]),
        ("Gemma4-12B-Dense", ["poly9_tauri_gemma4_12b_dense_t06.jsonl"]),
        ("Qwen2.5-Coder-14B", ["poly9_tauri_qwen25_coder_14b_t06.jsonl"]),
        ("Qwen3-14B-Dense", ["poly9_tauri_qwen3_14b_dense_t06.jsonl"]),
        ("Qwen3-8B-Dense", ["poly9_tauri_qwen3_8b_dense_t06.jsonl"]),
        ("Gemma4-E4B-Dense", ["poly9_tauri_gemma4_e4b_dense_t06.jsonl"]),
        ("Qwen3-4B-Dense", ["poly9_tauri_qwen3_4b_dense_t06.jsonl"]),
        ("Nemotron-Cascade-3-30B-A3B", ["poly9_tauri_nemotron_cascade3_30b_t06.jsonl"]),
    ]
    md.append("\n## 2. Tauri v2 (Poly9: Headless Rust <-> TypeScript IPC)\n")
    md.append("| Model | N | Prose | F14 | F26 | F28 | F34 | F36 | Best Struct | Delta vs Prose |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---|---:|")
    tauri_out: Dict[str, Any] = {}
    for name, files in tauri_models:
        rows = load_rows(files)
        if not rows:
            continue
        st = fmt_stats(rows)
        pr = st.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        bf, bs = best_structured(st)
        tauri_out[name] = {"n": len(rows), "formats": st, "best_struct": bf, "delta_pp": round(bs["rate"] - pr, 2)}
        def _gt(f: str) -> str:
            return f"{st[f]['rate']:.1f}%" if f in st else "—"
        md.append(
            f"| {name} | {len(rows)} | {_gt('F0_EN_PROSE')} | {_gt('F14_TRS_REWRITE')} | {_gt('F26_TRS_SEMANTIC_ROUTER')} | "
            f"{_gt('F28_LANG_NATIVE_SPEC')} | {_gt('F34_PROLOG_HORN_CLAUSES')} | {_gt('F36_MATHEMATICAL_PIECEWISE')} | "
            f"**{short_fmt(bf)} ({bs['rate']:.1f}%)** | **{bs['rate']-pr:+.1f} pp** |"
        )
    report["tauri_v2"] = tauri_out

    # ------------------------------------------------------------------
    # 3. Frontier Cloud (Helium-Low/Med & Neon-Low/Med) Full Pareto Table
    # ------------------------------------------------------------------
    frontier_suites = [
        ("Helium-Low | 4-Suite Core (Py20+Rust6+SQL6+JS6)", "helium_low_4suites_3trials.jsonl", None),
        ("Helium-Medium | 4-Suite Core (Py20+Rust6+SQL6+JS6)", "helium_medium_4suites_3trials.jsonl", None),
        ("Helium-Low | Held-Out Py12", "helium_low_heldout12.jsonl", None),
        ("Helium-Medium | Held-Out Py12", "helium_medium_heldout12.jsonl", None),
        ("Helium-Low | Poly8 (8 Languages)", "helium_low_poly8.jsonl", None),
        ("Helium-Medium | Poly8 (8 Languages)", "helium_medium_poly8.jsonl", None),
        ("Helium-Low | Tauri v2", "helium_low_tauri_v2_v2.jsonl", None),
        ("Helium-Medium | Tauri v2", "helium_medium_tauri_v2_v2.jsonl", None),
        ("Neon-Low | 4-Suite Core", "neon_low_4suites_3trials.jsonl", None),
        ("Neon-Medium | 4-Suite Core", "neon_medium_4suites_3trials.jsonl", None),
        ("Neon-Low | Poly8 (8 Languages)", "neon_low_poly8.jsonl", None),
        ("Neon-Medium | Poly8 (8 Languages)", "neon_medium_poly8.jsonl", None),
        ("Neon-Low | Tauri v2", "neon_low_tauri_v2.jsonl", None),
        ("Neon-Medium | Tauri v2", "neon_medium_tauri_v2.jsonl", None),
        ("GPT-6.1-Terra-Low | 4-Suite Core", "codex_terra_low_4suites.jsonl", None),
        ("GPT-6.1-Terra-Medium | 4-Suite Core", "codex_terra_medium_4suites.jsonl", None),
        ("GPT-6.1-Terra-Low | Poly8 (8 Languages)", "codex_terra_low_poly8.jsonl", None),
        ("GPT-6.1-Terra-Medium | Poly8 (8 Languages)", "codex_terra_medium_poly8.jsonl", None),
        ("GPT-6.1-Terra-Low | Tauri v2", "codex_terra_low_tauri_v2.jsonl", None),
        ("GPT-6.1-Terra-Medium | Tauri v2", "codex_terra_medium_tauri_v2.jsonl", None),
        ("GPT-6.2-Sol-Low | 4-Suite Core", "codex_sol_low_4suites.jsonl", None),
        ("GPT-6.2-Sol-Medium | 4-Suite Core", "codex_sol_medium_4suites.jsonl", None),
        ("GPT-6.2-Sol-Low | Poly8 (8 Languages)", "codex_sol_low_poly8.jsonl", None),
        ("GPT-6.2-Sol-Medium | Poly8 (8 Languages)", "codex_sol_medium_poly8.jsonl", None),
        ("GPT-6.2-Sol-Low | Tauri v2", "codex_sol_low_tauri_v2.jsonl", None),
        ("GPT-6.2-Sol-Medium | Tauri v2", "codex_sol_medium_tauri_v2.jsonl", None),
        ("Grok-4.7-Low | 4-Suite Core", "grok_47_low_4suites.jsonl", None),
        ("Grok-4.7-Medium | 4-Suite Core", "grok_47_medium_4suites.jsonl", None),
        ("Grok-4.7-Low | Poly8 (8 Languages)", "grok_47_low_poly8.jsonl", None),
        ("Grok-4.7-Medium | Poly8 (8 Languages)", "grok_47_medium_poly8.jsonl", None),
        ("Grok-4.7-Low | Tauri v2", "grok_47_low_tauri_v2.jsonl", None),
        ("Grok-4.7-Medium | Tauri v2", "grok_47_medium_tauri_v2.jsonl", None),
        ("Grok-4.6-Low | 4-Suite Core", "grok_46_low_4suites.jsonl", None),
        ("Grok-4.6-Medium | 4-Suite Core", "grok_46_medium_4suites.jsonl", None),
        ("Grok-4.6-Low | Poly8 (8 Languages)", "grok_46_low_poly8.jsonl", None),
        ("Grok-4.6-Medium | Poly8 (8 Languages)", "grok_46_medium_poly8.jsonl", None),
        ("Grok-4.6-Low | Tauri v2", "grok_46_low_tauri_v2.jsonl", None),
        ("Grok-4.6-Medium | Tauri v2", "grok_46_medium_tauri_v2.jsonl", None),
        ("Claude-Opus-5.6-Low | 4-Suite Core", "claude_opus56_low_4suites.jsonl", None),
        ("Claude-Opus-5.6-Medium | 4-Suite Core", "claude_opus56_medium_4suites.jsonl", None),
        ("Claude-Opus-5.6-Low | Poly8 (8 Languages)", "claude_opus56_low_poly8.jsonl", None),
        ("Claude-Opus-5.6-Medium | Poly8 (8 Languages)", "claude_opus56_medium_poly8.jsonl", None),
        ("Claude-Opus-5.6-Low | Tauri v2", "claude_opus56_low_tauri_v2.jsonl", None),
        ("Claude-Opus-5.6-Medium | Tauri v2", "claude_opus56_medium_tauri_v2.jsonl", None),
        ("Claude-Sonnet-5.6-Low | 4-Suite Core", "claude_sonnet56_low_4suites.jsonl", None),
        ("Claude-Sonnet-5.6-Medium | 4-Suite Core", "claude_sonnet56_medium_4suites.jsonl", None),
        ("Claude-Sonnet-5.6-Low | Poly8 (8 Languages)", "claude_sonnet56_low_poly8.jsonl", None),
        ("Claude-Sonnet-5.6-Medium | Poly8 (8 Languages)", "claude_sonnet56_medium_poly8.jsonl", None),
        ("Claude-Sonnet-5.6-Low | Tauri v2", "claude_sonnet56_low_tauri_v2.jsonl", None),
        ("Claude-Sonnet-5.6-Medium | Tauri v2", "claude_sonnet56_medium_tauri_v2.jsonl", None),
        ("Claude-Opus-5.5-Low | 4-Suite Core", "claude_opus55_low_4suites.jsonl", None),
        ("Claude-Opus-5.5-Medium | 4-Suite Core", "claude_opus55_medium_4suites.jsonl", None),
        ("Claude-Opus-5.5-Low | Poly8 (8 Languages)", "claude_opus55_low_poly8.jsonl", None),
        ("Claude-Opus-5.5-Medium | Poly8 (8 Languages)", "claude_opus55_medium_poly8.jsonl", None),
        ("Claude-Opus-5.5-Low | Tauri v2", "claude_opus55_low_tauri_v2.jsonl", None),
        ("Claude-Opus-5.5-Medium | Tauri v2", "claude_opus55_medium_tauri_v2.jsonl", None),
        ("Claude-Sonnet-5.5-Low | 4-Suite Core", "claude_sonnet55_low_4suites.jsonl", None),
        ("Claude-Sonnet-5.5-Medium | 4-Suite Core", "claude_sonnet55_medium_4suites.jsonl", None),
        ("Claude-Sonnet-5.5-Low | Poly8 (8 Languages)", "claude_sonnet55_low_poly8.jsonl", None),
        ("Claude-Sonnet-5.5-Medium | Poly8 (8 Languages)", "claude_sonnet55_medium_poly8.jsonl", None),
        ("Claude-Sonnet-5.5-Low | Tauri v2", "claude_sonnet55_low_tauri_v2.jsonl", None),
        ("Claude-Sonnet-5.5-Medium | Tauri v2", "claude_sonnet55_medium_tauri_v2.jsonl", None),
    ]
    md.append("\n## 3. Frontier Cloud Reasoning-Token & Latency Pareto Scaling (Helium & Neon)\n")
    md.append("| Model & Suite | N | Prose Acc | Best Struct Acc | Prose Think | Best Struct Think | Think Delta | Prose Lat(s) | Best Lat(s) |")
    md.append("|---|---:|---:|---|---:|---:|---:|---:|---:|")
    frontier_out: Dict[str, Any] = {}
    for label, fname, sf in frontier_suites:
        rows = load_rows([fname], suite_filter=sf)
        if not rows:
            continue
        st = fmt_stats(rows)
        pr = st.get("F0_EN_PROSE", {"rate": 0, "avg_think": 1, "avg_s": 0})
        bf, bs = best_structured(st)
        th_delta = 100.0 * (bs["avg_think"] - pr["avg_think"]) / max(pr["avg_think"], 1.0)
        frontier_out[label] = {"n": len(rows), "formats": st, "best_struct": bf, "think_delta_pct": round(th_delta, 1)}
        md.append(
            f"| {label} | {len(rows)} | {pr['rate']:.1f}% | **{short_fmt(bf)} {bs['rate']:.1f}%** ({bs['rate']-pr['rate']:+.1f} pp) | "
            f"{pr['avg_think']:.0f} | {bs['avg_think']:.0f} | **{th_delta:+.1f}%** | {pr['avg_s']:.1f} | {bs['avg_s']:.1f} |"
        )
    report["frontier_pareto"] = frontier_out

    # ------------------------------------------------------------------
    # 4. Local 30B Reasoning Curve (Muse-Glimmer-1.5-30B Laptop)
    # ------------------------------------------------------------------
    lap_rows = load_rows(["glimmer_laptop_reasoning_t06.jsonl"])
    md.append("\n## 4. Local 30B Reasoning-Effort Curve (Muse-Glimmer-1.5-30B on 24GB 5090 Laptop)\n")
    md.append("| Effort | Suite | Format | Pass | Rate | Avg Reason Chars | Avg Comp Tok | Avg Sec |")
    md.append("|---|---|---|---:|---:|---:|---:|---:|")
    lap_out: Dict[str, Any] = {}
    for eff in ("low", "medium"):
        for suite in ("rust6", "py20"):
            sub = [r for r in lap_rows if (r.get("reasoning_effort") or r.get("effort")) == eff and r.get("suite") == suite]
            if not sub:
                continue
            st = fmt_stats(sub)
            lap_out[f"{eff}_{suite}"] = st
            for f, s in st.items():
                md.append(f"| {eff} | {suite} | {short_fmt(f)} | {s['passed']}/{s['n']} | {s['rate']:.1f}% | {s['avg_think']:.0f} | {s['avg_out']:.0f} | {s['avg_s']:.1f} |")
    report["laptop_reasoning"] = lap_out

    # ------------------------------------------------------------------
    # 5. Capacity-Inversion Scaling Law on External CL-62 Python (10 Models)
    # ------------------------------------------------------------------
    cl62_models = [
        ("Qwen3-4B-Dense (4B)", ["cl62py_qwen3_4b_dense_all15_t06.jsonl"], None),
        ("Gemma4-E4B-Dense (4.5B)", ["cl62py_gemma4_e4b_all15_t06.jsonl"], None),
        ("Qwen3-8B-Dense (8B)", ["cl62py_qwen3_8b_dense_all15_t06.jsonl"], None),
        ("Gemma4-12B-Dense (12B)", ["cl62py_gemma4_12b_dense_all15_t06.jsonl"], None),
        ("Qwen3-14B-Dense (14B)", ["cl62py_qwen3_14b_dense_all15_t06.jsonl"], None),
        ("Gemma4-26B-A4B (26B MoE)", ["cl62py_gemma4_all15_t06.jsonl"], None),
        ("Qwen3.8-27B-Base (27B)", ["cl81_d3_qwen38_27b_base_all15_t06.jsonl"], "rs_"),
        ("Qwen3.8-27B-Coder (27B)", ["cl81_d3_qwen38_27b_coder_all15_t06.jsonl"], "rs_"),
        ("Inkling-2-Mini (30B MoE)", ["cl62py_inkling_all15_t06.jsonl"], None),
        ("Muse-Glimmer-1.5-30B (30B)", ["cl81_muse_glimmer_30b_all15_t06.jsonl"], "rs_"),
        ("Qwen4-35B-A3B (35B MoE)", ["cl81_qwen4_35b_all15_t06.jsonl"], "rs_"),
    ]
    md.append("\n## 5. 4B -> 35B Capacity-Inversion Scaling Law (External CL-62 Python, 15 Formats)\n")
    md.append("| Model | N | Prose | Prose Rank / 15 | Best Struct | Delta vs Prose | p-val |")
    md.append("|---|---:|---:|---:|---|---:|---:|")
    cl62_out: Dict[str, Any] = {}
    for name, files, excl in cl62_models:
        rows = load_rows(files, exclude_lang_prefix=excl)
        if not rows:
            continue
        st = fmt_stats(rows)
        ranked = sorted(st.items(), key=lambda kv: -kv[1]["rate"])
        pr_rank = next((i + 1 for i, (f, _) in enumerate(ranked) if f == "F0_EN_PROSE"), -1)
        pr = st.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        bf, bs = best_structured(st)
        perm = cluster_permutation_test(rows, bf, "F0_EN_PROSE")
        cl62_out[name] = {"n": len(rows), "prose": pr, "prose_rank": pr_rank, "n_formats": len(st), "best_struct": bf, "best_rate": bs["rate"], "delta_pp": round(bs["rate"] - pr, 2), "perm": perm}
        md.append(f"| {name} | {len(rows)} | {pr:.1f}% | {pr_rank}/{len(st)} | **{short_fmt(bf)} ({bs['rate']:.1f}%)** | **{bs['rate']-pr:+.1f} pp** | {perm['p_two_sided']:.4f} |")
    report["cl62_scaling"] = cl62_out

    # ------------------------------------------------------------------
    # 6. Architecture & Quantization Ablations
    # ------------------------------------------------------------------
    ablation_specs = [
        ("Qwen3.8-27B-Base | Core Py20", ["d3_qwen38_27b_base_py20_t06.jsonl"]),
        ("Qwen3.8-27B-Coder | Core Py20", ["d3_qwen38_27b_coder_py20_t06.jsonl"]),
        ("Ternary-Bonsai-2.5-27B (1.76b) | Core Py20", ["d3_bonsai_27b_py20_t06.jsonl"]),
        ("GPT-OSS-20B-MoE | Core Py20", ["d3_gptoss_20b_py20_t06.jsonl"]),
        ("Nemotron-Cascade-3-30B (Mamba-2) | Core Py20", ["d3_nemotron_cascade3_30b_py20_t06.jsonl"]),
        ("Qwen3.8-27B-Base | Rust6", ["d3_qwen38_27b_base_rust6_t06.jsonl"]),
        ("Qwen3.8-27B-Coder | Rust6", ["d3_qwen38_27b_coder_rust6_t06.jsonl"]),
        ("Ternary-Bonsai-2.5-27B (1.76b) | Rust6", ["d3_bonsai_27b_rust6_t06.jsonl"]),
        ("GPT-OSS-20B-MoE | Rust6", ["d3_gptoss_20b_rust6_t06.jsonl"]),
        ("Nemotron-Cascade-3-30B (Mamba-2) | Rust6", ["d3_nemotron_cascade3_30b_rust6_t06.jsonl"]),
        ("Ternary-Bonsai-2.5-27B (1.76b) | CL-81", ["cl81_bonsai_27b_top8_t06.jsonl"]),
        ("GPT-OSS-20B-MoE | CL-81", ["cl81_gptoss_20b_top8_t06.jsonl"]),
        ("Nemotron-Cascade-3-30B (Mamba-2) | CL-81", ["cl81_nemotron_cascade3_30b_top8_t06.jsonl"]),
    ]
    md.append("\n## 6. Architecture, Coder-Distillation & 1.76-Bit Ternary Quantization Ablations\n")
    md.append("| Model & Suite | N | Prose | Best Struct | Delta vs Prose | p-val |")
    md.append("|---|---:|---:|---|---:|---:|")
    ab_out: Dict[str, Any] = {}
    for label, files in ablation_specs:
        rows = load_rows(files)
        if not rows:
            continue
        st = fmt_stats(rows)
        pr = st.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        bf, bs = best_structured(st)
        perm = cluster_permutation_test(rows, bf, "F0_EN_PROSE")
        ab_out[label] = {"n": len(rows), "prose": pr, "best_struct": bf, "best_rate": bs["rate"], "delta_pp": round(bs["rate"] - pr, 2), "perm": perm}
        md.append(f"| {label} | {len(rows)} | {pr:.1f}% | **{short_fmt(bf)} ({bs['rate']:.1f}%)** | **{bs['rate']-pr:+.1f} pp** | {perm['p_two_sided']:.4f} |")
    report["ablations"] = ab_out

    # ------------------------------------------------------------------
    # 7. 4-Lab Optical Pixel-Prompting (PNG vs BMP)
    # ------------------------------------------------------------------
    vis_specs = [
        ("Muse-Glimmer-1.5-30B-VL (low)", "vision_muse_glimmer_30b_py20_png_bmp.jsonl", "vision_muse_glimmer_30b_rust6_png_bmp.jsonl"),
        ("Qwen4-35B-A3B-VL (nothink)", "vision_qwen4_35b_py20_png_bmp.jsonl", "vision_qwen4_35b_rust6_png_bmp.jsonl"),
        ("Gemma4-26B-A4B-VL (nothink)", "vision_gemma4_26b_py20_png_bmp.jsonl", "vision_gemma4_26b_rust6_png_bmp.jsonl"),
        ("Inkling-2-Mini-VL (jinja)", "vision_inkling_2_mini_py20_png_bmp.jsonl", "vision_inkling_2_mini_rust6_png_bmp.jsonl"),
    ]
    md.append("\n## 7. 4-Lab Optical Pixel-Prompting (PNG vs BMP)\n")
    md.append("| Vision Model | Py20 PNG Prose | Py20 BMP Prose | Py20 PNG F14 | Py20 BMP F14 | Rust6 PNG Prose | Rust6 BMP Prose | Rust6 PNG F14 | Rust6 BMP F14 |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    vis_out: Dict[str, Any] = {}
    for label, pyf, rsf in vis_specs:
        def _vcell(fn: str, img: str, fmt: str) -> str:
            rs = [
                r for r in load_rows([fn])
                if r.get("img_format", r.get("image_format", "")).lower() == img
                and (r.get("base_format") == fmt or r.get("format") == fmt or r.get("format", "").endswith("__" + fmt))
            ]
            if not rs:
                return "—"
            p = sum(1 for r in rs if r.get("passed"))
            return f"{p}/{len(rs)} ({100*p/len(rs):.0f}%)"
        cells = [
            _vcell(pyf, "png", "F0_EN_PROSE"), _vcell(pyf, "bmp", "F0_EN_PROSE"),
            _vcell(pyf, "png", "F14_TRS_REWRITE"), _vcell(pyf, "bmp", "F14_TRS_REWRITE"),
            _vcell(rsf, "png", "F0_EN_PROSE"), _vcell(rsf, "bmp", "F0_EN_PROSE"),
            _vcell(rsf, "png", "F14_TRS_REWRITE"), _vcell(rsf, "bmp", "F14_TRS_REWRITE"),
        ]
        vis_out[label] = cells
        md.append(f"| {label} | " + " | ".join(cells) + " |")
    report["optical_vision"] = vis_out

    # ------------------------------------------------------------------
    # 8. Pooled Headline Statistical Tests (Task-Cluster Permutation)
    # ------------------------------------------------------------------
    md.append("\n## 8. Pooled Task-Cluster Permutation Tests (Headline Claims)\n")
    md.append("| Pool | Comparison | N Tasks | Delta (pp) | 95% Bootstrap CI | Two-Sided p |")
    md.append("|---|---|---:|---:|---|---:|")
    pooled_tests = [
        ("Helium-Medium Poly8 (8 Langs)", load_rows(["helium_medium_poly8.jsonl"]), "F28_LANG_NATIVE_SPEC"),
        ("Helium-Low Poly8 (8 Langs)", load_rows(["helium_low_poly8.jsonl"]), "F28_LANG_NATIVE_SPEC"),
        ("Helium-Low+Med Poly8 Pooled", load_rows(["helium_low_poly8.jsonl", "helium_medium_poly8.jsonl"]), "F28_LANG_NATIVE_SPEC"),
        ("All Frontier Models Poly8 Pooled", all_poly8_frontier_rows, "F28_LANG_NATIVE_SPEC"),
        ("All Local Models Poly8 Pooled", all_poly8_local_rows, "F28_LANG_NATIVE_SPEC"),
        ("All Local Models Poly8 Pooled", all_poly8_local_rows, "F34_PROLOG_HORN_CLAUSES"),
        ("All Local Models Poly8 Pooled", all_poly8_local_rows, "F14_TRS_REWRITE"),
        ("Small Dense CL-62 Py (4B-8B)", load_rows(["cl62py_qwen3_4b_dense_all15_t06.jsonl", "cl62py_gemma4_e4b_all15_t06.jsonl", "cl62py_qwen3_8b_dense_all15_t06.jsonl"]), "F36_MATHEMATICAL_PIECEWISE"),
        ("Small Dense CL-62 Py (4B-8B)", load_rows(["cl62py_qwen3_4b_dense_all15_t06.jsonl", "cl62py_gemma4_e4b_all15_t06.jsonl", "cl62py_qwen3_8b_dense_all15_t06.jsonl"]), "F34_PROLOG_HORN_CLAUSES"),
        ("Ternary-Bonsai 1.76b (Py20+Rust6+CL81)", load_rows(["d3_bonsai_27b_py20_t06.jsonl", "d3_bonsai_27b_rust6_t06.jsonl", "cl81_bonsai_27b_top8_t06.jsonl"]), "F26_TRS_SEMANTIC_ROUTER"),
    ]
    perm_out: Dict[str, Any] = {}
    for pname, prows, fmt in pooled_tests:
        if not prows:
            continue
        res = cluster_permutation_test(prows, fmt, "F0_EN_PROSE")
        key = f"{pname} :: {short_fmt(fmt)}"
        perm_out[key] = res
        md.append(f"| {pname} | {short_fmt(fmt)} vs Prose | {res['n_tasks']} | **{res['delta_pp']:+.2f} pp** | [{res['ci95'][0]:+.2f}, {res['ci95'][1]:+.2f}] | **{res['p_two_sided']:.4f}** |")
    report["pooled_permutation_tests"] = perm_out

    # ------------------------------------------------------------------
    # 9. Paired Reasoning-Token & Latency Permutation Tests (Frontier & Laptop)
    # ------------------------------------------------------------------
    md.append("\n## 9. Paired Thinking-Token & Latency Reduction Tests (Task-Cluster Permutation)\n")
    md.append("| Model & Suite | Format vs Prose | Metric | N Tasks | Struct Mean | Prose Mean | Change | Two-Sided p |")
    md.append("|---|---|---|---:|---:|---:|---:|---:|")
    think_tests = [
        ("Helium-Low Poly8 (8 Langs)", load_rows(["helium_low_poly8.jsonl"]), "F28_LANG_NATIVE_SPEC", "thinking_tokens"),
        ("Helium-Low Poly8 (8 Langs)", load_rows(["helium_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Helium-Low Poly8 (8 Langs)", load_rows(["helium_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "elapsed_s"),
        ("Helium-Medium Poly8 (8 Langs)", load_rows(["helium_medium_poly8.jsonl"]), "F28_LANG_NATIVE_SPEC", "thinking_tokens"),
        ("Helium-Medium Poly8 (8 Langs)", load_rows(["helium_medium_poly8.jsonl"]), "F28_LANG_NATIVE_SPEC", "elapsed_s"),
        ("Helium-Medium Poly8 (8 Langs)", load_rows(["helium_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Helium-Low Held-Out Py12", load_rows(["helium_low_heldout12.jsonl"]), "F29_DIFF_PATCH_TRS", "thinking_tokens"),
        ("Helium-Low Held-Out Py12", load_rows(["helium_low_heldout12.jsonl"]), "F28_LANG_NATIVE_SPEC", "thinking_tokens"),
        ("Helium-Low 4-Suite Core", load_rows(["helium_low_4suites_3trials.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Helium-Medium 4-Suite Core", load_rows(["helium_medium_4suites_3trials.jsonl"]), "F14_TRS_REWRITE", "thinking_tokens"),
        ("Muse-Glimmer Laptop (low Py20)", [r for r in lap_rows if (r.get("reasoning_effort") or r.get("effort")) == "low" and r.get("suite") == "py20"], "F26_TRS_SEMANTIC_ROUTER", "reasoning_chars"),
        ("Muse-Glimmer Laptop (med Py20)", [r for r in lap_rows if (r.get("reasoning_effort") or r.get("effort")) == "medium" and r.get("suite") == "py20"], "F26_TRS_SEMANTIC_ROUTER", "reasoning_chars"),
        ("GPT-6.2-Sol-Medium Poly8 (8 Langs)", load_rows(["codex_sol_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("GPT-6.2-Sol-Medium Poly8 (8 Langs)", load_rows(["codex_sol_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "elapsed_s"),
        ("GPT-6.1-Terra-Medium Poly8 (8 Langs)", load_rows(["codex_terra_medium_poly8.jsonl"]), "F14_TRS_REWRITE", "thinking_tokens"),
        ("GPT-6.1-Terra-Low Poly8 (8 Langs)", load_rows(["codex_terra_low_poly8.jsonl"]), "F34_PROLOG_HORN_CLAUSES", "thinking_tokens"),
        ("Grok-4.7-Medium Poly8 (8 Langs)", load_rows(["grok_47_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Grok-4.7-Medium Poly8 (8 Langs)", load_rows(["grok_47_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "elapsed_s"),
        ("Grok-4.7-Low Poly8 (8 Langs)", load_rows(["grok_47_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Grok-4.6-Medium Poly8 (8 Langs)", load_rows(["grok_46_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Opus-5.6-Medium Poly8 (8 Langs)", load_rows(["claude_opus56_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Opus-5.6-Medium Poly8 (8 Langs)", load_rows(["claude_opus56_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "elapsed_s"),
        ("Claude-Opus-5.6-Low Poly8 (8 Langs)", load_rows(["claude_opus56_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Sonnet-5.6-Medium Poly8 (8 Langs)", load_rows(["claude_sonnet56_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Sonnet-5.6-Low Poly8 (8 Langs)", load_rows(["claude_sonnet56_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Opus-5.5-Medium Poly8 (8 Langs)", load_rows(["claude_opus55_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Opus-5.5-Low Poly8 (8 Langs)", load_rows(["claude_opus55_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Sonnet-5.5-Medium Poly8 (8 Langs)", load_rows(["claude_sonnet55_medium_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
        ("Claude-Sonnet-5.5-Low Poly8 (8 Langs)", load_rows(["claude_sonnet55_low_poly8.jsonl"]), "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens"),
    ]
    think_out: Dict[str, Any] = {}
    for label, rows, fmt, metric in think_tests:
        if not rows:
            continue
        res = cluster_metric_permutation_test(rows, fmt, metric, "F0_EN_PROSE")
        think_out[f"{label} :: {short_fmt(fmt)} :: {metric}"] = res
        md.append(f"| {label} | {short_fmt(fmt)} | `{metric}` | {res['n_tasks']} | {res['mean_a']} | {res['mean_b']} | **{res['pct_change']:+.1f}%** | **{res['p_two_sided']:.4f}** |")
    report["thinking_token_tests"] = think_out

    # ------------------------------------------------------------------
    # 10. All-4-Lab Frontier Poly8 Within-Effort Efficiency Matrix (F26 vs Complete Prose)
    # ------------------------------------------------------------------
    md.append("\n## 10. All-4-Lab Frontier Poly8 Within-Effort Efficiency Matrix (F26 vs Complete Prose)\n")
    md.append("| Frontier Tier | N | F26 Acc | Prose Acc | Think Δ (p) | Input Δ | Output Δ (p) | Total (In+Out) Δ (p) | Latency Δ (p) | Cost Δ (p) | Sig Think Down / 5 |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    crosslab_out: Dict[str, Any] = {}
    f_all5 = ["F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F34_PROLOG_HORN_CLAUSES", "F36_MATHEMATICAL_PIECEWISE"]
    pooled_f26_frontier_rows: List[Dict[str, Any]] = []
    for name, files in poly8_models:
        if "Frontier" not in name:
            continue
        rows = load_rows(files)
        if not rows:
            continue
        st = fmt_stats(rows)
        if "F26_TRS_SEMANTIC_ROUTER" not in st or "F0_EN_PROSE" not in st:
            continue
        for r in rows:
            if r.get("output_tokens") is None and r.get("completion_tokens") is not None:
                r["output_tokens"] = r["completion_tokens"]
            if r.get("input_tokens") is None and r.get("prompt_tokens") is not None:
                r["input_tokens"] = r["prompt_tokens"]
            if r.get("elapsed_s") is None and r.get("duration_s") is not None:
                r["elapsed_s"] = r["duration_s"]
            inp = r.get("input_tokens")
            out = r.get("output_tokens")
            if inp is not None and out is not None:
                r["in_plus_out_tokens"] = float(inp) + float(out)
        pooled_f26_frontier_rows.extend(rows)
        th = cluster_metric_permutation_test(rows, "F26_TRS_SEMANTIC_ROUTER", "thinking_tokens", "F0_EN_PROSE")
        ip = cluster_metric_permutation_test(rows, "F26_TRS_SEMANTIC_ROUTER", "input_tokens", "F0_EN_PROSE")
        ot = cluster_metric_permutation_test(rows, "F26_TRS_SEMANTIC_ROUTER", "output_tokens", "F0_EN_PROSE")
        tt = cluster_metric_permutation_test(rows, "F26_TRS_SEMANTIC_ROUTER", "in_plus_out_tokens", "F0_EN_PROSE")
        lt = cluster_metric_permutation_test(rows, "F26_TRS_SEMANTIC_ROUTER", "elapsed_s", "F0_EN_PROSE")
        cs = cluster_metric_permutation_test(rows, "F26_TRS_SEMANTIC_ROUTER", "cost_usd", "F0_EN_PROSE")
        sig_down = 0
        sig_up = 0
        all5_th: Dict[str, Any] = {}
        for ff in f_all5:
            tff = cluster_metric_permutation_test(rows, ff, "thinking_tokens", "F0_EN_PROSE")
            all5_th[ff] = tff
            if tff["mean_b"] > 0 and tff["p_two_sided"] < 0.05:
                if tff["pct_change"] < 0:
                    sig_down += 1
                elif tff["pct_change"] > 0:
                    sig_up += 1
        f26_r = st["F26_TRS_SEMANTIC_ROUTER"]["rate"]
        pr_r = st["F0_EN_PROSE"]["rate"]
        th_str = "n.a." if th["mean_b"] <= 0 else f"{th['pct_change']:+.1f}% ({fmt_p(th['p_two_sided'])})"
        cs_str = f"{cs['pct_change']:+.1f}% ({fmt_p(cs['p_two_sided'])})" if cs["mean_b"] > 0 else "—"
        crosslab_out[name] = {
            "n": len(rows),
            "f26_acc": f26_r,
            "prose_acc": pr_r,
            "think": th,
            "input": ip,
            "output": ot,
            "total_in_out": tt,
            "latency": lt,
            "cost": cs if cs["mean_b"] > 0 else None,
            "sig_down_of_5": sig_down,
            "sig_up_of_5": sig_up,
            "all5_think": all5_th,
        }
        md.append(
            f"| {name} | {len(rows)} | {f26_r:.1f}% | {pr_r:.1f}% | "
            f"{th_str} | {ip['pct_change']:+.1f}% | "
            f"{ot['pct_change']:+.1f}% ({fmt_p(ot['p_two_sided'])}) | "
            f"{tt['pct_change']:+.1f}% ({fmt_p(tt['p_two_sided'])}) | "
            f"{lt['pct_change']:+.1f}% ({fmt_p(lt['p_two_sided'])}) | "
            f"{cs_str} | {sig_down}/5 (up {sig_up}) |"
        )
    # Pooled F26 vs Prose accuracy bound + BH/Holm multiplicity summary across all 20 frontier tiers
    f26_pooled_acc = cluster_permutation_test(pooled_f26_frontier_rows, "F26_TRS_SEMANTIC_ROUTER", "F0_EN_PROSE")
    tiers_list = list(crosslab_out.keys())
    th_pvals = [crosslab_out[t]["think"]["p_two_sided"] if crosslab_out[t]["think"]["mean_b"] > 0 else 1.0 for t in tiers_list]
    ot_pvals = [crosslab_out[t]["output"]["p_two_sided"] for t in tiers_list]
    lt_pvals = [crosslab_out[t]["latency"]["p_two_sided"] for t in tiers_list]
    tt_pvals = [crosslab_out[t]["total_in_out"]["p_two_sided"] for t in tiers_list]
    th_bh, th_holm = _bh_adjust(th_pvals), _holm_adjust(th_pvals)
    ot_bh, ot_holm = _bh_adjust(ot_pvals), _holm_adjust(ot_pvals)
    lt_bh, lt_holm = _bh_adjust(lt_pvals), _holm_adjust(lt_pvals)
    all5_pvals = []
    all5_dirs = []
    for t in tiers_list:
        for ff in f_all5:
            tf = crosslab_out[t]["all5_think"][ff]
            if tf["mean_b"] > 0:
                all5_pvals.append(tf["p_two_sided"])
                all5_dirs.append(-1 if tf["pct_change"] < 0 else (1 if tf["pct_change"] > 0 else 0))
    all5_bh, all5_holm = _bh_adjust(all5_pvals), _holm_adjust(all5_pvals)
    report["frontier_crosslab_summary"] = {
        "pooled_f26_acc": f26_pooled_acc,
        "f26_think_nominal_down": sum(1 for t, p in zip(tiers_list, th_pvals) if p < 0.05 and crosslab_out[t]["think"]["pct_change"] < 0),
        "f26_think_bh_down": sum(1 for t, p in zip(tiers_list, th_bh) if p < 0.05 and crosslab_out[t]["think"]["pct_change"] < 0),
        "f26_think_holm_down": sum(1 for t, p in zip(tiers_list, th_holm) if p < 0.05 and crosslab_out[t]["think"]["pct_change"] < 0),
        "f26_out_nominal_down": sum(1 for t, p in zip(tiers_list, ot_pvals) if p < 0.05 and crosslab_out[t]["output"]["pct_change"] < 0),
        "f26_out_holm_down": sum(1 for t, p in zip(tiers_list, ot_holm) if p < 0.05 and crosslab_out[t]["output"]["pct_change"] < 0),
        "f26_lat_nominal_down": sum(1 for t, p in zip(tiers_list, lt_pvals) if p < 0.05 and crosslab_out[t]["latency"]["pct_change"] < 0),
        "f26_lat_holm_down": sum(1 for t, p in zip(tiers_list, lt_holm) if p < 0.05 and crosslab_out[t]["latency"]["pct_change"] < 0),
        "f26_total_sig_up": sum(1 for t, p in zip(tiers_list, tt_pvals) if p < 0.05 and crosslab_out[t]["total_in_out"]["pct_change"] > 0),
        "f26_total_sig_down": sum(1 for t, p in zip(tiers_list, tt_pvals) if p < 0.05 and crosslab_out[t]["total_in_out"]["pct_change"] < 0),
        "all5_measurable": len(all5_pvals),
        "all5_nominal_down": sum(1 for d, p in zip(all5_dirs, all5_pvals) if p < 0.05 and d < 0),
        "all5_nominal_up": sum(1 for d, p in zip(all5_dirs, all5_pvals) if p < 0.05 and d > 0),
        "all5_bh_down": sum(1 for d, p in zip(all5_dirs, all5_bh) if p < 0.05 and d < 0),
        "all5_bh_up": sum(1 for d, p in zip(all5_dirs, all5_bh) if p < 0.05 and d > 0),
        "all5_holm_down": sum(1 for d, p in zip(all5_dirs, all5_holm) if p < 0.05 and d < 0),
    }
    report["frontier_crosslab_poly8"] = crosslab_out

    # Save outputs
    (RESULTS / "master_13lang_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (RESULTS / "master_13lang_audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {RESULTS / 'master_13lang_audit.md'} and {RESULTS / 'master_13lang_audit.json'}")


if __name__ == "__main__":
    main()
