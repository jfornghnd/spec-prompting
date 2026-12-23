"""Parallel, resumable evaluation runner for Antigravity CLI (`agy`) models across Python, Rust, JS, and SQL.

Captures wall-clock time, agy duration_seconds, input/output/thinking/cache/total tokens,
num_turns (tool-free audit), pass/fail, and exact error diagnostics using the identical
language verifiers as the local llama-server runners.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from formats.renderers import FORMAT_REGISTRY
from runner.eval_runner import extract_python_code, run_tests as run_python_tests
from runner.rust_eval_runner import _adapt_sys_for_rust, extract_rust_code, run_rust_tests
from runner.js_eval_runner import _adapt_sys_for_js, extract_js_code, run_js_tests
from runner.sql_eval_runner import _adapt_sys_for_sql, extract_sql_code, run_sql_tests

EMPTY_CWD = Path("/tmp/agy-eval-empty")

SUITE_CFG = {
    "python_core": {
        "tasks": ROOT / "bench/tasks.json",
        "fence": "python",
        "formats": ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS"],
    },
    "rust": {
        "tasks": ROOT / "bench/rust_tasks.json",
        "fence": "rust",
        "formats": ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS"],
    },
    "js": {
        "tasks": ROOT / "bench/js_tasks.json",
        "fence": "javascript",
        "formats": ["F0_EN_PROSE", "F5_MINJSON_NATIVE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS"],
    },
    "sql": {
        "tasks": ROOT / "bench/sql_tasks.json",
        "fence": "sql",
        "formats": ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS"],
    },
}


def adapt_sys(suite: str, sys_prompt: str) -> str:
    if suite == "rust":
        return _adapt_sys_for_rust(sys_prompt)
    if suite == "js":
        return _adapt_sys_for_js(sys_prompt)
    if suite == "sql":
        return _adapt_sys_for_sql(sys_prompt)
    return sys_prompt


def build_single_turn_prompt(suite: str, sys_prompt: str, user_prompt: str) -> str:
    fence = SUITE_CFG[suite]["fence"]
    adapted = adapt_sys(suite, sys_prompt)
    return (
        f"Do NOT call any tools, read files, search the workspace, or run shell commands. "
        f"Answer in a single turn with ONLY one fenced ```{fence} code block containing the complete solution and nothing else.\n\n"
        f"[SPECIFICATION PROTOCOL]\n{adapted}\n\n"
        f"[TASK]\n{user_prompt}"
    )


def verify_solution(suite: str, task: dict, raw_response: str) -> tuple[str, dict]:
    if suite == "python_core":
        code = extract_python_code(raw_response)
        res = run_python_tests(code, task["test_code"], timeout_s=6)
        return code, res
    if suite == "rust":
        code = extract_rust_code(raw_response)
        res = run_rust_tests(code, task["test_code"], timeout_s=15)
        return code, res
    if suite == "js":
        code = extract_js_code(raw_response)
        res = run_js_tests(code, task["test_code"], timeout_s=6)
        return code, res
    if suite == "sql":
        code = extract_sql_code(raw_response)
        res = run_sql_tests(code, task["setup_sql"], task["test_code"], timeout_s=6)
        return code, res
    raise ValueError(f"Unknown suite: {suite}")


def call_agy(model_slug: str, prompt: str, timeout_s: int = 180, retries: int = 3) -> dict:
    EMPTY_CWD.mkdir(parents=True, exist_ok=True)
    last_err = ""
    for attempt in range(retries):
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                [
                    "agy",
                    "--model", model_slug,
                    "--output-format", "json",
                    "--disable-slash-commands",
                    "--print-timeout", f"{timeout_s}s",
                    f"-p={prompt}",
                ],
                cwd=str(EMPTY_CWD),
                capture_output=True,
                text=True,
                timeout=timeout_s + 20,
            )
            elapsed = time.monotonic() - t0
            out = (proc.stdout or "").strip()
            if proc.returncode == 0 and out:
                # Parse last JSON object line in stdout
                data = None
                for line in reversed(out.splitlines()):
                    line = line.strip()
                    if line.startswith("{") and line.endswith("}"):
                        try:
                            data = json.loads(line)
                            break
                        except json.JSONDecodeError:
                            pass
                if data is not None and data.get("status") == "SUCCESS":
                    return {"ok": True, "elapsed_s": elapsed, "data": data}
                last_err = f"Non-success JSON: {out[-400:]}"
            else:
                last_err = f"rc={proc.returncode} stderr={(proc.stderr or '')[-300:]} stdout={out[-200:]}"
        except subprocess.TimeoutExpired:
            elapsed = time.monotonic() - t0
            last_err = f"SubprocessTimeout({timeout_s}s)"
        except Exception as exc:
            elapsed = time.monotonic() - t0
            last_err = f"{type(exc).__name__}: {exc}"
        if attempt + 1 < retries:
            time.sleep(3 * (attempt + 1))
    return {"ok": False, "elapsed_s": round(elapsed, 3), "error": last_err}


def load_done(out_path: Path, model_tag: str) -> set[tuple[str, str, str, int]]:
    done = set()
    if not out_path.exists():
        return done
    for line in out_path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
            if r.get("model_tag") == model_tag and r.get("agy_status") == "SUCCESS":
                done.add((r.get("suite", ""), r["format"], r["task_id"], int(r["seed"])))
        except Exception:
            pass
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-slug", required=True, help="agy --model slug, e.g. gemini-helium-low")
    ap.add_argument("--model-tag", required=True, help="tag stored in JSONL, e.g. Gemini-Helium-Low")
    ap.add_argument("--suites", nargs="+", default=["python_core", "rust", "js", "sql"], choices=list(SUITE_CFG.keys()))
    ap.add_argument("--seeds", nargs="+", type=int, default=[101, 202, 303])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--limit-tasks", type=int, default=0, help="optional cap per suite for smoke testing")
    ap.add_argument("--formats-override", nargs="+", default=None)
    ap.add_argument("--shuffle", action="store_true", help="deterministically shuffle job order to eliminate time/load ordering confounds")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(args.out, args.model_tag)

    jobs = []
    for suite in args.suites:
        cfg = SUITE_CFG[suite]
        tasks = json.loads(cfg["tasks"].read_text())
        if args.limit_tasks > 0:
            tasks = tasks[:args.limit_tasks]
        fmts = args.formats_override or cfg["formats"]
        for seed in args.seeds:
            for fmt in fmts:
                for task in tasks:
                    key = (suite, fmt, task["id"], seed)
                    if key not in done:
                        jobs.append((suite, fmt, task, seed))

    if args.shuffle:
        import random
        random.Random(20261218).shuffle(jobs)

    total = len(jobs)
    print(f"=== AGY EVAL {args.model_tag} ({args.model_slug}) | pending={total} already_done={len(done)} workers={args.workers} ===", flush=True)
    if total == 0:
        print("Nothing to run.")
        return

    write_lock = threading.Lock()
    stats = {"done": 0, "passed": 0, "infra_err": 0, "multi_turn": 0}
    t_start = time.monotonic()

    def run_one(job):
        suite, fmt, task, seed = job
        sys_p, usr_p = FORMAT_REGISTRY[fmt](task)
        full_prompt = build_single_turn_prompt(suite, sys_p, usr_p)
        res = call_agy(args.model_slug, full_prompt, timeout_s=args.timeout)
        if not res["ok"]:
            rec = {
                "model_tag": args.model_tag,
                "model_slug": args.model_slug,
                "suite": suite,
                "format": fmt,
                "task_id": task["id"],
                "category": task.get("category"),
                "temperature": None,
                "sampling_mode": "agy_default",
                "seed": seed,
                "passed": False,
                "error_type": "AgyInfraError",
                "stderr": res["error"][:1000],
                "agy_status": "ERROR",
                "num_turns": 0,
                "elapsed_s": round(res["elapsed_s"], 3),
                "agy_duration_s": 0.0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "thinking_tokens": 0,
                "cache_read_tokens": 0,
                "total_tokens": 0,
                "spec_prompt_chars": len(sys_p) + len(usr_p),
                "gen_tps": 0.0,
                "extracted_code": "",
            }
            return rec

        data = res["data"]
        usage = data.get("usage") or {}
        raw_resp = data.get("response") or ""
        agy_dur = float(data.get("duration_seconds") or 0.0)
        out_tok = int(usage.get("output_tokens") or 0)
        think_tok = int(usage.get("thinking_tokens") or 0)
        in_tok = int(usage.get("input_tokens") or 0)
        cache_tok = int(usage.get("cache_read_tokens") or 0)
        tot_tok = int(usage.get("total_tokens") or (in_tok + out_tok))
        num_turns = int(data.get("num_turns") or 0)

        code, vres = verify_solution(suite, task, raw_resp)
        rec = {
            "model_tag": args.model_tag,
            "model_slug": args.model_slug,
            "suite": suite,
            "format": fmt,
            "task_id": task["id"],
            "category": task.get("category"),
            "temperature": None,
            "sampling_mode": "agy_default",
            "seed": seed,
            "passed": bool(vres["passed"]),
            "error_type": vres["error_type"],
            "stderr": (vres.get("stderr") or "")[:1000],
            "agy_status": data.get("status", "UNKNOWN"),
            "conversation_id": data.get("conversation_id", ""),
            "num_turns": num_turns,
            "elapsed_s": round(res["elapsed_s"], 3),
            "agy_duration_s": round(agy_dur, 3),
            "prompt_tokens": in_tok,
            "completion_tokens": out_tok,
            "thinking_tokens": think_tok,
            "cache_read_tokens": cache_tok,
            "total_tokens": tot_tok,
            "spec_prompt_chars": len(sys_p) + len(usr_p),
            "output_chars": len(raw_resp),
            "gen_tps": round(out_tok / agy_dur, 2) if agy_dur > 0 else 0.0,
            "extracted_code": code,
        }
        return rec

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_one, j) for j in jobs]
        with args.out.open("a") as fh:
            for fut in concurrent.futures.as_completed(futs):
                rec = fut.result()
                with write_lock:
                    fh.write(json.dumps(rec) + "\n")
                    fh.flush()
                    stats["done"] += 1
                    if rec["passed"]:
                        stats["passed"] += 1
                    if rec["agy_status"] != "SUCCESS":
                        stats["infra_err"] += 1
                    if rec["num_turns"] > 1:
                        stats["multi_turn"] += 1
                    tag = "PASS" if rec["passed"] else f"FAIL({rec['error_type']})"
                    pct = 100.0 * stats["passed"] / stats["done"]
                    wall = time.monotonic() - t_start
                    eta = (wall / stats["done"]) * (total - stats["done"])
                    print(
                        f"[{stats['done']:3d}/{total}] {rec['suite']:11s} {rec['format']:24s} "
                        f"{rec['task_id']:14s} s={rec['seed']} {tag:22s} "
                        f"t={rec['agy_duration_s']:5.1f}s out={rec['completion_tokens']:4d} "
                        f"thk={rec['thinking_tokens']:4d} tps={rec['gen_tps']:6.1f} "
                        f"turns={rec['num_turns']} | run_pass={pct:5.1f}% eta={eta/60:4.1f}m",
                        flush=True,
                    )

    wall = time.monotonic() - t_start
    print(
        f"=== DONE {args.model_tag}: {stats['passed']}/{stats['done']} ({100*stats['passed']/max(1,stats['done']):.1f}%) "
        f"infra_err={stats['infra_err']} multi_turn={stats['multi_turn']} wall={wall:.1f}s ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
