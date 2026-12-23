"""Controlled evaluation runner for standalone JavaScript tasks (Node.js >= 18, ES2022, zero deps).

Mirrors rust_eval_runner.py: same templates, seeds, resume key (model_tag, format, task_id, seed).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from formats.renderers import FORMAT_REGISTRY
from runner.rust_eval_runner import TEMPLATES, build_lang_prompt, call_completion_raw, load_done

JS_TARGET = "JavaScript (Node.js ES2022, stdlib only)"


def _adapt_sys_for_js(sys_prompt: str) -> str:
    return (
        sys_prompt
        .replace("Python 3", JS_TARGET)
        .replace("Python3", JS_TARGET)
        .replace("Python", "JavaScript")
    )


def extract_js_code(raw: str) -> str:
    if not raw:
        return ""
    text = raw.strip()
    blocks = re.findall(r"```(?:javascript|js|mjs|cjs)?[ \t]*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        return max(blocks, key=len).strip()
    return text


def prepare_js(code: str) -> str:
    """Make model code loadable as CommonJS: drop `export` keywords (test code calls top-level names)."""
    code = re.sub(r"(?m)^(\s*)export\s+default\s+(?=(async\s+)?(function|class)\b)", r"\1", code)
    code = re.sub(r"(?m)^(\s*)export\s+(?=(async\s+)?(function|class|const|let|var)\b)", r"\1", code)
    code = re.sub(r"(?m)^\s*export\s*\{[^}]*\};?\s*$", "", code)
    return code


def run_js_tests(code: str, test_code: str, timeout_s: int = 6) -> dict:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "No JavaScript code"}
    src = f"{prepare_js(code)}\n;\n{test_code}\n"
    with tempfile.TemporaryDirectory() as d:
        path = Path(d, "solution_test.cjs")
        path.write_text(src)
        try:
            run = subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=timeout_s, cwd=d)
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": f"Exceeded {timeout_s}s"}
    if run.returncode == 0 and "ALL_OK" in run.stdout:
        return {"passed": True, "error_type": None, "stderr": ""}
    err = (run.stderr or run.stdout or "").strip()
    m = re.search(r"^(\w*Error)\b", err, flags=re.M)
    etype = "SyntaxError" if "SyntaxError" in err else (m.group(1) if m else "TestFail")
    return {"passed": False, "error_type": etype, "stderr": err[-1000:]}


def call_server_js(url: str, sys_prompt: str, user_prompt: str, temperature: float, max_tokens: int, seed: int,
                   template: str = "inkling_direct") -> dict:
    prompt, stops = build_lang_prompt(template, _adapt_sys_for_js(sys_prompt), user_prompt, "javascript")
    res = call_completion_raw(url, prompt, stops, temperature, max_tokens, seed)
    res["content"] = f"```javascript\n{res.pop('raw')}\n```"
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="bench/js_tasks.json")
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--model-tag", default="inkling", help="label stored per record; part of the resume key")
    ap.add_argument("--template", default="inkling_direct", choices=TEMPLATES)
    ap.add_argument("--formats", nargs="+", default=["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F3_HOARE_FORMAL", "F5_MINJSON_NATIVE"])
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--seeds", nargs="+", type=int, default=None, help="list of seeds (overrides --seed)")
    ap.add_argument("--seed", type=int, default=42, help="single seed")
    ap.add_argument("--timeout", type=int, default=6)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    seeds = args.seeds or [args.seed]

    tasks = json.loads(Path(args.tasks).read_text())
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(out_path, args.model_tag)

    for seed in seeds:
        for fmt in args.formats:
            renderer = FORMAT_REGISTRY[fmt]
            passed = total = 0
            print(f"\n=== JS {args.model_tag} | {fmt} | template={args.template} temp={args.temperature} seed={seed} ===", flush=True)
            for task in tasks:
                if (args.model_tag, fmt, task["id"], seed) in done:
                    continue
                sys_p, usr_p = renderer(task)
                try:
                    res = call_server_js(args.url, sys_p, usr_p, args.temperature, args.max_tokens, seed, args.template)
                    code = extract_js_code(res["content"])
                    tres = run_js_tests(code, task["test_code"], timeout_s=args.timeout)
                except Exception as exc:
                    res = {"finish_reason": "error", "prompt_tokens": 0, "completion_tokens": 0, "elapsed_s": 0.0, "gen_tps": 0.0}
                    code = ""
                    tres = {"passed": False, "error_type": type(exc).__name__, "stderr": str(exc)}
                rec = {
                    "model_tag": args.model_tag,
                    "template": args.template,
                    "format": fmt,
                    "task_id": task["id"],
                    "category": task["category"],
                    "lang": "javascript",
                    "seed": seed,
                    "temperature": args.temperature,
                    "passed": tres["passed"],
                    "error_type": tres["error_type"],
                    "stderr": tres["stderr"],
                    "prompt_tokens": res["prompt_tokens"],
                    "completion_tokens": res["completion_tokens"],
                    "finish_reason": res["finish_reason"],
                    "elapsed_s": res["elapsed_s"],
                    "gen_tps": res["gen_tps"],
                    "extracted_code": code,
                }
                with out_path.open("a") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                total += 1
                passed += int(tres["passed"])
                mark = "PASS" if tres["passed"] else f"FAIL({tres['error_type']})"
                print(f"  [{fmt}] {task['id']:14s} {mark:20s} ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} {res['elapsed_s']:5.1f}s", flush=True)
            if total:
                print(f"--> JS {args.model_tag} {fmt} seed={seed}: {passed}/{total} ({100.0*passed/total:.1f}%)", flush=True)


if __name__ == "__main__":
    main()
