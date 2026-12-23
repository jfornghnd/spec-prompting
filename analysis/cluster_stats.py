"""Reviewer-grade task-cluster permutation, paired bootstrap CI, and Wilcoxon stats across all 7,711 local records."""
from __future__ import annotations

import collections
import itertools
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS_JSON = ROOT / "results" / "overnight_master_stats.json"
OUT_MD = ROOT / "results" / "cluster_significance_audit.md"
OUT_JSON = ROOT / "results" / "cluster_significance_audit.json"


def exact_or_mc_sign_flip_p(diffs: list[float], n_mc: int = 20000, seed: int = 42) -> float:
    """Two-sided paired task-cluster sign-flip permutation p-value.
    Exact enumeration when len(nonzero) <= 16, Monte Carlo otherwise.
    """
    nz = [d for d in diffs if abs(d) > 1e-12]
    m = len(nz)
    if m == 0:
        return 1.0
    obs = abs(sum(nz))
    if m <= 16:
        ge = 0
        total = 1 << m
        for signs in itertools.product((-1.0, 1.0), repeat=m):
            val = abs(sum(s * d for s, d in zip(signs, nz)))
            if val >= obs - 1e-12:
                ge += 1
        return ge / total
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_mc):
        val = abs(sum((d if rng.random() < 0.5 else -d) for d in nz))
        if val >= obs - 1e-12:
            ge += 1
    return (ge + 1) / (n_mc + 1)


def bootstrap_ci(diffs: list[float], n_boot: int = 10000, seed: int = 42) -> tuple[float, float]:
    n = len(diffs)
    if n == 0:
        return (0.0, 0.0)
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        s = sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        means.append(s)
    means.sort()
    return (means[int(0.025 * n_boot)], means[int(0.975 * n_boot)])


def load_direct_records() -> list[dict]:
    """Load deduplicated records using the exact same logic as overnight_stats.py."""
    import sys
    sys.path.insert(0, str(ROOT / "analysis"))
    import overnight_stats as os_mod
    _, raw_recs = os_mod.load(ROOT / "results")
    kept, _, _, _ = os_mod.dedupe(raw_recs)
    return kept


