"""Analyze JSONL evaluation results: pass rates, category splits, paired diffs vs F0_EN, token/time stats."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--baseline", default="F0_EN")
    args = ap.parse_args()

    recs = []
    for f in args.files:
        for line in Path(f).read_text().splitlines():
            if line.strip():
                recs.append(json.loads(line))

    # Group by (format, task_id) -> list of records (across seeds if multiple)
    by_fmt = defaultdict(list)
    by_fmt_task = defaultdict(dict)
    for r in recs:
        by_fmt[r["format"]].append(r)
        by_fmt_task[r["format"]][(r["task_id"], r["seed"])] = r

    base_map = by_fmt_task.get(args.baseline, {})
    cats = sorted({r["category"] for r in recs})

    print(f"{'FORMAT':20s} {'PASS':9s} {'RATE':7s} {'DELTA':8s} {'W/L':7s} {'PTok':6s} {'CTok':6s} {'Sec':6s}  " + " ".join(f"{c[:4]:>5s}" for c in cats))
    print("-" * 100)

    rows = []
    for fmt, items in by_fmt.items():
        n = len(items)
        p = sum(1 for x in items if x["passed"])
        rate = 100.0 * p / n if n else 0.0
        avg_pt = sum(x["prompt_tokens"] for x in items) / n
        avg_ct = sum(x["completion_tokens"] for x in items) / n
        avg_s = sum(x["elapsed_s"] for x in items) / n

        wins = losses = 0
        for k, rec in by_fmt_task[fmt].items():
            if k in base_map:
                if rec["passed"] and not base_map[k]["passed"]:
                    wins += 1
                elif not rec["passed"] and base_map[k]["passed"]:
                    losses += 1

        cat_rates = []
        for c in cats:
            ci = [x for x in items if x["category"] == c]
            cp = sum(1 for x in ci if x["passed"])
            cat_rates.append(f"{cp}/{len(ci)}")

        base_rate = 100.0 * sum(1 for x in by_fmt.get(args.baseline, []) if x["passed"]) / max(1, len(by_fmt.get(args.baseline, [])))
        delta = rate - base_rate
        rows.append((rate, -avg_pt, fmt, p, n, delta, wins, losses, avg_pt, avg_ct, avg_s, cat_rates))

    rows.sort(reverse=True)
    for rate, _, fmt, p, n, delta, wins, losses, avg_pt, avg_ct, avg_s, cat_rates in rows:
        print(
            f"{fmt:20s} {p:2d}/{n:<6d} {rate:5.1f}%  {delta:+6.1f}pp {wins:2d}/{losses:<4d} {avg_pt:6.0f} {avg_ct:6.0f} {avg_s:6.1f}  "
            + " ".join(f"{cr:>5s}" for cr in cat_rates)
        )

    print("\n=== ERROR BREAKDOWN BY FORMAT ===")
    for _, _, fmt, *_ in rows:
        errs = Counter(x["error_type"] for x in by_fmt[fmt] if not x["passed"])
        print(f"  {fmt:20s}: {dict(errs)}")

    print("\n=== PER-TASK MATRIX ===")
    task_ids = sorted({r["task_id"] for r in recs})
    fmt_names = [r[2] for r in rows]
    print(f"{'TASK':13s} " + " ".join(f"{f[:8]:>8s}" for f in fmt_names))
    for tid in task_ids:
        cells = []
        for f in fmt_names:
            matches = [r for (t, s), r in by_fmt_task[f].items() if t == tid]
            if not matches:
                cells.append(f"{'-':>8s}")
            else:
                p = sum(1 for m in matches if m["passed"])
                cells.append(f"{p}/{len(matches):<6d}" if len(matches) > 1 else ("PASS" if p else "FAIL").rjust(8))
        print(f"{tid:13s} " + " ".join(cells))


if __name__ == "__main__":
    main()
