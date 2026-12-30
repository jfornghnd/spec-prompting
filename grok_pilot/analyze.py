"""Analyze saved results offline. No API calls."""

import csv
import json
import random
from pathlib import Path
from statistics import mean

root = Path(__file__).resolve().parent


def read():
    rows = {}
    for file in ["attempts.jsonl", "fresh.jsonl"]:
        for a in map(json.loads, (root / file).open()):
            key = a["task"], a["arm"]
            assert key not in rows, key
            if "error" in a:
                rows[key] = {
                    "task": key[0],
                    "arm": key[1],
                    "passed": 0,
                    "thinking": None,
                    "output": None,
                    "input": None,
                    "cached": None,
                    "total": None,
                    "cost": None,
                    "elapsed": None,
                    "cli_error": None,
                }
                continue
            u = a["usage"]
            assert u["total_tokens"] == sum(
                u[n]
                for n in (
                    "input_tokens",
                    "cache_read_input_tokens",
                    "cache_creation_input_tokens",
                    "output_tokens",
                )
            )
            rows[key] = {
                "task": key[0],
                "arm": key[1],
                "passed": int(a["passed"]),
                "thinking": u["reasoning_tokens"],
                "output": u["output_tokens"],
                "input": u["total_tokens"] - u["output_tokens"],
                "cached": u["cache_read_input_tokens"],
                "total": u["total_tokens"],
                "cost": a["cost"],
                "elapsed": a["elapsed"],
                "cli_error": int(a["cli_error"]),
            }
    return rows


def test(x, y):
    # Each observation is one task or one equally weighted family.
    d = [a - b for a, b in zip(x, y)]
    sums = [0]
    for v in d:
        sums = [z + v for z in sums] + [z - v for z in sums]
    p = sum(abs(z) >= abs(sum(d)) - 1e-7 for z in sums) / len(sums)
    rng = random.Random(912)
    boot = sorted(mean(rng.choices(d, k=len(d))) for _ in range(10000))
    return f"{mean(d):+.0f} [{boot[249]:+.0f}, {boot[9749]:+.0f}] | {p:.4f}"


