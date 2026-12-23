"""V2 Immutable Billing-Ledger Runner & Harness Gate Verifier.

Supports:
  - Backend 'sglang': OpenAI-compatible endpoint (e.g. local-sglang muse-glimmer-1.5-30b)
  - Backend 'agy'   : `agy --model <slug> --output-format json` (Neon-Low, Helium-Low)
  - Backend 'codex' : `codex exec --ephemeral --json` (GPT-6.2-Sol-Medium, GPT-6.1-Terra-Low)

Key Accounting & Integrity Invariants (from V2 Preregistration):
  1. Immutable append-only attempt ledger: EVERY API attempt (lead compile, worker exec,
     D0_RETRY turn 2, infra retry) is appended with its own attempt_id and exact token usage.
  2. Candidate code timeouts / test failures are NEVER retried or erased.
  3. Exact same code extractor across all arms; extraction failures logged separately.
  4. Track 2 handoffs are compiled ONCE per (lead_tag, task_id, arm), frozen, and audited
     for anti-solution-paste leaks (code block > sig+3 lines or executable passing span).
  5. Track 2 D0_RETRY uses ONLY visible test output / self-review — never hidden tests.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import json
import os
import random
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

V2_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(V2_ROOT))
import fact_renderer as fr

SGLANG_URL = "http://127.0.0.1:8080/v1/chat/completions"

MODELS: Dict[str, Dict[str, Any]] = {
    "Muse-Glimmer-1.5-30B-Low": {
        "backend": "sglang",
        "slug": "muse-glimmer-1.5-30b",
        "effort": "low",
        "url": SGLANG_URL,
    },
    "Neon-Low": {
        "backend": "agy",
        "slug": "gemini-4-neon-low",
        "effort": "low",
    },
    "Helium-Low": {
        "backend": "agy",
        "slug": "gemini-helium-low",
        "effort": "low",
    },
    "GPT-6.2-Sol-Medium": {
        "backend": "codex",
        "slug": "gpt-6.2-sol",
        "effort": "medium",
    },
    "GPT-6.1-Terra-Low": {
        "backend": "codex",
        "slug": "gpt-6.1-terra",
        "effort": "low",
    },
}

LEAD_SYSTEM_PROMPT = (
    "You are a senior software architect compiling a concise, lossless specification handoff "
    "for a coding sub-agent. You will receive a user issue/request and the relevant repository files. "
    "Do NOT write the implementation! Forbidden: fenced code blocks longer than the public signature "
    "plus 3 lines, full function bodies, or step-by-step pseudocode solutions. "
    "Output ONLY the requested specification text."
)

TRACK2_WORKER_SYSTEM_PROMPT = (
    "You are a precise software engineer working on a Python 3 repository (stdlib only). "
    "Output ONLY the complete updated contents of the target file inside a single fenced "
    "```python code block with no commentary."
)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def extract_python_code(raw: str) -> Tuple[str, bool]:
    """Unified Python code extractor. Returns (code, extracted_ok)."""
    if not raw or not raw.strip():
        return "", False
    text = raw.strip()
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        code = max(blocks, key=len).strip()
        return code, bool(code)
    # Fallback: if entire response parses as valid Python without markdown prose
    try:
        ast.parse(text)
        return text, True
    except SyntaxError:
        return "", False


def static_hygiene(code: str) -> Dict[str, Any]:
    """Deterministic AST hygiene & complexity check (stdlib only)."""
    if not code.strip():
        return {"static_clean": False, "sloc": 0, "cyclomatic": 0, "bare_except": 0}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return {"static_clean": False, "sloc": 0, "cyclomatic": 0, "bare_except": 0}
    sloc = sum(1 for ln in code.splitlines() if ln.strip() and not ln.strip().startswith("#"))
    bare_except = sum(1 for n in ast.walk(tree) if isinstance(n, ast.ExceptHandler) and n.type is None)
    branch_nodes = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.With, ast.IfExp, ast.comprehension)
    cyc = 1 + sum(1 for n in ast.walk(tree) if isinstance(n, branch_nodes))
    cyc += sum(len(n.values) - 1 for n in ast.walk(tree) if isinstance(n, ast.BoolOp))
    return {
        "static_clean": bare_except == 0,
        "sloc": sloc,
        "cyclomatic": cyc,
        "bare_except": bare_except,
    }


def grade_track1_python(code: str, test_code: str, timeout_s: int = 8) -> Dict[str, Any]:
    if not code.strip():
        return {"passed": False, "failure_class": "ExtractionFail", "stderr": "No Python code extracted"}
    with tempfile.TemporaryDirectory(prefix="v2_t1_") as td:
        p = Path(td) / "run_test.py"
        p.write_text(code + "\n\n" + test_code + "\n", encoding="utf-8")
        try:
            r = subprocess.run(
                [sys.executable, "-B", str(p)],
                cwd=td,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "failure_class": "TimeoutExpired", "stderr": f"Timed out after {timeout_s}s"}
    if r.returncode == 0 and "ALL_OK" in r.stdout:
        return {"passed": True, "failure_class": None, "stderr": ""}
    err = (r.stderr or r.stdout or "").strip()[-800:]
    if "SyntaxError" in err or "IndentationError" in err:
        fcls = "SyntaxError"
    elif "AssertionError" in err:
        fcls = "TestFail"
    else:
        fcls = "RuntimeError"
    return {"passed": False, "failure_class": fcls, "stderr": err}


def grade_track2_repo(
    task: Dict[str, Any],
    candidate_code: str,
    run_hidden: bool = True,
    timeout_s: int = 10,
) -> Dict[str, Any]:
    """Grade candidate target file in a completely isolated fresh temp workspace."""
    if not candidate_code.strip():
        return {
            "visible_passed": False,
            "passed": False,
            "failure_class": "ExtractionFail",
            "visible_stderr": "No Python code extracted",
            "stderr": "No Python code extracted",
        }
    target = task["target_files"][0]
    with tempfile.TemporaryDirectory(prefix="v2_t2_") as td:
        root = Path(td)
        for rel, content in task["repo_files"].items():
            fp = root / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
        # Overwrite ONLY the allowed target file
        tpath = root / target
        tpath.parent.mkdir(parents=True, exist_ok=True)
        tpath.write_text(candidate_code + "\n", encoding="utf-8")

        # 1. Compile check
        comp = subprocess.run(
            [sys.executable, "-B", "-m", "py_compile", str(tpath)],
            cwd=td,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5,
        )
        if comp.returncode != 0:
            err = (comp.stderr or comp.stdout).strip()[-800:]
            return {
                "visible_passed": False,
                "passed": False,
                "failure_class": "SyntaxError",
                "visible_stderr": err,
                "stderr": err,
            }

        # 2. Visible smoke test
        vis_ok = True
        vis_err = ""
        if "test_visible.py" in task["repo_files"]:
            try:
                rv = subprocess.run(
                    [sys.executable, "-B", "test_visible.py"],
                    cwd=td,
                    capture_output=True,
                    text=True,
                    errors="replace",
                    timeout=timeout_s,
                )
                vis_ok = rv.returncode == 0 and "VISIBLE_OK" in rv.stdout
                if not vis_ok:
                    vis_err = (rv.stderr or rv.stdout).strip()[-800:]
            except subprocess.TimeoutExpired:
                vis_ok = False
                vis_err = f"Visible test timed out after {timeout_s}s"

        if not run_hidden:
            return {
                "visible_passed": vis_ok,
                "passed": None,
                "failure_class": None if vis_ok else "VisibleFail",
                "visible_stderr": vis_err,
                "stderr": vis_err,
            }

        # 3. Hidden test (written ONLY after visible check; separate file)
        hpath = root / "_hidden_eval_harness.py"
        hpath.write_text(task["hidden_test_code"] + "\n", encoding="utf-8")
        try:
            rh = subprocess.run(
                [sys.executable, "-B", str(hpath)],
                cwd=td,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout_s,
            )
            hid_ok = rh.returncode == 0 and "HIDDEN_OK" in rh.stdout
            hid_err = "" if hid_ok else (rh.stderr or rh.stdout).strip()[-800:]
        except subprocess.TimeoutExpired:
            hid_ok = False
            hid_err = f"Hidden test timed out after {timeout_s}s"
            return {
                "visible_passed": vis_ok,
                "passed": False,
                "failure_class": "TimeoutExpired",
                "visible_stderr": vis_err,
                "stderr": hid_err,
            }

    passed = bool(vis_ok and hid_ok)
    if passed:
        fcls = None
    elif not vis_ok:
        fcls = "VisibleRegression"
    elif "AssertionError" in hid_err:
        fcls = "TestFail"
    else:
        fcls = "RuntimeError"
    return {
        "visible_passed": vis_ok,
        "passed": passed,
        "failure_class": fcls,
        "visible_stderr": vis_err,
        "stderr": hid_err or vis_err,
    }


def audit_handoff_leak(handoff_text: str, task: Dict[str, Any]) -> Dict[str, Any]:
    """Anti-solution-paste & hidden-literal audit on Track 2 compiled specs."""
    sig_lines = max(1, len(task["schema_fact_table"]["signature"].strip().splitlines()))
    max_allowed_block_lines = sig_lines + 3
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", handoff_text or "", flags=re.DOTALL | re.IGNORECASE)
    code_block_leak = False
    executable_solution_leak = False
    for blk in blocks:
        nonempty = [ln for ln in blk.splitlines() if ln.strip()]
        if len(nonempty) > max_allowed_block_lines:
            code_block_leak = True
            # Check if the pasted block itself passes hidden tests!
            g = grade_track2_repo(task, blk, run_hidden=True, timeout_s=6)
            if g["passed"]:
                executable_solution_leak = True
    return {
        "code_block_leak": code_block_leak,
        "executable_solution_leak": executable_solution_leak,
        "solution_leak": bool(code_block_leak or executable_solution_leak),
        "num_code_blocks": len(blocks),
    }


# ---------------------------------------------------------------------------
# Backends (SGLang, AGY, Codex) — single-attempt primitives (caller logs ALL attempts)
# ---------------------------------------------------------------------------
def _call_sglang_once(cfg: Dict[str, Any], sys_p: str, usr_p: str, timeout_s: int = 240) -> Dict[str, Any]:
    payload = {
        "model": cfg["slug"],
        "messages": [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": usr_p},
        ],
        "temperature": 0.0,
        "max_tokens": 8192,
        "reasoning_effort": cfg["effort"],
    }
    req = urllib.request.Request(
        cfg["url"],
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    wall_s = round(time.monotonic() - t0, 3)
    msg = data["choices"][0]["message"]
    text = msg.get("content") or ""
    usage = data.get("usage") or {}
    cdet = usage.get("completion_tokens_details") or {}
    think = int(usage.get("reasoning_tokens") or cdet.get("reasoning_tokens") or 0)
    inp = int(usage.get("prompt_tokens") or 0)
    out = int(usage.get("completion_tokens") or 0)
    return {
        "ok": True,
        "text": text,
        "prompt_tokens": inp,
        "cached_input_tokens": 0,
        "output_tokens": out,
        "reasoning_tokens": think,
        "total_tokens": int(usage.get("total_tokens") or (inp + out)),
        "wall_s": wall_s,
        "api_s": wall_s,
        "num_turns": 1,
    }


def _call_agy_once(cfg: Dict[str, Any], sys_p: str, usr_p: str, timeout_s: int = 240) -> Dict[str, Any]:
    combined = (
        f"[SYSTEM INSTRUCTIONS]\n{sys_p}\n\n"
        f"[IMPORTANT: Single-turn response only. Do NOT call any tools or inspect files.]\n\n"
        f"{usr_p}"
    )
    with tempfile.TemporaryDirectory(prefix="v2_agy_") as cwd:
        t0 = time.monotonic()
        proc = subprocess.run(
            [
                "agy",
                "--model", cfg["slug"],
                "--output-format", "json",
                "--disable-slash-commands",
                "--print-timeout", f"{timeout_s}s",
                f"-p={combined}",
            ],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout_s + 20,
        )
        wall_s = round(time.monotonic() - t0, 3)
    out_raw = (proc.stdout or "").strip()
    data = None
    for line in reversed(out_raw.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                data = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    if proc.returncode != 0 or data is None or data.get("status") != "SUCCESS":
        raise RuntimeError(f"agy rc={proc.returncode}: {(proc.stderr or '')[-250:]} {out_raw[-250:]}")
    usage = data.get("usage") or {}
    inp = int(usage.get("input_tokens") or 0)
    out = int(usage.get("output_tokens") or 0)
    think = int(usage.get("thinking_tokens") or 0)
    cached = int(usage.get("cache_read_tokens") or 0)
    return {
        "ok": True,
        "text": data.get("response") or "",
        "prompt_tokens": inp,
        "cached_input_tokens": cached,
        "output_tokens": out,
        "reasoning_tokens": think,
        "total_tokens": int(usage.get("total_tokens") or (inp + out)),
        "wall_s": wall_s,
        "api_s": round(float(data.get("duration_seconds") or wall_s), 3),
        "num_turns": int(data.get("num_turns") or 1),
    }


def _call_codex_once(cfg: Dict[str, Any], sys_p: str, usr_p: str, timeout_s: int = 240) -> Dict[str, Any]:
    combined = (
        f"[SYSTEM INSTRUCTIONS]\n{sys_p}\n\n"
        f"[IMPORTANT: Single-turn response only. Do NOT run commands or edit files.]\n\n"
        f"{usr_p}"
    )
    with tempfile.TemporaryDirectory(prefix="v2_codex_") as cwd:
        cmd = [
            "codex", "exec", "--ephemeral", "--json", "--skip-git-repo-check",
            "-s", "read-only", "-c", 'approval_policy="never"',
            "-m", cfg["slug"], "-c", f"model_reasoning_effort={cfg['effort']}", "-",
        ]
        t0 = time.monotonic()
        with subprocess.Popen(
            cmd, cwd=cwd, text=True, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        ) as proc:
            try:
                stdout, stderr = proc.communicate(combined, timeout=timeout_s)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.communicate()
                raise
        wall_s = round(time.monotonic() - t0, 3)
    if proc.returncode != 0:
        raise RuntimeError(f"codex rc={proc.returncode}: {stderr[-250:]} {stdout[-250:]}")

    text = ""
    turn_usages: List[Dict[str, Any]] = []
    err_msg = ""
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = ev.get("type")
        item = ev.get("item") or {}
        if kind == "item.completed" and item.get("type") == "agent_message":
            text = item.get("text") or ""
        elif kind == "turn.completed" and ev.get("usage"):
            turn_usages.append(ev["usage"])
        elif kind in ("error", "turn.failed"):
            err_msg = str(ev.get("message") or ev.get("error"))
            if kind == "turn.failed":
                raise RuntimeError(err_msg[:350])
    if not text.strip() or not turn_usages:
        raise RuntimeError(err_msg[:350] or "Missing codex message or usage")
    # Sum incremental turn usages (logged raw in turns_usage_count for auditability)
    inp = sum(int(u.get("input_tokens") or 0) for u in turn_usages)
    out = sum(int(u.get("output_tokens") or 0) for u in turn_usages)
    cached = sum(int(u.get("cached_input_tokens") or 0) for u in turn_usages)
    think = sum(int(u.get("reasoning_output_tokens") or 0) for u in turn_usages)
    return {
        "ok": True,
        "text": text,
        "prompt_tokens": inp,
        "cached_input_tokens": cached,
        "output_tokens": out,
        "reasoning_tokens": think,
        "total_tokens": inp + out,
        "wall_s": wall_s,
        "api_s": wall_s,
        "num_turns": len(turn_usages),
    }


def invoke_with_ledger(
    ledger_fh,
    ledger_lock: threading.Lock,
    model_tag: str,
    sys_p: str,
    usr_p: str,
    base_meta: Dict[str, Any],
    max_infra_attempts: int = 4,
    timeout_s: int = 240,
) -> Tuple[Optional[Dict[str, Any]], str]:
    """Call model with immutable per-attempt ledger logging. Retries ONLY infra errors."""
    cfg = MODELS[model_tag]
    caller = {"sglang": _call_sglang_once, "agy": _call_agy_once, "codex": _call_codex_once}[cfg["backend"]]
    phash = fr.prompt_hash(sys_p, usr_p)
    last_attempt_id = ""
    for attempt in range(1, max_infra_attempts + 1):
        attempt_id = uuid.uuid4().hex[:12]
        last_attempt_id = attempt_id
        t0 = time.monotonic()
        try:
            res = caller(cfg, sys_p, usr_p, timeout_s=timeout_s)
            return res, attempt_id
        except Exception as exc:
            wall_s = round(time.monotonic() - t0, 3)
            rec = {
                **base_meta,
                "attempt_id": attempt_id,
                "attempt_num": attempt,
                "is_final": attempt == max_infra_attempts,
                "model_tag": model_tag,
                "model_slug": cfg["slug"],
                "backend": cfg["backend"],
                "effort": cfg["effort"],
                "prompt_hash": phash,
                "timestamp_utc": now_utc(),
                "wall_s": wall_s,
                "api_s": 0.0,
                "prompt_tokens": 0,
                "cached_input_tokens": 0,
                "output_tokens": 0,
                "reasoning_tokens": 0,
                "total_tokens": 0,
                "num_turns": 0,
                "extracted_ok": False,
                "passed": False,
                "failure_class": "InfraError",
                "stderr": str(exc)[:600],
            }
            with ledger_lock:
                ledger_fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                ledger_fh.flush()
            if attempt < max_infra_attempts:
                time.sleep(min(40, 6 * attempt) + random.uniform(0.5, 3.0))
    return None, last_attempt_id


# ---------------------------------------------------------------------------
# Track 2 Prompt Builders
# ---------------------------------------------------------------------------
def format_gold_files(task: Dict[str, Any]) -> str:
    blocks = []
    for rel in task["gold_files"]:
        blocks.append(f"### FILE: {rel}\n```python\n{task['repo_files'][rel].strip()}\n```")
    return "\n\n".join(blocks)


def build_track2_lead_prompt(task: Dict[str, Any], arm: str) -> str:
    target = task["target_files"][0]
    gold = format_gold_files(task)
    base = (
        f"Repository target file to modify: `{target}`\n\n"
        f"User Request ({task['prompt_genre']}):\n{task['raw_prompt'].strip()}\n\n"
        f"Repository Context Files (identical files visible to the worker):\n{gold}\n\n"
    )
    if arm == "D1":
        return base + (
            "Write a clean, well-structured Markdown specification (`## Goal`, `## Requirements`, "
            "`## Edge Cases`, `## Constraints`) for a coding sub-agent updating `" + target + "`. "
            "Be lossless and concrete, referencing only evidence from the request and visible repo files. "
            "Do NOT write implementation code or pseudocode."
        )
    if arm == "D2":
        return base + (
            "Compile an ordered plain-English contract (`Signature`, `Ordered Rules` numbered 1..N "
            "in first-match priority order using 'If <condition>, then <action>', `Invariants`, "
            "`Prohibitions (MUST NOT)`) for a coding sub-agent updating `" + target + "`. "
            "Be lossless and concrete, referencing only evidence from the request and visible repo files. "
            "Do NOT write implementation code or pseudocode."
        )
    if arm == "D3":
        return base + (
            "Compile a 100% pure-ASCII piecewise specification (`[SIG]`, `[PIECEWISE_RULES]` numbered "
            "1..N using `CASE <condition> => <action>`, `[INV]`, `[FORBID]` using `NOT(...)`) for a "
            "coding sub-agent updating `" + target + "`. Use pure ASCII operators (`<=`, `>=`, `!=`, "
            "`==`, `AND`, `OR`, `NOT`) — NO Unicode math glyphs. Reference only evidence from the "
            "request and visible repo files. Do NOT write implementation code or pseudocode."
        )
    raise ValueError(f"Unknown lead arm: {arm}")


def build_track2_worker_prompt(task: Dict[str, Any], arm: str, handoff_text: str = "") -> str:
    target = task["target_files"][0]
    gold = format_gold_files(task)
    base = (
        f"Target file to output in full: `{target}`\n\n"
        f"Original User Request:\n{task['raw_prompt'].strip()}\n\n"
        f"Repository Files:\n{gold}\n\n"
    )
    if arm in ("D0", "LEAD_DIRECT"):
        return base + f"Implement the requested change in `{target}` and return the complete updated `{target}` inside a single ```python code block."
    if arm == "SCHEMA_E5":
        return base + f"Compiled Specification:\n{fr.render_schema_e5_track2(task)}\n\nImplement the requested change in `{target}` following the specification above and return the complete updated `{target}` inside a single ```python code block."
    if arm in ("D1", "D2", "D3"):
        return base + f"Lead Architect Handoff Specification:\n{handoff_text.strip()}\n\nImplement the requested change in `{target}` following the handoff specification above and return the complete updated `{target}` inside a single ```python code block."
    raise ValueError(f"Unknown worker arm: {arm}")


def build_track2_retry_prompt(task: Dict[str, Any], prev_code: str, vis_ok: bool, vis_err: str) -> str:
    target = task["target_files"][0]
    gold = format_gold_files(task)
    if not vis_ok:
        feedback = (
            f"Your previous attempt for `{target}` FAILED the visible checks with this error:\n"
            f"```\n{vis_err}\n```\n"
            f"Fix the issue carefully and output the complete corrected `{target}` inside a single ```python code block."
        )
    else:
        feedback = (
            f"Your previous attempt for `{target}` passed the visible smoke checks, but you have one final "
            f"self-review turn before submission. Carefully audit your code against the original request and "
            f"all repository invariants/edge cases, fix any subtle bugs or missing cases, and output the "
            f"complete final `{target}` inside a single ```python code block."
        )
    return (
        f"Target file: `{target}`\n\n"
        f"Original User Request:\n{task['raw_prompt'].strip()}\n\n"
        f"Repository Files:\n{gold}\n\n"
        f"Your Previous `{target}`:\n```python\n{prev_code.strip()}\n```\n\n"
        f"{feedback}"
    )


# ---------------------------------------------------------------------------
# Gate A Verification (Must Pass 100% Before Any Model Call)
# ---------------------------------------------------------------------------
def load_track1_tasks() -> List[Dict[str, Any]]:
    tasks = []
    for name in ("track1_part1.json", "track1_part2.json"):
        p = V2_ROOT / "tasks" / name
        if p.exists():
            tasks.extend(json.loads(p.read_text(encoding="utf-8")))
    return tasks


def load_track2_tasks() -> List[Dict[str, Any]]:
    p = V2_ROOT / "tasks" / "track2_pilot.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def verify_gate_a() -> int:
    t1 = load_track1_tasks()
    t2 = load_track2_tasks()
    print(f"=== GATE A INSTRUMENT VERIFICATION: Track1={len(t1)} tasks, Track2={len(t2)} tasks ===")
    failures = 0

    # 1. Track 1 parity + negative controls + 3x ref PASS + broken FAIL
    if t1:
        ok_nc, nc_lines = fr.run_validator_negative_controls(t1[0])
        for ln in nc_lines:
            print(f"  [NEG-CTRL] {ln}")
        if not ok_nc:
            failures += 1

    for t in t1:
        errs = fr.validate_track1_task(t)
        if re.search(r"(?m)^\s*(?:[-*]|\d+[.)]) ", t.get("narrative_p", "")):
            errs.append(f"{t['id']}: narrative_p contains bullet/numbered list")
        if errs:
            print(f"  [T1 PARITY FAIL] {t['id']}: {errs}")
            failures += 1
        # 3x reference PASS
        for rep in range(3):
            g = grade_track1_python(t["reference_solution"], t["test_code"])
            if not g["passed"]:
                print(f"  [T1 REF FAIL] {t['id']} rep={rep+1}: {g}")
                failures += 1
                break
        # Broken / starter FAIL
        broken = t.get("starter_code") or t.get("broken_variant") or ""
        gb = grade_track1_python(broken, t["test_code"])
        if gb["passed"]:
            print(f"  [T1 BROKEN PASSED!] {t['id']}: starter/broken variant should FAIL")
            failures += 1

    # 2. Track 2 3x ref PASS + alt PASS (underspecified) + pre-fix & broken FAIL
    for t in t2:
        _ = fr.render_schema_e5_track2(t)
        for rep in range(3):
            g = grade_track2_repo(t, t["reference_solution"], run_hidden=True)
            if not g["passed"]:
                print(f"  [T2 REF FAIL] {t['id']} rep={rep+1}: {g}")
                failures += 1
                break
        if t.get("reference_solution_alt"):
            ga = grade_track2_repo(t, t["reference_solution_alt"], run_hidden=True)
            if not ga["passed"]:
                print(f"  [T2 ALT REF FAIL] {t['id']}: {ga}")
                failures += 1
        pre = t["repo_files"][t["target_files"][0]]
        gp = grade_track2_repo(t, pre, run_hidden=True)
        if gp["passed"]:
            print(f"  [T2 PRE-FIX PASSED!] {t['id']}: pre-fix code should FAIL hidden tests")
            failures += 1
        gb = grade_track2_repo(t, t["broken_variant"], run_hidden=True)
        if gb["passed"]:
            print(f"  [T2 BROKEN PASSED!] {t['id']}: broken_variant should FAIL hidden tests")
            failures += 1

    if failures == 0:
        print(f"=== GATE A PASSED 100% ({len(t1)} Track1 + {len(t2)} Track2 tasks, 3x zero flake) ===")
        return 0
    print(f"=== GATE A FAILED with {failures} errors ===")
    return 1


# ---------------------------------------------------------------------------
# Main Execution Orchestration
# ---------------------------------------------------------------------------
def load_completed_keys(ledger_path: Path) -> Dict[str, Dict[str, Any]]:
    done: Dict[str, Dict[str, Any]] = {}
    if not ledger_path.exists():
        return done
    for line in ledger_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("is_final") and r.get("failure_class") != "InfraError":
            done[r["manifest_key"]] = r
    return done


def load_frozen_handoffs(path: Path) -> Dict[Tuple[str, str, str], Dict[str, Any]]:
    out: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        out[(r["lead_tag"], r["task_id"], r["arm"])] = r
    return out


def run_track1(workers_list: List[str], concurrency: int, ledger_path: Path) -> None:
    tasks = load_track1_tasks()
    done = load_completed_keys(ledger_path)
    jobs = []
    for worker_tag in workers_list:
        for task in tasks:
            for arm in fr.TRACK1_ARMS:
                mkey = f"T1|{worker_tag}|{task['id']}|{arm}|t1"
                if mkey not in done:
                    jobs.append((worker_tag, task, arm, mkey))
    random.Random(20261221).shuffle(jobs)
    print(f"=== TRACK 1 PILOT: pending={len(jobs)} already_done={len(done)} workers={workers_list} ===", flush=True)
    if not jobs:
        return

    lock = threading.Lock()
    count = {"n": 0, "pass": 0}
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a", encoding="utf-8") as lfh, concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        def _do(job):
            worker_tag, task, arm, mkey = job
            sys_p, usr_p = fr.render_track1_arm(task, arm)
            meta = {
                "manifest_key": mkey, "track": "track1", "task_id": task["id"],
                "stratum": task.get("category", ""), "arm": arm, "role": "worker",
                "lead_tag": None, "worker_tag": worker_tag, "handoff_id": None, "trial": 1,
            }
            res, attempt_id = invoke_with_ledger(lfh, lock, worker_tag, sys_p, usr_p, meta)
            if res is None:
                return None
            code, ext_ok = extract_python_code(res["text"])
            grade = grade_track1_python(code, task["test_code"])
            hyg = static_hygiene(code)
            cfg = MODELS[worker_tag]
            rec = {
                **meta, "attempt_id": attempt_id, "parent_attempt_id": None, "attempt_num": 1,
                "is_final": True, "model_tag": worker_tag, "model_slug": cfg["slug"],
                "backend": cfg["backend"], "effort": cfg["effort"],
                "prompt_hash": fr.prompt_hash(sys_p, usr_p), "prompt_chars": len(sys_p) + len(usr_p),
                "timestamp_utc": now_utc(), "wall_s": res["wall_s"], "api_s": res["api_s"],
                "prompt_tokens": res["prompt_tokens"], "cached_input_tokens": res["cached_input_tokens"],
                "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                "total_tokens": res["total_tokens"], "num_turns": res["num_turns"],
                "extracted_ok": ext_ok, "passed": bool(grade["passed"]),
                "failure_class": grade["failure_class"], "stderr": grade["stderr"],
                **hyg, "extracted_code": code,
            }
            with lock:
                lfh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                lfh.flush()
                count["n"] += 1
                if rec["passed"]:
                    count["pass"] += 1
                mark = "PASS" if rec["passed"] else str(rec["failure_class"])
                print(
                    f"[T1 {count['n']:3d}/{len(jobs)}] {worker_tag:24s} {task['id']} {arm:3s} "
                    f"{mark:14s} thk={rec['reasoning_tokens']:4d} out={rec['output_tokens']:4d} "
                    f"{rec['wall_s']:5.1f}s",
                    flush=True,
                )
            return rec

        futs = [pool.submit(_do, j) for j in jobs]
        for f in concurrent.futures.as_completed(futs):
            f.result()
    print(f"=== TRACK 1 DONE: {count['pass']}/{count['n']} PASS ===", flush=True)


def run_track2(leads: List[str], workers_list: List[str], concurrency: int, ledger_path: Path, handoffs_path: Path) -> None:
    tasks = load_track2_tasks()
    done = load_completed_keys(ledger_path)
    handoffs = load_frozen_handoffs(handoffs_path)
    lock = threading.Lock()
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    handoffs_path.parent.mkdir(parents=True, exist_ok=True)

    # Phase A: Compile & freeze lead handoffs (D1, D2, D3) once per (lead, task, arm)
    lead_jobs = []
    for lead_tag in leads:
        for task in tasks:
            for arm in ("D1", "D2", "D3"):
                if (lead_tag, task["id"], arm) not in handoffs:
                    lead_jobs.append((lead_tag, task, arm))
    random.Random(20261222).shuffle(lead_jobs)
    print(f"=== TRACK 2 LEAD COMPILATION: pending={len(lead_jobs)} frozen={len(handoffs)} ===", flush=True)

    with ledger_path.open("a", encoding="utf-8") as lfh, handoffs_path.open("a", encoding="utf-8") as hfh:
        if lead_jobs:
            done_l = {"n": 0}
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                def _compile(job):
                    lead_tag, task, arm = job
                    usr_p = build_track2_lead_prompt(task, arm)
                    mkey = f"T2_LEAD|{lead_tag}|{task['id']}|{arm}|t1"
                    hid = f"{lead_tag}_{task['id']}_{arm}_{uuid.uuid4().hex[:6]}"
                    meta = {
                        "manifest_key": mkey, "track": "track2", "task_id": task["id"],
                        "stratum": task["stratum"], "arm": arm, "role": "lead",
                        "lead_tag": lead_tag, "worker_tag": None, "handoff_id": hid, "trial": 1,
                    }
                    res, attempt_id = invoke_with_ledger(lfh, lock, lead_tag, LEAD_SYSTEM_PROMPT, usr_p, meta)
                    if res is None:
                        return
                    leak = audit_handoff_leak(res["text"], task)
                    cfg = MODELS[lead_tag]
                    rec = {
                        **meta, "attempt_id": attempt_id, "parent_attempt_id": None, "attempt_num": 1,
                        "is_final": True, "model_tag": lead_tag, "model_slug": cfg["slug"],
                        "backend": cfg["backend"], "effort": cfg["effort"],
                        "prompt_hash": fr.prompt_hash(LEAD_SYSTEM_PROMPT, usr_p),
                        "timestamp_utc": now_utc(), "wall_s": res["wall_s"], "api_s": res["api_s"],
                        "prompt_tokens": res["prompt_tokens"], "cached_input_tokens": res["cached_input_tokens"],
                        "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                        "total_tokens": res["total_tokens"], "num_turns": res["num_turns"],
                        "extracted_ok": True, "passed": None, "failure_class": None,
                        "leak_flags": leak, "handoff_chars": len(res["text"]),
                    }
                    hrec = {
                        "handoff_id": hid, "lead_tag": lead_tag, "task_id": task["id"], "arm": arm,
                        "handoff_text": res["text"], "leak_flags": leak,
                        "lead_attempt_id": attempt_id, "lead_wall_s": res["wall_s"],
                        "lead_prompt_tokens": res["prompt_tokens"], "lead_output_tokens": res["output_tokens"],
                        "lead_reasoning_tokens": res["reasoning_tokens"],
                    }
                    with lock:
                        lfh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        lfh.flush()
                        hfh.write(json.dumps(hrec, ensure_ascii=False) + "\n")
                        hfh.flush()
                        handoffs[(lead_tag, task["id"], arm)] = hrec
                        done_l["n"] += 1
                        lflag = "LEAK!" if leak["solution_leak"] else "CLEAN"
                        print(
                            f"[T2-LEAD {done_l['n']:2d}/{len(lead_jobs)}] {lead_tag:18s} {task['id']} {arm} "
                            f"{lflag} thk={res['reasoning_tokens']:4d} out={res['output_tokens']:4d} {res['wall_s']:5.1f}s",
                            flush=True,
                        )
                futs = [pool.submit(_compile, j) for j in lead_jobs]
                for f in concurrent.futures.as_completed(futs):
                    f.result()

        # Phase B: Worker execution (LEAD_DIRECT, D0, SCHEMA_E5, and D1/D2/D3 for each frozen lead)
        # Note: D0 runs first so D0_RETRY can reference D0's attempt & visible output cleanly
        worker_jobs = []
        # 1. LEAD_DIRECT (why delegate?)
        for lead_tag in leads:
            for task in tasks:
                mkey = f"T2|{lead_tag}|NONE|{task['id']}|LEAD_DIRECT|t1"
                if mkey not in done:
                    worker_jobs.append((lead_tag, None, task, "LEAD_DIRECT", mkey))
        # 2. D0 & SCHEMA_E5 per worker
        for wtag in workers_list:
            for task in tasks:
                for arm in ("D0", "SCHEMA_E5"):
                    mkey = f"T2|{wtag}|NONE|{task['id']}|{arm}|t1"
                    if mkey not in done:
                        worker_jobs.append((wtag, None, task, arm, mkey))
        # 3. D1/D2/D3 per (worker, lead): each frontier worker uses its own lab's lead;
        #    Muse-Glimmer (local) tests BOTH frozen leads to measure lead-compiler portability!
        for wtag in workers_list:
            for lead_tag in leads:
                if wtag == "Helium-Low" and lead_tag != "Neon-Low":
                    continue
                if wtag == "GPT-6.1-Terra-Low" and lead_tag != "GPT-6.2-Sol-Medium":
                    continue
                for task in tasks:
                    for arm in ("D1", "D2", "D3"):
                        if (lead_tag, task["id"], arm) not in handoffs:
                            continue
                        mkey = f"T2|{wtag}|{lead_tag}|{task['id']}|{arm}|t1"
                        if mkey not in done:
                            worker_jobs.append((wtag, lead_tag, task, arm, mkey))

        random.Random(20261223).shuffle(worker_jobs)
        print(f"=== TRACK 2 WORKERS: pending={len(worker_jobs)} ===", flush=True)
        done_w = {"n": 0, "pass": 0}
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
            def _work(job):
                wtag, lead_tag, task, arm, mkey = job
                hrec = handoffs.get((lead_tag, task["id"], arm)) if lead_tag else None
                htext = hrec["handoff_text"] if hrec else ""
                hid = hrec["handoff_id"] if hrec else None
                usr_p = build_track2_worker_prompt(task, arm, htext)
                meta = {
                    "manifest_key": mkey, "track": "track2", "task_id": task["id"],
                    "stratum": task["stratum"], "arm": arm, "role": "worker",
                    "lead_tag": lead_tag, "worker_tag": wtag, "handoff_id": hid, "trial": 1,
                }
                res, attempt_id = invoke_with_ledger(lfh, lock, wtag, TRACK2_WORKER_SYSTEM_PROMPT, usr_p, meta)
                if res is None:
                    return
                code, ext_ok = extract_python_code(res["text"])
                grade = grade_track2_repo(task, code, run_hidden=True)
                hyg = static_hygiene(code)
                cfg = MODELS[wtag]
                rec = {
                    **meta, "attempt_id": attempt_id, "parent_attempt_id": None, "attempt_num": 1,
                    "is_final": True, "model_tag": wtag, "model_slug": cfg["slug"],
                    "backend": cfg["backend"], "effort": cfg["effort"],
                    "prompt_hash": fr.prompt_hash(TRACK2_WORKER_SYSTEM_PROMPT, usr_p),
                    "timestamp_utc": now_utc(), "wall_s": res["wall_s"], "api_s": res["api_s"],
                    "prompt_tokens": res["prompt_tokens"], "cached_input_tokens": res["cached_input_tokens"],
                    "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                    "total_tokens": res["total_tokens"], "num_turns": res["num_turns"],
                    "extracted_ok": ext_ok, "visible_passed": grade["visible_passed"],
                    "visible_stderr": grade["visible_stderr"], "passed": bool(grade["passed"]),
                    "failure_class": grade["failure_class"], "stderr": grade["stderr"],
                    "leak_flags": hrec["leak_flags"] if hrec else None,
                    **hyg, "extracted_code": code,
                }
                with lock:
                    lfh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    lfh.flush()
                    done[mkey] = rec
                    done_w["n"] += 1
                    if rec["passed"]:
                        done_w["pass"] += 1
                    mark = "PASS" if rec["passed"] else str(rec["failure_class"])
                    lt = lead_tag or "NONE"
                    print(
                        f"[T2-WORK {done_w['n']:3d}/{len(worker_jobs)}] {wtag:24s} <- {lt:18s} "
                        f"{task['id']:10s} {arm:11s} {mark:17s} thk={rec['reasoning_tokens']:4d} {rec['wall_s']:5.1f}s",
                        flush=True,
                    )
            futs = [pool.submit(_work, j) for j in worker_jobs]
            for f in concurrent.futures.as_completed(futs):
                f.result()

        # Phase C: D0_RETRY (budget-matched visible-only retry/self-review turn 2)
        retry_jobs = []
        for wtag in workers_list:
            for task in tasks:
                d0_key = f"T2|{wtag}|NONE|{task['id']}|D0|t1"
                r_key = f"T2|{wtag}|NONE|{task['id']}|D0_RETRY|t1"
                if d0_key in done and r_key not in done:
                    retry_jobs.append((wtag, task, done[d0_key], r_key))
        print(f"=== TRACK 2 D0_RETRY (VISIBLE-ONLY TURN 2): pending={len(retry_jobs)} ===", flush=True)
        if retry_jobs:
            done_r = {"n": 0, "pass": 0}
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                def _retry(job):
                    wtag, task, d0_rec, r_key = job
                    usr_p = build_track2_retry_prompt(
                        task, d0_rec.get("extracted_code", ""),
                        bool(d0_rec.get("visible_passed")), d0_rec.get("visible_stderr", "")
                    )
                    meta = {
                        "manifest_key": r_key, "track": "track2", "task_id": task["id"],
                        "stratum": task["stratum"], "arm": "D0_RETRY", "role": "worker",
                        "lead_tag": None, "worker_tag": wtag, "handoff_id": None, "trial": 1,
                        "parent_attempt_id": d0_rec["attempt_id"],
                    }
                    res, attempt_id = invoke_with_ledger(lfh, lock, wtag, TRACK2_WORKER_SYSTEM_PROMPT, usr_p, meta)
                    if res is None:
                        return
                    code, ext_ok = extract_python_code(res["text"])
                    grade = grade_track2_repo(task, code, run_hidden=True)
                    hyg = static_hygiene(code)
                    cfg = MODELS[wtag]
                    rec = {
                        **meta, "attempt_id": attempt_id, "attempt_num": 2,
                        "is_final": True, "model_tag": wtag, "model_slug": cfg["slug"],
                        "backend": cfg["backend"], "effort": cfg["effort"],
                        "prompt_hash": fr.prompt_hash(TRACK2_WORKER_SYSTEM_PROMPT, usr_p),
                        "timestamp_utc": now_utc(), "wall_s": res["wall_s"], "api_s": res["api_s"],
                        "prompt_tokens": res["prompt_tokens"], "cached_input_tokens": res["cached_input_tokens"],
                        "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                        "total_tokens": res["total_tokens"], "num_turns": res["num_turns"],
                        "extracted_ok": ext_ok, "visible_passed": grade["visible_passed"],
                        "passed": bool(grade["passed"]), "failure_class": grade["failure_class"],
                        "stderr": grade["stderr"], **hyg, "extracted_code": code,
                    }
                    with lock:
                        lfh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        lfh.flush()
                        done_r["n"] += 1
                        if rec["passed"]:
                            done_r["pass"] += 1
                        mark = "PASS" if rec["passed"] else str(rec["failure_class"])
                        print(
                            f"[T2-RETRY {done_r['n']:2d}/{len(retry_jobs)}] {wtag:24s} {task['id']:10s} "
                            f"{mark:17s} thk={rec['reasoning_tokens']:4d} {rec['wall_s']:5.1f}s",
                            flush=True,
                        )
                futs = [pool.submit(_retry, j) for j in retry_jobs]
                for f in concurrent.futures.as_completed(futs):
                    f.result()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify-gates", action="store_true", help="Run Gate A instrument verification")
    ap.add_argument("--track", choices=["track1", "track2", "both"], default="both")
    ap.add_argument("--workers-models", nargs="+", default=["Muse-Glimmer-1.5-30B-Low", "Helium-Low", "GPT-6.1-Terra-Low"])
    ap.add_argument("--leads", nargs="+", default=["Neon-Low", "GPT-6.2-Sol-Medium"])
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--ledger", type=Path, default=V2_ROOT / "results" / "ledger.jsonl")
    ap.add_argument("--handoffs", type=Path, default=V2_ROOT / "results" / "handoffs.jsonl")
    args = ap.parse_args()

    if args.verify_gates:
        return verify_gate_a()
    if args.track in ("track1", "both"):
        run_track1(args.workers_models, args.concurrency, args.ledger)
    if args.track in ("track2", "both"):
        run_track2(args.leads, args.workers_models, args.concurrency, args.ledger, args.handoffs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
