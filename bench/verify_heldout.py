#!/usr/bin/env python3
"""Verify heldout_tasks.json: schema, prose parity, no overlap, references pass, starters fail, examples hold."""
import ast, json, pathlib, re, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).parent
KEYS = ["id", "category", "title", "fn_name", "signature", "starter_code", "canonical",
        "english_prose", "reference_solution", "test_code"]
CKEYS = ["goal", "inputs", "outputs", "rules", "invariants", "edge_cases", "complexity", "forbidden", "examples"]
CATS = ["algo", "bugfix", "refactor", "agent"]


def run(code):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d, "t.py")
        p.write_text(code + "\nprint('ALL_OK')\n")
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, "-I", str(p)], capture_output=True, text=True, timeout=5, cwd=d)
        except subprocess.TimeoutExpired:
            return False, "timeout", 5.0
        ok = r.returncode == 0 and r.stdout.endswith("ALL_OK\n")
        return ok, (r.stderr.strip().splitlines() or [""])[-1], time.time() - t0


def schema(t, old_fns):
    c, p, errs = t["canonical"], t["english_prose"], []
    def ck(ok, msg):
        if not ok:
            errs.append(msg)
    ck(list(t) == KEYS, "task keys")
    ck(t["category"] in CATS and t["id"].startswith(f"h_{t['category']}_"), "category")
    ck(list(c) == CKEYS, "canonical keys")
    ck(all(list(r) == ["id", "cond", "act"] for r in c["rules"]) and 4 <= len(c["rules"]) <= 8, "rules")
    ck(c["examples"] and all(list(e) == ["in", "out"] for e in c["examples"]), "examples")
    ck(t["signature"].startswith(f"def {t['fn_name']}("), "signature")
    ck(t["fn_name"] not in old_fns, "fn_name overlaps bench/tasks.json")
    n = sum(isinstance(x, ast.Assert) for x in ast.parse(t["test_code"]).body)
    ck(10 <= n <= 14, f"{n} top-level asserts")
    # prose: natural paragraphs, carries the signature, every quoted literal, examples and starter verbatim
    ck(not re.search(r"(?m)^\s*(\d+[.)]|[-*]) |Case:|Required behaviour", p), "prose has list markup")
    ck(t["signature"][4:-1] in p, "signature missing from prose")
    facts = " ".join([c["goal"], c["outputs"], *c["inputs"], *c["inputs"].values(), *c["invariants"], *c["edge_cases"],
                      *c["forbidden"], *(r[k] for r in c["rules"] for k in ("cond", "act"))])
    lits = set(re.findall(r"'[^'\s]{1,24}'", facts)) - {"'s"}
    missing = sorted(l for l in lits if l not in p and l.replace("\\\\", "\\") not in p)
    ck(not missing, f"prose lacks literals {missing}")
    ck(all(e["in"] in p and e["out"] in p for e in c["examples"]), "examples missing from prose")
    if t["category"] != "algo":
        ck(t["starter_code"] and t["starter_code"] in p, "starter not verbatim in prose")
    if t["category"] in ("bugfix", "refactor"):
        k = len(t["starter_code"].splitlines())
        ck(35 <= k <= 65, f"starter has {k} lines")
    for key in ("reference_solution", "test_code", "starter_code"):
        for x in ast.walk(ast.parse(t[key])):
            mods = [a.name for a in x.names] if isinstance(x, ast.Import) else [x.module] if isinstance(x, ast.ImportFrom) else []
            ck(all(m.split(".")[0] in sys.stdlib_module_names for m in mods), f"non-stdlib import in {key}")
    return errs


def main():
    tasks = json.loads((HERE / "heldout_tasks.json").read_text())
    old = json.loads((HERE / "tasks.json").read_text())
    old_fns = {t["fn_name"] for t in old}
    assert [t["id"] for t in tasks] == [f"h_{c}_{i:02d}" for c in CATS for i in range(1, 4)], "ids"
    good = fails = 0
    for t in tasks:
        errs = schema(t, old_fns)
        ok, msg, sec = run(t["reference_solution"] + "\n" + t["test_code"])
        if not ok:
            errs.append(f"reference: {msg}")
        elif sec >= 1:
            errs.append(f"slow {sec:.2f}s")
        ex = "\n".join(f"assert repr({e['in']}) == {e['out']!r}" for e in t["canonical"]["examples"])
        ok, msg, _ = run(t["starter_code"] + "\n" + t["reference_solution"] + "\n" + ex)
        if not ok:
            errs.append(f"example: {msg}")
        note = ""
        if t["category"] != "algo":
            ok, msg, _ = run(t["starter_code"] + "\n" + t["test_code"])
            note = f"starter fails ({msg.split(':')[0]})"
            if ok:
                errs.append("starter passes the tests")
            else:
                fails += 1
        good += not errs
        print(f"{'PASS' if not errs else 'FAIL'} {t['id']:<15}{sec:.2f}s {note} {'; '.join(errs)}")
    print(f"{good}/{len(tasks)} PASS; starters failing {fails}/9")
    sys.exit(not (good == 12 and fails == 9))


if __name__ == "__main__":
    main()
