"""Model-agnostic direct-code evaluation runner for D3 cross-model generalization (Inkling / Qwen3 Dense / Qwen3 MoE)."""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from formats.renderers import FORMAT_REGISTRY
from runner.eval_runner import extract_python_code, run_tests


def build_prompt(template: str, sys_prompt: str, user_prompt: str) -> tuple[str, list[str]]:
    if template == "nemotron_nothink":
        p = (
            f"<|im_start|>system\n{sys_prompt}<|im_end|>\n"
            f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
            f"<|im_start|>assistant\n<think></think>\n```python\n"
        )
        return p, ["\n```", "<|im_end|>", "<|endoftext|>"]
    if template == "qwen3_nothink":
        prompt = (
            f"<|im_start|>system\n{sys_prompt}<|im_end|>\n"
            f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
            f"<|im_start|>assistant\n<think>\n\n</think>\n```python\n"
        )
        stops = ["\n```", "<|im_end|>", "<|endoftext|>"]
        return prompt, stops
    if template == "qwen35_nothink":
        prompt = (
            f"<|im_start|>system\n{sys_prompt}<|im_end|>\n"
            f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
            f"<|im_start|>assistant\n<think>\n\n</think>\n\n```python\n"
        )
        stops = ["\n```", "<|im_end|>", "<|endoftext|>"]
        return prompt, stops
    if template == "qwen3_instruct":
        prompt = (
            f"<|im_start|>system\n{sys_prompt}<|im_end|>\n"
            f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
            f"<|im_start|>assistant\n```python\n"
        )
        stops = ["\n```", "<|im_end|>", "<|endoftext|>"]
        return prompt, stops
    if template == "qwen4_nothink":
        prompt = (
            f"<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n"
            f"<|im_start|>system\n{sys_prompt}<|im_end|>\n"
            f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
            f"<|im_start|>assistant\n<think></think>```python\n"
        )
        stops = ["\n```", "<|im_end|>", "<|endoftext|>"]
        return prompt, stops
    if template == "gemma4_nothink":
        prompt = (
            f"<|turn>system\n{sys_prompt}<turn|>\n"
            f"<|turn>user\n{user_prompt}<turn|>\n"
            f"<|turn>model\n<|channel>thought\n<channel|>```python\n"
        )
        stops = ["\n```", "<turn|>", "<eos>"]
        return prompt, stops
    if template == "inkling_direct":
        prompt = (
            f"<|message_system|><|content_text|>{sys_prompt}<|end_message|>"
            f"<|message_system|><|content_text|>Thinking effort level: 0<|end_message|>"
            f"<|message_user|><|content_text|>{user_prompt}<|end_message|>"
            f"<|message_model|><|content_text|>```python\n"
        )
        stops = ["\n```", "<|end_message|>", "<|content_model_end_sampling|>"]
        return prompt, stops
    if template == "muse_glimmer_nothink":
        sp = sys_prompt.replace("<|", "< |")
        up = user_prompt.replace("<|", "< |")
        sys_block = (
            "You are an open source large language model trained by Meta Superintelligence Labs\n\n"
            "Knowledge cutoff: 2026-02-28.\n\n"
            f"{sp}\n\n"
            "Reasoning strength: 8.\n\n"
            "Use the appropriate recipient for each message:\n\n"
            '- "self": private reasoning and tool planning.\n'
            '- "commentary": user-visible intermediate updates while the assistant will continue working, including messages sent to the user before or between tool calls.\n'
            '- "user": messages that end the assistant turn, such as a completed response or clarification question that waits for the user\'s reply; do not use for pre-tool updates or partial responses.\n\n'
            '# Valid recipients: "self", "commentary", "user".'
        )
        prompt = (
            f"<|start|>system<|message|>{sys_block}<|eot|>"
            f"<|start|>user<|message|>{up}<|eot|>"
            f"<|start|>assistant to=user<|message|>```python\n"
        )
        stops = ["\n```", "<|eot|>", "<|eom|>"]
        return prompt, stops
    if template == "gptoss_nothink":
        prompt = (
            f"<|start|>system<|message|>Reasoning: low\n\n{sys_prompt}<|end|>"
            f"<|start|>user<|message|>{user_prompt}<|end|>"
            f"<|start|>assistant<|channel|>final<|message|>```python\n"
        )
        stops = ["\n```", "<|return|>", "<|end|>"]
        return prompt, stops
    raise ValueError(f"Unknown template: {template}")


