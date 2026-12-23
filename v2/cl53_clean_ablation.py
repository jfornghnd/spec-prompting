"""V2 Local GPU Runner for Box D (RTX 5090):
1. Clean 53-task CL-62 Ablation (excludes Codex's 9 signature-leak tasks, strips invented
   complexity boilerplate, uses ONE identical shared system prompt across all 6 arms):
     P_RAW (original external English) vs M_PLUS (Expanded Markdown from exact same canonical)
     vs E5_CONTRACT vs F26_ROUTER vs F28_NATIVE vs F36_PIECEWISE
2. V2 Track 1 Pilot (18 tasks x 7 arms: P, M, M+, E5, F26, F28, F36)
3. V2 Track 2 Pilot (12 mini-repos: D0, D0_RETRY, SCHEMA_E5, + frozen GPT-6.2-Sol-Medium D1/D2/D3)

All runs write to an immutable append-only JSONL ledger with exact prompt/completion token counts.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

V2_ROOT = Path(__file__).resolve().parent
REPO_ROOT = V2_ROOT.parent
sys.path.insert(0, str(V2_ROOT))
import fact_renderer as fr
import v2_runner as vr

# Exact 9 CL-62 Python tasks flagged by Codex where build_cl_external scraped a private helper
CL62_SIGNATURE_LEAK_IDS = {
    "rsi_hard_data_etl_repair_159",
    "rsi_hard_storage_db_engines_059",
    "rsi_hard_security_crypto_verify_114",
    "rsi_hard_ops_finance_optimization_149",
    "rsi_hard_sci_numeric_ml_systems_189",
    "rsi_hard_sci_numeric_ml_systems_199",
    "git_ood_lockfile_merge",
    "go_ood_struct_align",
    "pg_ood_iam_wildcard",
}

INVENTED_COMP_RE = re.compile(r"O\(n\)\s+or\s+clean\s+standard\s+solution", re.IGNORECASE)
CL53_ARMS = ("P_RAW", "M_PLUS", "E5_CONTRACT", "F26_ROUTER", "F28_NATIVE", "F36_PIECEWISE")


def _clean_ascii(s: str) -> str:
    rep = {
        "\u2264": "<=", "\u2265": ">=", "\u2260": "!=", "\u2192": "->", "\u21d2": "=>",
        "\u2200": "ALL ", "\u2203": "EXISTS ", "\u00ac": "NOT ", "\u2014": "--",
        "\u2013": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u00d7": "*", "\u2212": "-", "\u2026": "...", "\u00a0": " ",
    }
    for k, v in rep.items():
        s = s.replace(k, v)
    return s.encode("ascii", "ignore").decode("ascii")


def _clean_canonical(task: Dict[str, Any]) -> Dict[str, Any]:
    c = dict(task.get("canonical") or {})
    comp = (c.get("complexity") or "").strip()
    if INVENTED_COMP_RE.search(comp):
        comp = ""
    c["complexity"] = comp
    return c


def _validate_canonical_types(task: Dict[str, Any]) -> Dict[str, Any]:
    tid = task["id"]
    c = _clean_canonical(task)
    assert isinstance(c.get("goal", ""), str), f"{tid}: goal must be str"
    assert isinstance(c.get("inputs", {}), dict), f"{tid}: inputs must be dict"
    assert isinstance(c.get("outputs", ""), str), f"{tid}: outputs must be str"
    assert isinstance(c.get("rules", []), list), f"{tid}: rules must be list"
    for r in c.get("rules", []):
        assert isinstance(r, dict) and {"id", "cond", "act"} <= set(r.keys()), f"{tid}: malformed rule {r}"
    for list_key in ("invariants", "edge_cases", "forbidden"):
        val = c.get(list_key, [])
        assert isinstance(val, list) and all(isinstance(x, str) for x in val), f"{tid}: {list_key} must be list[str]"
    for ex in c.get("examples", []):
        assert isinstance(ex, dict) and {"in", "out"} <= set(ex.keys()), f"{tid}: malformed example {ex}"
    return c


LEADING_NEG_RE = re.compile(
    r"^(?:do\s+not\s+|don't\s+|must\s+not\s+|never\s+|avoid\s+|no\s+)",
    re.IGNORECASE,
)


def _strip_leading_neg(s: str) -> str:
    """Normalize forbidden clause so no arm emits doubled negatives (H1)."""
    out = s.strip()
    while True:
        nxt = LEADING_NEG_RE.sub("", out, count=1).strip()
        if nxt == out or not nxt:
            break
        out = nxt
    return out


def render_cl53_arm(task: Dict[str, Any], arm: str) -> Tuple[str, str]:
    sig = (task.get("signature") or "").strip()
    c = _validate_canonical_types(task)
    goal = c.get("goal", "").strip()
    inputs: Dict[str, Any] = c.get("inputs") or {}
    outputs: str = c.get("outputs", "").strip()
    rules: List[Dict[str, str]] = c.get("rules") or []
    edges: List[str] = [x.strip() for x in (c.get("edge_cases") or []) if x.strip()]
    invs: List[str] = [x.strip() for x in (c.get("invariants") or []) if x.strip()]
    forbs: List[str] = [_strip_leading_neg(x) for x in (c.get("forbidden") or []) if x.strip()]
    comp: str = c.get("complexity", "").strip()
    examples: List[Dict[str, Any]] = c.get("examples") or []

    in_pairs = [(str(k).strip(), str(v).strip()) for k, v in inputs.items()]
    ex_pairs = [(str(ex["in"]).strip(), str(ex["out"]).strip()) for ex in examples]

    if arm == "P_RAW":
        return fr.SHARED_SYSTEM_PROMPT, (task.get("english_prose") or "").strip()

    if arm == "M_PLUS":
        lines = [
            f"# Task: {task['id']}",
            "",
            "## Signature",
            "```python",
            sig,
            "```",
            "",
            f"## Goal\n{goal}",
        ]
        if in_pairs:
            lines += ["", "## Inputs"] + [f"- `{k}`: {v}" for k, v in in_pairs]
        if outputs:
            lines += ["", f"## Outputs\n{outputs}"]
        if rules:
            lines += ["", "## Requirements"] + [f"- [{r['id']}] When {r['cond'].strip()}: {r['act'].strip()}" for r in rules]
        if edges:
            lines += ["", "## Explicit Edge Cases"] + [f"- {x}" for x in edges]
        if invs:
            lines += ["", "## Invariants"] + [f"- {x}" for x in invs]
        if forbs:
            lines += ["", "## Constraints"] + [f"- Do not: {x}" for x in forbs]
        if comp:
            lines += ["", f"## Complexity\n- {comp}"]
        if ex_pairs:
            lines += ["", "## Examples"] + [f"- `{inp}` -> `{out}`" for inp, out in ex_pairs]
        return fr.SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    if arm == "E5_CONTRACT":
        lines = [
            f"Task: {task['id']}",
            f"Goal: {goal}",
            "Contract semantics: Follow all ordered rules, edge cases, invariants, and prohibitions exactly.",
            "",
            "Signature:",
            "```python",
            sig,
            "```",
        ]
        if in_pairs:
            lines += ["", "Inputs:"] + [f"- {k}: {v}" for k, v in in_pairs]
        if outputs:
            lines += ["", f"Outputs:\n{outputs}"]
        if rules:
            lines += ["", "Ordered Rules:"] + [
                f"{i}. [{r['id']}] If {r['cond'].strip()}, then {r['act'].strip()}"
                for i, r in enumerate(rules, 1)
            ]
        if edges:
            lines += ["", "Explicit Edge Cases:"] + [f"- [E{i}] {x}" for i, x in enumerate(edges, 1)]
        if invs:
            lines += ["", "Invariants (must always hold):"] + [f"- {x}" for x in invs]
        if forbs:
            lines += ["", "Prohibitions (MUST NOT):"] + [f"- MUST NOT {x}" for x in forbs]
        if comp:
            lines += ["", f"Complexity: {comp}"]
        if ex_pairs:
            lines += ["", "Examples:"] + [f"- {inp} => {out}" for inp, out in ex_pairs]
        return fr.SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    if arm == "F26_ROUTER":
        lines = [
            f"Intent: {_clean_ascii(goal)}",
            "",
            "[SIG]",
            _clean_ascii(sig),
        ]
        if in_pairs:
            lines += ["", "[IN]"] + [f"  - {_clean_ascii(k)}: {_clean_ascii(v)}" for k, v in in_pairs]
        if outputs:
            lines += ["", f"[OUT]\n  {_clean_ascii(outputs)}"]
        if rules:
            lines += ["", "[RULES]"] + [
                f"  {i}. [{r['id']}] WHEN {_clean_ascii(r['cond'].strip())} => {_clean_ascii(r['act'].strip())}"
                for i, r in enumerate(rules, 1)
            ]
        if edges:
            lines += ["", "[EDGE_CASES]"] + [f"  - [E{i}] {_clean_ascii(x)}" for i, x in enumerate(edges, 1)]
        if invs:
            lines += ["", "[INV]"] + [f"  - {_clean_ascii(x)}" for x in invs]
        if forbs:
            lines += ["", "[FORBID]"] + [f"  - {_clean_ascii(x)}" for x in forbs]
        if comp:
            lines += ["", f"[COMPLEXITY] {_clean_ascii(comp)}"]
        if ex_pairs:
            lines += ["", "[EXAMPLES]"] + [f"  - {_clean_ascii(inp)} => {_clean_ascii(out)}" for inp, out in ex_pairs]
        return fr.SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    if arm == "F28_NATIVE":
        doc = [goal, ""]
        if in_pairs:
            doc += ["Args:"] + [f"  {k}: {v}" for k, v in in_pairs] + [""]
        if outputs:
            doc += ["Returns:", f"  {outputs}", ""]
        if rules:
            doc += ["Behavior:"] + [f"  - [{r['id']}] When {r['cond'].strip()}: {r['act'].strip()}" for r in rules] + [""]
        if edges:
            doc += ["Edge Cases:"] + [f"  - {x}" for x in edges] + [""]
        if invs:
            doc += ["Invariants:"] + [f"  - {x}" for x in invs] + [""]
        if forbs:
            doc += ["Forbidden:"] + [f"  - Do not {x}" for x in forbs] + [""]
        if comp:
            doc += [f"Complexity: {comp}", ""]
        if ex_pairs:
            doc += ["Examples:"] + [f"  >>> {inp}\n  {out}" for inp, out in ex_pairs]
        ind = "\n".join("    " + ln if ln else "" for ln in doc)
        stub = f"{sig}\n    \"\"\"\n{ind}\n    \"\"\"\n    raise NotImplementedError"
        return fr.SHARED_SYSTEM_PROMPT, f"Implement the Python 3 function/class specified in the docstring below:\n```python\n{stub}\n```"

    if arm == "F36_PIECEWISE":
        lines = [
            f"[TASK] {_clean_ascii(task['id'])}",
            f"[GOAL] {_clean_ascii(goal)}",
            "[SIG]",
            _clean_ascii(sig),
        ]
        if in_pairs:
            lines += ["", "[IN]"] + [f"  - {_clean_ascii(k)}: {_clean_ascii(v)}" for k, v in in_pairs]
        if outputs:
            lines += ["", f"[OUT]\n  {_clean_ascii(outputs)}"]
        if rules:
            lines += ["", "[PIECEWISE_CASES]"] + [
                f"  {i}. [{r['id']}] CASE {_clean_ascii(r['cond'].strip())} => {_clean_ascii(r['act'].strip())}"
                for i, r in enumerate(rules, 1)
            ]
        if edges:
            lines += ["", "[BOUNDARY]"] + [f"  - [E{i}] {_clean_ascii(x)}" for i, x in enumerate(edges, 1)]
        if invs:
            lines += ["", "[INV]"] + [f"  - {_clean_ascii(x)}" for x in invs]
        if forbs:
            lines += ["", "[FORBID]"] + [f"  - NOT({_clean_ascii(x)})" for x in forbs]
        if comp:
            lines += ["", f"[COMPLEXITY] {_clean_ascii(comp)}"]
        if ex_pairs:
            lines += ["", "[EXAMPLES]"] + [f"  - {_clean_ascii(inp)} => {_clean_ascii(out)}" for inp, out in ex_pairs]
        return fr.SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    raise ValueError(f"Unknown CL53 arm: {arm}")


DOUBLED_NEG_RE = re.compile(
    r"(?:do\s+not[:\s]+(?:do\s+not|must\s+not|never)|must\s+not\s+(?:do\s+not|must\s+not|never)|NOT\((?:do\s+not|must\s+not|never))",
    re.IGNORECASE,
)


def validate_cl53_renders(tasks: List[Dict[str, Any]]) -> None:
    """Fail-fast FULL-TEXT parity, polarity & type check across all 53 tasks x 6 arms (H1, H2)."""
    for t in tasks:
        c = _validate_canonical_types(t)
        for arm in CL53_ARMS:
            sys_p, usr_p = render_cl53_arm(t, arm)
            assert sys_p == fr.SHARED_SYSTEM_PROMPT
            assert not INVENTED_COMP_RE.search(usr_p), f"{t['id']}/{arm}: invented complexity"
            if arm == "P_RAW":
                continue
            norm = _clean_ascii if arm.startswith("F") else (lambda s: s)
            if arm.startswith("F"):
                assert fr.is_pure_ascii(usr_p), f"{t['id']}/{arm}: non-ASCII"
            assert not DOUBLED_NEG_RE.search(usr_p), f"{t['id']}/{arm}: doubled negative detected!"
            assert "{'id':" not in usr_p and '{"id":' not in usr_p, f"{t['id']}/{arm}: raw dict leaked"
            # Full-text presence check for EVERY canonical field
            assert norm(c["goal"].strip()) in usr_p, f"{t['id']}/{arm}: full goal missing"
            out_s = norm(c["outputs"].strip())
            if out_s:
                assert out_s in usr_p, f"{t['id']}/{arm}: full outputs missing"
            for k, v in c["inputs"].items():
                assert norm(str(k).strip()) in usr_p, f"{t['id']}/{arm}: input key {k} missing"
                assert norm(str(v).strip()) in usr_p, f"{t['id']}/{arm}: full input desc {k} missing"
            for r in c["rules"]:
                assert f"[{r['id']}]" in usr_p, f"{t['id']}/{arm}: rule id {r['id']} missing"
                assert norm(r["cond"].strip()) in usr_p, f"{t['id']}/{arm}: full cond {r['id']} missing"
                assert norm(r["act"].strip()) in usr_p, f"{t['id']}/{arm}: full act {r['id']} missing"
            for x in c.get("edge_cases") or []:
                if x.strip():
                    assert norm(x.strip()) in usr_p, f"{t['id']}/{arm}: edge_case missing"
            for x in c.get("invariants") or []:
                if x.strip():
                    assert norm(x.strip()) in usr_p, f"{t['id']}/{arm}: invariant missing"
            for x in c.get("forbidden") or []:
                if x.strip():
                    assert norm(_strip_leading_neg(x)) in usr_p, f"{t['id']}/{arm}: forbidden missing"
            for ex in c.get("examples") or []:
                assert norm(str(ex["in"]).strip()) in usr_p, f"{t['id']}/{arm}: example input missing"
                assert norm(str(ex["out"]).strip()) in usr_p, f"{t['id']}/{arm}: example output missing"


def call_llama_chat(
    url: str,
    sys_p: str,
    usr_p: str,
    disable_thinking: bool = True,
    temperature: float = 0.0,
    max_tokens: int = 3072,
    timeout_s: int = 180,
    top_p: float | None = None,
    top_k: int | None = None,
    seed: int | None = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "model": "local",
        "messages": [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": usr_p},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if top_p is not None:
        payload["top_p"] = top_p
    if top_k is not None:
        payload["top_k"] = top_k
    if seed is not None:
        payload["seed"] = seed
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions",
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
    return {
        "text": text,
        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
        "output_tokens": int(usage.get("completion_tokens") or 0),
        "reasoning_tokens": 0,
        "total_tokens": int(usage.get("total_tokens") or 0),
        "wall_s": wall_s,
    }


def load_done(path: Path) -> Dict[str, Dict[str, Any]]:
    done = {}
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                if r.get("is_final") and r.get("failure_class") != "InfraError":
                    done[r["manifest_key"]] = r
    return done


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--suites", nargs="+", default=["cl53", "track1", "track2"], choices=["py20", "cl53", "track1", "track2"])
    ap.add_argument("--cl81-path", type=Path, default=REPO_ROOT / "bench" / "cl_external_81.json")
    ap.add_argument("--py20-path", type=Path, default=REPO_ROOT / "bench" / "tasks.json")
    ap.add_argument("--handoffs", type=Path, default=V2_ROOT / "results" / "handoffs.jsonl")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--top-p", type=float, default=None)
    ap.add_argument("--top-k", type=int, default=None)
    ap.add_argument("--py20-seeds", nargs="+", type=int, default=[101, 202, 303])
    ap.add_argument("--max-tokens", type=int, default=3072)
    ap.add_argument("--enable-thinking", action="store_true")
    args = ap.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(args.out)
    disable_thinking = not args.enable_thinking
    samp_meta = {"temperature": args.temperature, "top_p": args.top_p, "top_k": args.top_k}

    with args.out.open("a", encoding="utf-8") as fh:
        # 0. Optional V1 Core Py20 at official recommended sampling (3 seeds x 6 formats = 360 runs)
        if "py20" in args.suites:
            sys.path.insert(0, str(REPO_ROOT))
            from formats.renderers import FORMAT_REGISTRY
            py20_tasks = json.loads(args.py20_path.read_text(encoding="utf-8"))
            py20_fmts = [
                "F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER",
                "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS", "F3_HOARE_FORMAL",
            ]
            jobs = []
            for seed in args.py20_seeds:
                for t in py20_tasks:
                    for fmt in py20_fmts:
                        mk = f"PY20|{args.model_tag}|{t['id']}|{fmt}|s{seed}"
                        if mk not in done:
                            jobs.append((t, fmt, seed, mk))
            random.Random(20261221).shuffle(jobs)
            print(f"=== PY20 OFFICIAL SAMPLING ({len(py20_tasks)} tasks x 6 fmts x {len(args.py20_seeds)} seeds) {args.model_tag}: pending={len(jobs)} ===", flush=True)
            passed_n = 0
            for i, (t, fmt, seed, mk) in enumerate(jobs, 1):
                sys_p, usr_p = FORMAT_REGISTRY[fmt](t)
                try:
                    res = call_llama_chat(
                        args.url, sys_p, usr_p, disable_thinking, args.temperature, args.max_tokens,
                        top_p=args.top_p, top_k=args.top_k, seed=seed,
                    )
                    code, ext_ok = vr.extract_python_code(res["text"])
                    grade = vr.grade_track1_python(code, t["test_code"] + "\nprint('ALL_OK')\n", timeout_s=8)
                    hyg = vr.static_hygiene(code)
                    rec = {
                        "manifest_key": mk, "track": "py20", "task_id": t["id"],
                        "stratum": t.get("category", ""), "arm": fmt, "format": fmt, "seed": seed,
                        "role": "worker", "worker_tag": args.model_tag, "model_tag": args.model_tag,
                        "is_final": True, "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "prompt_chars": len(sys_p) + len(usr_p), "prompt_tokens": res["prompt_tokens"],
                        "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                        "total_tokens": res["total_tokens"], "wall_s": res["wall_s"],
                        "extracted_ok": ext_ok, "passed": bool(grade["passed"]),
                        "failure_class": grade["failure_class"], "stderr": grade["stderr"],
                        "extracted_code": code, **samp_meta, **hyg,
                    }
                except Exception as exc:
                    rec = {
                        "manifest_key": mk, "track": "py20", "task_id": t["id"],
                        "stratum": t.get("category", ""), "arm": fmt, "format": fmt, "seed": seed,
                        "role": "worker", "worker_tag": args.model_tag, "model_tag": args.model_tag,
                        "is_final": True, "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "extracted_ok": False, "passed": False, "failure_class": "InfraError",
                        "stderr": str(exc)[:500], **samp_meta,
                    }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                if rec["passed"]:
                    passed_n += 1
                if i % 20 == 0 or i == len(jobs):
                    print(f"[PY20 {i:3d}/{len(jobs)}] {args.model_tag} {t['id']:12s} {fmt[:22]:22s} s={seed} {'PASS' if rec['passed'] else rec['failure_class']} (run {passed_n}/{i})", flush=True)
        # 1. Clean 53-task CL-62 Ablation
        if "cl53" in args.suites:
            raw_cl = json.loads(args.cl81_path.read_text(encoding="utf-8"))
            tasks = [t for t in raw_cl if t.get("lang") == "python" and t["id"] not in CL62_SIGNATURE_LEAK_IDS]
            validate_cl53_renders(tasks)
            jobs = []
            for t in tasks:
                for arm in CL53_ARMS:
                    mk = f"CL53|{args.model_tag}|{t['id']}|{arm}|t1"
                    if mk not in done:
                        jobs.append((t, arm, mk))
            random.Random(20261221).shuffle(jobs)
            print(f"=== CL53 CLEAN ({len(tasks)} tasks) {args.model_tag}: pending={len(jobs)} ===", flush=True)
            passed_n = 0
            for i, (t, arm, mk) in enumerate(jobs, 1):
                sys_p, usr_p = render_cl53_arm(t, arm)
                try:
                    res = call_llama_chat(args.url, sys_p, usr_p, disable_thinking, args.temperature, args.max_tokens, top_p=args.top_p, top_k=args.top_k, seed=101)
                    code, ext_ok = vr.extract_python_code(res["text"])
                    grade = vr.grade_track1_python(code, t["test_code"] + "\nprint('ALL_OK')\n", timeout_s=8)
                    hyg = vr.static_hygiene(code)
                    rec = {
                        "manifest_key": mk, "track": "cl53", "task_id": t["id"],
                        "stratum": t.get("source", ""), "arm": arm, "role": "worker",
                        "worker_tag": args.model_tag, "model_tag": args.model_tag, "is_final": True,
                        "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "prompt_chars": len(sys_p) + len(usr_p), "prompt_tokens": res["prompt_tokens"],
                        "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                        "total_tokens": res["total_tokens"], "wall_s": res["wall_s"],
                        "extracted_ok": ext_ok, "passed": bool(grade["passed"]),
                        "failure_class": grade["failure_class"], "stderr": grade["stderr"],
                        "extracted_code": code, **hyg,
                    }
                except Exception as exc:
                    rec = {
                        "manifest_key": mk, "track": "cl53", "task_id": t["id"],
                        "stratum": t.get("source", ""), "arm": arm, "role": "worker",
                        "worker_tag": args.model_tag, "model_tag": args.model_tag, "is_final": True,
                        "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "extracted_ok": False, "passed": False, "failure_class": "InfraError",
                        "stderr": str(exc)[:500],
                    }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                if rec["passed"]:
                    passed_n += 1
                if i % 15 == 0 or i == len(jobs):
                    print(f"[CL53 {i:3d}/{len(jobs)}] {args.model_tag} {t['id'][:28]:28s} {arm:13s} {'PASS' if rec['passed'] else rec['failure_class']} (run {passed_n}/{i})", flush=True)

        # 2. V2 Track 1 (18 tasks x 7 arms: P, M, M+, E5, F36, F26, F28)
        if "track1" in args.suites:
            tasks = vr.load_track1_tasks()
            jobs = []
            for t in tasks:
                for arm in fr.TRACK1_ARMS:
                    mk = f"T1|{args.model_tag}|{t['id']}|{arm}|t1"
                    if mk not in done:
                        jobs.append((t, arm, mk))
            random.Random(20261221).shuffle(jobs)
            print(f"=== TRACK 1 ({len(tasks)} tasks x 7 arms) {args.model_tag}: pending={len(jobs)} ===", flush=True)
            passed_n = 0
            for i, (t, arm, mk) in enumerate(jobs, 1):
                sys_p, usr_p = fr.render_track1_arm(t, arm)
                try:
                    res = call_llama_chat(args.url, sys_p, usr_p, disable_thinking, args.temperature, args.max_tokens, top_p=args.top_p, top_k=args.top_k, seed=101)
                    code, ext_ok = vr.extract_python_code(res["text"])
                    grade = vr.grade_track1_python(code, t["test_code"] + "\nprint('ALL_OK')\n", timeout_s=8)
                    hyg = vr.static_hygiene(code)
                    rec = {
                        "manifest_key": mk, "track": "track1", "task_id": t["id"],
                        "stratum": t.get("category", ""), "arm": arm, "role": "worker",
                        "worker_tag": args.model_tag, "model_tag": args.model_tag, "is_final": True,
                        "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "prompt_chars": len(sys_p) + len(usr_p), "prompt_tokens": res["prompt_tokens"],
                        "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                        "total_tokens": res["total_tokens"], "wall_s": res["wall_s"],
                        "extracted_ok": ext_ok, "passed": bool(grade["passed"]),
                        "failure_class": grade["failure_class"], "stderr": grade["stderr"],
                        "extracted_code": code, **hyg,
                    }
                except Exception as exc:
                    rec = {
                        "manifest_key": mk, "track": "track1", "task_id": t["id"],
                        "stratum": t.get("category", ""), "arm": arm, "role": "worker",
                        "worker_tag": args.model_tag, "model_tag": args.model_tag, "is_final": True,
                        "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "extracted_ok": False, "passed": False, "failure_class": "InfraError",
                        "stderr": str(exc)[:500],
                    }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                if rec["passed"]:
                    passed_n += 1
                if i % 15 == 0 or i == len(jobs):
                    print(f"[T1 {i:3d}/{len(jobs)}] {args.model_tag} {t['id']} {arm:3s} {'PASS' if rec['passed'] else rec['failure_class']} (run {passed_n}/{i})", flush=True)

        # 3. V2 Track 2 (12 mini-repos using 0-leak frozen GPT-6.2-Sol-Medium handoffs + D0 + D0_RETRY + SCHEMA_E5)
        if "track2" in args.suites:
            tasks = vr.load_track2_tasks()
            handoffs = vr.load_frozen_handoffs(args.handoffs)
            lead_tag = "GPT-6.2-Sol-Medium"
            jobs = []
            for t in tasks:
                for arm, lt in [("D0", None), ("SCHEMA_E5", None), ("D1", lead_tag), ("D2", lead_tag), ("D3", lead_tag)]:
                    mk = f"T2|{args.model_tag}|{lt or 'NONE'}|{t['id']}|{arm}|t1"
                    if mk not in done:
                        jobs.append((t, arm, lt, mk))
            print(f"=== TRACK 2 ({len(tasks)} repos) {args.model_tag}: pending={len(jobs)} ===", flush=True)
            d0_cache: Dict[str, Dict[str, Any]] = {
                r["task_id"]: r for r in done.values()
                if r.get("track") == "track2" and r.get("arm") == "D0" and r.get("worker_tag") == args.model_tag
            }
            for i, (t, arm, lt, mk) in enumerate(jobs, 1):
                hrec = handoffs.get((lt, t["id"], arm)) if lt else None
                htext = hrec["handoff_text"] if hrec else ""
                hid = hrec["handoff_id"] if hrec else None
                usr_p = vr.build_track2_worker_prompt(t, arm, htext)
                try:
                    res = call_llama_chat(args.url, vr.TRACK2_WORKER_SYSTEM_PROMPT, usr_p, disable_thinking, args.temperature, args.max_tokens, top_p=args.top_p, top_k=args.top_k, seed=101)
                    code, ext_ok = vr.extract_python_code(res["text"])
                    grade = vr.grade_track2_repo(t, code, run_hidden=True)
                    hyg = vr.static_hygiene(code)
                    rec = {
                        "manifest_key": mk, "track": "track2", "task_id": t["id"],
                        "stratum": t["stratum"], "arm": arm, "role": "worker",
                        "lead_tag": lt, "worker_tag": args.model_tag, "model_tag": args.model_tag,
                        "handoff_id": hid, "is_final": True, "attempt_id": uuid.uuid4().hex[:12],
                        "timestamp_utc": vr.now_utc(), "prompt_tokens": res["prompt_tokens"],
                        "output_tokens": res["output_tokens"], "reasoning_tokens": res["reasoning_tokens"],
                        "total_tokens": res["total_tokens"], "wall_s": res["wall_s"],
                        "extracted_ok": ext_ok, "visible_passed": grade["visible_passed"],
                        "visible_stderr": grade["visible_stderr"], "passed": bool(grade["passed"]),
                        "failure_class": grade["failure_class"], "stderr": grade["stderr"],
                        "leak_flags": hrec["leak_flags"] if hrec else None, **hyg,
                        "extracted_code": code,
                    }
                    if arm == "D0":
                        d0_cache[t["id"]] = rec
                except Exception as exc:
                    rec = {
                        "manifest_key": mk, "track": "track2", "task_id": t["id"],
                        "stratum": t["stratum"], "arm": arm, "role": "worker",
                        "lead_tag": lt, "worker_tag": args.model_tag, "model_tag": args.model_tag,
                        "is_final": True, "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "extracted_ok": False, "passed": False, "failure_class": "InfraError",
                        "stderr": str(exc)[:500],
                    }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                if i % 10 == 0 or i == len(jobs):
                    print(f"[T2 {i:2d}/{len(jobs)}] {args.model_tag} {t['id']} {arm:9s} {'PASS' if rec['passed'] else rec['failure_class']}", flush=True)

            # D0_RETRY turn 2 (strictly visible-only)
            for t in tasks:
                mk = f"T2|{args.model_tag}|NONE|{t['id']}|D0_RETRY|t1"
                if mk in done or t["id"] not in d0_cache:
                    continue
                d0 = d0_cache[t["id"]]
                usr_p = vr.build_track2_retry_prompt(
                    t, d0.get("extracted_code", ""), bool(d0.get("visible_passed")), d0.get("visible_stderr", "")
                )
                try:
                    res = call_llama_chat(args.url, vr.TRACK2_WORKER_SYSTEM_PROMPT, usr_p, disable_thinking, args.temperature, args.max_tokens, top_p=args.top_p, top_k=args.top_k, seed=101)
                    code, ext_ok = vr.extract_python_code(res["text"])
                    grade = vr.grade_track2_repo(t, code, run_hidden=True)
                    hyg = vr.static_hygiene(code)
                    rec = {
                        "manifest_key": mk, "track": "track2", "task_id": t["id"],
                        "stratum": t["stratum"], "arm": "D0_RETRY", "role": "worker",
                        "lead_tag": None, "worker_tag": args.model_tag, "model_tag": args.model_tag,
                        "parent_attempt_id": d0["attempt_id"], "is_final": True,
                        "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "prompt_tokens": res["prompt_tokens"], "output_tokens": res["output_tokens"],
                        "reasoning_tokens": res["reasoning_tokens"], "total_tokens": res["total_tokens"],
                        "wall_s": res["wall_s"], "extracted_ok": ext_ok,
                        "visible_passed": grade["visible_passed"], "passed": bool(grade["passed"]),
                        "failure_class": grade["failure_class"], "stderr": grade["stderr"], **hyg,
                    }
                except Exception as exc:
                    rec = {
                        "manifest_key": mk, "track": "track2", "task_id": t["id"],
                        "stratum": t["stratum"], "arm": "D0_RETRY", "role": "worker",
                        "worker_tag": args.model_tag, "model_tag": args.model_tag, "is_final": True,
                        "attempt_id": uuid.uuid4().hex[:12], "timestamp_utc": vr.now_utc(),
                        "extracted_ok": False, "passed": False, "failure_class": "InfraError",
                        "stderr": str(exc)[:500],
                    }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
            print(f"=== TRACK 2 DONE {args.model_tag} ===", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
