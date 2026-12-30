"""Regrade all saved answers locally without making model calls."""

import json
import re

from fresh import jobs
from run import ROOT, SYSTEM, grade, v2jobs


def verify():
    panel = {
        (t, a): (p, tests, fixed) for t, a, p, tests, fixed in [*v2jobs(), *jobs()]
    }
    assert len(panel) == 120
    for f in (ROOT.parent / "v2/tasks").glob("track1*.json"):
        for t in json.loads(f.read_text()):
            assert grade(t["reference_solution"], t["test_code"])[0], t["id"]
            assert not grade(t["broken_variant"], t["test_code"])[0], t["id"]
    for (t, a), (_, tests, _) in panel.items():
        if a == "P":
            assert not grade(
                f"def simulate_{t.split('_')[0]}(events): return []", tests
            )[0]
    missing = []
    for file in ["attempts.jsonl", "fresh.jsonl"]:
        for row in map(json.loads, (ROOT / file).open()):
            key = row["task"], row["arm"]
            p, tests, fixed = panel.pop(key)
            assert (
                row["prompt"]
                == "Do NOT call any tools, read files, search the workspace, or run shell commands. Answer in a single turn. "
                + SYSTEM
                + "\n\n"
                + p
            ), key
            assert fixed == row["fixed"]
            if "error" in row:
                missing.append(key)
                continue
            response = row["response"]
            code = re.search(r"```(?:python|py)?\s*\n(.*?)```", response, re.DOTALL)
            assert grade(code[1] if code else response, tests)[0] == row["passed"], key
    assert not panel, sorted(panel)
    print("Verified", 120 - len(missing), "responses. Missing:", sorted(missing))


if __name__ == "__main__":
    verify()
