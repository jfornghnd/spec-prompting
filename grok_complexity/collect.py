"""Opt-in, resumable CLI collection. Run one copy at a time."""

import json
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from tasks import ROOT, jobs
from run import run


def collect():
    ledger = ROOT / "attempts.jsonl"
    assigned = list(jobs())
    random.Random(3902).shuffle(assigned)
    for attempt in range(3):
        rows = list(map(json.loads, ledger.open())) if ledger.exists() else []
        by_key = {}
        for row in rows:
            by_key.setdefault((row["task"], row["arm"]), []).append(row)
        pending = []
        for job in assigned:
            prior = by_key.get(job[:2], [])
            if len(prior) != attempt:
                continue
            if not prior or prior[-1]["retryable"]:
                pending.append(job)
        if not pending:
            continue
        failed = 0
        with ThreadPoolExecutor(14) as pool, ledger.open("a") as out:
            it = iter(pending)
            active = {
                pool.submit(run, j) for j in [next(it, None) for _ in range(14)] if j
            }
            while active:
                fut = next(as_completed(active))
                active.remove(fut)
                row = fut.result()
                err = row.get("error", "").lower()
                row["retryable"] = bool(
                    err
                    and "response" not in row
                    and "timeout" not in err
                    and any(
                        s in err
                        for s in [
                            "rate limit",
                            "429",
                            "overloaded",
                            "connection",
                            "unavailable",
                            "capacity",
                            "gateway",
                            "network",
                            "502",
                            "503",
                        ]
                    )
                )
                row["attempt"] = attempt + 1
                failed = failed + 1 if err else 0
                print(json.dumps(row), file=out, flush=True)
                print(row["task"], row["arm"], row.get("passed"), err[:90], flush=True)
                if failed >= 5:
                    print("service pause", flush=True)
                    it = iter(())
                j = next(it, None)
                if j:
                    active.add(pool.submit(run, j))
        if len(list(map(json.loads, ledger.open()))) < len(rows) + len(pending):
            return
        if any(
            r["retryable"] and r["attempt"] == attempt + 1
            for r in map(json.loads, ledger.open())
        ):
            time.sleep(60)


if __name__ == "__main__":
    collect()
