#!/usr/bin/env python3
"""Verify tasks.json: schema, prompt/canonical parity, references pass, buggy/v1 starters fail."""
import ast, json, pathlib, subprocess, sys, tempfile, time

KEYS = ["id", "category", "title", "fn_name", "signature", "starter_code", "canonical",
        "english_prompt", "reference_solution", "test_code"]
CKEYS = ["goal", "inputs", "outputs", "rules", "invariants", "edge_cases", "complexity", "forbidden", "examples"]
CATS = ["algo", "bugfix", "refactor", "agent"]


def run(code):
    """Return (returncode or 'timeout', last stderr line, seconds), in an isolated interpreter."""
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d, "t.py")
        p.write_text(code + "\nprint('ALL_OK')\n")
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, "-I", str(p)], capture_output=True, text=True, timeout=5, cwd=d)
        except subprocess.TimeoutExpired:
            return "timeout", "timeout", 5.0
        ok = r.returncode == 0 and r.stdout.endswith("ALL_OK\n")
        return (0 if ok else r.returncode or 1), (r.stderr.strip().splitlines() or [""])[-1], time.time() - t0


def schema(t):
    c, p, cat, errs = t["canonical"], t["english_prompt"], t["category"], []
    def ck(ok, msg):
        if not ok:
            errs.append(msg)
    ck(list(t) == KEYS, "task keys")
    ck(list(c) == CKEYS, "canonical keys")
    ck(all(list(r) == ["id", "cond", "act"] for r in c["rules"]), "rule keys")
    ck(all(list(e) == ["in", "out"] for e in c["examples"]) and c["examples"], "example keys")
    ck(t["signature"].startswith(f"def {t['fn_name']}("), "signature")
    facts = [c["goal"], c["outputs"], c["complexity"], *c["inputs"], *c["inputs"].values(), *c["invariants"],
             *c["edge_cases"], *c["forbidden"], *(r[k] for r in c["rules"] for k in ("cond", "act")),
             *(e[k] for e in c["examples"] for k in ("in", "out"))]
    ck(all(f in p for f in facts), "canonical fact missing from english_prompt")
    n = sum(isinstance(x, ast.Assert) for x in ast.parse(t["test_code"]).body)
    ck(10 <= n <= 14, f"{n} top-level asserts")
    if cat != "algo":
        ck(t["starter_code"] and t["starter_code"] in p, "starter not verbatim in prompt")
    if cat in ("bugfix", "refactor"):
        k = len(t["starter_code"].splitlines())
        ck(35 <= k <= 65, f"starter has {k} lines")
    for key in ("reference_solution", "test_code", "starter_code"):
        for x in ast.walk(ast.parse(t[key])):
            mods = [a.name for a in x.names] if isinstance(x, ast.Import) else [x.module] if isinstance(x, ast.ImportFrom) else []
            ck(all(m.split(".")[0] in sys.stdlib_module_names for m in mods), f"non-stdlib import in {key}")
    return errs


def main():
    tasks = json.loads(pathlib.Path(__file__).with_name("tasks.json").read_text())
    assert [t["id"] for t in tasks] == [f"{c}_{i:02d}" for c in CATS for i in range(1, 6)], "ids"
    good = 0
    for t in tasks:
        errs = schema(t)
        rc, msg, sec = run(t["reference_solution"] + "\n" + t["test_code"])
        if rc != 0:
            errs.append(f"reference: {msg}")
        elif sec >= 1:
            errs.append(f"slow: {sec:.2f}s")
        # starter first, so the reference overrides the agent stub while its API class stays available
        ex = "\n".join(f"assert repr({e['in']}) == {e['out']!r}" for e in t["canonical"]["examples"])
        rc, msg, _ = run(t["starter_code"] + "\n" + t["reference_solution"] + "\n" + ex)
        if rc != 0:
            errs.append(f"example: {msg}")
        note = ""
        if t["category"] != "algo":
            rc, msg, _ = run(t["starter_code"] + "\n" + t["test_code"])
            note = f"starter fails ({msg.split(':')[0]})"
            if rc == 0:
                errs.append("starter_code passes the tests")
        good += not errs
        print(f"{'PASS' if not errs else 'FAIL'} {t['id']:<12}{sec:.2f}s {note} {'; '.join(errs)}")
    print(f"{good}/{len(tasks)} PASS")
    sys.exit(good != 20)


if __name__ == "__main__":
    main()
