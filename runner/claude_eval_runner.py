"""Resumable Claude Code CLI trials using the exact v1 benchmark prompts and graders.

Strips Claude Code scaffolding (--tools "" --disable-slash-commands --strict-mcp-config
--setting-sources "" --system-prompt ...) for 16x lower token overhead and pure coding parity
with Google (agy), OpenAI (codex), and xAI (grok).
"""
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
MINIMAL_SYS = (
    "You are an expert software engineer. Follow the specification in the user message "
    "exactly and return only the requested code with no surrounding commentary."
)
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


def parse_claude_json(stdout):
    raw = (stdout or "").strip()
    if not raw:
        raise RuntimeError("Empty stdout from claude")
    obj = None
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        for line in reversed(raw.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    obj = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue
    if not isinstance(obj, dict):
        raise RuntimeError(f"Unparseable claude JSON: {raw[-300:]}")
    if obj.get("is_error") or obj.get("subtype") != "success":
        raise RuntimeError(str(obj.get("result") or obj)[:400])
    text = obj.get("result") or ""
    usage = obj.get("usage") or {}
    turns = obj.get("num_turns") or 1
    if not text.strip():
        raise RuntimeError(f"Missing response text: {raw[-300:]}")
    return text, usage, turns, obj


def call_claude(slug, effort, prompt, cwd, timeout=360):
    cmd = [
        "claude", "-p",
        "--model", slug,
        "--effort", effort,
        "--output-format", "json",
        "--no-session-persistence",
        "--tools", "",
        "--disable-slash-commands",
        "--strict-mcp-config",
        "--mcp-config", '{"mcpServers":{}}',
        "--setting-sources", "",
        "--max-turns", "1",
        "--system-prompt", MINIMAL_SYS,
    ]
    started = time.monotonic()
    with subprocess.Popen(
        cmd,
        cwd=cwd,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    ) as proc:
        try:
            stdout, stderr = proc.communicate(prompt, timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.communicate()
            raise
    if proc.returncode:
        raise RuntimeError(f"claude exit {proc.returncode}: {stderr[-250:]} {stdout[-350:]}")
    text, usage, turns, meta = parse_claude_json(stdout)
    elapsed = round(time.monotonic() - started, 3)
    return text, usage, turns, meta, elapsed


def evaluate(args, job, cwd):
    suite, fmt, task, trial = job
    prompt = prompt_for(suite, fmt, task)
    lang = task.get("lang", "python")
    timeout_hits = 0
    for attempt in range(8):
        try:
            raw, usage, turns, meta, elapsed = call_claude(args.model_slug, args.effort, prompt, cwd)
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
            low_msg = msg.lower()
            if "credit" in low_msg or "usage limit" in low_msg or "hit your limit" in low_msg:
                print(f"[QUOTA-STOP] {args.model_tag}: detected quota/usage limit: {msg[:300]}", flush=True)
                return None
            if isinstance(exc, subprocess.TimeoutExpired):
                timeout_hits += 1
                if timeout_hits >= 2:
                    return None
            if attempt == 7:
                return None
            if "overloaded" in low_msg or "rate" in low_msg or "429" in low_msg or "529" in low_msg:
                wait_s = min(90, 12 * (attempt + 1)) + random.uniform(1.0, 6.0)
            else:
                wait_s = min(45, 5 * (attempt + 1)) + random.uniform(0.5, 3.0)
            time.sleep(wait_s)

    inp_direct = int(usage.get("input_tokens") or 0)
    cache_create = int(usage.get("cache_creation_input_tokens") or 0)
    cache_read = int(usage.get("cache_read_input_tokens") or 0)
    inp_total = inp_direct + cache_create + cache_read
    out = int(usage.get("output_tokens") or 0)
    out_det = usage.get("output_tokens_details") or {}
    m_usage = next(iter((meta.get("modelUsage") or {}).values()), {})
    think = int(out_det.get("thinking_tokens") or m_usage.get("thinkingTokens") or 0)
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
        input_tokens=inp_total,
        output_tokens=out,
        cached_input_tokens=cache_read,
        cache_creation_tokens=cache_create,
        thinking_tokens=think,
        cache_read_tokens=cache_read,
        total_tokens=inp_total + out,
        prompt_tokens=inp_total,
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
    ap.add_argument("--effort", choices=["low", "medium", "high", "max"])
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
    with tempfile.TemporaryDirectory(prefix="claude-eval-") as cwd, \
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
