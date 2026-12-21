#!/usr/bin/env python3
"""Verify rust_tasks.json: schema, prose parity, references pass, examples hold, starters fail (rustc --edition 2021 --test)."""
import json, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).parent
KEYS = ["id", "lang", "category", "title", "fn_name", "signature", "starter_code", "canonical",
        "english_prose", "reference_solution", "test_code"]
CKEYS = ["goal", "inputs", "outputs", "rules", "invariants", "edge_cases", "complexity", "forbidden", "examples"]
IDS = [f"rs_{c}_0{i}" for c in ("algo", "bugfix", "refactor") for i in (1, 2)]


def rust(code):
    """Compile with rustc --edition 2021 --test and run; return (stage, ok, last message)."""
    with tempfile.TemporaryDirectory() as d:
        src, exe = pathlib.Path(d, "t.rs"), pathlib.Path(d, "t")
        src.write_text(code)
        c = subprocess.run(["rustc", "--edition", "2021", "--test", "-A", "warnings", "-o", str(exe), str(src)],
                           capture_output=True, text=True, timeout=120)
        if c.returncode:
            return "compile", False, (c.stderr.strip().splitlines() or [""])[0]
        r = subprocess.run([str(exe), "--test-threads=1"], capture_output=True, text=True, timeout=30)
        m = re.search(r"test result: \w+\. (\d+) passed; (\d+) failed", r.stdout)
        return "test", r.returncode == 0, m.group(0) if m else r.stdout[-200:]


def schema(t):
    c, p, errs = t["canonical"], t["english_prose"], []
    def ck(ok, msg):
        if not ok:
            errs.append(msg)
    ck(list(t) == KEYS and t["lang"] == "rust", "task keys/lang")
    ck(t["category"] == t["id"].split("_")[1], "category")
    ck(list(c) == CKEYS and all(list(r) == ["id", "cond", "act"] for r in c["rules"]), "canonical keys")
    ck(c["examples"] and all(list(e) == ["in", "out"] for e in c["examples"]), "examples")
    ck(f"fn {t['fn_name']}(" in t["signature"] and t["signature"] in t["reference_solution"], "signature")
    ck(t["signature"] in p, "signature missing from prose")
    n = t["test_code"].count("#[test]")
    ck(t["test_code"].lstrip().startswith("#[cfg(test)]") and 8 <= n <= 12, f"{n} tests")
    ck(not re.search(r"(?m)^\s*(\d+[.)]|[-*]) |Case:|Required behaviour", p), "prose has list markup")
    facts = " ".join([c["goal"], c["outputs"], *c["inputs"], *c["inputs"].values(), *c["invariants"], *c["edge_cases"],
                      *c["forbidden"], *(r[k] for r in c["rules"] for k in ("cond", "act"))])
    lits = set(re.findall(r"'[^'\s]{1,4}'", facts)) | set(re.findall(r"\b(?:i32|i64)::(?:MIN|MAX)\b|0xFF|-overdraft", facts))
    ck(all(l in p for l in lits), f"prose lacks {sorted(l for l in lits if l not in p)}")
    ck(all(e["in"] in p and e["out"] in p for e in c["examples"]), "examples missing from prose")
    for code in (t["reference_solution"], t["starter_code"], t["test_code"]):
        ck(not re.search(r"\bextern\s+crate\b|\bunsafe\b|use\s+(?!std\b|super\b|core\b|self\b)\w+::", code), "non-std or unsafe code")
    if t["category"] != "algo":
        k = len(t["starter_code"].splitlines())
        ck(35 <= k <= 60 and t["starter_code"] in p, f"starter ({k} lines) not 35-60 or not verbatim in prose")
    return errs


def main():
    tasks = json.loads((HERE / "rust_tasks.json").read_text())
    assert [t["id"] for t in tasks] == IDS, "ids"
    good = fails = 0
    for t in tasks:
        errs = schema(t)
        stage, ok, msg = rust(t["reference_solution"] + "\n" + t["test_code"])
        if not ok:
            errs.append(f"reference {stage}: {msg}")
        ex = "#[cfg(test)]\nmod examples {\n    use super::*;\n" + "".join(
            f"    #[test] fn ex{i}() {{ assert_eq!({e['in']}, {e['out']}); }}\n" for i, e in enumerate(t["canonical"]["examples"])) + "}\n"
        _, eok, emsg = rust(t["reference_solution"] + "\n" + ex)
        if not eok:
            errs.append(f"examples: {emsg}")
        note = ""
        if t["category"] != "algo":
            stage, sok, smsg = rust(t["starter_code"] + "\n" + t["test_code"])
            note = f"starter fails at {stage}"
            if sok:
                errs.append("starter passes")
            else:
                fails += 1
        good += not errs
        print(f"{'PASS' if not errs else 'FAIL'} {t['id']:<15} {msg} | {note} {'; '.join(errs)}")
    print(f"{good}/6 PASS; starters failing {fails}/4")
    sys.exit(not (good == 6 and fails == 4))


if __name__ == "__main__":
    main()
