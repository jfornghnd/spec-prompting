"""Unified evaluation runner for the 81-task external cartridge-looper multi-language benchmark.

Supports:
- Python tasks (`rsi_hard_forge_ood` 26 + 6 OOD-6 suites 36 = 62 hard tasks) via isolated subprocess execution
- Rust `fn main()` borrow-checker/lifetime bugfix tasks (`synth_ergo_rust` 19) via `rustc --edition 2021` + stdout match
- All prompt formats in FORMAT_REGISTRY (F0..F30) and all model templates in cross_model_runner.py
- Resumable per (model_tag, format, task_id, seed)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from formats.renderers import FORMAT_REGISTRY
from runner.eval_runner import extract_python_code, run_tests as run_py_tests
from runner.rust_eval_runner import (
    TEMPLATES,
    _adapt_sys_for_rust,
    build_lang_prompt,
    call_completion_raw,
    extract_rust_code,
    load_done,
)


def adapt_sys_for_task(task: dict, sys_prompt: str) -> str:
    if task.get("lang") == "rust":
        s = _adapt_sys_for_rust(sys_prompt)
        if task.get("fn_name") == "main":
            s = s.replace(" No main fn, no tests.", " Keep fn main() intact so it compiles and prints the expected stdout.")
            s = s.replace("No main fn, no tests.", "Keep fn main() intact so it compiles and prints the expected stdout.")
        return s
    return sys_prompt


def run_rust_main_test(code: str, expected_stdout: str, timeout_s: int = 15) -> dict:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "No Rust code"}
    with tempfile.TemporaryDirectory() as d:
        src = Path(d, "main.rs")
        bin_p = Path(d, "main_bin")
        src.write_text(code)
        try:
            comp = subprocess.run(
                ["rustc", "--edition", "2021", str(src), "-o", str(bin_p)],
                capture_output=True, text=True, timeout=timeout_s,
            )
            if comp.returncode != 0:
                return {"passed": False, "error_type": "CompileError", "stderr": (comp.stderr or comp.stdout)[-1000:]}
            run = subprocess.run([str(bin_p)], capture_output=True, text=True, timeout=timeout_s)
            if run.returncode == 0 and run.stdout.strip() == expected_stdout.strip():
                return {"passed": True, "error_type": None, "stderr": ""}
            return {
                "passed": False,
                "error_type": "TestFail",
                "stderr": f"rc={run.returncode} expected={expected_stdout!r} got={run.stdout.strip()!r} err={(run.stderr or '')[-400:]}",
            }
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": f"Exceeded {timeout_s}s"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--template", required=True, choices=TEMPLATES)
    ap.add_argument("--url", required=True)
    ap.add_argument("--tasks", type=Path, default=ROOT / "bench/cl_external_81.json")
    ap.add_argument("--langs", nargs="+", default=["python", "rust"])
    ap.add_argument("--formats", nargs="+", default=[
        "F0_EN_PROSE", "F3_HOARE_FORMAL", "F5_MINJSON_NATIVE",
        "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F27_TRS_POLYGLOT_V3",
        "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS", "F30_ULTRA_COMPACT_DENSE",
    ])
    ap.add_argument("--seeds", nargs="+", type=int, default=[101, 202, 303])
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    tasks = [t for t in json.loads(args.tasks.read_text()) if t.get("lang") in args.langs]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(args.out, args.model_tag)

    for seed in args.seeds:
        for fmt in args.formats:
            renderer = FORMAT_REGISTRY[fmt]
            passed_n = 0
            total_n = 0
            print(f"\n=== CL-EXT {args.model_tag} | {fmt} | template={args.template} temp={args.temperature} seed={seed} ({len(tasks)} tasks) ===", flush=True)
            for task in tasks:
                tid = task["id"]
                if (fmt, tid, seed) in done:
                    continue
                sys_p, usr_p = renderer(task)
                sys_p = adapt_sys_for_task(task, sys_p)
                fence = "rust" if task["lang"] == "rust" else "python"
                prompt, stops = build_lang_prompt(args.template, sys_p, usr_p, fence)
                try:
                    res = call_completion_raw(args.url, prompt, stops, args.temperature, args.max_tokens, seed)
                except Exception as exc:
                    print(f"  [{fmt}] {tid:40s} INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                    continue
                raw = res["raw"]
                wrapped = f"```{fence}\n{raw}\n```"
                if task["lang"] == "rust":
                    code = extract_rust_code(wrapped)
                    vres = run_rust_main_test(code, task["expected_stdout"])
                else:
                    code = extract_python_code(wrapped)
                    vres = run_py_tests(code, task["test_code"], timeout_s=8)

                total_n += 1
                if vres["passed"]:
                    passed_n += 1
                rec = {
                    "model_tag": args.model_tag,
                    "suite": f"cl_ext_{task['lang']}",
                    "source": task.get("source"),
                    "domain": task.get("domain"),
                    "lang": task["lang"],
                    "format": fmt,
                    "task_id": tid,
                    "category": task.get("category"),
                    "temperature": args.temperature,
                    "seed": seed,
                    "passed": bool(vres["passed"]),
                    "error_type": vres["error_type"],
                    "stderr": (vres.get("stderr") or "")[:1000],
                    "prompt_tokens": res["prompt_tokens"],
                    "completion_tokens": res["completion_tokens"],
                    "finish_reason": res["finish_reason"],
                    "elapsed_s": res["elapsed_s"],
                    "gen_tps": res["gen_tps"],
                    "extracted_code": code,
                }
                with args.out.open("a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                tag = "PASS" if vres["passed"] else f"FAIL({vres['error_type']})"
                print(
                    f"  [{fmt:23s}] {tid:40s} {tag:22s} "
                    f"ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} "
                    f"{res['elapsed_s']:5.1f}s ({res['gen_tps']:5.1f} t/s)",
                    flush=True,
                )
            if total_n:
                print(f"--> CL-EXT {args.model_tag} {fmt} seed={seed}: {passed_n}/{total_n} ({100*passed_n/total_n:.1f}%)", flush=True)


if __name__ == "__main__":
    main()
