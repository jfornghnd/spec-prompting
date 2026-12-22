#!/usr/bin/env python3
"""Master V2 + Clean CL-53 + Official Model-Card Sampling Audit.

Ingests:
  1. V2 Pilot Track 1 (`v2/results/ledger_t1.jsonl`: 30B + Frontier, 18 fresh complex Python tasks x 7 arms)
  2. V2 Box D T=0.0 Track 1 & Track 2 (`v2/results/boxd/boxd_*.jsonl`: 6 local models 4B-27B;
     pre-fix A1 CL-53 rows are explicitly EXCLUDED/WITHDRAWN)
  3. V2 Box D Official Model-Card Sampling (`v2/results/boxd_official/boxd_official_*.jsonl`):
     PY20, H1+H2 Clean CL-53 (`P_RAW`, `M_PLUS`, `E5_CONTRACT`, `F26_ROUTER`, `F28_NATIVE`, `F36_PIECEWISE`),
     Track 1, Track 2
  4. V1 Unified T=0.6 PY20 baselines for side-by-side Official Sampling vs T=0.6 comparison lines

Writes:
  - v2/results/v2_master_summary.json
  - v2/results/v2_master_summary.md
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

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
        "rate_a": round(sum(ra_list) / len(ra_list), 2),
        "rate_b": round(sum(rb_list) / len(rb_list), 2),
        "delta_pp": round(obs, 2),
        "p_two_sided": round((ge + 1) / (n_perm + 1), 4),
    }


def summarize_by_arm(rows: List[Dict[str, Any]], key_field: str = "arm") -> Dict[str, Dict[str, Any]]:
    by_arm: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_arm[str(r.get(key_field, ""))].append(r)
    out = {}
    for arm, rs in sorted(by_arm.items()):
        p = sum(1 for r in rs if r.get("passed"))
        n = len(rs)
        out[arm] = {"passed": p, "n": n, "rate": round(100.0 * p / n, 2) if n else 0.0}
    return out


def main() -> None:
    summary: Dict[str, Any] = {}
    md: List[str] = ["# V2 Controlled English-Spectrum, Realistic Delegation & Official Sampling Audit\n"]

    # ------------------------------------------------------------------
    # 1. V2 Pilot Track 1 (30B + Frontier, 18 fresh complex Python tasks)
    # ------------------------------------------------------------------
    pilot_t1 = [r for r in load_jsonl(V2_RES / "ledger_t1.jsonl") if r.get("track") == "track1"]
    pilot_t1_by_model: Dict[str, Any] = {}
    models_t1 = sorted({r.get("model_tag", "") for r in pilot_t1 if r.get("model_tag")})
    md.append("## 1. V2 Track 1: 7-Arm English-to-Spec Spectrum (18 Fresh Complex Python Tasks)\n")
    md.append("| Model | N | P (Prose) | M (Markdown) | M+ (Expanded MD) | E5 (Contract) | F26 (Router) | F28 (Native) | F36 (Piecewise) |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for m in models_t1:
        rs = [r for r in pilot_t1 if r.get("model_tag") == m]
        st = summarize_by_arm(rs, "arm")
        pilot_t1_by_model[m] = {"n": len(rs), "arms": st}
        cells = [f"{st[a]['rate']:.1f}%" if a in st else "—" for a in T1_ARMS]
        md.append(f"| {m} | {len(rs)} | " + " | ".join(cells) + " |")
    if pilot_t1:
        st_all = summarize_by_arm(pilot_t1, "arm")
        pilot_t1_by_model["POOLED_PILOT_3_MODELS"] = {"n": len(pilot_t1), "arms": st_all}
        cells = [f"**{st_all[a]['rate']:.1f}%**" if a in st_all else "—" for a in T1_ARMS]
        md.append(f"| **Pooled Pilot (3 models)** | {len(pilot_t1)} | " + " | ".join(cells) + " |")
    summary["track1_pilot"] = pilot_t1_by_model

    # ------------------------------------------------------------------
    # 2. V2 Track 2: Realistic GitHub-Issue & Short-Chat Mini-Repos (Box D T=0.0, 6 Models)
    # ------------------------------------------------------------------
    boxd_t0_dir = V2_RES / "boxd"
    boxd_t2_all: List[Dict[str, Any]] = []
    boxd_t2_models: Dict[str, Any] = {}
    md.append("\n## 2. V2 Track 2: Realistic GitHub-Issue & Short-Chat Delegation (12 Mini-Repos, 0-Leak Frozen Lead)\n")
    md.append("| Sub-Agent (Box D T=0.0) | D0 Direct | D0 Retry | Schema E5 | D1 Lead->MD | D2 Lead->Contract | D3 Lead->ASCII Spec |")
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
        md.append(f"| {mtag} | " + " | ".join(cells) + " |")
    t2_perms = {}
    if boxd_t2_all:
        st_pool = summarize_by_arm(boxd_t2_all, "arm")
        boxd_t2_models["POOLED_6_MODELS"] = {"n": len(boxd_t2_all), "arms": st_pool}
        cells = [f"**{st_pool[a]['rate']:.1f}%**" if a in st_pool else "—" for a in T2_ARMS]
        md.append(f"| **Pooled 6 Local Models (4B-27B)** | " + " | ".join(cells) + " |")
        for arm in ("D0_RETRY", "SCHEMA_E5", "D1", "D2", "D3"):
            t2_perms[f"{arm}_vs_D0"] = cluster_perm(boxd_t2_all, "arm", arm, "D0")
        t2_perms["D3_vs_D1"] = cluster_perm(boxd_t2_all, "arm", "D3", "D1")
        md.append("\n**Track 2 Pooled Task-Cluster Permutation Tests (`N=12` tasks × 6 models = 72 runs/arm):**")
        for k, v in t2_perms.items():
            md.append(f"- `{k}`: **{v['delta_pp']:+.1f} pp** (`{v['rate_a']:.1f}%` vs `{v['rate_b']:.1f}%`, two-sided `p = {v['p_two_sided']:.4f}`)")
    summary["track2_boxd_t0"] = {"models": boxd_t2_models, "perms": t2_perms}

    # ------------------------------------------------------------------
    # 3. Clean Parity-Verified CL-53 (H1+H2 Fixed, Official Sampling)
    # ------------------------------------------------------------------
    off_dir = V2_RES / "boxd_official"
    cl53_by_model: Dict[str, Any] = {}
    cl53_all_rows: List[Dict[str, Any]] = []
    cl53_small_rows: List[Dict[str, Any]] = []

    model_order = [
        ("Gemma4-E4B-Dense", "T=1.0, p=0.95, k=64", True),
        ("Qwen3-4B-Dense", "T=0.7, p=0.80, k=20", True),
        ("Qwen3-8B-Dense", "T=0.7, p=0.80, k=20", True),
        ("Gemma4-12B-Dense", "T=1.0, p=0.95, k=64", False),
        ("Gemma4-26B-A4B", "T=1.0, p=0.95, k=64", False),
        ("Swift-Inkling-2-Mini", "T=0.6, p=0.95", False),
        ("Ternary-Bonsai-2.5-27B", "T=1.0, p=0.95", False),
        ("Muse-Glimmer-1.5-30B", "T=1.0, p=0.95", False),
        ("Nemotron-Cascade-3-30B-A3B", "T=1.0, p=0.95", False),
    ]
    md.append("\n## 3. Clean Parity-Verified CL-53 Ablation (Zero Signature Leaks, Zero Doubled Negatives, Matched System Prompt)\n")
    md.append("*Note: Pre-fix Box D T=0.0 CL-53 rows (affected by bug A1) are formally withdrawn and excluded here.*\n")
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
            if len(loaded) >= 300:
                rs = loaded
                src_used = cf.name
                break
        if not rs:
            for cf in cand_files:
                loaded = [r for r in load_jsonl(cf) if r.get("track") == "cl53"]
                if loaded:
                    rs = loaded
                    src_used = cf.name
                    break
        if not rs:
            continue
        st = summarize_by_arm(rs, "arm")
        non_p = [(a, st[a]) for a in CL53_ARMS if a != "P_RAW" and a in st]
        best_a, _ = max(non_p, key=lambda kv: kv[1]["rate"]) if non_p else ("NONE", {"rate": 0.0})
        pm = cluster_perm(rs, "arm", best_a, "P_RAW") if best_a != "NONE" else {"delta_pp": 0.0, "p_two_sided": 1.0}
        cl53_by_model[mname] = {
            "sampling": samp,
            "n": len(rs),
            "arms": st,
            "best": best_a,
            "perm_best": pm,
            "h1_clean": ("h1fix" in src_used) or (mname not in ("Gemma4-E4B-Dense", "Gemma4-12B-Dense")),
        }
        cl53_all_rows.extend(rs)
        if is_small:
            cl53_small_rows.extend(rs)
        cells = [f"{st[a]['rate']:.1f}%" if a in st else "—" for a in CL53_ARMS]
        md.append(f"| {mname} | {samp} | {len(rs)} | " + " | ".join(cells) + f" | **{best_a} ({pm['delta_pp']:+.1f}pp, p={pm['p_two_sided']:.4f})** |")

    cl53_pooled: Dict[str, Any] = {}
    for pname, prows in [("Pooled Small 4B-8B (3 models)", cl53_small_rows), ("Pooled All Clean CL-53 Models", cl53_all_rows)]:
        if not prows:
            continue
        st = summarize_by_arm(prows, "arm")
        perms = {a: cluster_perm(prows, "arm", a, "P_RAW") for a in CL53_ARMS if a != "P_RAW" and a in st}
        best_a = max(perms, key=lambda a: perms[a]["delta_pp"]) if perms else "NONE"
        cl53_pooled[pname] = {"n": len(prows), "arms": st, "perms": perms}
        cells = [f"**{st[a]['rate']:.1f}%**" if a in st else "—" for a in CL53_ARMS]
        pm = perms.get(best_a, {"delta_pp": 0.0, "p_two_sided": 1.0})
        md.append(f"| **{pname}** | Official | {len(prows)} | " + " | ".join(cells) + f" | **{best_a} ({pm['delta_pp']:+.1f}pp, p={pm['p_two_sided']:.4f})** |")
    summary["cl53_clean"] = {"models": cl53_by_model, "pooled": cl53_pooled}

    # ------------------------------------------------------------------
    # 4. Official Model-Card Sampling (T=1.0) vs Unified T=0.6 Comparison Lines (PY20)
    # ------------------------------------------------------------------
    py20_pairs = [
        ("Gemma4-E4B-Dense", "T=1.0, p=0.95, k=64", "boxd_official_Gemma4-E4B-Dense.jsonl", "d3_gemma4_e4b_py20_clean_t06.jsonl"),
        ("Gemma4-12B-Dense", "T=1.0, p=0.95, k=64", "boxd_official_Gemma4-12B-Dense.jsonl", "d3_gemma4_12b_dense_py20_t06.jsonl"),
        ("Gemma4-26B-A4B", "T=1.0, p=0.95, k=64", "boxd_official_Gemma4-26B-A4B.jsonl", "w4_gemma4_py20_9fmt_t06.jsonl"),
        ("Muse-Glimmer-1.5-30B", "T=1.0, p=0.95", "boxd_official_Muse-Glimmer-1.5-30B.jsonl", "d3_muse_glimmer_30b_dense_py20_t06.jsonl"),
        ("Ternary-Bonsai-2.5-27B", "T=1.0, p=0.95", "boxd_official_Ternary-Bonsai-2.5-27B.jsonl", "d3_bonsai_27b_py20_t06.jsonl"),
        ("Nemotron-Cascade-3-30B-A3B", "T=1.0, p=0.95", "boxd_official_Nemotron-Cascade-3-30B-A3B.jsonl", "d3_nemotron_cascade3_30b_py20_t06.jsonl"),
    ]
    md.append("\n## 4. Official Model-Card Sampling (T=1.0) vs Unified T=0.6 Comparison Lines (Core PY20)\n")
    md.append("| Model | Official Sampling | T=0.6 Prose | T=0.6 Best Struct | Official Prose | Official Best Struct | Official vs T=0.6 Shift |")
    md.append("|---|---|---:|---|---:|---|---:|")
    off_cmp: Dict[str, Any] = {}
    py_fmts = ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS", "F3_HOARE_FORMAL"]
    for mname, samp, off_fn, t06_fn in py20_pairs:
        off_rs = [r for r in load_jsonl(off_dir / off_fn) if r.get("track") == "py20"]
        t06_rs = [r for r in load_jsonl(V1_RES / t06_fn) if r.get("format") in py_fmts]
        if not off_rs:
            continue
        st_off = summarize_by_arm(off_rs, "arm")
        st_t06 = summarize_by_arm(t06_rs, "format")
        off_pr = st_off.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        t06_pr = st_t06.get("F0_EN_PROSE", {"rate": 0.0})["rate"]
        off_b = max([(f, s) for f, s in st_off.items() if f != "F0_EN_PROSE"], key=lambda kv: kv[1]["rate"])
        t06_b = max([(f, s) for f, s in st_t06.items() if f != "F0_EN_PROSE"], key=lambda kv: kv[1]["rate"]) if st_t06 else ("—", {"rate": 0.0})
        off_avg = sum(s["rate"] for s in st_off.values()) / max(len(st_off), 1)
        t06_avg = sum(s["rate"] for s in st_t06.values()) / max(len(st_t06), 1) if st_t06 else 0.0
        off_cmp[mname] = {
            "sampling": samp,
            "official": st_off,
            "t06": st_t06,
            "official_avg": round(off_avg, 2),
            "t06_avg": round(t06_avg, 2),
            "shift_pp": round(off_avg - t06_avg, 2),
        }
        md.append(
            f"| {mname} | {samp} | {t06_pr:.1f}% | {t06_b[0][:3]} ({t06_b[1]['rate']:.1f}%) | "
            f"{off_pr:.1f}% | {off_b[0][:3]} ({off_b[1]['rate']:.1f}%) | {off_avg - t06_avg:+.1f} pp |"
        )
    summary["official_sampling_py20"] = off_cmp

    # ------------------------------------------------------------------
    # 5. Box D Official Sampling Track 1 & Track 2 (T=1.0)
    # ------------------------------------------------------------------
    off_t1_all: List[Dict[str, Any]] = []
    off_t2_all: List[Dict[str, Any]] = []
    for p in sorted(off_dir.glob("boxd_official_*.jsonl")):
        if "_cl53_" in p.name:
            continue
        for r in load_jsonl(p):
            if r.get("track") == "track1":
                off_t1_all.append(r)
            elif r.get("track") == "track2":
                off_t2_all.append(r)
    if off_t1_all:
        summary["official_sampling_track1"] = summarize_by_arm(off_t1_all, "arm")
    if off_t2_all:
        summary["official_sampling_track2"] = {
            "arms": summarize_by_arm(off_t2_all, "arm"),
            "perms": {
                a: cluster_perm(off_t2_all, "arm", a, "D0")
                for a in ("D1", "D2", "D3")
                if any(r.get("arm") == a for r in off_t2_all)
            },
        }

    (V2_RES / "v2_master_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (V2_RES / "v2_master_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {V2_RES / 'v2_master_summary.json'} and {V2_RES / 'v2_master_summary.md'}")


if __name__ == "__main__":
    main()
