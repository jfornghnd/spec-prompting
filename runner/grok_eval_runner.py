"""Resumable Grok CLI trials using the agy benchmark prompts and graders."""
import argparse
import json
import os
import random
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runner import agy_eval_runner as core, agy_poly9_runner as poly

CORE = ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC"]
POLY_FILES = sorted((ROOT / "bench").glob("poly8_*.json"))
TAURI = ROOT / "bench/poly9_tauri.json"
KEY = ("model_tag", "suite", "format", "task_id", "trial")
# The Tauri grader shares a single per-PID Cargo target, including its initial copy.
tauri_lock = threading.Lock()


def cases(mode):
    if mode == "core4":
        for suite, cfg in core.SUITE_CFG.items():
            formats = CORE + ["F5_MINJSON_NATIVE" if suite == "js" else "F29_DIFF_PATCH_TRS"]
            for task in json.loads(cfg["tasks"].read_text()):
                for fmt in formats:
                    yield suite, fmt, task
    else:
        files = [TAURI] if mode == "tauri" else POLY_FILES
        if mode == "poly8" and len(files) != 8:
            raise ValueError("Expected eight bench/poly8_*.json files")
        for task in poly.load_tasks(files):
            for fmt in poly.DEFAULT_POLY6:
                yield "poly_" + task["lang"], fmt, task


def prompt_for(suite, fmt, task):
    if suite in core.SUITE_CFG:
        return core.build_single_turn_prompt(suite, *core.FORMAT_REGISTRY[fmt](task))
    return poly.build_prompt_for_task(task, fmt)


def parse_grok_json(stdout):
    raw = (stdout or "").strip()
    if not raw:
        raise RuntimeError("Empty stdout from grok")
    # grok --output-format json prints a single JSON object (occasionally prefixed by logs)
    obj = None
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        idx = raw.rfind("\n{")
        if idx != -1:
            try:
                obj = json.loads(raw[idx + 1:])
            except json.JSONDecodeError:
                obj = None
        if obj is None:
            for line in reversed(raw.splitlines()):
                line = line.strip()
                if line.startswith("{") and line.endswith("}"):
                    try:
                        obj = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue
    if not isinstance(obj, dict):
        raise RuntimeError(f"Unparseable grok JSON: {raw[-300:]}")
    if obj.get("is_error"):
        raise RuntimeError(str(obj.get("result") or obj.get("text") or obj)[:400])
    text = obj.get("text") or obj.get("result") or ""
    usage = obj.get("usage") or {}
    turns = obj.get("num_turns") or 1
    if not text.strip():
        raise RuntimeError(f"Missing response text: {raw[-300:]}")
    return text, usage, turns, obj


def call_grok(slug, effort, prompt, cwd, timeout=600):
    fd, ppath = tempfile.mkstemp(prefix="grok-prompt-", suffix=".txt", dir=cwd)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(prompt)
        cmd = [
            "grok",
            "--prompt-file", ppath,
            "--verbatim",
            "-m", slug,
            "--reasoning-effort", effort,
            "--output-format", "json",
            "--cwd", cwd,
            "--no-memory",
            "--no-subagents",
            "--disable-web-search",
            "--max-turns", "1",
            "--tools", "",
        ]
        started = time.monotonic()
        with subprocess.Popen(
            cmd,
            cwd=cwd,
            text=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        ) as proc:
            try:
                stdout, stderr = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.communicate()
                raise
        if proc.returncode:
            raise RuntimeError(f"grok exit {proc.returncode}: {stderr[-240:]} {stdout[-350:]}")
        text, usage, turns, meta = parse_grok_json(stdout)
        elapsed = round(time.monotonic() - started, 3)
        return text, usage, turns, meta, elapsed
    finally:
        try:
            os.unlink(ppath)
        except OSError:
            pass