def stats(rows):
    def compare(name, keys, levels=1):
        pairs = [
            (rows[a], rows[b])
            for a, b in keys
            if rows[a]["thinking"] is not None and rows[b]["thinking"] is not None
        ]
        if levels > 1 and len(pairs) != len(keys):
            raise ValueError("Incomplete family panel")

        def grp(k):
            values = [a["thinking"] for a in k]
            return [mean(values[i : i + levels]) for i in range(0, len(values), levels)]

        x, y = map(grp, zip(*pairs))
        pct = (sum(x) / sum(y) - 1) * 100
        wins = sum(a["thinking"] < b["thinking"] for a, b in pairs)
        print(f"| {name} | {len(pairs)} | {wins} | {pct:+.1f}% | {test(x, y)} |")

    v = [f"p1_{i:02d}" for i in range(1, 19)]
    families = sorted({t.split("_")[0] for t, a in rows if t not in v})
    assert len(families) == 6 and len(rows) == 120
    fresh = [f"{f}_{n}" for f in families for n in (4, 8, 12)]
    mid = fresh[1::3]
    missing = [t + " " + a for (t, a), v in rows.items() if v["thinking"] is None]
    print("# Grok 4.7 Medium results\n")
    print(
        "F26 did not reproduce the earlier Poly8 reasoning reduction on the V2 Python panel. Fresh F34 used fewer reasoning tokens than F26 on 14 of 18 tasks (five of six families), with an inconclusive exact family-level test. All 66 fresh calls passed. The density series showed no consistent trend.\n"
    )
    print(
        "The CLI system override removed an average of 1,042 input tokens across 12 identical prompts, leaving 22,609. It did not isolate the model from CLI context. Cache reads differed by arm. See [cache accounting](CACHE.md) and [methods](README.md).\n"
    )
    if missing:
        print(
            "Failed calls with no usage are included as failures for accuracy, excluded from means and omitted pairwise for efficiency. Affected cells include "
            + ", ".join(missing)
            + ".\n"
        )
    print("## Per-call means\n")
    print(
        "| Panel | Arm | Passed | Thinking | Output | Full input | Cached | Total | USD | Seconds | Missing usage |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for group, tasks, arms in [
        ("V2", v, ["Pfull", "E5", "F26"]),
        ("Fresh", fresh, ["P", "F26", "F34"]),
        ("8 commands", mid, ["F26_default", "F26", "F34_default", "F34"]),
    ]:
        for arm in arms:
            data = [rows[t, arm] for t in tasks]

            def avg(k, data=data):
                return mean(r[k] for r in data if r[k] is not None)

            values = " | ".join(
                f"{avg(k):,.0f}"
                for k in ("thinking", "output", "input", "cached", "total")
            )
            print(
                f"| {group} | {arm} | {sum(r['passed'] for r in data)}/{len(data)} | {values} | {avg('cost'):.5f} | {avg('elapsed'):.1f} | {sum(r['thinking'] is None for r in data)} |"
            )
    print("\n## Paired reasoning comparisons\n")
    print(
        "| First versus second | Pairs | First lower | Change | Mean token difference [95% CI] | Exact p |"
    )
    print("|---|---|---|---|---|---|")
    for title, tasks, a, b, levels in [
        ("1. V2 F26 vs continuous", v, "F26", "Pfull", 1),
        ("2. Fresh F34 vs F26", fresh, "F34", "F26", 3),
        ("3. V2 F26 vs E5", v, "F26", "E5", 1),
        ("3. V2 E5 vs continuous", v, "E5", "Pfull", 1),
        ("4. All levels F26 vs prose", fresh, "F26", "P", 3),
        *[
            (f"4. {n} commands F26 vs prose", fresh[i::3], "F26", "P", 1)
            for i, n in enumerate([4, 8, 12])
        ],
        ("5. Default F34 vs F26", mid, "F34_default", "F26_default", 1),
        ("5. Override F34 vs F26", mid, "F34", "F26", 1),
    ]:
        compare(title, [((t, a), (t, b)) for t in tasks], levels)
    compare(
        "5. Override vs default",
        [((t, a), (t, a + "_default")) for t in mid for a in ("F26", "F34")],
        2,
    )

    def delta(tasks, a, b):
        return [rows[t, a]["thinking"] - rows[t, b]["thinking"] for t in tasks]

    print("\n## Post hoc sensitivity checks\n")
    common = [
        t
        for t in v
        if t != "p1_01"
        and all(rows[t, a]["thinking"] is not None for a in ("Pfull", "E5", "F26"))
    ]
    print(
        "Exclude the disputed p1_01 case and require all three calls to return usage. Pass counts on these",
        len(common),
        "tasks are",
        ", ".join(
            a + " " + str(sum(rows[t, a]["passed"] for t in common))
            for a in ("Pfull", "E5", "F26")
        )
        + ".\n",
    )
    print(
        "| First versus second | Pairs | First lower | Change | Mean token difference [95% CI] | Exact p |"
    )
    print("|---|---|---|---|---|---|")
    for a, b in [("F26", "Pfull"), ("F26", "E5"), ("E5", "Pfull")]:
        compare(a + " vs " + b, [((t, a), (t, b)) for t in common])
    print("\n## Differences in paired effects\n")
    print("| Contrast | Mean token difference [95% CI] | Exact p |\n|---|---|---|")
    print(
        "| F26 minus prose at 12 commands minus at 4 |",
        test(delta(fresh[2::3], "F26", "P"), delta(fresh[0::3], "F26", "P")),
        "|",
    )
    print(
        "| F34 minus F26 under override minus default |",
        test(delta(mid, "F34", "F26"), delta(mid, "F34_default", "F26_default")),
        "|",
    )
    print(
        "\nAll intervals use percentile bootstrap resampling of available paired V2 tasks or six fresh families (10,000 draws). With only six families, the bootstrap interval can be unstable and disagree with the exact test. Use the exact test for inference. Two-sided exact paired sign flips use the same units. Exploratory, unadjusted for multiple comparisons. Percentages compare means. Output includes thinking. Full input includes cache reads. Times include concurrent CLI overhead."
    )
    print(
        f"\nCLI-reported cost for calls with usage was ${sum(r['cost'] or 0 for r in rows.values()):.4f}, excluding missing usage and the $0.110316 setup attempt."
    )


if __name__ == "__main__":
    rows = read()
    with (root / "metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(
            file, lineterminator="\n", fieldnames=next(iter(rows.values())).keys()
        )
        writer.writeheader()
        writer.writerows(rows[k] for k in sorted(rows))
    stats(rows)
