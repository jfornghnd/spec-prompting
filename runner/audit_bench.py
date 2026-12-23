"""Audit benchmark tasks.json for schema, fairness, reference pass rate, starter failure, and format token/char density."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from formats.renderers import FORMAT_REGISTRY
from runner.eval_runner import run_tests


def main():
    tasks_path = Path("bench/tasks.json")
    tasks = json.loads(tasks_path.read_text())
    print(f"Loaded {len(tasks)} tasks.")
    cats = {}
    ref_pass = 0
    starter_fail_ok = 0
    starter_checked = 0

    for t in tasks:
        cats[t["category"]] = cats.get(t["category"], 0) + 1
        res = run_tests(t["reference_solution"], t["test_code"], timeout_s=8)
        if res["passed"]:
            ref_pass += 1
        else:
            print(f"  [REF FAIL] {t['id']}: {res['error_type']} | {res['stderr'][-200:]}")
        if t["category"] in ("bugfix", "refactor") and t.get("starter_code", "").strip():
            starter_checked += 1
            sres = run_tests(t["starter_code"], t["test_code"], timeout_s=5)
            if not sres["passed"]:
                starter_fail_ok += 1
            else:
                print(f"  [WARN STARTER ALREADY PASSES] {t['id']}")

    print(f"Categories: {cats}")
    print(f"Reference solutions passed: {ref_pass}/{len(tasks)}")
    print(f"Starter code properly fails tests (bugfix/refactor): {starter_fail_ok}/{starter_checked}")

    print("\n=== FORMAT USER-PROMPT CHAR STATS (avg across tasks) ===")
    base_avg = None
    for name, fn in FORMAT_REGISTRY.items():
        sys_lens = []
        usr_lens = []
        for t in tasks:
            sp, up = fn(t)
            sys_lens.append(len(sp))
            usr_lens.append(len(up))
        avg_s = sum(sys_lens) / len(sys_lens)
        avg_u = sum(usr_lens) / len(usr_lens)
        if name == "F0_EN":
            base_avg = avg_u
        ratio = (avg_u / base_avg) if base_avg else 1.0
        print(f"  {name:20s} sys_chars={avg_s:5.0f}  usr_chars={avg_u:6.0f}  vs_EN={ratio:.2f}x")


if __name__ == "__main__":
    main()
