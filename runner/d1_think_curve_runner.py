"""D1 bounded reasoning followed by a separately capped Python completion."""
import argparse
import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from formats.renderers import FORMAT_REGISTRY
from runner.cross_model_runner import call_completion
from runner.eval_runner import extract_python_code, run_tests

TEMPLATES = ("inkling_think", "qwen4_think", "qwen3_think", "gemma4_think")
KEY = ("model_tag", "format", "task_id", "budget", "seed")
FENCE = "```python\n"


def build_prompt(template, system, user, think=None):
    if template == "inkling_think":
        start = (f"<|message_system|><|content_text|>{system}<|end_message|>"
                 "<|message_system|><|content_text|>Thinking effort level: 1<|end_message|>"
                 f"<|message_user|><|content_text|>{user}<|end_message|>"
                 "<|message_model|><|content_thinking|>")
        if think is None:
            return start, ["<|end_content|>", "<|end_message|>"]
        return (start + think + "<|end_content|><|content_text|>" + FENCE,
                ["\n```", "<|end_message|>", "<|content_model_end_sampling|>"])
    if template == "gemma4_think":
        start = (f"<|turn>system\n<|think|>\n{system}<turn|>\n"
                 f"<|turn>user\n{user}<turn|>\n"
                 f"<|turn>model\n<|channel>thought\n")
        if think is None:
            return start, ["<channel|>", "<turn|>", "<eos>"]
        return (start + think + "\n<channel|>" + FENCE,
                ["\n```", "<turn|>", "<eos>"])
    if template not in TEMPLATES:
        raise ValueError(template)
    q4 = template == "qwen4_think"
    start = "<|im_start|>system\nReasoning effort is set to low.<|im_end|>\n" if q4 else ""
    start += (f"<|im_start|>system\n{system}<|im_end|>\n"
              f"<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n<think>")
    if not q4:
        start += "\n"
    if think is None:
        return start, ["</think>", "<|im_end|>"]
    close = "</think>" if q4 else "\n</think>\n\n"
    return start + think + close + FENCE, ["\n```", "<|im_end|>", "<|endoftext|>"]


def evaluate(args, task, fmt, budget, seed):
    rec = dict(model_tag=args.model_tag, template=args.template, format=fmt, task_id=task["id"],
               category=task.get("category"), seed=seed, temperature=args.temperature,
               budget=budget, think_tokens=0, code_tokens=0, extracted_code="", raw_reasoning="")
    responses = []
    try:
        system, user = FORMAT_REGISTRY[fmt](task)
        for stage, limit in (("think", budget), ("code", args.max_code_tokens)):
            if not limit:
                continue
            think = None if stage == "think" else rec["raw_reasoning"]
            prompt, stops = build_prompt(args.template, system, user, think)
            res = call_completion(args.url, prompt, stops, args.temperature, limit, seed)
            responses.append(res)
            rec[stage + "_tokens"] = res["completion_tokens"]
            if stage == "think":
                # Undo only the wrapper added by cross_model_runner, retaining whitespace.
                rec["raw_reasoning"] = res["content"].removeprefix(FENCE).removesuffix("\n```")
                rec["think_finish_reason"] = res.get("finish_reason")
            else:
                rec["finish_reason"] = res.get("finish_reason")
                rec["extracted_code"] = extract_python_code(res["content"])
        rec.update(run_tests(rec["extracted_code"], task["test_code"]))
    except Exception as exc:
        rec.update(passed=False, error_type=type(exc).__name__, stderr=str(exc), finish_reason="error")
    rec["elapsed_s"] = round(sum(r["elapsed_s"] for r in responses), 3)
    rec["completion_tokens"] = rec["think_tokens"] + rec["code_tokens"]
    # Combine decode speeds by estimated generation time, excluding prefill.
    active = [r for r in responses if r["completion_tokens"]]
    seconds = sum(r["completion_tokens"] / r["gen_tps"] for r in active if r.get("gen_tps"))
    rec["gen_tps"] = (round(rec["completion_tokens"] / seconds, 2)
                      if seconds and all(r.get("gen_tps") for r in active) else 0.0)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--template", choices=TEMPLATES, required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--tasks", type=Path, default=ROOT / "bench/tasks.json")
    ap.add_argument("--formats", nargs="+", default=["F0_EN_PROSE"])
    ap.add_argument("--budgets", nargs="+", type=int, default=[384, 1024])
    ap.add_argument("--seeds", nargs="+", type=int, default=[101, 202, 303])
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--max-code-tokens", type=int, default=2048)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if min(args.budgets) < 0 or args.max_code_tokens < 1:
        ap.error("Budgets must be nonnegative and the code limit positive")
    if unknown := set(args.formats) - FORMAT_REGISTRY.keys():
        ap.error(f"Unknown formats {sorted(unknown)}")
    tasks = json.loads(args.tasks.read_text())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a+", encoding="utf-8") as out:
        out.seek(0)
        done = {tuple(r[k] for k in KEY) for r in (json.loads(s) for s in out if s.strip())}
        for seed, fmt, budget, task in product(args.seeds, args.formats, args.budgets, tasks):
            key = (args.model_tag, fmt, task["id"], budget, seed)
            if key in done:
                continue
            rec = evaluate(args, task, fmt, budget, seed)
            print(json.dumps(rec, ensure_ascii=False), file=out, flush=True)
            done.add(key)
            print(*key, "PASS" if rec["passed"] else rec["error_type"], flush=True)


if __name__ == "__main__":
    main()
