"""Offline validation of command sets, prompts, ledgers and grades."""

import gzip
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor


from tasks import LIB, ROOT, cases, designs, grade, jobs
from run import SYSTEM  # noqa: I001


def stress(domain, indices, dependent):
    """Supplemental deterministic tests. Never replace original grades."""
    rng = random.Random(20261229)
    checks = []
    for _ in range(12):
        if domain == "seq":
            seed = [rng.randint(-20, 20) for _ in range(9)]
        elif domain == "bag":
            seed = {rng.randint(-12, 12): rng.randint(1, 20) for _ in range(9)}
        else:
            seed = "".join(rng.choices("aBeAzXYiIOu_012356789", k=15))
        commands = [
            (rng.randint(1, len(indices)), rng.randint(0, 6)) for _ in range(25)
        ]
        expected = []
        for op, k in commands:
            arg = expected[-1] if dependent and expected else seed
            expected.append(LIB[domain][0][indices[op - 1]][1](arg, k))
        checks.append(
            f"seed={seed!r}\ncommands={commands!r}\nassert process(seed,commands)=={expected!r}\nassert seed=={seed!r} and commands=={commands!r}"
        )
    return "\n".join(checks)


def build_extra():
    draws = list(designs())
    assert len({name for name, *_ in draws}) == 96
    for domain in LIB:
        for d in [False, True]:
            assert sum((domain, d) == (y, z) for _, y, z, _ in draws) == 16
    extra = {}
    for name, domain, dep, ids in draws:
        assert len(set(ids)) == 12
        for n in (4, 8, 12):
            k = ids[:n]
            cc = list(cases(domain, k))
            assert len(cc) == 31 and all(
                set(range(1, n + 1)) == {v for v, _ in ops} for _, ops in cc[1:]
            )
            extra[f"{name}_{n}"] = stress(domain, k, dep)
    return extra


def validate(folder=ROOT, scheduled=jobs, extra=None):
    if extra is None:
        extra = build_extra()
    refs = {(t, a): (p, tests, f) for t, a, p, tests, f in scheduled()}
    assert len(refs) == 864
    path = folder / "responses.jsonl.gz"
    with (
        gzip.open(path, "rt") if path.exists() else (folder / "attempts.jsonl").open()
    ) as f:
        rows = list(map(json.loads, f))
    last = {}
    for row in rows:
        key = (row["task"], row["arm"])
        if key in last:
            assert last[key]["retryable"]
        last[key] = row
        prompt, _, fixed = refs[key]
        assert (
            row["prompt"]
            == "Do NOT call any tools, read files, search the workspace, or run shell commands. Answer in a single turn. "
            + SYSTEM
            + "\n\n"
            + prompt
        )
        assert fixed and row["fixed"]
    if "--partial" not in sys.argv:
        assert set(refs) == set(last)

    def check(pair):
        k, r = pair
        if "response" not in r:
            return k, "missing"
        answer = r["response"]
        match = re.search(r"```(?:python|py)?\s*\n(.*?)```", answer, re.DOTALL)
        code = match[1] if match else answer
        passed = grade(code, refs[k][1])[0]
        assert passed == r["passed"], k
        if not passed:
            return k, "failed"
        return k, "pass" if grade(code, extra[k[0]])[0] else "stress-only failure"

    with ThreadPoolExecutor(4) as pool:
        outcomes = dict(pool.map(check, last.items()))
    print(len(last), "assignments verified,", len(rows), "ledger entries")
    for label in ["pass", "failed", "stress-only failure", "missing"]:
        cells = sorted(k for k, v in outcomes.items() if v == label)
        print(label, len(cells), cells if label != "pass" else "")


if __name__ == "__main__":
    validate()
