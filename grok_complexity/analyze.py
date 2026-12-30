"""Offline inference and paired diagnostics following PLAN.md."""

import csv
import gzip
import json
from collections import defaultdict
from statistics import mean

import numpy as np
from scipy import stats

from tasks import ROOT, designs

ARMS = ("P", "F26", "F34")
LEVELS = (4, 8, 12)
PAIRS = ((1, 0), (2, 0), (2, 1))


def ledger():
    bundle = ROOT / "responses.jsonl.gz"
    with (
        gzip.open(bundle, "rt") if bundle.exists() else (ROOT / "attempts.jsonl").open()
    ) as f:
        yield from map(json.loads, f)


def measures():
    seen = defaultdict(list)
    for r in ledger():
        name, level = r["task"].split("_")
        key = name, int(level), r["arm"]
        if seen[key]:
            assert seen[key][-1]["retryable"]
        seen[key].append(r)
    result = []
    for name, domain, dep, ids in designs():
        for n in LEVELS:
            for arm in ARMS:
                calls = seen.pop((name, n, arm))
                r = calls[-1]
                u = r.get("usage")
                data = {
                    "draw": name,
                    "domain": domain,
                    "dependent": int(dep),
                    "commands": n,
                    "arm": arm,
                    "attempts": len(calls),
                    "passed": int(bool(r.get("passed"))),
                    "seconds": r.get("elapsed"),
                    "cost": r.get("cost"),
                    "thinking": None,
                    "output": None,
                    "full_input": None,
                    "cached": None,
                    "total": None,
                }
                if u:
                    assert u["total_tokens"] == sum(
                        u[k]
                        for k in [
                            "input_tokens",
                            "cache_read_input_tokens",
                            "cache_creation_input_tokens",
                            "output_tokens",
                        ]
                    )
                    data.update(
                        thinking=u["reasoning_tokens"],
                        output=u["output_tokens"],
                        full_input=u["total_tokens"] - u["output_tokens"],
                        cached=u["cache_read_input_tokens"],
                        total=u["total_tokens"],
                    )
                result.append(data)
    assert not seen
    return result


def holm(p):
    order = np.argsort(p)
    out = np.empty(len(p))
    out[order] = np.minimum(
        1, np.maximum.accumulate(np.array(p)[order] * np.arange(len(p), 0, -1))
    )
    return out


def pct(x):
    return f"{100 * np.expm1(x):+.1f}%"


def summarize(logs, dep):
    # Dimensions are command set, level, arm.
    diffs = [logs[:, :, a] - logs[:, :, b] for a, b in PAIRS]
    curve = [d[:, 1] - (d[:, 0] + d[:, 2]) / 2 for d in diffs[:2]]
    tests = [stats.ttest_1samp(d.mean(axis=1), 0) for d in diffs]
    tests.extend(stats.ttest_1samp(q, 0) for q in curve)
    tests.extend(stats.ttest_ind(q[dep], q[~dep], equal_var=False) for q in curve)
    estimates = (
        [d.mean() for d in diffs]
        + [q.mean() for q in curve]
        + [q[dep].mean() - q[~dep].mean() for q in curve]
    )
    adjusted = holm([t.pvalue for t in tests])
    labels = [
        "F26 vs English",
        "F34 vs English",
        "F34 vs F26",
        "F26 middle vs ends",
        "F34 middle vs ends",
        "F26 dependency × curvature",
        "F34 dependency × curvature",
    ]
    results = []
    for label, test, estimate, p in zip(labels, tests, estimates, adjusted):
        ci = test.confidence_interval()
        results.append(
            {
                "contrast": label,
                "effect": float(estimate),
                "lo": float(ci.low),
                "hi": float(ci.high),
                "p": float(test.pvalue),
                "holm": float(p),
            }
        )
    return results


