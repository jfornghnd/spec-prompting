"""D4 test-guided repairs and D5 prose-to-TRS self-compilation."""
import argparse
import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from formats.renderers import FORMAT_REGISTRY
from runner.cross_model_runner import build_prompt, call_completion
from runner.eval_runner import extract_python_code, run_tests

TEMPLATES = ("inkling_direct", "qwen4_nothink", "qwen3_instruct", "gemma4_nothink")
FENCE = "```python\n"
LAYOUT = {
    "F14": "=== TASK ===\n=== CODE ===\n=== RULES ===\n=== TESTS ===\nUse condition => action rules.",
    "F26": "/// TASK\n/// CODE\n/// RULES\n/// TESTS\nUse [INV] for invariants and [CRIT] for edge cases.",
}


def compile_prompt(template, prose, target):
    system = ("Rewrite the user's specification losslessly as compact ASCII TRS. "
              "Output only the spec. Do not solve the task. Preserve the exact signature, "
              "starter code, ordered rules, constraints, edge cases and examples. "
              "Use these section headings in order and fill each section.\n" + LAYOUT[target])
    prompt, stops = build_prompt(template, system, prose)
    # The compiler must be able to reproduce fenced starter code.
    return prompt.removesuffix(FENCE), [stop for stop in stops if stop != "\n```"]


def evaluate(args, task, fmt, seed):
    rec = dict(mode=args.mode, model_tag=args.model_tag, template=args.template, format=fmt,
               task_id=task["id"], category=task.get("category"), seed=seed,
               temperature=args.temperature, tot_ctok=0, elapsed_s=0.0, extracted_code="")

    def complete(pair, limit):
        res = call_completion(args.url, *pair, args.temperature, limit, seed)
        rec["tot_ctok"] += res["completion_tokens"]
        rec["elapsed_s"] = round(rec["elapsed_s"] + res["elapsed_s"], 3)
        return res

    tdd = args.mode == "tdd"
    if tdd:
        rec.update(turn_passed=None, turns_used=0, turn_errors=[])
    else:
        rec.update(target_fmt=args.target_fmt, compile_ctok=0, solve_ctok=0)
    try:
        system, original = FORMAT_REGISTRY[fmt](task)
        if not tdd:
            res = complete(compile_prompt(args.template, original, args.target_fmt), 1024)
            spec = res["content"].removeprefix(FENCE).removesuffix("\n```").strip()
            rec.update(compiled_spec=spec, compile_ctok=res["completion_tokens"],
                       compile_finish_reason=res.get("finish_reason"))
            if not spec:
                return dict(rec, passed=False, error_type="EmptyCompilation", stderr="Empty compiled spec")
            original = spec
            system = ("Implement the TRS specification in Python 3. Preserve the signature and "
                      "obey every rule, invariant, edge case and test. Return only complete Python code.")
        user = original
        for turn in range(1, (args.turns if tdd else 1) + 1):
            res = complete(build_prompt(args.template, system, user), args.max_tokens)
            if tdd:
                rec["turns_used"] = turn
            else:
                rec["solve_ctok"] = res["completion_tokens"]
            code = extract_python_code(res["content"])
            rec.update(extracted_code=code, finish_reason=res.get("finish_reason"))
            rec.update(run_tests(code, task["test_code"]))
            if not tdd:
                break
            if rec["passed"]:
                rec["turn_passed"] = turn
                break
            error = (rec.get("stderr") or rec["error_type"] or "Test failed").strip()[-700:]
            rec["turn_errors"].append(error)
            user = (f"{original}\n\nPrevious attempt:\n```python\n{code}\n```\n"
                    f"Test failure:\n{error}\nFix the failure and return the complete corrected code.")
    except Exception as exc:
        rec.update(passed=False, error_type=type(exc).__name__, stderr=str(exc), finish_reason="error")
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["tdd", "self_compile"], required=True)
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--template", choices=TEMPLATES, required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--tasks", type=Path, default=ROOT / "bench/tasks.json")
    ap.add_argument("--formats", nargs="+", default=["F0_EN_PROSE"], help="TDD formats. Self-compile always starts from F0_EN_PROSE.")
    ap.add_argument("--seeds", nargs="+", type=int, default=[101, 202, 303])
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--turns", type=int, default=3)
    ap.add_argument("--target-fmt", choices=LAYOUT, default="F14")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.max_tokens < 1 or args.turns < 1:
        ap.error("Token and turn limits must be positive")
    formats = args.formats if args.mode == "tdd" else ["F0_EN_PROSE"]
    if unknown := set(formats) - FORMAT_REGISTRY.keys():
        ap.error(f"Unknown formats {sorted(unknown)}")
    tasks = json.loads(args.tasks.read_text())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a+", encoding="utf-8") as out:
        out.seek(0)
        done = set()
        for line in out:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("mode", "tdd") != args.mode:
                continue
            if args.mode == "self_compile" and r.get("target_fmt") != args.target_fmt:
                continue
            done.add((r["model_tag"], r["format"], r["task_id"], r["seed"]))
        for seed, fmt, task in product(args.seeds, formats, tasks):
            key = (args.model_tag, fmt, task["id"], seed)
            if key in done:
                continue
            rec = evaluate(args, task, fmt, seed)
            print(json.dumps(rec, ensure_ascii=False), file=out, flush=True)
            done.add(key)
            print(*key, "PASS" if rec["passed"] else rec["error_type"], flush=True)


if __name__ == "__main__":
    main()
