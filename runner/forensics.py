"""Rank eval_runner JSONL files and locate failed tests without executing model output."""

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import fmean

TASKS = Path(__file__).resolve().parents[1] / "bench" / "tasks.json"
CATEGORIES = ("algo", "bugfix", "refactor", "agent")
FRAME = re.compile(r'File "([^"]+)", line (\d+)')
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def load(paths, tasks):
    groups = defaultdict(dict)
    duplicates = 0
    for path in paths:
        stream = sys.stdin if path == "-" else Path(path).open(encoding="utf-8")
        try:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    fmt, task = row["format"], row["task_id"]
                    if not isinstance(row["passed"], bool):
                        raise ValueError("passed must be boolean")
                    key = (task, row.get("seed"), row.get("reasoning_effort"), row.get("temperature"))
                    row.setdefault("category", tasks.get(task, {}).get("category"))
                    duplicates += key in groups[fmt]
                    groups[fmt][key] = row
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"{path}:{number}: {exc}") from exc
        finally:
            if stream is not sys.stdin:
                stream.close()
    if duplicates:
        print(f"Repeated records: {duplicates}. Using last occurrence per format and pair.", file=sys.stderr)
    return groups


def exact_p(wins, losses):
    """Exact two-sided conditional McNemar test, including the all-ties case."""
    n = wins + losses
    if wins == losses:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(wins, losses) + 1))
    return 2 * tail / (1 << n)


def comparison(rows, baseline):
    shared = rows.keys() & baseline.keys()
    if not shared:
        return ["-", "-", "-", "-"]
    diffs = [rows[k]["passed"] - baseline[k]["passed"] for k in shared]
    wins, losses = diffs.count(1), diffs.count(-1)
    return [f"{100 * sum(diffs) / len(shared):+.2f}", str(len(shared)),
            f"{wins}/{losses}", f"{exact_p(wins, losses):.6g}"]


def ratio(items):
    return f"{sum(r['passed'] for r in items)}/{len(items)}"


def ranking(groups):
    bases = ["F0_EN"]
    if "F0_EN_PROSE" in groups:
        bases.append("F0_EN_PROSE")
    header = ["format", "pass/N", "rate%"]
    for base in bases:
        header.extend([f"delta_pp/{base}", "pairs", "W/L", "p"])
    header.extend(["prompt_tok", "comp_tok", "reasoning_chars", "elapsed_s", *CATEGORIES])
    table = [header]
    for fmt, rows in sorted(groups.items(), key=lambda pair: (
            -fmean(r["passed"] for r in pair[1].values()), pair[0])):
        items = rows.values()
        line = [fmt, ratio(items), f"{100 * fmean(r['passed'] for r in items):.2f}"]
        for base in bases:
            line.extend(comparison(rows, groups.get(base, {})))
        for field in ("prompt_tokens", "completion_tokens", "raw_reasoning", "elapsed_s"):
            if field == "raw_reasoning":
                avg = fmean(len(r.get(field) or "") for r in items)
            else:
                avg = fmean(r.get(field) or 0 for r in items)
            line.append(f"{avg:.2f}")
        line.extend(ratio([r for r in items if r["category"] == cat]) for cat in CATEGORIES)
        table.append(line)
    widths = [max(map(len, column)) for column in zip(*table)]
    for row in table:
        print("  ".join(s.rjust(w) if i else s.ljust(w)
                        for i, (s, w) in enumerate(zip(row, widths))))
    print("Paired delta_pp, W/L and exact two-sided McNemar p match task, seed, effort and temperature.")
    print("Token, reasoning character and time columns are means. Categories show pass/N.")


def failure(row, task):
    err = ANSI.sub("", row.get("stderr") or "").strip()
    kind = row.get("error_type") or ""
    last = err.splitlines()[-1] if err else kind
    signature = f"{kind} {last}"
    if row.get("finish_reason") == "length":
        mode = "truncated/length"
    elif re.search(r"Timeout|timed out|^\s*Exceeded \d+s", signature, re.I):
        mode = "timeout"
    elif re.search(r"SyntaxError|IndentationError|TabError", signature):
        mode = "syntax"
    elif "AssertionError" in signature:
        mode = "wrong_output/assert"
    else:
        mode = "runtime_error"

    code = row.get("extracted_code") or ""
    tests = task.get("test_code", "").splitlines()
    # eval_runner writes code, a blank line and a comment before test_code.
    offset = code.count("\n") + 3
    frames = FRAME.findall(err)
    source = ""
    if frames and code:
        script = frames[0][0]
        # A helper may be the innermost test frame. Keep the assertion that called it.
        for filename, raw in reversed(frames):
            num = int(raw)
            index = num - offset
            if filename != script or not 1 <= index <= len(tests):
                continue
            line = tests[index - 1].strip()
            is_assert = line.startswith(("assert ", "assert("))
            if not source or is_assert:
                source = f"test L{index} (script L{num}) {line}"
            if is_assert:
                break
    if not source:
        # The runner retains only the last 1000 characters of stderr.
        assertion = re.search(r"^[ \t]*(assert(?:\s+|\()[^\n]+)", err, re.M)
        if assertion:
            text = assertion.group(1).strip()
            pos = next((i for i, line in enumerate(tests, 1) if line.strip() == text), None)
            source = (f"test L{pos} " if pos else "") + text
        elif frames:
            source = f"script L{frames[-1][1]}"
    if frames and code and frames[-1][0] == frames[0][0]:
        num = int(frames[-1][1])
        if num <= offset - 2:
            via = f" via {source}" if source.startswith("test") else ""
            source = f"code L{num}{via}"
    if mode == "syntax" and not source:
        match = re.search(r"line (\d+)", err)
        if match:
            source = f"code L{match[1]}"
    detail = " ".join(last.split())
    if source and detail == "AssertionError":
        detail = ""
    if len(detail) > 110:
        detail = detail[:107] + "..."
    if len(source) > 185:
        source = source[:115] + " ... " + source[-65:]
    return " | ".join(x for x in (mode, detail, source) if x)


def report(groups, tasks):
    if groups:
        ranking(groups)
    else:
        print("No evaluation records.")
    by_key = defaultdict(dict)
    for fmt, rows in groups.items():
        for key, row in rows.items():
            by_key[key][fmt] = row
    differing, others = [], []
    for key, rows in sorted(by_key.items(), key=lambda item: tuple(map(str, item[0]))):
        task, seed, effort, temp = key
        passed = sorted(fmt for fmt, row in rows.items() if row["passed"])
        label = " ".join(f"{name}={v}" for name, v in
                         (("seed", seed), ("effort", effort), ("temp", temp)) if v is not None)
        for fmt, row in sorted(rows.items()):
            if row["passed"]:
                continue
            reason = failure(row, tasks.get(task, {}))
            line = f"{task} {label} | {fmt} | {reason}"
            if passed:
                differing.append(f"{line} | passed {', '.join(passed)}")
            else:
                others.append(line)
    print("\nDIFFERENTIATOR TASKS")
    print("\n".join(differing) or "(none)")
    if others:
        print("\nOTHER FAILURES")
        print("\n".join(others))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", help="JSONL paths, or - for stdin")
    args = parser.parse_args()
    try:
        tasks = {t["id"]: t for t in json.loads(TASKS.read_text(encoding="utf-8"))}
        report(load(args.files, tasks), tasks)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
