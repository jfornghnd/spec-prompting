"""Verify the SQLite references, failing starters and rendered contracts offline."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runner.sql_eval_runner import (
    FORMATS, FORMAT_REGISTRY, TEMPLATES, _adapt_sys_for_sql, build_lang_prompt, run_sql_tests,
)

IDS = ("sql_algo_01", "sql_algo_02", "sql_bugfix_01", "sql_bugfix_02",
       "sql_refactor_01", "sql_agent_01")


def check(task):
    assert task["lang"] == "sql" and task["id"].split("_")[1] == task["category"]
    assert task["reference_code"] == task["reference_solution"]
    assert task["english_prompt"] == task["english_prose"]
    c = task["canonical"]
    assert c["inputs"]["schema"] == task["setup_sql"]
    assert c["forbidden"] == task["anti_patterns"]
    for k in ("rules", "examples", "edge_cases"):
        assert task[k] and task[k] == c[k]
    cases = task["test_code"]
    assert len(cases) >= 2 and len({x["name"] for x in cases}) == len(cases)
    assert len({x["fixture_sql"] for x in cases}) == len(cases)
    assert bool(task["starter_code"]) == (task["category"] != "algo")
    for fmt in FORMATS:
        system, user = FORMAT_REGISTRY[fmt](task)
        system = _adapt_sys_for_sql(system)
        assert "SQLite3 SQL" in system and "Python" not in system and "API class" not in system
        assert task["signature"] in user and task["starter_code"] in user
        for line in task["setup_sql"].splitlines():
            assert line in user, (task["id"], fmt, line)
        for template in TEMPLATES:
            prompt, stops = build_lang_prompt(template, system, user, "sql")
            assert prompt.endswith("```sql\n") and stops[0] == "\n```"
    result = run_sql_tests(task["reference_code"], task["setup_sql"], cases)
    assert result["passed"], (task["id"], result)
    if task["starter_code"]:
        result = run_sql_tests(task["starter_code"], task["setup_sql"], cases)
        assert result["error_type"] == "TestFail", (task["id"], result)
    print(task["id"], f"reference PASS ({len(cases)} fixtures)",
          "starter FAIL (wrong rows)" if task["starter_code"] else "")


def main():
    tasks = json.loads((ROOT / "bench/sql_tasks.json").read_text())
    assert sorted(t["id"] for t in tasks) == sorted(IDS)
    for task in tasks:
        check(task)
    print("6/6 references PASS, 4/4 starters FAIL, 30/30 renderings, 120/120 template checks")


if __name__ == "__main__":
    main()

