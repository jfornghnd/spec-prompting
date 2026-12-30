"""Read only the Grok Poly8 members of the public V1 bundle."""

import json
import tarfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

root = Path(__file__).resolve().parent
print("## Archived Poly8 sensitivity to cache accounting\n")
print(
    "These are estimates assuming the archived CLI counted cache reads separately, as the new CLI does. The original runner constructed its own total, so the original provider total is unavailable. Use equal task weights, then compare F26 versus prose.\n"
)
print(
    "| Tier | Input change incl. cache | Input + output change excl. cache | Input + output change incl. cache |"
)
print("|---|---|---|---|")
robustness = []
with tarfile.open(root.parent / "data/v1_results.tar.xz") as src:
    for member in src:
        if "/grok_" not in member.name or not member.name.endswith("_poly8.jsonl"):
            continue
        groups = defaultdict(list)
        for row in map(json.loads, src.extractfile(member)):
            arm = row["format"].split("_")[0]
            if arm in ("F0", "F26"):
                groups[row["task_id"], arm].append(row)
        tasks = sorted({t for t, a in groups})

        def averages(*keys, groups=groups, tasks=tasks):
            return [
                mean(mean(sum(x[k] for k in keys) for x in groups[t, a]) for t in tasks)
                for a in ("F0", "F26")
            ]

        def change(a, b):
            return f"{100 * (b / a - 1):+.2f}%"

        p, f = averages("input_tokens", "cached_input_tokens")
        before = averages("input_tokens", "output_tokens")
        after = averages("input_tokens", "cached_input_tokens", "output_tokens")
        print(
            f"| {row['model_tag']} | {f - p:+.1f} | {change(*before)} | {change(*after)} |"
        )
        assert len(tasks) == 48
        delta = {}
        joint = []
        for task in tasks:
            base, spec = averages("thinking_tokens", tasks=[task])
            delta[task] = spec - base
            trials = groups[task, "F0"] + groups[task, "F26"]
            if len(trials) == 4 and all(x["passed"] for x in trials):
                joint.append(task)
        without_lang = [t for t in tasks if not t.startswith(("ts_", "bash_"))]
        trimmed = sorted(tasks, key=delta.get)[3:]
        base_out, spec_out = averages("output_tokens")
        base_th, spec_th = averages("thinking_tokens")
        fewer = sum(d < 0 for d in delta.values())
        robustness.append(
            f"| {row['model_tag']} | {fewer}/48 | {change(base_th, spec_th)} | "
            f"{change(*averages('thinking_tokens', tasks=without_lang))} | "
            f"{change(*averages('thinking_tokens', tasks=joint))} ({len(joint)} tasks) | "
            f"{change(*averages('thinking_tokens', tasks=trimmed))} | "
            f"{base_out - base_th:,.1f} → {spec_out - spec_th:,.1f} |"
        )

print("\n## How broadly did reasoning savings occur?\n")
print(
    "These post hoc checks compare F26 with prose using task means. Joint passes require all four trials to pass. Trimming drops the three largest absolute token savings within each tier. Both filters select on outcomes, so use them only to assess sensitivity. Non-reasoning output is reported output minus reasoning.\n"
)
print(
    "| Tier | Tasks using less reasoning | Overall | Without TypeScript and Bash | Joint passes | Trimmed | Non-reasoning output, prose → F26 |"
)
print("|---|---|---|---|---|---|---|")
print(*robustness, sep="\n")
print(
    "\nOn Grok 4.7 Medium, reasoning accounted for about 98.5% of the output reduction. On 4.6 Low, just 12 tasks used less reasoning. Dropping the three largest savings reverses the sign of the average effect."
)
