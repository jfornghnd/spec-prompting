"""Targeted evaluation runner for Muse-Glimmer-1.5-30B on laptop Tailscale endpoint (llama.cpp b13523):
  Stage 1: Optical Pixel-Prompting (PNG & BMP on Rust6 + Py20, reasoning_effort=low, max_tokens=4096)
  Stage 2: Reasoning-Effort Token & Latency Scaling Curve (low vs medium on Rust6 + Py20, 5 formats x 2 seeds)
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from formats.renderers import FORMAT_REGISTRY
from runner.eval_runner import extract_python_code, run_tests as run_py_tests
from runner.rust_eval_runner import _adapt_sys_for_rust, extract_rust_code, run_rust_tests
from runner.vision_prompt_runner import render_text_to_image_bytes

URL_DEFAULT = "http://127.0.0.1:8080/v1/chat/completions"
MODEL_DEFAULT = "muse-glimmer-1.5-30b"


def post_chat(url: str, payload: dict, timeout_s: int = 300) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - t0
    choice = body["choices"][0]
    msg = choice["message"]
    usage = body.get("usage", {})
    timings = body.get("timings", {})
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    return {
        "content": content,
        "reasoning_content": reasoning,
        "reasoning_chars": len(reasoning),
        "content_chars": len(content),
        "finish_reason": choice.get("finish_reason", "stop"),
        "prompt_tokens": usage.get("prompt_tokens", timings.get("prompt_n", 0)),
        "completion_tokens": usage.get("completion_tokens", timings.get("predicted_n", 0)),
        "elapsed_s": round(elapsed, 3),
        "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
    }


def load_done(path: Path) -> set:
    done = set()
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("finish_reason") != "error":
                done.add((r.get("reasoning_effort", ""), r["format"], r["task_id"], r["seed"]))
    return done


def clean_fence(raw: str, lang: str) -> str:
    if lang == "rust":
        code = extract_rust_code(raw)
        if code.startswith("```"):
            lines = code.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            code = "\n".join(lines).strip()
        return code
    return extract_python_code(raw)


def run_optical_suite(url: str, model: str, tasks_path: Path, suite_name: str,
                      base_formats: list[str], img_formats: list[str], out_path: Path) -> None:
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(out_path)
    for base_fmt in base_formats:
        renderer = FORMAT_REGISTRY[base_fmt]
        for img_fmt in img_formats:
            fmt_tag = f"IMG_{img_fmt.upper()}__{base_fmt}"
            passed = total = 0
            print(f"\n=== VISION Muse-Glimmer-1.5-30B-VL | {fmt_tag} | {suite_name} ({len(tasks)} tasks) ===", flush=True)
            for t in tasks:
                key = ("low", fmt_tag, t["id"], 101)
                if key in done:
                    continue
                lang = t.get("lang", "python")
                lang_name = "Rust (edition 2021, std only)" if lang == "rust" else "Python 3"
                fence = "rust" if lang == "rust" else "python"
                sys_p, usr_p = renderer(t)
                if lang == "rust":
                    sys_p = _adapt_sys_for_rust(sys_p)
                full_text = f"=== SYSTEM SPECIFICATION ===\n{sys_p}\n\n=== TASK ===\n{usr_p}"
                img_bytes, w, h = render_text_to_image_bytes(full_text, img_fmt=img_fmt)
                mime = "image/png" if img_fmt.upper() == "PNG" else "image/bmp"
                b64 = base64.b64encode(img_bytes).decode("ascii")
                payload = {
                    "model": model,
                    "reasoning_effort": "low",
                    "temperature": 0.6,
                    "top_p": 0.95,
                    "max_tokens": 4096,
                    "seed": 101,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                f"You are an expert {lang_name} programmer. Read EVERY line, identifier, signature, "
                                f"rule, invariant, edge case, and starter code in the provided image carefully. "
                                f"Output ONLY a single fenced ```{fence} code block containing complete runnable {lang_name} code."
                            ),
                        },
                        {
                            "role": "user",
                            "content": [
                                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                                {"type": "text", "text": f"Implement the complete {lang_name} solution specified in the image above. Emit ONLY one ```{fence} code block."},
                            ],
                        },
                    ],
                }
                try:
                    res = post_chat(url, payload, timeout_s=300)
                except Exception as exc:
                    print(f"  [{fmt_tag:28s}] {t['id']:14s} INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                    time.sleep(5)
                    continue
                code = clean_fence(res["content"], lang)
                tres = run_rust_tests(code, t["test_code"], timeout_s=12) if lang == "rust" else run_py_tests(code, t["test_code"], timeout_s=6)
                rec = {
                    "model_tag": "Muse-Glimmer-1.5-30B-VL",
                    "suite": suite_name,
                    "lang": lang,
                    "format": fmt_tag,
                    "base_format": base_fmt,
                    "img_format": img_fmt.upper(),
                    "img_w": w,
                    "img_h": h,
                    "img_kb": round(len(img_bytes) / 1024.0, 1),
                    "reasoning_effort": "low",
                    "task_id": t["id"],
                    "category": t["category"],
                    "temperature": 0.6,
                    "seed": 101,
                    "passed": tres["passed"],
                    "error_type": tres["error_type"],
                    "stderr": tres["stderr"],
                    "prompt_tokens": res["prompt_tokens"],
                    "completion_tokens": res["completion_tokens"],
                    "reasoning_chars": res["reasoning_chars"],
                    "content_chars": res["content_chars"],
                    "finish_reason": res["finish_reason"],
                    "elapsed_s": res["elapsed_s"],
                    "gen_tps": res["gen_tps"],
                    "extracted_code": code,
                }
                with out_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                done.add(key)
                total += 1
                passed += int(tres["passed"])
                mark = "PASS" if tres["passed"] else f"FAIL({tres['error_type']})"
                print(
                    f"  [{fmt_tag:28s}] {t['id']:14s} {mark:20s} {w}x{h} ({rec['img_kb']:5.0f}KB) ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} rc={res['reasoning_chars']:4d}ch {res['elapsed_s']:5.1f}s ({res['gen_tps']:5.1f} t/s)",
                    flush=True,
                )
            if total:
                print(f"--> VISION Muse-Glimmer-1.5-30B-VL {fmt_tag}: {passed}/{total} ({100*passed/total:.1f}%)", flush=True)


def run_reasoning_curve(url: str, model: str, out_path: Path) -> None:
    suites = [
        ("rust6", ROOT / "bench/rust_tasks.json"),
        ("py20", ROOT / "bench/tasks.json"),
    ]
    formats = [
        "F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER",
        "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS",
    ]
    efforts = ["low", "medium"]
    seeds = [101, 202]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(out_path)

    for effort in efforts:
        for suite_name, tpath in suites:
            tasks = json.loads(tpath.read_text(encoding="utf-8"))
            for seed in seeds:
                for fmt in formats:
                    renderer = FORMAT_REGISTRY[fmt]
                    passed = total = 0
                    tot_ctok = tot_rc = 0
                    print(f"\n=== REASONING Muse-Glimmer-1.5-30B | effort={effort} | {suite_name} | {fmt} | seed={seed} ===", flush=True)
                    for t in tasks:
                        key = (effort, fmt, t["id"], seed)
                        if key in done:
                            continue
                        lang = t.get("lang", "python")
                        sys_p, usr_p = renderer(t)
                        if lang == "rust":
                            sys_p = _adapt_sys_for_rust(sys_p)
                        payload = {
                            "model": model,
                            "reasoning_effort": effort,
                            "temperature": 0.6,
                            "top_p": 0.95,
                            "max_tokens": 8192,
                            "seed": seed,
                            "messages": [
                                {"role": "system", "content": sys_p},
                                {"role": "user", "content": usr_p},
                            ],
                        }
                        try:
                            res = post_chat(url, payload, timeout_s=300)
                        except Exception as exc:
                            print(f"  [{effort}:{fmt}] {t['id']:14s} INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                            time.sleep(5)
                            continue
                        code = clean_fence(res["content"], lang)
                        tres = run_rust_tests(code, t["test_code"], timeout_s=12) if lang == "rust" else run_py_tests(code, t["test_code"], timeout_s=6)
                        rec = {
                            "model_tag": f"Muse-Glimmer-1.5-30B-{effort}",
                            "suite": suite_name,
                            "lang": lang,
                            "format": fmt,
                            "reasoning_effort": effort,
                            "task_id": t["id"],
                            "category": t["category"],
                            "temperature": 0.6,
                            "seed": seed,
                            "passed": tres["passed"],
                            "error_type": tres["error_type"],
                            "stderr": tres["stderr"],
                            "prompt_tokens": res["prompt_tokens"],
                            "completion_tokens": res["completion_tokens"],
                            "reasoning_chars": res["reasoning_chars"],
                            "content_chars": res["content_chars"],
                            "finish_reason": res["finish_reason"],
                            "elapsed_s": res["elapsed_s"],
                            "gen_tps": res["gen_tps"],
                            "extracted_code": code,
                        }
                        with out_path.open("a", encoding="utf-8") as f:
                            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        done.add(key)
                        total += 1
                        passed += int(tres["passed"])
                        tot_ctok += res["completion_tokens"]
                        tot_rc += res["reasoning_chars"]
                        mark = "PASS" if tres["passed"] else f"FAIL({tres['error_type']})"
                        print(
                            f"  [{effort:6s}:{fmt:24s}] {t['id']:14s} {mark:20s} ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} rc={res['reasoning_chars']:5d}ch {res['elapsed_s']:5.1f}s ({res['gen_tps']:5.1f} t/s)",
                            flush=True,
                        )
                    if total:
                        print(f"--> REASONING {effort} {suite_name} {fmt} s={seed}: {passed}/{total} ({100*passed/total:.1f}%) avg_ctok={tot_ctok/total:.1f} avg_rc={tot_rc/total:.0f}ch", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL_DEFAULT)
    ap.add_argument("--model", default=MODEL_DEFAULT)
    args = ap.parse_args()

    # Stage 1: Optical Pixel-Prompting (PNG & BMP)
    run_optical_suite(
        args.url, args.model,
        ROOT / "bench/rust_tasks.json", "vision_rust6",
        ["F0_EN_PROSE", "F14_TRS_REWRITE", "F28_LANG_NATIVE_SPEC"],
        ["PNG", "BMP"],
        ROOT / "results/vision_muse_glimmer_30b_rust6_png_bmp.jsonl",
    )
    run_optical_suite(
        args.url, args.model,
        ROOT / "bench/tasks.json", "vision_py20",
        ["F0_EN_PROSE", "F14_TRS_REWRITE"],
        ["PNG", "BMP"],
        ROOT / "results/vision_muse_glimmer_30b_py20_png_bmp.jsonl",
    )
    # Stage 2: Reasoning-Token Scaling Curve (low vs medium on Rust6 + Py20)
    run_reasoning_curve(args.url, args.model, ROOT / "results/glimmer_laptop_reasoning_t06.jsonl")
    print("\n=== ALL LAPTOP MUSE-GLIMMER-1.5 EXPERIMENTS COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
