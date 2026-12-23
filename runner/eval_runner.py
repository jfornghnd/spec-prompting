"""Controlled evaluation harness for Inkling 2 Mini prompt format experiments."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from formats.renderers import FORMAT_REGISTRY


def extract_python_code(raw: str) -> str:
    """Robustly extract runnable Python code from model response."""
    if not raw:
        return ""
    text = raw.strip()
    # Prefer fenced python blocks; pick the longest valid-syntax block (or last if equal)
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        valid = []
        for b in blocks:
            b_clean = b.strip()
            try:
                ast.parse(b_clean)
                valid.append(b_clean)
            except SyntaxError:
                pass
        if valid:
            return max(valid, key=len)
        return max(blocks, key=len).strip()
    # No code fences: check if whole text parses
    try:
        ast.parse(text)
        return text
    except SyntaxError:
        pass
    # Try stripping leading/trailing non-code prose lines
    lines = text.splitlines()
    start = 0
    for i, ln in enumerate(lines):
        if re.match(r"^(from\s+\S+\s+import|import\s+\S+|def\s+|class\s+|@|#|\"\"\"|''')", ln):
            start = i
            break
    candidate = "\n".join(lines[start:]).strip()
    return candidate


def call_server(
    url: str,
    sys_prompt: str,
    user_prompt: str,
    reasoning_effort: str,
    reasoning_budget: int,
    temperature: float,
    max_tokens: int,
    seed: int,
    mode: str = "direct_code",
    timeout: int = 300,
) -> dict:
    if mode == "direct_code":
        effort_val = "0" if reasoning_effort == "none" else reasoning_effort
        prompt = (
            f"<|message_system|><|content_text|>{sys_prompt}<|end_message|>"
            f"<|message_system|><|content_text|>Thinking effort level: {effort_val}<|end_message|>"
            f"<|message_user|><|content_text|>{user_prompt}<|end_message|>"
            f"<|message_model|><|content_text|>```python\n"
        )
        payload = {
            "prompt": prompt,
            "temperature": temperature,
            "top_p": 0.95 if temperature > 0 else 1.0,
            "n_predict": max_tokens,
            "seed": seed,
            "stop": ["\n```", "<|end_message|>", "<|content_model_end_sampling|>"],
            "cache_prompt": True,
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{url.rstrip('/')}/completion",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        elapsed = time.perf_counter() - t0
        timings = body.get("timings", {})
        raw_code = body.get("content") or ""
        return {
            "content": f"```python\n{raw_code}\n```",
            "reasoning": "",
            "finish_reason": body.get("stop_type", "stop"),
            "prompt_tokens": body.get("tokens_evaluated", timings.get("prompt_n", 0)),
            "completion_tokens": body.get("tokens_predicted", timings.get("predicted_n", 0)),
            "elapsed_s": round(elapsed, 3),
            "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
            "prompt_tps": round(timings.get("prompt_per_second", 0.0), 2),
        }

    if mode == "bounded_think":
        effort_val = "0.2" if reasoning_effort in ("none", "low") else reasoning_effort
        think_prompt = (
            f"<|message_system|><|content_text|>{sys_prompt}<|end_message|>"
            f"<|message_system|><|content_text|>Thinking effort level: {effort_val}<|end_message|>"
            f"<|message_user|><|content_text|>{user_prompt}<|end_message|>"
            f"<|message_model|><|content_thinking|>"
        )
        t0 = time.perf_counter()
        p1 = {
            "prompt": think_prompt,
            "temperature": temperature,
            "top_p": 0.95 if temperature > 0 else 1.0,
            "n_predict": max(64, reasoning_budget),
            "seed": seed,
            "stop": ["<|end_message|>", "<|content_model_end_sampling|>"],
            "cache_prompt": True,
        }
        req1 = urllib.request.Request(
            f"{url.rstrip('/')}/completion",
            data=json.dumps(p1).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req1, timeout=timeout) as resp:
            b1 = json.loads(resp.read().decode("utf-8"))
        reasoning = b1.get("content") or ""
        code_prompt = f"{think_prompt}{reasoning}<|end_message|><|message_model|><|content_text|>```python\n"
        p2 = {
            "prompt": code_prompt,
            "temperature": temperature,
            "top_p": 0.95 if temperature > 0 else 1.0,
            "n_predict": max_tokens,
            "seed": seed,
            "stop": ["\n```", "<|end_message|>", "<|content_model_end_sampling|>"],
            "cache_prompt": True,
        }
        req2 = urllib.request.Request(
            f"{url.rstrip('/')}/completion",
            data=json.dumps(p2).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req2, timeout=timeout) as resp:
            b2 = json.loads(resp.read().decode("utf-8"))
        elapsed = time.perf_counter() - t0
        timings = b2.get("timings", {})
        raw_code = b2.get("content") or ""
        return {
            "content": f"```python\n{raw_code}\n```",
            "reasoning": reasoning,
            "finish_reason": b2.get("stop_type", "stop"),
            "prompt_tokens": b1.get("tokens_evaluated", 0),
            "completion_tokens": b1.get("tokens_predicted", 0) + b2.get("tokens_predicted", 0),
            "elapsed_s": round(elapsed, 3),
            "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
            "prompt_tps": round(timings.get("prompt_per_second", 0.0), 2),
        }

    payload = {
        "model": "inkling-2-mini",
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "top_p": 0.95 if temperature > 0 else 1.0,
        "max_tokens": max_tokens,
        "seed": seed,
        "reasoning_effort": reasoning_effort,
        "reasoning_budget_tokens": reasoning_budget,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - t0
    choice = body["choices"][0]
    msg = choice["message"]
    usage = body.get("usage", {})
    timings = body.get("timings", {})
    return {
        "content": msg.get("content") or "",
        "reasoning": msg.get("reasoning_content") or "",
        "finish_reason": choice.get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens", timings.get("prompt_n", 0)),
        "completion_tokens": usage.get("completion_tokens", timings.get("predicted_n", 0)),
        "elapsed_s": round(elapsed, 3),
        "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
        "prompt_tps": round(timings.get("prompt_per_second", 0.0), 2),
    }


def run_tests(code: str, test_code: str, timeout_s: int = 6) -> dict:
    """Execute generated code + task test suite in isolated Python subprocess."""
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "No code generated"}
    try:
        ast.parse(code)
    except SyntaxError as e:
        return {"passed": False, "error_type": "SyntaxError", "stderr": f"SyntaxError: {e}"}

    full_script = f"{code}\n\n# === TEST SUITE ===\n{test_code}\nprint('__EVAL_ALL_OK__')\n"
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as tf:
        tf.write(full_script)
        tmp_path = tf.name
    try:
        proc = subprocess.run(
            [sys.executable, "-I", tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        if proc.returncode == 0 and proc.stdout.strip().endswith("__EVAL_ALL_OK__"):
            return {"passed": True, "error_type": None, "stderr": ""}
        err = (proc.stderr or proc.stdout or "").strip()
        last_line = err.splitlines()[-1] if err else "UnknownError"
        err_type = last_line.split(":")[0].strip() if ":" in last_line else last_line[:40]
        return {"passed": False, "error_type": err_type, "stderr": err[-1000:]}
    except subprocess.TimeoutExpired:
        return {"passed": False, "error_type": "TimeoutExpired", "stderr": f"Exceeded {timeout_s}s"}
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="bench/tasks.json")
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--formats", nargs="+", default=["F0_EN"])
    ap.add_argument("--task-ids", nargs="*", default=None)
    ap.add_argument("--reasoning-effort", default="none")
    ap.add_argument("--reasoning-budget", type=int, default=0)
    ap.add_argument("--mode", default="direct_code", choices=["direct_code", "bounded_think", "chat"])
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    tasks = json.loads(Path(args.tasks).read_text())
    if args.task_ids:
        wanted = set(args.task_ids)
        tasks = [t for t in tasks if t["id"] in wanted]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Support resuming if out file already has records
    done_keys = set()
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                done_keys.add((rec["format"], rec["task_id"], rec["seed"]))

    summary = {}
    for fmt in args.formats:
        if fmt not in FORMAT_REGISTRY:
            raise ValueError(f"Unknown format: {fmt}. Known: {list(FORMAT_REGISTRY)}")
        renderer = FORMAT_REGISTRY[fmt]
        passed_cnt = 0
        total_cnt = 0
        tot_ptok = 0
        tot_ctok = 0
        tot_time = 0.0

        print(f"\n=== FORMAT: {fmt} (effort={args.reasoning_effort}, budget={args.reasoning_budget}, temp={args.temperature}, seed={args.seed}) ===", flush=True)
        for task in tasks:
            key = (fmt, task["id"], args.seed)
            if key in done_keys:
                continue
            sys_p, usr_p = renderer(task)
            try:
                res = call_server(
                    url=args.url,
                    sys_prompt=sys_p,
                    user_prompt=usr_p,
                    reasoning_effort=args.reasoning_effort,
                    reasoning_budget=args.reasoning_budget,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    seed=args.seed,
                    mode=args.mode,
                )
                code = extract_python_code(res["content"])
                test_res = run_tests(code, task["test_code"])
            except Exception as exc:
                res = {
                    "content": "",
                    "reasoning": "",
                    "finish_reason": "error",
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "elapsed_s": 0.0,
                    "gen_tps": 0.0,
                    "prompt_tps": 0.0,
                }
                code = ""
                test_res = {"passed": False, "error_type": type(exc).__name__, "stderr": str(exc)}

            record = {
                "format": fmt,
                "task_id": task["id"],
                "category": task["category"],
                "reasoning_effort": args.reasoning_effort,
                "temperature": args.temperature,
                "seed": args.seed,
                "passed": test_res["passed"],
                "error_type": test_res["error_type"],
                "stderr": test_res["stderr"],
                "prompt_tokens": res["prompt_tokens"],
                "completion_tokens": res["completion_tokens"],
                "finish_reason": res["finish_reason"],
                "elapsed_s": res["elapsed_s"],
                "gen_tps": res["gen_tps"],
                "prompt_chars": len(sys_p) + len(usr_p),
                "extracted_code": code,
                "raw_content": res["content"],
                "raw_reasoning": res["reasoning"],
            }
            with out_path.open("a") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

            total_cnt += 1
            if test_res["passed"]:
                passed_cnt += 1
            tot_ptok += res["prompt_tokens"]
            tot_ctok += res["completion_tokens"]
            tot_time += res["elapsed_s"]
            mark = "PASS" if test_res["passed"] else f"FAIL({test_res['error_type']})"
            print(
                f"  [{fmt}] {task['id']:12s} {mark:22s} ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} {res['elapsed_s']:5.1f}s ({res['gen_tps']} t/s)",
                flush=True,
            )

        if total_cnt:
            summary[fmt] = {
                "passed": passed_cnt,
                "total": total_cnt,
                "rate": round(100.0 * passed_cnt / total_cnt, 1),
                "avg_ptok": round(tot_ptok / total_cnt, 1),
                "avg_ctok": round(tot_ctok / total_cnt, 1),
                "tot_time_s": round(tot_time, 1),
            }
            print(f"--> {fmt}: {passed_cnt}/{total_cnt} ({summary[fmt]['rate']}%) avg_ptok={summary[fmt]['avg_ptok']} avg_ctok={summary[fmt]['avg_ctok']} time={summary[fmt]['tot_time_s']}s", flush=True)

    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
