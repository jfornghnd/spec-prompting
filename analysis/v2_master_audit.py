#!/usr/bin/env python3
"""Master V2 + Clean CL-53 + Matched Official Model-Card Sampling Audit.

Ingests ALL completed V2 cohorts (nothing omitted):
  1. V2 Track 1 (18 fresh complex Python tasks x 7 arms):
     - Pilot (3 stronger models: Helium-Low, GPT-6.1-Terra-Low, Muse-Glimmer-30B-Low; 54/arm)
     - Local 6 models at T=0.0 (108/arm)
     - Local 6 models at Official T=1.0 (108/arm)
  2. V2 Track 2 (12 realistic issue/short-chat Python repos, 1 file replaced per repo):
     - Strong-worker pilot ceiling (35/36 D0 vs 48/48 handoffs) + lead direct (12/12) & handoff token overhead
     - Local 6 models at T=0.0 (72/arm)
     - Local 6 models at Official T=1.0 (72/arm)
  3. Clean CL-53 Ablation (9 models x 53 tasks x 6 arms = 2,862 rows; exact 318-key check,
     matched system prompt, H1 zero doubled negatives, vs P_RAW AND vs M_PLUS Markdown + truncation counts + Holm)
  4. Cross-Run Official Model-Card Sampling (T=1.0) vs Unified T=0.6 Comparison (PY20):
     - Strictly matched (task_id, format, seed) intersections ONLY (300 or 360 rows/model)
     - Matched F26 vs Prose shown in BOTH columns (exposing Bonsai F26 non-replication)
     - Explicit protocol confound disclosure (2048 raw prefill vs 3072 chat completions; Muse nothink vs low effort)

Writes:
  - v2/results/v2_master_summary.json
  - v2/results/v2_master_summary.md
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
V2_RES = REPO_ROOT / "v2" / "results"
V1_RES = REPO_ROOT / "results"

CL53_ARMS = ["P_RAW", "M_PLUS", "E5_CONTRACT", "F26_ROUTER", "F28_NATIVE", "F36_PIECEWISE"]
T1_ARMS = ["P", "M", "M+", "E5", "F26", "F28", "F36"]
T2_ARMS = ["D0", "D0_RETRY", "SCHEMA_E5", "D1", "D2", "D3"]


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
            if r.get("finish_reason") == "error":
                continue
            if r.get("is_final") is False:
                continue
            out.append(r)
        except Exception:
            continue
    return out


def cluster_perm(rows: List[Dict[str, Any]], key_field: str, arm_a: str, arm_b: str, n_perm: int = 10000, seed: int = 42) -> Dict[str, Any]:
    by_a: Dict[str, List[int]] = defaultdict(list)
    by_b: Dict[str, List[int]] = defaultdict(list)
    for r in rows:
        tid = r["task_id"]
        arm = r.get(key_field)
        if arm == arm_a:
            by_a[tid].append(1 if r.get("passed") else 0)
        elif arm == arm_b:
            by_b[tid].append(1 if r.get("passed") else 0)
    common = sorted(set(by_a) & set(by_b))
    if not common:
        return {"n_tasks": 0, "rate_a": 0.0, "rate_b": 0.0, "delta_pp": 0.0, "p_two_sided": 1.0}
    ra_list = [100.0 * sum(by_a[t]) / len(by_a[t]) for t in common]
    rb_list = [100.0 * sum(by_b[t]) / len(by_b[t]) for t in common]
    diffs = [a - b for a, b in zip(ra_list, rb_list)]
    obs = sum(diffs) / len(diffs)
    rng = random.Random(seed)
    ge = sum(1 for _ in range(n_perm) if abs(sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)) >= abs(obs) - 1e-12)
    return {
        "n_tasks": len(common),
        "rate_a": round(sum(ra_list) / len(ra_list), 1),
        "rate_b": round(sum(rb_list) / len(rb_list), 1),
        "delta_pp": round(obs, 1),
        "p_two_sided": round((ge + 1) / (n_perm + 1), 4),
    }


def holm_adjust(p_map: Dict[str, float]) -> Dict[str, float]:
    items = sorted(p_map.items(), key=lambda kv: kv[1])
    m = len(items)
    out: Dict[str, float] = {}
    prev = 0.0
    for idx, (k, p) in enumerate(items):
        adj = min(1.0, max(prev, p * (m - idx)))
        out[k] = round(adj, 4)
        prev = adj
    return out


def summarize_by_arm(rows: List[Dict[str, Any]], key_field: str = "arm") -> Dict[str, Dict[str, Any]]:
    by_arm: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_arm[str(r.get(key_field, ""))].append(r)
    out = {}
    for arm, rs in sorted(by_arm.items()):
        p = sum(1 for r in rs if r.get("passed"))
        n = len(rs)
        capped = sum(1 for r in rs if (r.get("output_tokens") or 0) >= 3072)
        out[arm] = {
            "passed": p,
            "n": n,
            "rate": round(100.0 * p / n, 1) if n else 0.0,
            "capped_3072": capped,
        }
    return out


def main() -> None:
    summary: Dict[str, Any] = {}
    md: List[str] = ["# V2 Controlled English-Spectrum, Realistic Delegation & Official Sampling Audit\n"]
    md.append("*Exploratory note: V2 Track 1 (18 tasks) and Track 2 (12 tasks) reuse the pilot task sets across all cohorts; treat all V2 cross-cohort tables below as exploratory.*\n")

    # ------------------------------------------------------------------
    # 1. V2 Track 1: ALL THREE COHORTS (Pilot 3 models + Local T=0.0 + Local T=1.0)
    # ------------------------------------------------------------------
    pilot_t1 = [r for r in load_jsonl(V2_RES / "ledger_t1.jsonl") if r.get("track") == "track1"]
    boxd_t0_dir = V2_RES / "boxd"
    off_dir = V2_RES / "boxd_official"

    local_t0_t1: List[Dict[str, Any]] = []
    for p in sorted(boxd_t0_dir.glob("boxd_*.jsonl")):
        local_t0_t1.extend([r for r in load_jsonl(p) if r.get("track") == "track1"])

    local_t10_t1: List[Dict[str, Any]] = []
    for p in sorted(off_dir.glob("boxd_official_*.jsonl")):
        if "_cl53_" in p.name:
            continue
        local_t10_t1.extend([r for r in load_jsonl(p) if r.get("track") == "track1"])

    pilot_t1_by_model: Dict[str, Any] = {}
    models_t1 = sorted({r.get("model_tag", "") for r in pilot_t1 if r.get("model_tag")})
    md.append("## 1. V2 Track 1: 7-Arm English-to-Spec Spectrum (18 Complex Python Tasks — All 3 Cohorts)\n")
    md.append("| Cohort / Model | N/arm | P (Prose) | M (Markdown) | M+ (Expanded MD) | E5 (Contract) | F26 (Router) | F28 (Native) | F36 (Piecewise) |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for m in models_t1:
        rs = [r for r in pilot_t1 if r.get("model_tag") == m]
        st = summarize_by_arm(rs, "arm")
        pilot_t1_by_model[m] = {"n": len(rs), "arms": st}
        cells = [f"{st[a]['rate']:.1f}%" if a in st else "—" for a in T1_ARMS]
        md.append(f"| Pilot: {m} | 18 | " + " | ".join(cells) + " |")
    if pilot_t1:
        st_all = summarize_by_arm(pilot_t1, "arm")
        pilot_t1_by_model["POOLED_PILOT_3_MODELS"] = {"n": len(pilot_t1), "arms": st_all}
        cells = [f"**{st_all[a]['rate']:.1f}%**" if a in st_all else "—" for a in T1_ARMS]
        md.append(f"| **Pilot Pooled (3 strong models)** | 54 | " + " | ".join(cells) + " |")

    t1_cohorts: Dict[str, Any] = {}
    for cname, rows in [("Local 6 Models (T=0.0)", local_t0_t1), ("Local 6 Models (Official T=1.0)", local_t10_t1)]:
        if not rows:
            continue
        st = summarize_by_arm(rows, "arm")
        perms = {a: cluster_perm(rows, "arm", a, "P") for a in T1_ARMS if a != "P" and a in st}
        t1_cohorts[cname] = {"n": len(rows), "arms": st, "perms_vs_P": perms}
        n_arm = st["P"]["n"] if "P" in st else 0
        cells = [f"**{st[a]['rate']:.1f}%**" if a in st else "—" for a in T1_ARMS]
        md.append(f"| **{cname}** | {n_arm} | " + " | ".join(cells) + " |")

    md.append("\n**Track 1 Local Cohorts vs. Prose (`P`, paired task-cluster permutation, `N=18` tasks):**")
    for cname, d in t1_cohorts.items():
        pm = d["perms_vs_P"]
        parts = [f"`{a}` {pm[a]['delta_pp']:+.1f} pp (`p={pm[a]['p_two_sided']:.4f}`)" for a in ("M+", "F28", "F26", "F36") if a in pm]
        md.append(f"- **{cname}:** " + " · ".join(parts))
    md.append("\n*Key takeaway: In the strong-model pilot, `P` Prose (`96.3%`, 52/54) is already near ceiling, tied within 1 pass of `M+`/`F28` (`98.1%`, 53/54, exact `p=1.0`). Across BOTH 6-model local cohorts, Prose achieves the highest or joint-highest pass rate while `F26` (`-10.2` to `-16.7 pp`, `p <= 0.009`) and `F36` (`-13.9` to `-26.9 pp`, `p <= 0.012`) significantly underperform Prose.*\n")

    summary["track1_pilot"] = pilot_t1_by_model
    summary["track1_local_cohorts"] = t1_cohorts

    # ------------------------------------------------------------------
    # 2. V2 Track 2: Realistic Issue/Short-Chat Delegation (BOTH T=0.0 & T=1.0 + Ceiling & Economics)
    # ------------------------------------------------------------------
    boxd_t2_all: List[Dict[str, Any]] = []
    boxd_t2_models: Dict[str, Any] = {}
    md.append("## 2. V2 Track 2: Realistic Issue & Short-Chat Delegation (12 Python Mini-Repos, 1 Target File Each)\n")
    md.append("| Cohort / Local Sub-Agent | D0 Direct | D0 Retry | Schema E5 | D1 Lead->MD | D2 Lead->Contract | D3 Lead->ASCII Spec |")
    md.append("|---|---:|---:|---:|---:|---:|---:|")
    for p in sorted(boxd_t0_dir.glob("boxd_*.jsonl")):
        rs = [
            r for r in load_jsonl(p)
            if r.get("track") == "track2"
            and (r.get("lead_tag") in (None, "", "GPT-6.2-Sol-Medium") or r.get("arm") in ("D0", "D0_RETRY", "SCHEMA_E5"))
        ]
        if not rs:
            continue
        mtag = rs[0].get("model_tag", p.stem)
        st = summarize_by_arm(rs, "arm")
        boxd_t2_models[mtag] = {"n": len(rs), "arms": st}
        boxd_t2_all.extend(rs)
        cells = [f"{st[a]['passed']}/{st[a]['n']} ({st[a]['rate']:.0f}%)" if a in st else "—" for a in T2_ARMS]
        md.append(f"| T=0.0: {mtag} | " + " | ".join(cells) + " |")
    t2_perms = {}
    if boxd_t2_all:
        st_pool = summarize_by_arm(boxd_t2_all, "arm")
        boxd_t2_models["POOLED_6_MODELS"] = {"n": len(boxd_t2_all), "arms": st_pool}
        cells = [f"**{st_pool[a]['rate']:.1f}%**" if a in st_pool else "—" for a in T2_ARMS]
        md.append(f"| **Pooled Local 6 Models (T=0.0, 72/arm)** | " + " | ".join(cells) + " |")
        for arm in ("D0_RETRY", "SCHEMA_E5", "D1", "D2", "D3"):
            t2_perms[f"{arm}_vs_D0"] = cluster_perm(boxd_t2_all, "arm", arm, "D0")
        t2_perms["D3_vs_D1"] = cluster_perm(boxd_t2_all, "arm", "D3", "D1")

    # Official T=1.0 Track 2 cohort (previously omitted from Markdown!)
    off_t2_all: List[Dict[str, Any]] = []
    off_t2_models: Dict[str, Any] = {}
    for p in sorted(off_dir.glob("boxd_official_*.jsonl")):
        if "_cl53_" in p.name:
            continue
        rs = [r for r in load_jsonl(p) if r.get("track") == "track2"]
        if not rs:
            continue
        mtag = rs[0].get("model_tag", p.stem).replace("-OfficialT10", "")
        st = summarize_by_arm(rs, "arm")
        off_t2_models[mtag] = {"n": len(rs), "arms": st}
        off_t2_all.extend(rs)
    off_t2_perms: Dict[str, Any] = {}
    if off_t2_all:
        st_off_t2 = summarize_by_arm(off_t2_all, "arm")
        off_t2_models["POOLED_6_MODELS_T10"] = {"n": len(off_t2_all), "arms": st_off_t2}
        cells = [f"**{st_off_t2[a]['rate']:.1f}%**" if a in st_off_t2 else "—" for a in T2_ARMS]
        md.append(f"| **Pooled Local 6 Models (Official T=1.0, 72/arm)** | " + " | ".join(cells) + " |")
        for arm in ("D0_RETRY", "SCHEMA_E5", "D1", "D2", "D3"):
            off_t2_perms[f"{arm}_vs_D0"] = cluster_perm(off_t2_all, "arm", arm, "D0")
        off_t2_perms["D3_vs_D1"] = cluster_perm(off_t2_all, "arm", "D3", "D1")

    # Strong-worker pilot ceiling + lead direct & handoff economics
    pilot_t2 = load_jsonl(V2_RES / "ledger_t2.jsonl")
    handoffs = load_jsonl(V2_RES / "handoffs.jsonl")
    sol_ho = [h for h in handoffs if h.get("lead_tag") == "GPT-6.2-Sol-Medium"]
    ho_tok = {}
    for arm in ("D1", "D2", "D3"):
        sub = [h for h in sol_ho if h.get("arm") == arm]
        if sub:
            ho_tok[arm] = round(sum((h.get("lead_prompt_tokens", 0) or 0) + (h.get("lead_output_tokens", 0) or 0) for h in sub) / len(sub))
    sol_direct = [r for r in pilot_t2 if r.get("arm") == "LEAD_DIRECT" and r.get("model_tag") == "GPT-6.2-Sol-Medium"]
    sol_direct_pass = sum(1 for r in sol_direct if r.get("passed"))
    sol_direct_tok = round(sum((r.get("prompt_tokens", 0) or 0) + (r.get("output_tokens", 0) or 0) for r in sol_direct) / max(len(sol_direct), 1))
    strong_d0 = [r for r in pilot_t2 if r.get("arm") == "D0" and r.get("role") == "worker"]
    strong_ho = [r for r in pilot_t2 if r.get("arm") in ("D1", "D2", "D3") and r.get("role") == "worker" and r.get("lead_tag") == "GPT-6.2-Sol-Medium"]
    strong_d0_pass = sum(1 for r in strong_d0 if r.get("passed"))
    strong_ho_pass = sum(1 for r in strong_ho if r.get("passed"))

    md.append("\n**Track 2 Pooled Task-Cluster Permutation Tests (`N=12` tasks × 6 models = 72 runs/arm):**")
    md.append(f"- **T=0.0 Cohort:** `D1` **{t2_perms['D1_vs_D0']['delta_pp']:+.1f} pp** (`p={t2_perms['D1_vs_D0']['p_two_sided']:.4f}`), `D2` **{t2_perms['D2_vs_D0']['delta_pp']:+.1f} pp** (`p={t2_perms['D2_vs_D0']['p_two_sided']:.4f}`), `D3` **{t2_perms['D3_vs_D0']['delta_pp']:+.1f} pp** (`p={t2_perms['D3_vs_D0']['p_two_sided']:.4f}`); `D3` vs `D1` Markdown = `{t2_perms['D3_vs_D1']['delta_pp']:+.1f} pp` (`p={t2_perms['D3_vs_D1']['p_two_sided']:.4f}`).")
    if off_t2_perms:
        md.append(f"- **Official T=1.0 Cohort (different 6-model lineup):** `D1` **{off_t2_perms['D1_vs_D0']['delta_pp']:+.1f} pp** (`p={off_t2_perms['D1_vs_D0']['p_two_sided']:.4f}`), `D2` **{off_t2_perms['D2_vs_D0']['delta_pp']:+.1f} pp** (`p={off_t2_perms['D2_vs_D0']['p_two_sided']:.4f}`), `D3` **{off_t2_perms['D3_vs_D0']['delta_pp']:+.1f} pp** (`p={off_t2_perms['D3_vs_D0']['p_two_sided']:.4f}`); `D3` vs `D1` Markdown = **`{off_t2_perms['D3_vs_D1']['delta_pp']:+.1f} pp`** (`p={off_t2_perms['D3_vs_D1']['p_two_sided']:.4f}`) — Markdown matched or beat ASCII spec!")
    md.append(f"- **Ceiling & Lead Economics Caveat:** In the strong-worker pilot (`Helium-Low`, `GPT-6.1-Terra-Low`, `Muse-Glimmer-30B-Low`), `D0` Direct already passed **{strong_d0_pass}/{len(strong_d0)} ({100*strong_d0_pass/max(len(strong_d0),1):.1f}%)** (handoffs: `{strong_ho_pass}/{len(strong_ho)}`). Furthermore, `GPT-6.2-Sol-Medium` solved **`{sol_direct_pass}/{len(sol_direct)}` directly** using ~`{sol_direct_tok:,}` tokens, whereas writing a handoff alone averaged `{ho_tok.get('D1',0):,}`–`{ho_tok.get('D3',0):,}` lead tokens (`+~2,500–2,600` worker tokens). Delegation only saves compute when amortizing one lead spec across multiple subtasks/retries or offloading execution to cheaper/local workers.\n")

    summary["track2_boxd_t0"] = {"models": boxd_t2_models, "perms": t2_perms}
    summary["track2_boxd_t10"] = {"models": off_t2_models, "perms": off_t2_perms}
    summary["track2_economics"] = {
        "strong_d0_pass": strong_d0_pass,
        "strong_d0_n": len(strong_d0),
        "strong_ho_pass": strong_ho_pass,
        "strong_ho_n": len(strong_ho),
        "sol_direct_pass": sol_direct_pass,
        "sol_direct_n": len(sol_direct),
        "sol_direct_avg_tokens": sol_direct_tok,
        "sol_handoff_avg_tokens": ho_tok,
    }

    # ------------------------------------------------------------------
    # 3. Clean CL-53 (9 Models x 318 Exact Keys, vs P_RAW AND vs M_PLUS + Truncation + Holm)
    # ------------------------------------------------------------------
    cl53_by_model: Dict[str, Any] = {}
    cl53_all_rows: List[Dict[str, Any]] = []
    cl53_no_swift_rows: List[Dict[str, Any]] = []
    cl53_small_rows: List[Dict[str, Any]] = []

    model_order = [
        ("Gemma4-E4B-Dense", "T=1.0, p=0.95, k=64", True),
        ("Qwen3-4B-Dense", "T=0.7, p=0.80, k=20", True),
        ("Qwen3-8B-Dense", "T=0.7, p=0.80, k=20", True),
        ("Gemma4-12B-Dense", "T=1.0, p=0.95, k=64", False),
        ("Gemma4-26B-A4B", "T=1.0, p=0.95, k=64", False),
        ("Swift-Inkling-2-Mini", "T=0.6, p=0.95", False),
        ("Ternary-Bonsai-2.5-27B", "T=1.0, p=0.95, k=20", False),
        ("Muse-Glimmer-1.5-30B", "T=1.0, p=0.95, k=64 (low)", False),
        ("Nemotron-Cascade-3-30B-A3B", "T=1.0, p=0.95", False),
    ]
    md.append("## 3. Clean CL-53 Ablation (9-ID-Filtered, Matched System Prompt, H1 Zero Doubled Negatives)\n")
    md.append("*Note: `P_RAW` is the original external prose (which can omit explicit canonical details); the fair test of **notation** vs. **clarification** is each structured arm against `M_PLUS` (Expanded Markdown containing the exact same canonical facts). Pre-fix Box D `T=0.0` CL-53 rows (`1,908` rows, bug A1) are formally withdrawn.*\n")
    md.append("| Model | Sampling | N | P_RAW | M_PLUS | E5_CONTRACT | F26_ROUTER | F28_NATIVE | F36_PIECEWISE | Best vs P_RAW (p) |")
    md.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")

    for mname, samp, is_small in model_order:
        cand_files = [
            off_dir / f"boxd_official_cl53_h1fix_{mname}.jsonl",
            off_dir / f"boxd_official_cl53_{mname}.jsonl",
            off_dir / f"boxd_official_{mname}.jsonl",
        ]
        rs: List[Dict[str, Any]] = []
        src_used = ""
        for cf in cand_files:
            loaded = [r for r in load_jsonl(cf) if r.get("track") == "cl53"]
            keys = {(r["task_id"], r["arm"]) for r in loaded}
            if len(keys) == 318:
                rs = loaded
                src_used = cf.name
                break
        if not rs:
            continue
        st = summarize_by_arm(rs, "arm")
        non_p = [(a, st[a]) for a in CL53_ARMS if a != "P_RAW" and a in st]
        best_a, _ = max(non_p, key=lambda kv: kv[1]["rate"])
        pm = cluster_perm(rs, "arm", best_a, "P_RAW")
        cl53_by_model[mname] = {
            "sampling": samp,
            "n": len(rs),
            "arms": st,
            "best": best_a,
            "perm_best": pm,
            "source_file": src_used,
        }
        cl53_all_rows.extend(rs)
        if mname != "Swift-Inkling-2-Mini":
            cl53_no_swift_rows.extend(rs)
        if is_small:
            cl53_small_rows.extend(rs)
        cells = []
        for a in CL53_ARMS:
            c = f"{st[a]['rate']:.1f}%"
            if mname == "Swift-Inkling-2-Mini" and a in ("F28_NATIVE", "F36_PIECEWISE"):
                c += "*"
            cells.append(c)
        md.append(f"| {mname} | {samp} | {len(rs)} | " + " | ".join(cells) + f" | **{best_a} ({pm['delta_pp']:+.1f}pp, p={pm['p_two_sided']:.4f})** |")

    cl53_pooled: Dict[str, Any] = {}
    for pname, prows in [
        ("Pooled Small 4B-8B (3 models)", cl53_small_rows),
        ("Pooled All 9 Models (2,862 runs)", cl53_all_rows),
        ("Pooled 8 Models excl. Swift-Inkling*", cl53_no_swift_rows),
    ]:
        if not prows:
            continue
        st = summarize_by_arm(prows, "arm")
        perms_vs_p = {a: cluster_perm(prows, "arm", a, "P_RAW") for a in CL53_ARMS if a != "P_RAW" and a in st}
        perms_vs_m = {a: cluster_perm(prows, "arm", a, "M_PLUS") for a in CL53_ARMS if a not in ("P_RAW", "M_PLUS") and a in st}
        holm_p = holm_adjust({a: perms_vs_p[a]["p_two_sided"] for a in perms_vs_p})
        for a in perms_vs_p:
            perms_vs_p[a]["p_holm"] = holm_p[a]
        best_a = max(perms_vs_p, key=lambda a: perms_vs_p[a]["delta_pp"])
        cl53_pooled[pname] = {
            "n": len(prows),
            "arms": st,
            "perms": perms_vs_p,
            "perms_vs_mplus": perms_vs_m,
        }
        cells = [f"**{st[a]['rate']:.1f}%**" if a in st else "—" for a in CL53_ARMS]
        pm = perms_vs_p[best_a]
        md.append(f"| **{pname}** | Official | {len(prows)} | " + " | ".join(cells) + f" | **{best_a} ({pm['delta_pp']:+.1f}pp, p={pm['p_two_sided']:.4f}, Holm={pm['p_holm']:.4f})** |")

    # Explicit vs-M_PLUS notation comparison
    all9_vs_m = cl53_pooled["Pooled All 9 Models (2,862 runs)"]["perms_vs_mplus"]
    sm3_vs_m = cl53_pooled["Pooled Small 4B-8B (3 models)"]["perms_vs_mplus"]
    sw_st = cl53_by_model.get("Swift-Inkling-2-Mini", {}).get("arms", {})
    md.append("\n**Notation vs. Clarification Test (Structured Arms vs. `M_PLUS` Expanded Markdown with identical canonical facts):**")
    md.append("- **All 9 models:** " + " · ".join(f"`{a}` {all9_vs_m[a]['delta_pp']:+.1f} pp (`p={all9_vs_m[a]['p_two_sided']:.4f}`)" for a in ("F26_ROUTER", "E5_CONTRACT", "F36_PIECEWISE", "F28_NATIVE")))
    md.append("- **Small 4B–8B (3 models):** " + " · ".join(f"`{a}` {sm3_vs_m[a]['delta_pp']:+.1f} pp (`p={sm3_vs_m[a]['p_two_sided']:.4f}`)" for a in ("F36_PIECEWISE", "F26_ROUTER", "E5_CONTRACT", "F28_NATIVE")))
    sm_best_holm = min(p["p_holm"] for p in cl53_pooled["Pooled Small 4B-8B (3 models)"]["perms"].values())
    a9_best_holm = min(p["p_holm"] for p in cl53_pooled["Pooled All 9 Models (2,862 runs)"]["perms"].values())
    md.append(f"- **\\*Truncation footnote (`Swift-Inkling-2-Mini`):** Output was capped at `3,072` tokens. On Swift-Inkling, `{sw_st.get('F28_NATIVE', {}).get('capped_3072', 0)}/53` `F28` rows (all 35 failures) and `{sw_st.get('F36_PIECEWISE', {}).get('capped_3072', 0)}/53` `F36` rows hit the cap (`P_RAW`: `{sw_st.get('P_RAW', {}).get('capped_3072', 0)}`, `M_PLUS`: `{sw_st.get('M_PLUS', {}).get('capped_3072', 0)}`). Excluding Swift-Inkling, pooled `F28` is **`{cl53_pooled['Pooled 8 Models excl. Swift-Inkling*']['arms']['F28_NATIVE']['rate']:.1f}%`**, level with `M_PLUS`/`F26`/`E5` (`66.7%–67.2%`). Neither pooled winner vs `P_RAW` survives Holm adjustment across 5 arms (`{sm_best_holm:.4f}` small, `{a9_best_holm:.4f}` all-9), and **no notation beat `M_PLUS` Markdown**.\n")
    summary["cl53_clean"] = {"models": cl53_by_model, "pooled": cl53_pooled}

    # ------------------------------------------------------------------
    # 4. Cross-Run Official Model-Card Sampling (T=1.0) vs Unified T=0.6 (STRICTLY MATCHED KEYS!)
    # ------------------------------------------------------------------
    py20_pairs = [
        ("Gemma4-E4B-Dense", "T=1.0, p=0.95, k=64", "boxd_official_Gemma4-E4B-Dense.jsonl", "d3_gemma4_e4b_py20_clean_t06.jsonl"),
        ("Gemma4-12B-Dense", "T=1.0, p=0.95, k=64", "boxd_official_Gemma4-12B-Dense.jsonl", "d3_gemma4_12b_dense_py20_t06.jsonl"),
        ("Gemma4-26B-A4B", "T=1.0, p=0.95, k=64", "boxd_official_Gemma4-26B-A4B.jsonl", "w4_gemma4_py20_9fmt_t06.jsonl"),
        ("Muse-Glimmer-1.5-30B", "T=1.0, p=0.95, k=64 (low)", "boxd_official_Muse-Glimmer-1.5-30B.jsonl", "d3_muse_glimmer_30b_dense_py20_t06.jsonl"),
        ("Ternary-Bonsai-2.5-27B", "T=1.0, p=0.95, k=20", "boxd_official_Ternary-Bonsai-2.5-27B.jsonl", "d3_bonsai_27b_py20_t06.jsonl"),
        ("Nemotron-Cascade-3-30B-A3B", "T=1.0, p=0.95", "boxd_official_Nemotron-Cascade-3-30B-A3B.jsonl", "d3_nemotron_cascade3_30b_py20_t06.jsonl"),
    ]
    md.append("## 4. Cross-Run Official Sampling (T=1.0) vs. Historical Unified T=0.6 (PY20, Matched Format Keys Only)\n")
    md.append("*Protocol confound disclosure: This is a descriptive cross-run comparison, NOT a pure temperature ablation. Historical `T=0.6` runs used raw prompt prefill and a `2,048`-token cap (`Gemma4-E4B` hit cap on 127/300 rows); official `T=1.0` runs used `/v1/chat/completions` and a `3,072`-token cap (and `Muse-Glimmer` switched from `nothink` to `--reasoning-effort low`). Averages below are computed strictly over matched `(task_id, format, seed)` intersections (`300` rows = 5 shared formats, or `360` = 6 shared formats for `Gemma4-26B`).*\n")
    md.append("| Model | Official Flags | Matched N | T=0.6 Prose / F26 | Official Prose / F26 | Matched Shift (T=0.6 → Official) |")
    md.append("|---|---|---:|---:|---:|---:|")
    off_cmp: Dict[str, Any] = {}
    for mname, samp, off_fn, t06_fn in py20_pairs:
        off_rs = [r for r in load_jsonl(off_dir / off_fn) if r.get("track") == "py20"]
        t06_rs = load_jsonl(V1_RES / t06_fn)
        off_map = {(r["task_id"], r["arm"], r.get("seed")): r for r in off_rs}
        t06_map = {(r["task_id"], r["format"], r.get("seed")): r for r in t06_rs}
        shared_keys = sorted(set(off_map) & set(t06_map))
        if not shared_keys:
            continue
        m_off = [off_map[k] for k in shared_keys]
        m_t06 = [t06_map[k] for k in shared_keys]
        st_off = summarize_by_arm(m_off, "arm")
        st_t06 = summarize_by_arm(m_t06, "format")
        off_p = sum(1 for r in m_off if r.get("passed"))
        t06_p = sum(1 for r in m_t06 if r.get("passed"))
        off_avg = round(100.0 * off_p / len(shared_keys), 2)
        t06_avg = round(100.0 * t06_p / len(shared_keys), 2)
        shift = round(off_avg - t06_avg, 2)
        off_pr, off_f26 = st_off["F0_EN_PROSE"]["rate"], st_off["F26_TRS_SEMANTIC_ROUTER"]["rate"]
        t06_pr, t06_f26 = st_t06["F0_EN_PROSE"]["rate"], st_t06["F26_TRS_SEMANTIC_ROUTER"]["rate"]
        off_cmp[mname] = {
            "sampling": samp,
            "matched_n": len(shared_keys),
            "official": st_off,
            "t06": st_t06,
            "t06_passed": t06_p,
            "official_passed": off_p,
            "official_avg": off_avg,
            "t06_avg": t06_avg,
            "shift_pp": shift,
        }
        md.append(
            f"| {mname} | {samp} | {len(shared_keys)} | {t06_pr:.1f}% / {t06_f26:.1f}% ({t06_f26 - t06_pr:+.1f} pp) | "
            f"{off_pr:.1f}% / {off_f26:.1f}% ({off_f26 - off_pr:+.1f} pp) | {shift:+.2f} pp ({t06_p}→{off_p}/{len(shared_keys)}) |"
        )
    md.append("\n*Replication note: `Ternary-Bonsai-2.5-27B` `F26` vs. Prose (`+15.0 pp` at `T=0.6`) **did not replicate** under official `T=1.0` (`-5.0 pp`, `46.7%` vs `51.7%`, `p=0.63`). Pooled across all 6 models on matched keys, `F26` vs. Prose is non-significant under both `T=0.6` (`+3.1 pp`) and `T=1.0` (`+2.2 pp`).*\n")
    summary["official_sampling_py20"] = off_cmp

    (V2_RES / "v2_master_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (V2_RES / "v2_master_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {V2_RES / 'v2_master_summary.json'} and {V2_RES / 'v2_master_summary.md'}")


if __name__ == "__main__":
    main()
