"""Descriptive and exploratory checks using previously published data only."""

import csv
import json
import tarfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent
bench = ROOT.parent / "bench"
tasks = {}
for path in sorted(bench.glob("poly*.json")):
    for t in json.loads(path.read_text()):
        c = t["canonical"]
        tasks[t["id"]] = {
            "language": t["lang"],
            "rules": len(c["rules"]),
            "obligations": sum(
                len(c[k]) for k in ("rules", "invariants", "edge_cases", "forbidden")
            ),
            "characters": len(json.dumps(c, sort_keys=True))
            + len(t.get("starter_code") or ""),
        }


def read_archive():
    records = defaultdict(list)
    with tarfile.open(ROOT.parent / "data/v1_results.tar.xz") as src:
        for m in src:
            if "/grok_47_" not in m.name or not m.name.endswith(
                ("_poly8.jsonl", "_tauri_v2.jsonl")
            ):
                continue
            for a in map(json.loads, src.extractfile(m)):
                arm = a["format"].split("_")[0]
                if arm in ("F0", "F26", "F34"):
                    records[a["effort"], a["task_id"], arm].append(a["thinking_tokens"])
    out = []
    for effort in ("medium", "low"):
        for tid, info in sorted(tasks.items()):
            arms = {a: mean(records[effort, tid, a]) for a in ("F0", "F26", "F34")}
            out.append(dict(effort=effort, task=tid, **info, **arms))
    return out


def logdiff(rows, a, b):
    return np.array([np.log1p(r[a]) - np.log1p(r[b]) for r in rows])


def pct(x):
    return f"{100 * np.expm1(x):+.1f}%"


def contrast(rows, a, b):
    z = logdiff(rows, a, b)
    raw = mean(r[a] for r in rows) / mean(r[b] for r in rows) - 1
    return f"{100 * raw:+.1f}% | {pct(z.mean())} | {sum(z < 0)}/{len(rows)} | {stats.ttest_1samp(z, 0).pvalue:.3g}"


def shape(rows, proxy, a):
    # Curvature conditional on language intercepts. HC3 standard errors.
    x = np.array([r[proxy] for r in rows], float)
    x = (x - x.mean()) / x.std()
    labels = np.array([r["language"] for r in rows])
    X = np.column_stack([*(labels == k for k in sorted(set(labels))), x, x * x])
    y = logdiff(rows, a, "F0")
    assert np.linalg.matrix_rank(X) == X.shape[1]
    pinv = np.linalg.pinv(X)
    beta = pinv @ y
    resid = (y - X @ beta) / (1 - np.diag(X @ pinv))
    se = np.linalg.norm(pinv[-1] * resid)
    p = 2 * stats.t.sf(abs(beta[-1] / se), len(y) - len(beta))
    return f"{beta[-1]:+.3f} (p = {p:.3f})"


def main():
    archive = read_archive()
    with (ROOT / "archive.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=archive[0], lineterminator="\n")
        w.writeheader()
        w.writerows(archive)
    print("# Historical Grok 4.7 checks\n")
    print(
        "These comparisons reuse the V1 archive and earlier Python pilot. They are exploratory, with nominal two-sided p-values. The same tasks recur across efforts. Average observed trials within each task first. The raw change is a ratio of arithmetic means. The geometric change uses paired log(1 + reasoning tokens), as in the new study. Tests use those paired log differences.\n"
    )
    print("| Panel | Comparison | Raw | Geometric | First lower | p |")
    print("|---|---|---:|---:|---:|---:|")
    for effort in ("medium", "low"):
        for suite in ("Poly8", "Tauri"):
            rows = [
                r
                for r in archive
                if r["effort"] == effort
                and r["task"].startswith("tauri") == (suite == "Tauri")
            ]
            assert len(rows) == (48 if suite == "Poly8" else 6)
            for a, b in [("F26", "F0"), ("F34", "F0"), ("F34", "F26")]:
                print(f"| {suite} {effort} | {a} vs {b} | {contrast(rows, a, b)} |")
    pilot = defaultdict(dict)
    for row in csv.DictReader((ROOT.parent / "grok_pilot/metrics.csv").open()):
        if row["task"].startswith("p1_") and row["thinking"]:
            pilot[row["task"]][row["arm"]] = int(row["thinking"])
    v2 = [v for v in pilot.values() if "Pfull" in v and "F26" in v]
    print("| V2 Medium | F26 vs Pfull | " + contrast(v2, "F26", "Pfull") + " |")
    poly = [
        r
        for r in archive
        if r["effort"] == "medium" and not r["task"].startswith("tauri")
    ]
    x, y = logdiff(poly, "F26", "F0"), logdiff(v2, "F26", "Pfull")
    test = stats.ttest_ind(x, y, equal_var=False)
    ci = test.confidence_interval()
    print(
        f"\nPoly8 versus V2 Medium has a ratio of F26 effects of {np.exp(x.mean() - y.mean()):.3f} (95% CI {np.exp(ci.low):.3f} to {np.exp(ci.high):.3f}, Welch p = {test.pvalue:.4f}). This is a cross-study comparison. Languages, task sources, English baselines, renderers, CLI context and repeats differ. V2 has no F34 arm.\n"
    )
    print("## Can Poly8 separate rule count from task type?\n")
    print(
        "Count rules directly. Count obligations as rules plus invariants, edge cases and prohibitions. Characters include the serialized canonical contract and starter. Each quadratic regression uses one standardized proxy, its square and language intercepts. A positive squared term is consistent with convexity but does not establish an interior minimum. Uncertainty uses HC3 robust standard errors.\n"
    )
    print("| Effort | Predictor | F26 squared term | F34 squared term |")
    print("|---|---|---|---|")
    for effort in ("medium", "low"):
        rows = [
            r
            for r in archive
            if r["effort"] == effort and not r["task"].startswith("tauri")
        ]
        for proxy in ("rules", "obligations", "characters"):
            print(
                f"| {effort} | {proxy} | {shape(rows, proxy, 'F26')} | {shape(rows, proxy, 'F34')} |"
            )
    print(
        "\nThe smallest nominal p-value among these 12 regressions is 0.015 (F34 Medium, rules), which does not survive Holm correction. Omitting TypeScript, the only language with 8 or 9 rules, gives "
        + shape([r for r in poly if not r["task"].startswith("ts_")], "rules", "F34")
        + " for that squared term.\n"
    )
    print("\n## Support by rule count\n")
    print(
        "| Rules | Poly8 tasks | Languages | F26 vs prose, Medium | F34 vs prose, Medium |"
    )
    print("|---:|---:|---:|---:|---:|")
    for k in sorted({r["rules"] for r in poly}):
        rows = [r for r in poly if r["rules"] == k]
        print(
            f"| {k} | {len(rows)} | {len({r['language'] for r in rows})} | {pct(logdiff(rows, 'F26', 'F0').mean())} | {pct(logdiff(rows, 'F34', 'F0').mean())} |"
        )
    print(
        "\nOnly one Poly8 task has eight rules and one has nine. Both are TypeScript. There are no 12-rule tasks. The archive alone cannot test the new 4/8/12 contrast."
    )


if __name__ == "__main__":
    main()
