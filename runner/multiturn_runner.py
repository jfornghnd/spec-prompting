"""Multi-turn agentic edit-test-repair harness comparing English, TRS CRIT_FAIL, and XML/minJSON <err> feedback."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from formats.renderers import FORMAT_REGISTRY
from runner.eval_runner import extract_python_code, run_tests


def _extract_failing_assert(stderr: str, code_lines: int, test_code: str) -> str:
    """Pull exact failing assert or error line cleanly from stderr + test_code."""
    lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()]
    for ln in lines:
        if ln.startswith("assert "):
            return ln[:260]
    # Try mapping script line number to test_code line
    m = re.search(r"line (\d+)", stderr)
    if m:
        lno = int(m.group(1))
        t_lines = test_code.splitlines()
        # eval_runner prepends code + 3 blank/comment lines
        t_idx = lno - code_lines - 4
        if 0 <= t_idx < len(t_lines):
            return t_lines[t_idx].strip()[:260]
    return (lines[-1] if lines else "UnknownError")[:260]


def call_multiturn_direct(
    url: str,
    sys_prompt: str,
    turns: list[tuple[str, str]],
    next_user_msg: str,
    temperature: float,
    max_tokens: int,
    seed: int,
    timeout: int = 300,
) -> dict:
    """Render multi-turn Inkling 2 Mini conversation via native /completion prefill."""
    parts = [
        f"<|message_system|><|content_text|>{sys_prompt}<|end_message|>",
        "<|message_system|><|content_text|>Thinking effort level: 0<|end_message|>",
    ]
    for usr, asst_code in turns:
        parts.append(f"<|message_user|><|content_text|>{usr}<|end_message|>")
        parts.append(f"<|message_model|><|content_text|>```python\n{asst_code}\n```<|end_message|>")
    parts.append(f"<|message_user|><|content_text|>{next_user_msg}<|end_message|>")
    parts.append("<|message_model|><|content_text|>```python\n")
    prompt = "".join(parts)

    payload = {
        "prompt": prompt,
        "temperature": temperature,
        "top_p": 0.95 if temperature > 0 else 1.0,
        "n_predict": max_tokens,
        "seed": seed,
        "stop": ["\n```", "<|end_message|>", "<|content_model_end_sampling|>"],
        "cache_prompt": True,
    }
    req = urllib.request.Request(
        f"{url.rstrip('/')}/completion",
        data=json.dumps(payload).encode("utf-8"),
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
        "finish_reason": body.get("stop_type", "stop"),
        "prompt_tokens": body.get("tokens_evaluated", timings.get("prompt_n", 0)),
        "completion_tokens": body.get("tokens_predicted", timings.get("predicted_n", 0)),
        "elapsed_s": round(elapsed, 3),
        "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
    }


def build_feedback(protocol: str, task: dict, turn_idx: int, test_res: dict, code: str) -> str:
    err_kind = test_res["error_type"] or "Error"
    stderr = (test_res["stderr"] or "").strip()
    failing = _extract_failing_assert(stderr, len(code.splitlines()), task["test_code"])
    tail = " | ".join(ln.strip() for ln in stderr.splitlines()[-2:])[:280]

    if protocol == "MT_PROSE":
        return (
            f"Attempt {turn_idx - 1} failed automated tests with {err_kind}.\n"
            f"Failing check / error: {failing}\n"
            f"Traceback tail:\n{stderr[-500:]}\n\n"
            f"Please fix the bug carefully without breaking any other requirements. "
            f"Output ONLY the complete corrected Python 3 code for `{task['fn_name']}`."
        )
    if protocol == "MT_TRS_CRIT_FAIL":
        return (
            f"CRIT_FAIL turn={turn_idx}\n"
            f"ERR_KIND {err_kind}\n"
            f"FAIL_RED {failing}\n"
            f"OBS {tail}\n"
            f"PATCH {task['fn_name']} (preserve all valid transitions; fix violating step/edge; emit complete Python3)"
        )
    if protocol == "MT_MINJSON_ERR":
        err_obj = {
            "assert": failing,
            "fn": task["fn_name"],
            "kind": err_kind,
            "obs": tail,
            "turn": turn_idx,
        }
        return f"<err>{json.dumps(err_obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True)}</err>"
    raise ValueError(f"Unknown protocol: {protocol}")


PROTO_BASE_FORMAT = {
    "MT_PROSE": "F0_EN_PROSE",
    "MT_TRS_CRIT_FAIL": "F14_TRS_REWRITE",
    "MT_MINJSON_ERR": "F5_MINJSON_NATIVE",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--protocols", nargs="+", default=["MT_PROSE", "MT_TRS_CRIT_FAIL", "MT_MINJSON_ERR"])
    ap.add_argument("--trs-format", default="F14_TRS_REWRITE")
    ap.add_argument("--task-ids", nargs="*", default=None)
    ap.add_argument("--max-turns", type=int, default=3)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    PROTO_BASE_FORMAT["MT_TRS_CRIT_FAIL"] = args.trs_format
    tasks = json.loads(Path(args.tasks).read_text())
    if args.task_ids:
        want = set(args.task_ids)
        tasks = [t for t in tasks if t["id"] in want]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():
        for ln in out_path.read_text().splitlines():
            if ln.strip():
                rec = json.loads(ln)
                done.add((rec["protocol"], rec["task_id"], rec["seed"]))

    for proto in args.protocols:
        base_fmt = PROTO_BASE_FORMAT[proto]
        renderer = FORMAT_REGISTRY[base_fmt]
        print(f"\n=== MULTI-TURN PROTOCOL: {proto} (base={base_fmt}, max_turns={args.max_turns}) ===", flush=True)
        for task in tasks:
            if (proto, task["id"], args.seed) in done:
                continue
            # Support held-out tasks where english_prose is inline
            if base_fmt == "F0_EN_PROSE" and "english_prose" in task:
                sys_p = (
                    "You are an expert Python 3 programmer. "
                    "Solve the task accurately, satisfying every requirement and edge case. "
                    "Output ONLY valid Python 3 code (no explanations outside code)."
                )
                usr_p = task["english_prose"].strip()
            else:
                sys_p, usr_p = renderer(task)

            history: list[tuple[str, str]] = []
            next_msg = usr_p
            turn_logs = []
            passed_turn = None
            tot_ptok = tot_ctok = 0
            tot_sec = 0.0

            for turn in range(1, args.max_turns + 1):
                res = call_multiturn_direct(
                    url=args.url,
                    sys_prompt=sys_p,
                    turns=history,
                    next_user_msg=next_msg,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    seed=args.seed + turn - 1,
                )
                code = extract_python_code(res["content"])
                tres = run_tests(code, task["test_code"], timeout_s=6)
                tot_ptok += res["prompt_tokens"]
                tot_ctok += res["completion_tokens"]
                tot_sec += res["elapsed_s"]
                turn_logs.append({
                    "turn": turn,
                    "passed": tres["passed"],
                    "error_type": tres["error_type"],
                    "prompt_tokens": res["prompt_tokens"],
                    "completion_tokens": res["completion_tokens"],
                    "elapsed_s": res["elapsed_s"],
                    "finish_reason": res["finish_reason"],
                })
                if tres["passed"]:
                    passed_turn = turn
                    break
                history.append((next_msg, code))
                next_msg = build_feedback(proto, task, turn + 1, tres, code)

            rec = {
                "protocol": proto,
                "base_format": base_fmt,
                "task_id": task["id"],
                "category": task["category"],
                "seed": args.seed,
                "passed": passed_turn is not None,
                "passed_turn": passed_turn,
                "turns_used": len(turn_logs),
                "total_prompt_tokens": tot_ptok,
                "total_completion_tokens": tot_ctok,
                "total_elapsed_s": round(tot_sec, 2),
                "turns": turn_logs,
            }
            with out_path.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            status = f"PASS@T{passed_turn}" if passed_turn else f"FAIL({turn_logs[-1]['error_type']})"
            print(f"  [{proto}] {task['id']:12s} {status:16s} turns={len(turn_logs)} ctok={tot_ctok:4d} {tot_sec:5.1f}s", flush=True)


if __name__ == "__main__":
    main()
