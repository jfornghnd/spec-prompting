"""V2 Calibration Pilot Statistical & Billing-Ledger Auditor.

Reads immutable append-only `v2/results/ledger.jsonl` and `v2/results/handoffs.jsonl`,
computing:
  - Track 1 mechanism decomposition (M-P layout, M+-M expansion, E5-M+ slotting, F36-E5 notation)
  - Calibration band check (40-85% accuracy on E5 / D0) + discordant task counts
  - Exact task-level sign-flip permutation tests & non-inferiority screening (-3 pp / >=15% tokens)
  - Track 2 end-to-end economics at K=1 and K=4 (including ALL lead thinking tokens + retries!)
  - Anti-solution-paste leak rates & overall + paired static hygiene
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

V2_ROOT = Path(__file__).resolve().parent


def sign_flip_p(diffs: List[float], n_perm: int = 10000, seed: int = 42) -> float:
    nz = [d for d in diffs if abs(d) > 1e-12]
    if not nz:
        return 1.0
    obs = abs(sum(nz) / len(diffs))
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_perm):
        s = sum(d if rng.random() < 0.5 else -d for d in nz) / len(diffs)
        if abs(s) >= obs - 1e-12:
            ge += 1
    return (ge + 1) / (n_perm + 1)


def main() -> int:
    res_dir = V2_ROOT / "results"
    ledger_files = sorted(res_dir.glob("ledger*.jsonl"))
    handoffs_p = res_dir / "handoffs.jsonl"
    if not ledger_files:
        print("No ledger*.jsonl found yet.")
        return 1

    all_rows = []
    for lp in ledger_files:
        all_rows.extend(json.loads(ln) for ln in lp.read_text(encoding="utf-8").splitlines() if ln.strip())
    handoffs = {}
    if handoffs_p.exists():
        for ln in handoffs_p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                h = json.loads(ln)
                handoffs[h["handoff_id"]] = h

    # Final rows vs infra retries
    infra_rows = [r for r in all_rows if r.get("failure_class") == "InfraError"]
    final_rows = [r for r in all_rows if r.get("is_final") and r.get("failure_class") != "InfraError"]

    md: List[str] = [
        "# V2 Calibration Pilot Audit Report",
        "",
        f"- Total immutable ledger attempts: **{len(all_rows)}** (`{len(final_rows)}` final scored/compiled, `{len(infra_rows)}` infra retries preserved in ledger)",
        "",
        "## 1. Track 1 — 5-Arm Controlled Ladder (`P -> M -> M+ -> E5 -> F36`)",
        "",
    ]

    t1 = [r for r in final_rows if r["track"] == "track1"]
    workers_t1 = sorted(set(r["worker_tag"] for r in t1))
    arms_t1 = ["P", "M", "M+", "E5", "F36"]

    for w in workers_t1:
        sub = [r for r in t1 if r["worker_tag"] == w]
        by_arm = defaultdict(dict)
        for r in sub:
            by_arm[r["arm"]][r["task_id"]] = r
        e5_rows = list(by_arm["E5"].values())
        e5_acc = 100.0 * sum(1 for r in e5_rows if r["passed"]) / max(1, len(e5_rows))
        band = "IN BAND (40-85%)" if 40.0 <= e5_acc <= 85.0 else ("SATURATED (>85%)" if e5_acc > 85.0 else "FLOOR (<40%)")
        md.append(f"### {w} — E5 Calibration: **{e5_acc:.1f}%** [{band}]")
        md.append("")
        md.append("| Arm | N | Pass | Pass+Clean | Extract OK | Avg Think Tok | Avg Out Tok | Med Lat(s) |")
        md.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for a in arms_t1:
            rows = list(by_arm[a].values())
            if not rows:
                continue
            n = len(rows)
            p_rate = 100.0 * sum(1 for r in rows if r["passed"]) / n
            pc_rate = 100.0 * sum(1 for r in rows if r["passed"] and r.get("static_clean")) / n
            ex_rate = 100.0 * sum(1 for r in rows if r.get("extracted_ok")) / n
            thk = sum(r["reasoning_tokens"] for r in rows) / n
            out = sum(r["output_tokens"] for r in rows) / n
            lat = statistics.median(r["wall_s"] for r in rows)
            md.append(f"| {a} | {n} | {p_rate:.1f}% | {pc_rate:.1f}% | {ex_rate:.1f}% | {thk:.0f} | {out:.0f} | {lat:.1f}s |")

        # Prespecified pairwise mechanism contrasts
        md.append("")
        md.append("| Mechanism Contrast | Shared N | Delta Pass (pp) | Discordant (W/L) | p (acc) | Think Delta | p (think) | Gate C Screen |")
        md.append("|---|---:|---:|---|---:|---:|---:|---|")
        for label, a_hi, a_lo in [
            ("Layout (M - P)", "M", "P"),
            ("Expansion (M+ - M)", "M+", "M"),
            ("Slotting (E5 - M+)", "E5", "M+"),
            ("**Notation (F36 - E5) [PRIMARY]**", "F36", "E5"),
            ("End-to-End (F36 - P)", "F36", "P"),
        ]:
            shared = sorted(set(by_arm[a_hi]) & set(by_arm[a_lo]))
            if not shared:
                continue
            acc_d = [(1.0 if by_arm[a_hi][t]["passed"] else 0.0) - (1.0 if by_arm[a_lo][t]["passed"] else 0.0) for t in shared]
            wins = sum(1 for d in acc_d if d > 0)
            losses = sum(1 for d in acc_d if d < 0)
            dpp = 100.0 * sum(acc_d) / len(shared)
            p_acc = sign_flip_p(acc_d)
            thk_lo = [by_arm[a_lo][t]["reasoning_tokens"] for t in shared]
            thk_hi = [by_arm[a_hi][t]["reasoning_tokens"] for t in shared]
            thk_d = [h - l for h, l in zip(thk_hi, thk_lo)]
            base_thk = sum(thk_lo) / len(shared)
            pct_thk = 100.0 * (sum(thk_d) / len(shared)) / base_thk if base_thk > 0 else 0.0
            p_thk = sign_flip_p(thk_d)
            if (wins - losses) >= 2:
                gate = "ADVANCE (Acc)"
            elif dpp > -3.0 and pct_thk <= -15.0:
                gate = "ADVANCE (Eff)"
            else:
                gate = "HOLD/INCONCLUSIVE"
            md.append(f"| {label} | {len(shared)} | {dpp:+.1f} pp | {wins}W / {losses}L | {p_acc:.4f} | {pct_thk:+.1f}% | {p_thk:.4f} | {gate} |")
        md.append("")

    # Track 2 Summary
    md.append("## 2. Track 2 — Realistic GitHub Issue / Chat Delegation (End-to-End Billing)")
    md.append("")
    t2_leads = [r for r in final_rows if r["track"] == "track2" and r["role"] == "lead"]
    if t2_leads:
        md.append("### Lead Compiler Audit (Anti-Solution-Paste & Compilation Overhead)")
        md.append("")
        md.append("| Lead | Arm | N | Solution Leaks | Avg Lead Think | Avg Lead Out | Med Lead Lat(s) |")
        md.append("|---|---|---:|---:|---:|---:|---:|")
        for lead in sorted(set(r["lead_tag"] for r in t2_leads)):
            for arm in ("D1", "D2", "D3"):
                sub = [r for r in t2_leads if r["lead_tag"] == lead and r["arm"] == arm]
                if not sub:
                    continue
                leaks = sum(1 for r in sub if (r.get("leak_flags") or {}).get("solution_leak"))
                md.append(
                    f"| {lead} | {arm} | {len(sub)} | {leaks}/{len(sub)} | "
                    f"{sum(r['reasoning_tokens'] for r in sub)/len(sub):.0f} | "
                    f"{sum(r['output_tokens'] for r in sub)/len(sub):.0f} | "
                    f"{statistics.median(r['wall_s'] for r in sub):.1f}s |"
                )
        md.append("")

    t2_work = [r for r in final_rows if r["track"] == "track2" and r["role"] == "worker"]
    if t2_work:
        # Index D0 by (worker, task) to sum D0 + D0_RETRY billing cleanly
        d0_idx = {(r["worker_tag"], r["task_id"]): r for r in t2_work if r["arm"] == "D0"}
        md.append("### Worker End-to-End Results (All Strata Combined, K=1 Total Output+Think Tokens)")
        md.append("")
        md.append("| Worker | Lead | Arm | N | Pass (All) | Bug Pass | Feat Pass | Leaks | Avg Worker Out+Thk | Avg E2E K=1 Out+Thk | Avg E2E K=4 Out+Thk | Med E2E Lat(s) |")
        md.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        groups = defaultdict(list)
        for r in t2_work:
            groups[(r["worker_tag"], r.get("lead_tag") or "NONE", r["arm"])].append(r)
        for (w, l, a) in sorted(groups):
            rows = groups[(w, l, a)]
            n = len(rows)
            p_all = 100.0 * sum(1 for r in rows if r["passed"]) / n
            bugs = [r for r in rows if r["stratum"] == "bug_with_symptom"]
            feats = [r for r in rows if r["stratum"] == "underspecified_feature"]
            p_bug = f"{100.0*sum(1 for r in bugs if r['passed'])/len(bugs):.0f}%" if bugs else "—"
            p_feat = f"{100.0*sum(1 for r in feats if r['passed'])/len(feats):.0f}%" if feats else "—"
            leaks = sum(1 for r in rows if (r.get("leak_flags") or {}).get("solution_leak"))

            w_toks, k1_toks, k4_toks, lats = [], [], [], []
            for r in rows:
                wt = r["output_tokens"] + r["reasoning_tokens"]
                if a == "D0_RETRY":
                    d0 = d0_idx.get((w, r["task_id"]))
                    wt_tot = wt + (d0["output_tokens"] + d0["reasoning_tokens"] if d0 else 0)
                    w_toks.append(wt_tot)
                    k1_toks.append(wt_tot)
                    k4_toks.append(wt_tot)
                    lats.append(r["wall_s"] + (d0["wall_s"] if d0 else 0.0))
                else:
                    h = handoffs.get(r.get("handoff_id") or "")
                    lt = (h["lead_output_tokens"] + h["lead_reasoning_tokens"]) if h else 0
                    lw = h["lead_wall_s"] if h else 0.0
                    w_toks.append(wt)
                    k1_toks.append(wt + lt)
                    k4_toks.append(wt + lt / 4.0)
                    lats.append(r["wall_s"] + lw)
            md.append(
                f"| {w} | {l} | {a} | {n} | **{p_all:.1f}%** | {p_bug} | {p_feat} | {leaks} | "
                f"{sum(w_toks)/n:.0f} | {sum(k1_toks)/n:.0f} | {sum(k4_toks)/n:.0f} | {statistics.median(lats):.1f}s |"
            )

    out_md = V2_ROOT / "results" / "v2_pilot_audit.md"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {out_md}")
    print("\n".join(md[:60]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
