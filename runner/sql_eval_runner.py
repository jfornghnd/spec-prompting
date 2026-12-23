"""Evaluate one read-only SQLite query per task using isolated, ordered fixtures."""
import argparse
import json
import re
import sqlite3
import subprocess
import sys
from contextlib import closing
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from formats.renderers import FORMAT_REGISTRY
from runner.rust_eval_runner import TEMPLATES, build_lang_prompt, call_completion_raw, load_done

FORMATS = ["F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER",
           "F3_HOARE_FORMAL", "F5_MINJSON_NATIVE"]


def _adapt_sys_for_sql(system):
    system = re.sub(r"Python(?:\s*3)?", "SQLite3 SQL", system, flags=re.I).replace("PY3", "SQL")
    system = re.sub(r"(?m)^KIND algo:.*$",
                    "KIND algo: write query. bugfix/refactor: repair base. agent: model state transitions.",
                    system).replace("with the exact signature", "with the specified result columns")
    return (system + "\nReturn exactly one read-only SQLite3 SQL query: SELECT or WITH ... SELECT. "
            "The tables already exist. No schema creation, data changes, or explanations. "
            "Match the requested column positions and row order.")


def extract_sql_code(raw):
    text = (raw or "").strip()
    fence = re.search(r"```(?:sql|sqlite3?)?[ \t]*\r?\n(.*?)(?:```|\Z)", text, re.I | re.S)
    return (fence.group(1) if fence else text.removesuffix("```")).strip()


def call_server_sql(url, sys_prompt, user_prompt, temperature, max_tokens, seed,
                    template="inkling_direct"):
    prompt, stops = build_lang_prompt(template, _adapt_sys_for_sql(sys_prompt), user_prompt, "sql")
    res = call_completion_raw(url, prompt, stops, temperature, max_tokens, seed)
    res["content"] = res.pop("raw")
    return res


def failure(kind, message):
    return dict(passed=False, error_type=kind, stderr=message[:1000])


def authorize(action, name, arg, db_name, source):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and not name.lower().startswith(("sqlite_", "pragma_")):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and arg.lower() not in {"load_extension", "readfile", "writefile"}:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def check_cases(code, setup_sql, cases):
    if not code.strip():
        return failure("EmptyOutput", "No SQL query")
    start = re.sub(r"\A(?:\s|--[^\n]*(?:\n|$)|/\*.*?\*/)*", "", code, flags=re.S)
    if not re.match(r"(?:SELECT|WITH)\b", start, re.I):
        return failure("InvalidQuery", "Expected SELECT or WITH ... SELECT")
    if not cases:
        return failure("InvalidFixture", "No test cases")
    for case in cases:
        label = case["name"]
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("PRAGMA temp_store=MEMORY")
            db.executescript(setup_sql)
            db.executescript(case["fixture_sql"])
            db.execute("PRAGMA query_only=ON")
            db.set_authorizer(authorize)
            try:
                # execute rejects multiple statements. Never executescript model output.
                cursor = db.execute(code)
                for i, expected in enumerate(case["expected"], 1):
                    row = cursor.fetchone()
                    if row != tuple(expected):
                        return failure("TestFail", f"{label} row {i}: expected {expected!r}, got {row!r}")
                if cursor.fetchone() is not None:
                    return failure("TestFail", f"{label}: unexpected extra rows")
            except (sqlite3.Error, ValueError, OverflowError) as exc:
                kind = "SyntaxError" if "syntax error" in str(exc) else type(exc).__name__
                return failure(kind, f"{label}: {exc}")
    return dict(passed=True, error_type=None, stderr="")


def run_sql_tests(code, setup_sql, test_code, timeout_s=6):
    """One wall-clock limit covers all fixtures, including SQL compilation."""
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", __file__, "--worker"],
                              input=json.dumps([code, setup_sql, test_code]),
                              text=True, capture_output=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return failure("TimeoutExpired", f"Exceeded {timeout_s}s")
    if proc.returncode:
        return failure("WorkerError", proc.stderr[-1000:] or f"Exit {proc.returncode}")
    return json.loads(proc.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tasks", type=Path, default=ROOT / "bench/sql_tasks.json")
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    ap.add_argument("--model-tag", default="inkling")
    ap.add_argument("--template", choices=TEMPLATES, default="inkling_direct")
    ap.add_argument("--formats", nargs="+", default=FORMATS)
    ap.add_argument("--seeds", type=int, nargs="+")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--timeout", type=int, default=6)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.timeout <= 0 or args.max_tokens <= 0:
        ap.error("Timeout and token limit must be positive")
    if unknown := set(args.formats) - FORMAT_REGISTRY.keys():
        ap.error(f"Unknown formats {sorted(unknown)}")
    tasks = json.loads(args.tasks.read_text())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(args.out, args.model_tag)
    with args.out.open("a", encoding="utf-8") as out:
        for seed, fmt in product(args.seeds or [args.seed], args.formats):
            passed = total = 0
            for task in tasks:
                key = (args.model_tag, fmt, task["id"], seed)
                if key in done:
                    continue
                rec = dict(model_tag=args.model_tag, template=args.template, format=fmt,
                           task_id=task["id"], category=task["category"], lang="sql", seed=seed,
                           temperature=args.temperature, prompt_tokens=0, completion_tokens=0,
                           elapsed_s=0.0, gen_tps=0.0, finish_reason="error", extracted_code="")
                system, user = FORMAT_REGISTRY[fmt](task)
                try:
                    res = call_server_sql(args.url, system, user, args.temperature,
                                          args.max_tokens, seed, args.template)
                    code = extract_sql_code(res.pop("content"))
                    rec.update(res, extracted_code=code)
                    rec.update(run_sql_tests(code, task["setup_sql"], task["test_code"], args.timeout))
                except Exception as exc:
                    print(*key, f"INFRA_ERR({type(exc).__name__}: {exc})", flush=True)
                    import time as _time
                    _time.sleep(5)
                    continue
                print(json.dumps(rec, ensure_ascii=False), file=out, flush=True)
                done.add(key)
                total += 1
                passed += int(rec["passed"])
                print(*key, "PASS" if rec["passed"] else rec["error_type"], flush=True)
            if total:
                print(f"SQL {args.model_tag} {fmt} seed={seed}: {passed}/{total}", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
        print(json.dumps(check_cases(*json.load(sys.stdin))))
    else:
        main()

