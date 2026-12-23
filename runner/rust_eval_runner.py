"""Controlled evaluation runner for standalone Rust tasks (compiled & tested via rustc --edition 2021 --test)."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from formats.renderers import FORMAT_REGISTRY


def _adapt_sys_for_rust(sys_prompt: str) -> str:
    return (
        sys_prompt
        .replace("Python 3", "Rust (edition 2021, std only)")
        .replace("Python3", "Rust (edition 2021, std only)")
        .replace("Python", "Rust")
    )


def extract_rust_code(raw: str) -> str:
    if not raw:
        return ""
    text = raw.strip()
    blocks = re.findall(r"```(?:rust|rs)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        return max(blocks, key=len).strip()
    return text


TEMPLATES = ["inkling_direct", "qwen4_nothink", "qwen3_instruct", "qwen3_nothink", "qwen35_nothink", "gemma4_nothink", "muse_glimmer_nothink", "gptoss_nothink", "nemotron_nothink"]


def build_lang_prompt(template: str, sys_prompt: str, user_prompt: str, fence: str) -> tuple[str, list[str]]:
    """cross_model_runner.build_prompt with the trailing ```python prefill swapped for ```<fence>."""
    from runner.cross_model_runner import build_prompt
    prompt, stops = build_prompt(template, sys_prompt, user_prompt)
    tail = "```python\n"
    assert prompt.endswith(tail), template
    return prompt[: -len(tail)] + f"```{fence}\n", stops


def call_completion_raw(url: str, prompt: str, stops: list[str], temperature: float, max_tokens: int, seed: int) -> dict:
    payload = {
        "prompt": prompt,
        "temperature": temperature,
        "top_p": 0.95 if temperature > 0 else 1.0,
        "n_predict": max_tokens,
        "seed": seed,
        "stop": stops,
        "cache_prompt": True,
    }
    req = urllib.request.Request(
        f"{url.rstrip('/')}/completion",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - t0
    timings = body.get("timings", {})
    return {
        "raw": body.get("content") or "",
        "finish_reason": body.get("stop_type", "stop"),
        "prompt_tokens": body.get("tokens_evaluated", timings.get("prompt_n", 0)),
        "completion_tokens": body.get("tokens_predicted", timings.get("predicted_n", 0)),
        "elapsed_s": round(elapsed, 3),
        "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
    }


def call_server_rust(url: str, sys_prompt: str, user_prompt: str, temperature: float, max_tokens: int, seed: int,
                     template: str = "inkling_direct") -> dict:
    prompt, stops = build_lang_prompt(template, _adapt_sys_for_rust(sys_prompt), user_prompt, "rust")
    res = call_completion_raw(url, prompt, stops, temperature, max_tokens, seed)
    res["content"] = f"```rust\n{res.pop('raw')}\n```"
    return res


def run_rust_tests(code: str, test_code: str, timeout_s: int = 15) -> dict:
    if not code.strip():
        return {"passed": False, "error_type": "EmptyOutput", "stderr": "No Rust code"}
    # Strip any trailing #[cfg(test)] block emitted by the model to avoid duplicate mod tests
    clean_code = re.split(r"#\[cfg\(test\)\]", code, maxsplit=1)[0].strip()
    full_src = f"{clean_code}\n\n{test_code}\n"
    with tempfile.TemporaryDirectory() as d:
        src_path = Path(d, "lib.rs")
        bin_path = Path(d, "test_bin")
        src_path.write_text(full_src)
        try:
            comp = subprocess.run(
                ["rustc", "--edition", "2021", "--test", str(src_path), "-o", str(bin_path)],
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            if comp.returncode != 0:
                err = (comp.stderr or comp.stdout or "").strip()
                return {"passed": False, "error_type": "CompileError", "stderr": err[-1000:]}
            run = subprocess.run(
                [str(bin_path), "--nocapture"],
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            if run.returncode == 0 and "test result: ok." in run.stdout:
                return {"passed": True, "error_type": None, "stderr": ""}
            err = (run.stderr or run.stdout or "").strip()
            return {"passed": False, "error_type": "TestFail", "stderr": err[-1000:]}
        except subprocess.TimeoutExpired:
            return {"passed": False, "error_type": "TimeoutExpired", "stderr": f"Exceeded {timeout_s}s"}


def load_done(out_path: Path, default_tag: str) -> set:
    done = set()
    if out_path.exists():
        for ln in out_path.read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                done.add((r.get("model_tag", default_tag), r["format"], r["task_id"], r["seed"]))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="bench/rust_tasks.json")
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--model-tag", default="inkling", help="label stored per record; part of the resume key")
    ap.add_argument("--template", default="inkling_direct", choices=TEMPLATES)
    ap.add_argument("--formats", nargs="+", default=["F0_EN_PROSE", "F14_TRS_REWRITE", "F23_ROUTER_OPT_TRS", "F5_MINJSON_NATIVE"])
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--seeds", nargs="+", type=int, default=None, help="list of seeds (overrides --seed)")
    ap.add_argument("--seed", type=int, default=42, help="single seed (backwards compatible)")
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
            print(f"\n=== RUST {args.model_tag} | {fmt} | template={args.template} temp={args.temperature} seed={seed} ===", flush=True)
            for task in tasks:
                if (args.model_tag, fmt, task["id"], seed) in done:
                    continue
                sys_p, usr_p = renderer(task)
                try:
                    res = call_server_rust(args.url, sys_p, usr_p, args.temperature, args.max_tokens, seed, args.template)
                    code = extract_rust_code(res["content"])
                    tres = run_rust_tests(code, task["test_code"])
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
                    "lang": "rust",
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
                print(f"  [{fmt}] {task['id']:12s} {mark:20s} ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} {res['elapsed_s']:5.1f}s", flush=True)
            if total:
                print(f"--> RUST {args.model_tag} {fmt} seed={seed}: {passed}/{total} ({100.0*passed/total:.1f}%)", flush=True)


if __name__ == "__main__":
    main()
