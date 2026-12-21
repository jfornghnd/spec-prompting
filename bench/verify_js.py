"""Verify bench/js_tasks.json: schema, prose parity, references pass, examples pass, starters fail (via node)."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from runner.js_eval_runner import run_js_tests  # same harness the eval runner uses

KEYS = {"id", "lang", "category", "title", "fn_name", "signature", "starter_code", "canonical",
        "english_prose", "english_prompt", "reference_solution", "test_code"}
CKEYS = {"goal", "inputs", "outputs", "rules", "invariants", "edge_cases", "complexity", "forbidden", "examples"}
WANT = {"algo": 2, "bugfix": 2, "refactor": 1, "agent": 1}


def example_harness(task):
    lines = [f"assert.deepStrictEqual({e['in']}, {e['out']});" for e in task["canonical"]["examples"]]
    return ("{\nconst assert = require('node:assert/strict');\n(async () => {\n" + "\n".join(lines) +
            "\n})().then(() => console.log('ALL_OK'), (e) => { console.error(e); process.exit(1); });\n}\n")


def check(task, other_fns):
    errs = []
    if set(task) != KEYS:
        errs.append(f"keys {sorted(set(task) ^ KEYS)}")
        return errs
    c = task["canonical"]
    if set(c) != CKEYS:
        errs.append(f"canonical keys {sorted(set(c) ^ CKEYS)}")
    if task["lang"] != "javascript":
        errs.append("lang")
    if task["id"].split("_")[1] != task["category"]:
        errs.append("category/id mismatch")
    if task["fn_name"] in other_fns:
        errs.append("fn_name overlaps python/rust benches")
    if f"function {task['fn_name']}(" not in task["signature"]:
        errs.append("signature/fn_name")
    blob = json.dumps(task, ensure_ascii=False)
    if not blob.isascii():
        errs.append("non-ASCII")
    prose = task["english_prose"]
    if re.search(r"(?m)^\s*(\d+[.)]|[-*])\s", prose.split("```")[0]):
        errs.append("list markup in prose")
    if task["english_prompt"] != prose:
        errs.append("english_prompt != english_prose")
    if f"`{task['signature']}`" not in prose:
        errs.append("signature missing from prose")
    for lit in set(re.findall(r"`([^`]+)`", json.dumps(c))):
        lit = json.loads(f'"{lit}"')
        if lit not in prose:
            errs.append(f"literal not in prose: {lit!r}")
    for e in c["examples"]:
        if e["in"] not in prose or e["out"] not in prose:
            errs.append(f"example not in prose: {e['in'][:40]}")
    starter = task["starter_code"]
    if task["category"] == "algo":
        if starter:
            errs.append("algo has starter")
    else:
        n = len(starter.splitlines())
        if not 35 <= n <= 60:
            errs.append(f"starter has {n} lines")
        if starter not in prose:
            errs.append("starter not verbatim in prose")
    n_assert = len(re.findall(r"\bassert\.\w+\(", task["test_code"]))
    if not 10 <= n_assert <= 14:
        errs.append(f"{n_assert} asserts")
    for code_key in ("reference_solution", "starter_code"):
        if re.search(r"\brequire\s*\(|^\s*import\b", task[code_key], flags=re.M):
            errs.append(f"{code_key} imports a module")
    return errs


def main():
    tasks = json.loads((ROOT / "bench" / "js_tasks.json").read_text())
    other = {t["fn_name"] for f in ("tasks.json", "heldout_tasks.json", "rust_tasks.json")
             for t in json.loads((ROOT / "bench" / f).read_text())}
    cats = {}
    ok = starters_failing = starters_total = 0
    for t in tasks:
        cats[t["category"]] = cats.get(t["category"], 0) + 1
        errs = check(t, other)
        ref = run_js_tests(t["reference_solution"], t["test_code"])
        if not ref["passed"]:
            errs.append(f"reference FAIL {ref['error_type']}: {ref['stderr'][-300:]}")
        ex = run_js_tests(t["reference_solution"], example_harness(t))
        if not ex["passed"]:
            errs.append(f"examples FAIL: {ex['stderr'][-300:]}")
        sinfo = ""
        if t["category"] != "algo":
            starters_total += 1
            st = run_js_tests(t["starter_code"], t["test_code"])
            if st["passed"]:
                errs.append("starter PASSES tests")
            else:
                starters_failing += 1
                sinfo = f"starter fails ({st['error_type']})"
        if errs:
            print(f"FAIL {t['id']}: " + " | ".join(errs))
        else:
            ok += 1
            print(f"PASS {t['id']:15s} {t['fn_name']:15s} asserts={len(re.findall(r'assert[.]', t['test_code']))} {sinfo}")
    if cats != WANT:
        print(f"FAIL category counts {cats} != {WANT}")
    print(f"{ok}/{len(tasks)} PASS; starters failing {starters_failing}/{starters_total}")
    sys.exit(0 if ok == len(tasks) == 6 and starters_failing == starters_total == 4 and cats == WANT else 1)


if __name__ == "__main__":
    main()
