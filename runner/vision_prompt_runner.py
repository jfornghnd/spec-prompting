"""Optical / Pixel-Prompting Evaluation Runner (PNG & BMP via llama-server --mmproj).

Renders the entire problem specification (either F0_EN_PROSE or F14_TRS_REWRITE / F28) into a
crisp monospace PNG or uncompressed BMP image, feeds ONLY the image + minimal 1-line instruction
to a multimodal llama-server (/v1/chat/completions with image_url base64), and grades raw unit-test
correctness + prompt/image tokens + completion tokens + latency!
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import textwrap
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from formats.renderers import FORMAT_REGISTRY
from runner.cl_external_runner import adapt_sys_for_task, run_rust_main_test
from runner.eval_runner import extract_python_code, run_tests as run_py_tests
from runner.rust_eval_runner import extract_rust_code, run_rust_tests


def load_mono_font(size: int = 16):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_text_to_image_bytes(text: str, img_fmt: str = "PNG", font_size: int = 16, wrap_cols: int = 96) -> tuple[bytes, int, int]:
    """Render monospace black-on-white crisp text image (PNG or BMP)."""
    font = load_mono_font(font_size)
    lines: list[str] = []
    for raw_ln in text.splitlines():
        if not raw_ln:
            lines.append("")
        elif len(raw_ln) <= wrap_cols:
            lines.append(raw_ln)
        else:
            wrapped = textwrap.wrap(raw_ln, width=wrap_cols, break_long_words=True, break_on_hyphens=False)
            lines.extend(wrapped or [""])

    bbox = font.getbbox("Mg")
    char_w = max(8, font.getbbox("M")[2] - font.getbbox("M")[0])
    line_h = max(14, (bbox[3] - bbox[1]) + 5)
    pad = 24
    max_cols = max((len(l) for l in lines), default=40)
    width = min(1400, max(512, max_cols * char_w + 2 * pad))
    height = max(256, len(lines) * line_h + 2 * pad)

    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = pad
    for ln in lines:
        draw.text((pad, y), ln, fill=(10, 10, 10), font=font)
        y += line_h

    buf = io.BytesIO()
    img.save(buf, format=img_fmt.upper())
    return buf.getvalue(), width, height


def call_vision_chat(url: str, img_bytes: bytes, img_fmt: str, lang_name: str, fence: str,
                     temperature: float, max_tokens: int, seed: int, disable_thinking: bool = True) -> dict:
    mime = "image/png" if img_fmt.upper() == "PNG" else "image/bmp"
    b64 = base64.b64encode(img_bytes).decode("ascii")
    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                    f"You are an expert {lang_name} programmer. Read EVERY line, identifier, signature, "
                    f"rule, invariant, edge case, and starter code in the provided image carefully. "
                    f"Output ONLY a single fenced ```{fence} code block containing complete runnable {lang_name} code and nothing else."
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
        "temperature": temperature,
        "top_p": 0.95 if temperature > 0 else 1.0,
        "max_tokens": max_tokens,
        "seed": seed,
    }
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}

    req = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - t0
    choice = (body.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    usage = body.get("usage") or {}
    timings = body.get("timings") or {}
    return {
        "content": content,
        "reasoning": reasoning,
        "finish_reason": choice.get("finish_reason", "stop"),
        "prompt_tokens": int(usage.get("prompt_tokens") or timings.get("prompt_n") or 0),
        "completion_tokens": int(usage.get("completion_tokens") or timings.get("predicted_n") or 0),
        "elapsed_s": round(elapsed, 3),
        "gen_tps": round(float(timings.get("predicted_per_second") or 0.0), 2),
    }


def load_done(out_path: Path, model_tag: str) -> set:
    done = set()
    if not out_path.exists():
        return done
    for line in out_path.read_text().splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            if r.get("model_tag") == model_tag:
                done.add((r["format"], r["task_id"], int(r["seed"])))
        except Exception:
            pass
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--suite-name", default="vision_py20")
    ap.add_argument("--base-formats", nargs="+", default=["F0_EN_PROSE", "F14_TRS_REWRITE"])
    ap.add_argument("--img-formats", nargs="+", default=["PNG", "BMP"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[101])
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--font-size", type=int, default=16)
    ap.add_argument("--allow-thinking", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    tasks = json.loads(args.tasks.read_text())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(args.out, args.model_tag)

    for seed in args.seeds:
        for base_fmt in args.base_formats:
            renderer = FORMAT_REGISTRY[base_fmt]
            for img_fmt in args.img_formats:
                fmt_label = f"IMG_{img_fmt.upper()}__{base_fmt}"
                passed_n = total_n = 0
                print(f"\n=== VISION {args.model_tag} | {fmt_label} | seed={seed} ({len(tasks)} tasks) ===", flush=True)
                for task in tasks:
                    tid = task["id"]
                    if (fmt_label, tid, seed) in done:
                        continue
                    lang = task.get("lang", "python")
                    fence = "rust" if lang == "rust" else "python"
                    lang_name = "Rust (edition 2021, std only)" if lang == "rust" else "Python 3"
                    sys_p, usr_p = renderer(task)
                    sys_p = adapt_sys_for_task(task, sys_p)
                    full_text = f"{sys_p}\n\n{usr_p}"
                    img_bytes, w, h = render_text_to_image_bytes(full_text, img_fmt=img_fmt, font_size=args.font_size)
                    try:
                        res = call_vision_chat(
                            args.url, img_bytes, img_fmt, lang_name, fence,
                            args.temperature, args.max_tokens, seed,
                            disable_thinking=(not args.allow_thinking),
                        )
                    except Exception as exc:
                        print(f"  [{fmt_label}] {tid:24s} INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                        continue
                    raw = res["content"]
                    if lang == "rust":
                        code = extract_rust_code(raw)
                        if task.get("expected_stdout"):
                            vres = run_rust_main_test(code, task["expected_stdout"])
                        else:
                            vres = run_rust_tests(code, task["test_code"], timeout_s=15)
                    else:
                        code = extract_python_code(raw)
                        vres = run_py_tests(code, task["test_code"], timeout_s=8)
                    total_n += 1
                    if vres["passed"]:
                        passed_n += 1
                    rec = {
                        "model_tag": args.model_tag,
                        "suite": args.suite_name,
                        "format": fmt_label,
                        "base_format": base_fmt,
                        "img_format": img_fmt.upper(),
                        "img_width": w,
                        "img_height": h,
                        "img_bytes": len(img_bytes),
                        "text_chars": len(full_text),
                        "task_id": tid,
                        "category": task.get("category"),
                        "lang": lang,
                        "temperature": args.temperature,
                        "seed": seed,
                        "passed": bool(vres["passed"]),
                        "error_type": vres["error_type"],
                        "stderr": (vres.get("stderr") or "")[:1000],
                        "prompt_tokens": res["prompt_tokens"],
                        "completion_tokens": res["completion_tokens"],
                        "finish_reason": res["finish_reason"],
                        "elapsed_s": res["elapsed_s"],
                        "gen_tps": res["gen_tps"],
                        "extracted_code": code,
                    }
                    with args.out.open("a") as fh:
                        fh.write(json.dumps(rec) + "\n")
                    tag = "PASS" if vres["passed"] else f"FAIL({vres['error_type']})"
                    print(
                        f"  [{fmt_label:28s}] {tid:22s} {tag:20s} "
                        f"{w}x{h} ({len(img_bytes)//1024:4d}KB) ptok={res['prompt_tokens']:4d} "
                        f"ctok={res['completion_tokens']:4d} {res['elapsed_s']:5.1f}s",
                        flush=True,
                    )
                if total_n:
                    print(f"--> VISION {args.model_tag} {fmt_label} seed={seed}: {passed_n}/{total_n} ({100*passed_n/total_n:.1f}%)", flush=True)


if __name__ == "__main__":
    main()