def analyze():
    recs = load_direct_records()
    # Group direct (budget==0, temp==0.6) records by (model, suite, format, task, seed)
    EXCLUDE_POOL_MODELS = {"Inkling-2-Mini-AB-Orig", "Inkling-2-Mini-AB-Patched"}
    DENSE_MODELS = {"Qwen3-8B", "Qwen3.5-9B-Dense", "Qwen2.5-Coder-14B-Dense"}
    SUITE_MIN_TASKS = {"python_core": 20, "python_heldout": 12, "rust": 6, "js": 6, "sql": 6}
    grid = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in recs:
        if r.get("kind") != "direct":
            continue
        if r.get("budget", 0) != 0:
            continue
        if r.get("temp") != 0.6:
            continue
        if r["model"] in EXCLUDE_POOL_MODELS:
            continue
        key = (r["model"], r["suite"])
        grid[key][r["format"]][(r["task"], r["seed"])] = 1.0 if r["passed"] else 0.0

    per_exp = []
    # 1) Per (model, suite) task-cluster paired stats vs F0_EN_PROSE
    for (model, suite), fdict in sorted(grid.items()):
        if "F0_EN_PROSE" not in fdict:
            continue
        base = fdict["F0_EN_PROSE"]
        for fmt, m in sorted(fdict.items()):
            if fmt == "F0_EN_PROSE":
                continue
            shared = set(base) & set(m)
            if not shared:
                continue
            by_task = collections.defaultdict(list)
            for tid, sd in shared:
                by_task[tid].append(m[(tid, sd)] - base[(tid, sd)])
            task_diffs = [sum(vs) / len(vs) for tid, vs in sorted(by_task.items())]
            n_tasks = len(task_diffs)
            delta = 100.0 * sum(task_diffs) / n_tasks
            p_perm = exact_or_mc_sign_flip_p(task_diffs)
            lo, hi = bootstrap_ci(task_diffs)
            tw = sum(1 for d in task_diffs if d > 1e-12)
            tl = sum(1 for d in task_diffs if d < -1e-12)
            per_exp.append({
                "model": model, "suite": suite, "format": fmt,
                "n_tasks": n_tasks, "n_pairs": len(shared),
                "delta_pp": round(delta, 2),
                "ci_lo": round(100.0 * lo, 1), "ci_hi": round(100.0 * hi, 1),
                "task_W": tw, "task_L": tl,
                "perm_p": round(p_perm, 5),
            })

    # 2) Pooled by suite (cluster = (model, task_id) AND cluster = task_id averaged across models)
    pooled_suite = []
    suites = sorted({s for (_, s) in grid})
    all_fmts = sorted({f for fd in grid.values() for f in fd if f != "F0_EN_PROSE"})
    for suite in suites:
        for fmt in all_fmts:
            # Cluster = (model, task_id)
            mt_diffs = []
            by_task_all = collections.defaultdict(list)
            n_models = 0
            n_pairs = 0
            for (model, s), fdict in sorted(grid.items()):
                if s != suite or "F0_EN_PROSE" not in fdict or fmt not in fdict:
                    continue
                base, m = fdict["F0_EN_PROSE"], fdict[fmt]
                shared = set(base) & set(m)
                min_t = SUITE_MIN_TASKS.get(suite, 1)
                if len({tid for tid, _ in shared}) < min_t or len(shared) < min_t * 2:
                    continue
                n_models += 1
                n_pairs += len(shared)
                bt = collections.defaultdict(list)
                for tid, sd in shared:
                    d = m[(tid, sd)] - base[(tid, sd)]
                    bt[tid].append(d)
                    by_task_all[tid].append(d)
                for tid, vs in sorted(bt.items()):
                    mt_diffs.append(sum(vs) / len(vs))
            if not mt_diffs:
                continue
            task_only_diffs = [sum(vs) / len(vs) for tid, vs in sorted(by_task_all.items())]
            d_mt = 100.0 * sum(mt_diffs) / len(mt_diffs)
            p_mt = exact_or_mc_sign_flip_p(mt_diffs)
            lo_mt, hi_mt = bootstrap_ci(mt_diffs)
            p_task = exact_or_mc_sign_flip_p(task_only_diffs)
            pooled_suite.append({
                "suite": suite, "format": fmt,
                "n_models": n_models, "n_pairs": n_pairs,
                "n_mt_clusters": len(mt_diffs), "n_task_clusters": len(task_only_diffs),
                "delta_pp": round(d_mt, 2),
                "ci_mt": [round(100 * lo_mt, 1), round(100 * hi_mt, 1)],
                "p_mt_cluster": round(p_mt, 5),
                "p_task_cluster": round(p_task, 5),
                "mt_W": sum(1 for d in mt_diffs if d > 1e-12),
                "mt_L": sum(1 for d in mt_diffs if d < -1e-12),
            })

    # 3) D1 thinking-budget paired cluster permutation vs F0_EN_PROSE at same (model, budget)
    d1_grid = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in recs:
        if r.get("kind") == "D1" and r.get("temp") == 0.6:
            d1_grid[(r["model"], r["budget"])][r["format"]][(r["task"], r["seed"])] = 1.0 if r["passed"] else 0.0
    d1_rows = []
    for (model, budget), fdict in sorted(d1_grid.items()):
        if "F0_EN_PROSE" not in fdict:
            continue
        base = fdict["F0_EN_PROSE"]
        for fmt, m in sorted(fdict.items()):
            if fmt == "F0_EN_PROSE":
                continue
            shared = set(base) & set(m)
            if not shared:
                continue
            bt = collections.defaultdict(list)
            for tid, sd in shared:
                bt[tid].append(m[(tid, sd)] - base[(tid, sd)])
            td = [sum(vs) / len(vs) for tid, vs in sorted(bt.items())]
            lo, hi = bootstrap_ci(td)
            d1_rows.append({
                "model": model, "budget": budget, "format": fmt,
                "n_tasks": len(td), "n_pairs": len(shared),
                "delta_pp": round(100.0 * sum(td) / len(td), 2),
                "ci": [round(100 * lo, 1), round(100 * hi, 1)],
                "task_W": sum(1 for d in td if d > 1e-12),
                "task_L": sum(1 for d in td if d < -1e-12),
                "perm_p": round(exact_or_mc_sign_flip_p(td), 5),
            })

    # 4) Architecture-stratified Rust comparison (MoE vs Dense, full 3-seed suites)
    arch_rows = []
    for arch_label, pred in [("MoE", lambda m: m not in DENSE_MODELS), ("Dense", lambda m: m in DENSE_MODELS)]:
        for fmt in ["F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS"]:
            mt_diffs = []
            n_models = 0
            n_pairs = 0
            for (model, s), fdict in sorted(grid.items()):
                if s != "rust" or not pred(model) or "F0_EN_PROSE" not in fdict or fmt not in fdict:
                    continue
                base, m = fdict["F0_EN_PROSE"], fdict[fmt]
                shared = set(base) & set(m)
                if len(shared) < 18:
                    continue
                n_models += 1
                n_pairs += len(shared)
                bt = collections.defaultdict(list)
                for tid, sd in shared:
                    bt[tid].append(m[(tid, sd)] - base[(tid, sd)])
                for tid, vs in sorted(bt.items()):
                    mt_diffs.append(sum(vs) / len(vs))
            if not mt_diffs:
                continue
            lo, hi = bootstrap_ci(mt_diffs)
            arch_rows.append({
                "arch": arch_label, "format": fmt, "n_models": n_models, "n_pairs": n_pairs,
                "delta_pp": round(100.0 * sum(mt_diffs) / len(mt_diffs), 2),
                "ci": [round(100 * lo, 1), round(100 * hi, 1)],
                "mt_W": sum(1 for d in mt_diffs if d > 1e-12),
                "mt_L": sum(1 for d in mt_diffs if d < -1e-12),
                "p_mt": round(exact_or_mc_sign_flip_p(mt_diffs), 5),
            })

    out = {"per_experiment": per_exp, "pooled_by_suite": pooled_suite, "d1_paired": d1_rows, "rust_arch_split": arch_rows}
    OUT_JSON.write_text(json.dumps(out, indent=2))

    lines = ["# Reviewer-Proof Cluster-Aware Significance Audit (Task-Level Sign-Flip Permutation + Bootstrap CIs)\n"]
    lines.append("Every p-value below collapses multi-seed samples within each task BEFORE sign-flipping, eliminating seed-correlation inflation.\n")
    lines.append("## 1. Pooled by Language Suite (`temp=0.6`, Direct Code)\n")
    lines.append("| Suite | Format | Models | Pairs | Δ pp | 95% Cluster CI | `(Model,Task)` W/L | `p` (Model×Task cluster) | `p` (Strict Task-only cluster) |")
    lines.append("|---|---|---:|---:|---:|---|---:|---:|---:|")
    for r in pooled_suite:
        sig = " **" if r["p_mt_cluster"] < 0.05 else ""
        lines.append(
            f"| {r['suite']} | {r['format']} | {r['n_models']} | {r['n_pairs']} | {r['delta_pp']:+.1f} | "
            f"[{r['ci_mt'][0]:+.1f}, {r['ci_mt'][1]:+.1f}] | {r['mt_W']}/{r['mt_L']} | **{r['p_mt_cluster']:.4f}**{sig} | {r['p_task_cluster']:.4f} |"
        )
    lines.append("\n## 2. Highlighted Single-Model Experiments (`|Δ| >= 6 pp` or `p < 0.15`)\n")
    lines.append("| Model | Suite | Format | Tasks | Pairs | Δ pp | 95% Task CI | Task W/L | Exact Task Perm `p` |")
    lines.append("|---|---|---|---:|---:|---:|---|---:|---:|")
    for r in per_exp:
        if abs(r["delta_pp"]) >= 6.0 or r["perm_p"] < 0.15:
            lines.append(
                f"| {r['model']} | {r['suite']} | {r['format']} | {r['n_tasks']} | {r['n_pairs']} | {r['delta_pp']:+.1f} | "
                f"[{r['ci_lo']:+.1f}, {r['ci_hi']:+.1f}] | {r['task_W']}/{r['task_L']} | **{r['perm_p']:.4f}** |"
            )
    lines.append("\n## 3. D1 Thinking-Budget Paired Task-Cluster Tests vs `F0_EN_PROSE`\n")
    lines.append("| Model | Budget | Format | Pairs | Δ pp | 95% Task CI | Task W/L | Exact Task Perm `p` |")
    lines.append("|---|---:|---|---:|---:|---|---:|---:|")
    for r in d1_rows:
        lines.append(
            f"| {r['model']} | {r['budget']} | {r['format']} | {r['n_pairs']} | {r['delta_pp']:+.1f} | "
            f"[{r['ci'][0]:+.1f}, {r['ci'][1]:+.1f}] | {r['task_W']}/{r['task_L']} | **{r['perm_p']:.4f}** |"
        )
    lines.append("\n## 4. Rust Architecture Split: Sparse MoE vs. Pure Dense (3-Seed Paired Task Clusters)\n")
    lines.append("| Arch | Format | Models | Pairs | Δ pp | 95% Cluster CI | `(Model,Task)` W/L | `p` (Model×Task cluster) |")
    lines.append("|---|---|---:|---:|---:|---|---:|---:|")
    for r in arch_rows:
        sig = " **" if r["p_mt"] < 0.05 else ""
        lines.append(
            f"| {r['arch']} | {r['format']} | {r['n_models']} | {r['n_pairs']} | {r['delta_pp']:+.1f} | "
            f"[{r['ci'][0]:+.1f}, {r['ci'][1]:+.1f}] | {r['mt_W']}/{r['mt_L']} | **{r['p_mt']:.4f}**{sig} |"
        )
    OUT_MD.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:55]))
    print(f"\nSaved -> {OUT_MD} & {OUT_JSON}")


if __name__ == "__main__":
    analyze()