def evaluate(args, job, cwd):
    suite, fmt, task, trial = job
    prompt = prompt_for(suite, fmt, task)
    lang = task.get("lang", "python")
    timeout_hits = 0
    for attempt in range(8):
        try:
            raw, usage, turns, meta, elapsed = call_grok(args.model_slug, args.effort, prompt, cwd)
            if args.defer_grade:
                code = poly.extract_code(raw, lang)
                grade = dict(passed=None, error_type="PENDING_GRADE", stderr="")
            elif suite in core.SUITE_CFG:
                code, grade = core.verify_solution(suite, task, raw)
            else:
                code = poly.extract_code(raw, lang)
                if lang == "tauri":
                    with tauri_lock:
                        grade = poly.verify_task(code, task)
                else:
                    grade = poly.verify_task(code, task)
            if grade["error_type"] in ("EnvError", "WorkerError"):
                raise RuntimeError(grade["stderr"])
            break
        except (OSError, subprocess.SubprocessError, RuntimeError, ValueError) as exc:
            msg = str(exc)
            print(f"[INFRA] {suite} {fmt} {task['id']} trial={trial} attempt={attempt+1}: {msg[:400]}", flush=True)
            if isinstance(exc, subprocess.TimeoutExpired):
                timeout_hits += 1
                if timeout_hits >= 2:
                    print(f"[TIMEOUT-CAP] {suite} {fmt} {task['id']} trial={trial}: giving up after {timeout_hits} timeouts to preserve quota", flush=True)
                    return None
            if attempt == 7:
                return None
            low_msg = msg.lower()
            if "resource-exhausted" in low_msg or "capacity" in low_msg or "rate" in low_msg or "429" in low_msg:
                wait_s = min(90, 12 * (attempt + 1)) + random.uniform(1.0, 6.0)
            else:
                wait_s = min(45, 5 * (attempt + 1)) + random.uniform(0.5, 3.0)
            time.sleep(wait_s)

    inp = int(usage.get("input_tokens") or usage.get("inputTokens") or 0)
    out = int(usage.get("output_tokens") or usage.get("outputTokens") or 0)
    cached = int(usage.get("cache_read_input_tokens") or usage.get("cacheReadTokens") or 0)
    think = int(usage.get("reasoning_tokens") or usage.get("reasoningTokens") or 0)
    api_s = round((meta.get("duration_api_ms") or meta.get("duration_ms") or (elapsed * 1000)) / 1000.0, 3)
    return dict(
        model_tag=args.model_tag,
        model_slug=args.model_slug,
        effort=args.effort,
        suite=suite,
        lang=lang,
        format=fmt,
        task_id=task["id"],
        category=task["category"],
        trial=trial,
        seed=trial,
        graded=not args.defer_grade,
        **grade,
        input_tokens=inp,
        output_tokens=out,
        cached_input_tokens=cached,
        thinking_tokens=think,
        cache_read_tokens=cached,
        total_tokens=inp + out,
        prompt_tokens=inp,
        completion_tokens=out,
        cost_usd=meta.get("total_cost_usd"),
        num_turns=turns,
        elapsed_s=elapsed,
        duration_s=api_s,
        extracted_code=code,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model-slug")
    ap.add_argument("--effort", choices=["low", "medium", "high", "xhigh"])
    ap.add_argument("--model-tag")
    ap.add_argument("--suite-mode", choices=["core4", "tauri", "poly8"], default="core4")
    ap.add_argument("--trials", type=int, default=2)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--shuffle-seed", type=int, default=42)
    ap.add_argument("--defer-grade", action="store_true")
    ap.add_argument("--grade-jsonl", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--smoke", action="store_true", help="One Python and one Rust F0 trial")
    args = ap.parse_args()
    if args.grade_jsonl:
        poly.grade_existing_jsonl(args.grade_jsonl, [TAURI] if args.suite_mode == "tauri" else POLY_FILES)
        return 0
    if not all([args.model_tag, args.model_slug, args.effort, args.out]):
        ap.error("generation requires --model-slug, --effort, --model-tag and --out")
    if min(args.workers, args.trials) < 1:
        ap.error("workers and trials must be positive")
    if args.defer_grade and args.suite_mode == "core4":
        ap.error("deferred grading is for Poly8 or Tauri")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if args.out.exists():
        with args.out.open() as src:
            for line in src:
                if line.strip():
                    row = json.loads(line)
                    if not row.get("infra_error"):
                        done.add(tuple(row[k] for k in KEY))
    jobs = []
    for suite, fmt, task in cases(args.suite_mode):
        if args.smoke and (task["id"] not in ("algo_01", "rs_algo_01") or fmt != CORE[0]):
            continue
        for trial in range(1, 2 if args.smoke else args.trials + 1):
            if (args.model_tag, suite, fmt, task["id"], trial) not in done:
                jobs.append((suite, fmt, task, trial))
    if args.shuffle:
        random.Random(args.shuffle_seed).shuffle(jobs)
    print(f"=== {args.model_tag} {args.suite_mode} pending={len(jobs)} workers={args.workers} ===", flush=True)
    written = 0
    with tempfile.TemporaryDirectory(prefix="grok-eval-") as cwd, \
            ThreadPoolExecutor(args.workers) as pool, args.out.open("a", encoding="utf-8") as dest:
        futures = [pool.submit(evaluate, args, job, cwd) for job in jobs]
        for fut in as_completed(futures):
            row = fut.result()
            if row is None:
                continue
            print(json.dumps(row, ensure_ascii=False), file=dest, flush=True)
            written += 1
            mark = "DEFER" if not row["graded"] else ("PASS" if row["passed"] else row["error_type"])
            print(
                f"[{written}/{len(jobs)}] {args.model_tag} {row['suite']} {row['task_id']} "
                f"{row['format']} t{row['trial']} {mark} in={row['input_tokens']} "
                f"out={row['output_tokens']} think={row['thinking_tokens']} {row['elapsed_s']}s",
                flush=True,
            )
    print(f"=== wrote {written}/{len(jobs)} rows ===", flush=True)
    return 1 if written != len(jobs) else 0


if __name__ == "__main__":
    sys.exit(main())
