"""Parallel, resumable, shuffled single-turn evaluation runner for Antigravity CLI (`agy`) models
across ALL new suites: Tauri v2 (poly9), 8-Language Poly8 (C++20/Go/TS/React/Three/Postgres/Java/Bash),
and Held-Out Python 12.

Supports:
  - Immediate local grading for `tauri` (with local tauri_env), `python`, `cpp`, `bash`
  - Deferred batch grading (`--defer-grade` + `--grade-jsonl` on Box A with full 9-toolchain env)
    for `go`, `typescript`, `react`, `threejs`, `postgres`, `java`!
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import random
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from formats.renderers import FORMAT_REGISTRY
from runner.agy_eval_runner import EMPTY_CWD, call_agy
from runner.eval_runner import extract_python_code, run_tests as run_py_tests
from runner.poly8_eval_runner import LANG_META, adapt_sys_for_lang, extract_code, load_tasks, verify_task

DEFAULT_POLY6 = [
    "F0_EN_PROSE",
    "F14_TRS_REWRITE",
    "F26_TRS_SEMANTIC_ROUTER",
    "F28_LANG_NATIVE_SPEC",
    "F34_PROLOG_HORN_CLAUSES",
    "F36_MATHEMATICAL_PIECEWISE",
]


def build_prompt_for_task(task: dict, fmt: str) -> str:
    lang = task.get("lang", "python")
    _name, fence, _extra = LANG_META.get(lang, ("Python 3", "python", ""))
    sys_p, usr_p = FORMAT_REGISTRY[fmt](task)
    if lang != "python":
        sys_p = adapt_sys_for_lang(sys_p, lang)
    return (
        f"Do NOT call any tools, read files, search the workspace, or run shell commands. "
        f"Answer in a single turn with ONLY one fenced ```{fence} code block containing the complete solution and nothing else.\n\n"
        f"[SPECIFICATION PROTOCOL]\n{sys_p}\n\n"
        f"[TASK]\n{usr_p}"
    )


def grade_existing_jsonl(jsonl_path: Path, task_files: list[str]) -> None:
    tasks_by_id = {t["id"]: t for t in load_tasks(task_files)}
    rows = [json.loads(ln) for ln in jsonl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    graded = []
    passed = 0
    for i, r in enumerate(rows, 1):
        t = tasks_by_id[r["task_id"]]
        lang = t.get("lang", "python")
        code = r.get("extracted_code") or ""
        if lang == "python":
            tres = run_py_tests(code, t["test_code"], timeout_s=6)
        else:
            tres = verify_task(code, t)
        r["passed"] = tres["passed"]
        r["error_type"] = tres["error_type"]
        r["stderr"] = tres["stderr"]
        r["graded"] = True
        passed += int(tres["passed"])
        graded.append(r)
        if i % 50 == 0 or i == len(rows):
            print(f"  [GRADE {jsonl_path.name}] {i}/{len(rows)} passed={passed} ({100*passed/i:.1f}%)", flush=True)
    tmp = jsonl_path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in graded:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(jsonl_path)
    print(f"DONE GRADING {jsonl_path}: {passed}/{len(rows)} ({100*passed/max(len(rows),1):.1f}%)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grade-jsonl", default="", help="Batch-grade an existing JSONL using local toolchains")
    ap.add_argument("--tasks", nargs="+", required=True)
    ap.add_argument("--model-slug", default="gemini-helium-low")
    ap.add_argument("--model-tag", default="Helium-Low")
    ap.add_argument("--formats", nargs="+", default=DEFAULT_POLY6)
    ap.add_argument("--trials", type=int, default=2)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--shuffle-seed", type=int, default=42)
    ap.add_argument("--defer-grade", action="store_true", help="Skip execution grading locally (grade later on Box A)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    if args.grade_jsonl:
        grade_existing_jsonl(Path(args.grade_jsonl), args.tasks)
        return

    EMPTY_CWD.mkdir(parents=True, exist_ok=True)
    tasks = load_tasks(args.tasks)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    done = set()
    if out_path.exists():
        for ln in out_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if not r.get("infra_error"):
                done.add((r["model_tag"], r["format"], r["task_id"], r["trial"]))

    jobs = []
    for trial in range(1, args.trials + 1):
        for fmt in args.formats:
            for t in tasks:
                key = (args.model_tag, fmt, t["id"], trial)
                if key not in done:
                    jobs.append((trial, fmt, t))

    if args.shuffle:
        rng = random.Random(args.shuffle_seed)
        rng.shuffle(jobs)

    print(f"=== AGY POLY9 {args.model_tag} ({args.model_slug}): {len(jobs)} remaining jobs (done={len(done)}, workers={args.workers}, defer_grade={args.defer_grade}) ===", flush=True)
    if not jobs:
        return

    lock = threading.Lock()
    completed = 0
    passed_cnt = 0

    def run_one(job):
        trial, fmt, t = job
        lang = t.get("lang", "python")
        prompt = build_prompt_for_task(t, fmt)
        res = call_agy(args.model_slug, prompt, timeout_s=240, retries=3)
        if not res.get("ok"):
            return None, (trial, fmt, t["id"], res.get("error", "unknown"))
        data = res["data"]
        usage = data.get("usage") or {}
        raw = data.get("response") or ""
        code = extract_python_code(raw) if lang == "python" else extract_code(raw, lang)
        if args.defer_grade:
            tres = {"passed": None, "error_type": "PENDING_GRADE", "stderr": ""}
            graded = False
        else:
            tres = run_py_tests(code, t["test_code"], timeout_s=6) if lang == "python" else verify_task(code, t)
            graded = True
        in_tok = int(usage.get("input_tokens") or 0)
        out_tok = int(usage.get("output_tokens") or 0)
        think_tok = int(usage.get("thinking_tokens") or 0)
        tot_tok = int(usage.get("total_tokens") or (in_tok + out_tok))
        rec = {
            "model_tag": args.model_tag,
            "model_slug": args.model_slug,
            "suite": f"poly_{lang}",
            "lang": lang,
            "format": fmt,
            "task_id": t["id"],
            "category": t["category"],
            "trial": trial,
            "seed": trial,
            "passed": tres["passed"],
            "error_type": tres["error_type"],
            "stderr": tres["stderr"],
            "graded": graded,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "thinking_tokens": think_tok,
            "cache_read_tokens": int(usage.get("cache_read_tokens") or 0),
            "total_tokens": tot_tok,
            "num_turns": int(data.get("num_turns") or 0),
            "elapsed_s": round(float(res.get("elapsed_s") or 0.0), 3),
            "duration_s": round(float(data.get("duration_seconds") or 0.0), 3),
            "extracted_code": code,
        }
        return rec, None

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, j) for j in jobs]
        for fut in concurrent.futures.as_completed(futs):
            rec, err = fut.result()
            with lock:
                if err:
                    print(f"  [INFRA_ERR] {err}", flush=True)
                    continue
                with out_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                completed += 1
                if rec["passed"]:
                    passed_cnt += 1
                mark = "DEFER" if not rec["graded"] else ("PASS" if rec["passed"] else f"FAIL({rec['error_type']})")
                print(
                    f"  [{completed:4d}/{len(jobs)}] {rec['model_tag']} {rec['format']:24s} {rec['task_id']:18s} t{rec['trial']} "
                    f"{mark:18s} turns={rec['num_turns']} think={rec['thinking_tokens']:4d} out={rec['output_tokens']:4d} {rec['elapsed_s']:5.1f}s",
                    flush=True,
                )

    print(f"=== FINISHED {args.model_tag}: completed={completed}/{len(jobs)} passed={passed_cnt} ===", flush=True)


if __name__ == "__main__":
    main()
