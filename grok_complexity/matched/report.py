"""Matched six-response analysis under the replication plan."""

from run_matched import HERE, pairs
from grok_complexity import analyze
import numpy as np
from scipy import stats


def compute(logs, n):
    # dimensions: vocabulary, command mode (independent then dependent), arm
    effects = [logs[:, :, a] - logs[:, :, b] for a, b in analyze.PAIRS]
    delta = [e[:, 1] - e[:, 0] for e in effects]
    estimates = [d.mean() for d in delta]
    tests = [stats.ttest_1samp(d, 0) for d in delta]
    for e in effects[1:]:
        z = e.mean(axis=1)
        estimates.append(z[n == 12].mean() - z[n == 4].mean())
        tests.append(stats.ttest_ind(z[n == 12], z[n == 4], equal_var=False))
    labels = [
        "Dependency shift, F26 vs English",
        "Dependency shift, F34 vs English",
        "Dependency shift, F34 vs F26",
        "12 vs 4 commands, F34 vs English",
        "12 vs 4 commands, F34 vs F26",
    ]
    p = [t.pvalue for t in tests]
    adjusted = [p[0], *analyze.holm(p[1:])]
    out = []
    for i, (label, estimate, t) in enumerate(zip(labels, estimates, tests)):
        ci = t.confidence_interval()
        out.append(
            {
                "test": label,
                "effect": estimate,
                "lo": ci.low,
                "hi": ci.high,
                "p": p[i],
                "decision_p": adjusted[i],
            }
        )
    return out


def main():
    analyze.ROOT = HERE
    # One assigned level per vocabulary, unlike the first study.
    bykey = {}
    for r in analyze.ledger():
        key = r["task"], r["arm"]
        if key in bykey:
            assert bykey[key]["retryable"]
        bykey[key] = r
    rows = []
    for name, domain, n, ids in pairs():
        for mode in (0, 1):
            for arm in analyze.ARMS:
                r = bykey.pop((f"{name}{mode}_{n}", arm))
                u = r.get("usage", {})
                if u:
                    assert u["total_tokens"] == sum(
                        u[k]
                        for k in (
                            "input_tokens",
                            "cache_read_input_tokens",
                            "cache_creation_input_tokens",
                            "output_tokens",
                        )
                    )
                rows.append(
                    {
                        "draw": name,
                        "domain": domain,
                        "dependent": mode,
                        "commands": n,
                        "arm": arm,
                        "attempts": r["attempt"],
                        "passed": int(bool(r.get("passed"))),
                        "thinking": u.get("reasoning_tokens"),
                        "output": u.get("output_tokens"),
                        "total": u.get("total_tokens"),
                        "cached": u.get("cache_read_input_tokens"),
                        "seconds": r.get("elapsed"),
                        "cost": r.get("cost"),
                    }
                )
    assert not bykey and len(rows) == 864
    analyze.csvfile("metrics.csv", rows)
    y = np.array([r["thinking"] for r in rows], dtype=float).reshape(-1, 2, 3)
    complete = np.isfinite(y).all(axis=(1, 2))
    n = np.array([x[2] for x in pairs()])[complete]
    raw = y[complete]
    logs = np.log1p(raw)
    tests = compute(logs, n)
    analyze.csvfile("contrasts.csv", tests)
    print("# Matched dependency replication\n")
    print(
        f"{sum(r['attempts'] for r in rows)} attempts on 864 assignments, {sum(complete)} complete six-response vocabularies, USD {sum(r['cost'] or 0 for r in rows):.4f} reported for calls with cost data. These are separate, newly drawn command sets. Each vocabulary is evaluated in both modes at one level.\n"
    )
    print("## Planned replication tests\n")
    print("| Test | Shift | 95% interval | p | Decision p |\n|---|---:|---:|---:|---:|")
    for t in tests:
        print(
            f"| {t['test']} | {analyze.pct(t['effect'])} | {analyze.pct(t['lo'])} to {analyze.pct(t['hi'])} | {t['p']:.4g} | {t['decision_p']:.4g} |"
        )
    print(
        "\nThe first row is the single primary test. The last column applies Holm correction to the four secondary tests only. All intervals are pointwise. A positive shift means a greater relative reasoning cost in dependent mode or at 12 commands. The dependency comparison uses within-vocabulary log ratios. The 12 vs 4 comparison uses distinct vocabularies and averages across modes.\n"
    )
    print("## Descriptive reasoning comparisons\n")
    print(
        "| Mode | Commands | Sets | English mean | F26 mean | F34 mean | F26 vs prose | F34 vs prose | F34 vs F26 |\n|---|---|---:|---:|---:|---:|---:|---:|---:|"
    )
    levels = []
    for j, label in enumerate(["Independent", "Dependent", "Both"]):
        for level in (4, 8, 12, "All"):
            idx = n == level if level != "All" else np.ones_like(n, dtype=bool)
            selected = raw[idx, j] if j < 2 else raw[idx].reshape(-1, 3)
            m = np.log1p(selected).mean(axis=0)
            if level != "All":
                set_logs = logs[idx, j] if j < 2 else logs[idx].mean(axis=1)
                for a, b in analyze.PAIRS:
                    d = set_logs[:, a] - set_logs[:, b]
                    ci = stats.ttest_1samp(d, 0).confidence_interval()
                    levels.append(
                        {
                            "subset": label if j < 2 else "All",
                            "commands": level,
                            "first": analyze.ARMS[a],
                            "second": analyze.ARMS[b],
                            "effect": d.mean(),
                            "lo": ci.low,
                            "hi": ci.high,
                        }
                    )
            print(
                f"| {label} | {level} | {sum(idx)} | "
                + " | ".join(f"{v:,.0f}" for v in selected.mean(axis=0))
                + " | "
                + " | ".join(analyze.pct(m[a] - m[b]) for a, b in analyze.PAIRS)
                + " |"
            )
    analyze.csvfile("levels.csv", levels)
    print(
        "\nMeans are arithmetic. Changes use geometric means of reasoning tokens plus one. For all assigned prompts, including any failure, passes are "
        + ", ".join(
            f"{arm} {sum(r['passed'] for r in rows if r['arm'] == arm)}/288"
            for arm in analyze.ARMS
        )
        + ".\n"
    )
    print(
        "See the [frozen replication plan](PLAN.md), [metrics](metrics.csv), and [unrounded estimates](contrasts.csv)."
    )


if __name__ == "__main__":
    main()