def csvfile(name, rows):
    with (ROOT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    rows = measures()
    csvfile("metrics.csv", rows)

    def cube(k):
        return np.array([r[k] for r in rows], dtype=float).reshape(-1, 3, 3)

    ok = np.isfinite(cube("thinking")).all(axis=(1, 2))
    passed = cube("passed")[ok].astype(bool)
    raw = cube("thinking")[ok]
    dep = cube("dependent")[ok, 0, 0].astype(bool)
    domains = np.array([d for _, d, _, _ in designs()])[ok]
    logs = np.log1p(raw)
    results = summarize(logs, dep)
    csvfile("contrasts.csv", results)
    print("# Grok 4.7 Medium results\n")
    print(
        f"{len(rows)} assigned prompts, {sum(r['attempts'] for r in rows)} attempts, {np.isfinite(cube('thinking')).sum()} responses with usage and {ok.sum()} complete command sets. The primary tests include {dep.sum()} dependent and {(~dep).sum()} independent sets. The CLI reported USD {sum(r.get('cost') or 0 for r in rows):.4f} across final calls with cost data.\n"
    )
    print("## Seven planned comparisons\n")
    print("| Contrast | Effect | 95% interval | p | Holm p |")
    print("|---|---:|---:|---:|---:|")
    for r in results:
        print(
            f"| {r['contrast']} | {pct(r['effect'])} | {pct(r['lo'])} to {pct(r['hi'])} | {r['p']:.4g} | {r['holm']:.4g} |"
        )
    print(
        "\nEffects compare geometric means of reasoning tokens plus one. A negative effect means fewer tokens for the first format. The middle contrast compares the format-to-English ratio at eight commands with the geometric mean of its ratios at four and twelve. The interaction divides that contrast for dependent operations by the independent contrast. Intervals are pointwise. Use the Holm column for the seven planned decisions.\n"
    )
    print("## Reasoning by rule count\n")
    print(
        "| Subset | Sets | Commands | English mean | F26 mean | F34 mean | F26 vs English | F34 vs English | F34 vs F26 |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    effectrows = []
    for label, idx in [
        ("All", np.ones(len(dep), bool)),
        ("Independent", ~dep),
        ("Dependent", dep),
        ("Integer sequences", domains == "seq"),
        ("Text", domains == "text"),
        ("Inventories", domains == "bag"),
    ]:
        for j, n in enumerate(LEVELS):
            av = raw[idx, j].mean(axis=0)
            deltas = [logs[idx, j, a] - logs[idx, j, b] for a, b in PAIRS]
            print(
                f"| {label} | {sum(idx)} | {n} | "
                + " | ".join(f"{v:,.0f}" for v in av)
                + " | "
                + " | ".join(pct(d.mean()) for d in deltas)
                + " |"
            )
            for (a, b), d in zip(PAIRS, deltas):
                ci = stats.ttest_1samp(d, 0).confidence_interval()
                effectrows.append(
                    {
                        "subset": label,
                        "commands": n,
                        "first": ARMS[a],
                        "second": ARMS[b],
                        "effect": d.mean(),
                        "lo": ci.low,
                        "hi": ci.high,
                    }
                )
    csvfile("levels.csv", effectrows)
    print(
        "\nToken means are arithmetic. Relative changes use paired log ratios. Subgroup and level comparisons are descriptive.\n"
    )
    print("## Operational measures\n")
    print(
        "| Format | Rules | Passes | Reasoning | Output | Full input | Cache read | Total | Seconds | USD |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for j, arm in enumerate(ARMS):
        for n in (*LEVELS, "All"):
            sub = [r for r in rows if r["arm"] == arm and n in (r["commands"], "All")]
            values = [
                mean(r[k] for r in sub if r[k] is not None)
                for k in (
                    "thinking",
                    "output",
                    "full_input",
                    "cached",
                    "total",
                    "seconds",
                    "cost",
                )
            ]
            print(
                f"| {arm} | {n} | {sum(r['passed'] for r in sub)}/{len(sub)} | "
                + " | ".join(f"{v:,.0f}" for v in values[:5])
                + f" | {values[5]:.1f} | {values[6]:.5f} |"
            )
    print(
        "\nOutput includes reasoning. Full input includes cache reads. Concurrent requests and uncontrolled caching affect elapsed time and reported cost.\n"
    )
    print("## Sensitivity to averaging and passing tests\n")
    print(
        "| Comparison | First lower | Arithmetic change | Joint passes | Geometric change on joint passes |"
    )
    print("|---|---:|---:|---:|---:|")
    for a, b in PAIRS:
        first, second = raw[:, :, a], raw[:, :, b]
        joint = passed[:, :, a] & passed[:, :, b]
        print(
            f"| {ARMS[a]} vs {ARMS[b]} | {(first < second).sum()}/{first.size} | {100 * (first.mean() / second.mean() - 1):+.1f}% | {joint.sum()}/{first.size} | {pct((logs[:, :, a] - logs[:, :, b])[joint].mean())} |"
        )
    print(
        "\nJoint-pass comparisons condition on a model outcome. They are diagnostics only. See the [frozen plan](PLAN.md), [individual calls](metrics.csv), [unrounded tests](contrasts.csv) and [historical analysis](ARCHIVE.md)."
    )


if __name__ == "__main__":
    main()
