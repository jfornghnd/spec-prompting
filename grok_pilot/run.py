import concurrent.futures as cf
import json
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "v2"))
from fact_renderer import SHARED_SYSTEM_PROMPT as SYSTEM
from fact_renderer import (
    render_track1_arm,
    validate_track1_task,
)


def v2jobs():
    for f in sorted((ROOT.parent / "v2/tasks").glob("track1*.json")):
        for t in json.loads(f.read_text()):
            assert not validate_track1_task(t), t["id"]
            for arm in ["E5", "F26", "Pfull"]:
                p = render_track1_arm(t, "E5" if arm == "Pfull" else arm)[1]
                if arm == "F26":
                    from fact_renderer import E5_LEGEND

                    p = p.replace("[SIG]", E5_LEGEND + "\n\n[SIG]", 1)
                if arm == "Pfull":
                    head, sep, tail = p.partition("Starter Code:")
                    head = re.sub(r"(?m)^(?:\d+\. |- )?\[\w+\] |^- ", "", head)
                    p = (
                        " ".join(
                            head.replace("```python", "").replace("```", "").split()
                        )
                        + "\n"
                        + sep
                        + tail
                    )
                yield t["id"], arm, p, t["test_code"], True


def grade(code, tests):
    cmd = [
        "bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib",
        "/lib64",
        "--tmpfs",
        "/tmp",
        "--chdir",
        "/tmp",
        "--clearenv",
        "/usr/bin/python",
        "-IS",
        "-",
    ]
    try:
        r = subprocess.run(
            cmd,
            input=code + "\n" + tests + '\nprint("GRADING_DONE")',
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        return r.returncode == 0 and r.stdout.strip().endswith(
            "GRADING_DONE"
        ), r.stderr[-400:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


def run(job):
    tid, arm, p, tests, fixed = job
    p = (
        "Do NOT call any tools, read files, search the workspace, or run shell commands. Answer in a single turn. "
        + SYSTEM
        + "\n\n"
        + p
    )
    row = {"task": tid, "arm": arm, "prompt": p, "fixed": fixed, "start": time.time()}
    with tempfile.TemporaryDirectory() as d:
        cmd = [
            "grok",
            "-m",
            "grok-4.7",
            "--reasoning-effort",
            "medium",
            "--verbatim",
            "--output-format",
            "json",
            "--cwd",
            d,
            "--no-memory",
            "--no-subagents",
            "--disable-web-search",
            "--max-turns",
            "1",
            "--tools",
            "",
        ]
        if fixed:
            cmd.extend(["--system-prompt", SYSTEM])
        try:
            r = subprocess.run(
                cmd + ["-p", p],
                cwd=d,
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
            row["elapsed"] = round(time.time() - row["start"], 3)
            if r.returncode and not r.stdout.strip().startswith("{"):
                raise ValueError((r.stderr + r.stdout)[-500:])
            obj = json.loads(r.stdout)
            txt = obj.get("text") or obj.get("result")
            if not txt:
                raise ValueError(str(obj)[-400:])
            row.update(
                usage=obj["usage"],
                cost=obj.get("total_cost_usd"),
                response=txt,
                turns=obj.get("num_turns"),
            )
            row["cli_error"] = bool(obj.get("is_error"))
            code = re.search(r"```(?:python|py)?\s*\n(.*?)```", txt, re.DOTALL)
            row["passed"], row["failure"] = grade(code[1] if code else txt, tests)
        except subprocess.TimeoutExpired:
            row["error"] = "Grok CLI timeout after 600 seconds"
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            subprocess.SubprocessError,
        ) as exc:
            row["error"] = str(exc)[:500]
    return row


def batch(jobs, n):
    random.Random(1229).shuffle(jobs)
    file = ROOT / ("attempts.jsonl" if jobs[0][0].startswith("p1_") else "fresh.jsonl")
    done = (
        {(a["task"], a["arm"]) for a in map(json.loads, file.open())}
        if file.exists()
        else set()
    )
    jobs = [j for j in jobs if j[:2] not in done]
    print(len(jobs), "pending", flush=True)
    with cf.ThreadPoolExecutor(n) as pool:
        for fut in cf.as_completed([pool.submit(run, j) for j in jobs]):
            a = fut.result()
            with file.open("a") as f:
                print(json.dumps(a), file=f)
            print(
                a["task"],
                a["arm"],
                a.get("usage"),
                a.get("passed"),
                a.get("error"),
                flush=True,
            )


if __name__ == "__main__":
    jobs = list(v2jobs())
    batch(jobs[:1] if "smoke" in sys.argv else jobs, 8)
