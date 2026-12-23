"""Extract and verify 100 hard external tasks from ./external_repo into bench/cl_external_raw.json."""
from __future__ import annotations

import glob
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CL_ROOT = Path("./external_repo")
OUT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CL_ROOT))
sys.path.insert(0, str(OUT_ROOT))


def extract_code_block(text: str) -> str:
    blocks = re.findall(r"```(?:python|py|rust|rs)?\s*\n(.*?)```", text or "", flags=re.DOTALL | re.I)
    return max(blocks, key=len).strip() if blocks else (text or "").strip()


def run_py_harness(code: str, harness: str, timeout_s: int = 8) -> tuple[bool, str]:
    src = f"{code}\n\n{harness}\nprint('ALL_OK')\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d, "t.py")
        p.write_text(src)
        try:
            r = subprocess.run([sys.executable, str(p)], capture_output=True, text=True, timeout=timeout_s, cwd=d)
        except subprocess.TimeoutExpired:
            return False, "TimeoutExpired"
    if r.returncode == 0 and "ALL_OK" in r.stdout:
        return True, ""
    return False, (r.stderr or r.stdout)[-300:]


def extract_sig_py(prompt: str, ref_code: str) -> tuple[str, str]:
    for src in [ref_code, prompt]:
        m = re.search(r"^(class\s+[A-Za-z_]\w*[^\n:]*:|def\s+[A-Za-z_]\w*\([^)]*\)[^\n:]*:)", src or "", flags=re.M)
        if m:
            sig = m.group(1).strip()
            fn = re.split(r"[\s(:]", sig, maxsplit=2)[1]
            return sig, fn
    m = re.search(r"`((?:def\s+|class\s+)?[A-Za-z_]\w*\([^`]*\)[^`]*)`", prompt or "")
    if m:
        sig = m.group(1).strip()
        fn = re.split(r"[\s(:]", sig.replace("def ", "").replace("class ", ""))[0]
        return sig, fn
    return "def solve(...):", "solve"


def main():
    tasks = []

    # 1. rsi_hard_forge ood_eval impl (26 hard tasks)
    recs = [json.loads(l) for l in (CL_ROOT / "out/rsi_hard_forge_dataset.jsonl").read_text().splitlines() if l.strip()]
    ood_impl = [r for r in recs if r.get("split") == "ood_eval" and r.get("kind") == "impl"]
    py_ok = 0
    for r in ood_impl:
        msgs = r["messages"]
        prompt = msgs[1]["content"].strip()
        ref = extract_code_block(msgs[2]["content"]) if len(msgs) > 2 else ""
        harness = r["test_harness"]
        ok, err = run_py_harness(ref, harness) if ref else (False, "no ref")
        if ok:
            py_ok += 1
        sig, fn = extract_sig_py(prompt, ref)
        tasks.append({
            "id": r["task_id"],
            "source": "rsi_hard_forge_ood",
            "lang": "python",
            "category": "algo",
            "domain": r.get("family", "systems"),
            "topic": r.get("topic", ""),
            "signature": sig,
            "fn_name": fn,
            "starter_code": "",
            "english_prose": prompt,
            "test_code": harness,
            "ref_verified": ok,
        })
    print(f"1. rsi_hard_forge ood_eval impl: {len(ood_impl)} extracted, {py_ok}/{len(ood_impl)} ref verified PASS")

    # 2. synth_ergo RUST_DEBUGGER_SEEDS (20 real Rust borrow-checker / lifetime tasks)
    import cartridge_looper.synth_ergo as se
    rs_fail_ok = 0
    for s in se.RUST_DEBUGGER_SEEDS:
        # verify buggy_code fails to compile or fails stdout
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "main.rs")
            b = Path(d, "main_bin")
            p.write_text(s.buggy_code)
            c = subprocess.run(["rustc", "--edition", "2021", str(p), "-o", str(b)], capture_output=True, text=True, timeout=15)
            fails_as_expected = (c.returncode != 0)
            if not fails_as_expected:
                run = subprocess.run([str(b)], capture_output=True, text=True, timeout=10)
                fails_as_expected = (run.stdout.strip() != s.expected_stdout.strip())
            if fails_as_expected:
                rs_fail_ok += 1
        prompt = (
            f"Fix the following Rust (edition 2021, std only) code.\n"
            f"Bug category: {s.category}.\n"
            f"Requirement: {s.instruction}\n"
            f"When compiled with `rustc --edition 2021` and executed, `main()` must print exactly `{s.expected_stdout}`.\n\n"
            f"```rust\n{s.buggy_code.strip()}\n```"
        )
        tasks.append({
            "id": s.task_id,
            "source": "synth_ergo_rust",
            "lang": "rust",
            "category": "bugfix",
            "domain": s.category,
            "topic": s.instruction,
            "signature": "fn main()",
            "fn_name": "main",
            "starter_code": s.buggy_code.strip(),
            "english_prose": prompt,
            "expected_stdout": s.expected_stdout,
            "test_code": "",
            "buggy_confirmed_fails": fails_as_expected,
        })
    print(f"2. synth_ergo RUST_DEBUGGER_SEEDS: {len(se.RUST_DEBUGGER_SEEDS)} extracted, {rs_fail_ok}/{len(se.RUST_DEBUGGER_SEEDS)} buggy confirmed failing")

    # 3. All 9 OOD-6 specialized suites (54 tasks)
    ood6_total = 0
    ood6_ok = 0
    for p in sorted(glob.glob(str(CL_ROOT / "cartridge_looper/synth_*.py"))):
        mod_name = "cartridge_looper." + os.path.basename(p)[:-3]
        try:
            m = importlib.import_module(mod_name)
        except Exception:
            continue
        for fn_name in sorted(dir(m)):
            if fn_name.startswith("get_") and "ood" in fn_name:
                items = getattr(m, fn_name)()
                for it in items:
                    ood6_total += 1
                    msgs = it.get("messages", [])
                    prompt = msgs[1]["content"].strip() if len(msgs) > 1 else ""
                    ref = extract_code_block(msgs[2]["content"]) if len(msgs) > 2 else ""
                    harness = it.get("test_harness") or getattr(it.get("task"), "test_harness", "")
                    if not ref and hasattr(it.get("task"), "reference_code"):
                        ref = getattr(it["task"], "reference_code") or ""
                    ok, _ = run_py_harness(ref, harness) if (ref and harness) else (False, "no ref")
                    if ok:
                        ood6_ok += 1
                    sig, fn = extract_sig_py(prompt, ref)
                    tasks.append({
                        "id": it["task_id"],
                        "source": fn_name,
                        "lang": "python",
                        "category": "algo",
                        "domain": it.get("archetype", fn_name),
                        "topic": it.get("archetype", ""),
                        "signature": sig,
                        "fn_name": fn,
                        "starter_code": "",
                        "english_prose": prompt,
                        "test_code": harness,
                        "ref_verified": ok,
                    })
    print(f"3. 9 OOD-6 suites: {ood6_total} extracted, {ood6_ok}/{ood6_total} ref verified PASS")

    out_path = OUT_ROOT / "bench/cl_external_raw.json"
    out_path.write_text(json.dumps(tasks, indent=2))
    print(f"SAVED {len(tasks)} total tasks -> {out_path}")


if __name__ == "__main__":
    main()