def call_completion(url: str, prompt: str, stops: list[str], temperature: float, max_tokens: int, seed: int) -> dict:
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
    raw_code = body.get("content") or ""
    return {
        "content": f"```python\n{raw_code}\n```",
        "finish_reason": body.get("stop_type", "stop"),
        "prompt_tokens": body.get("tokens_evaluated", timings.get("prompt_n", 0)),
        "completion_tokens": body.get("tokens_predicted", timings.get("predicted_n", 0)),
        "elapsed_s": round(elapsed, 3),
        "gen_tps": round(timings.get("predicted_per_second", 0.0), 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--template", required=True, choices=["qwen3_nothink", "qwen35_nothink", "qwen3_instruct", "qwen4_nothink", "gemma4_nothink", "inkling_direct", "muse_glimmer_nothink", "gptoss_nothink", "nemotron_nothink"])
    ap.add_argument("--tasks", default="bench/tasks.json")
    ap.add_argument("--url", default="http://127.0.0.1:8100")
    ap.add_argument("--formats", nargs="+", default=["F0_EN_PROSE", "F14_TRS_REWRITE", "F3_HOARE_FORMAL", "F5_MINJSON_NATIVE"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[101, 202, 303])
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    tasks = json.loads(Path(args.tasks).read_text())
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():
        for ln in out_path.read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                done.add((r["model_tag"], r["format"], r["task_id"], r["seed"]))

    for seed in args.seeds:
        print(f"\n================ {args.model_tag} | seed={seed} (temp={args.temperature}) ================", flush=True)
        for fmt in args.formats:
            renderer = FORMAT_REGISTRY[fmt]
            passed = total = 0
            tot_ctok = 0
            tot_sec = 0.0
            print(f"\n--- {args.model_tag} | {fmt} | seed={seed} ---", flush=True)
            for task in tasks:
                if (args.model_tag, fmt, task["id"], seed) in done:
                    continue
                sys_p, usr_p = renderer(task)
                prompt, stops = build_prompt(args.template, sys_p, usr_p)
                try:
                    res = call_completion(args.url, prompt, stops, args.temperature, args.max_tokens, seed)
                    code = extract_python_code(res["content"])
                    tres = run_tests(code, task["test_code"], timeout_s=6)
                except Exception as exc:
                    print(f"  [{args.model_tag}:{fmt}] {task['id']:12s} INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                    import time as _time
                    _time.sleep(5)
                    continue

                rec = {
                    "model_tag": args.model_tag,
                    "format": fmt,
                    "task_id": task["id"],
                    "category": task["category"],
                    "reasoning_effort": "none",
                    "temperature": args.temperature,
                    "seed": seed,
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
                tot_ctok += res["completion_tokens"]
                tot_sec += res["elapsed_s"]
                mark = "PASS" if tres["passed"] else f"FAIL({tres['error_type']})"
                print(
                    f"  [{args.model_tag}:{fmt}] {task['id']:12s} {mark:22s} ptok={res['prompt_tokens']:4d} ctok={res['completion_tokens']:4d} {res['elapsed_s']:5.1f}s ({res['gen_tps']} t/s)",
                    flush=True,
                )
            if total:
                print(
                    f"--> {args.model_tag} {fmt} s={seed}: {passed}/{total} ({100*passed/total:.1f}%) avg_ctok={tot_ctok/total:.1f} time={tot_sec:.1f}s",
                    flush=True,
                )


if __name__ == "__main__":
    main()
