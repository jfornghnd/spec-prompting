"""Exact BPE tokenizer fragmentation & density audit across all 22 formats on Inkling 2 Mini."""

from __future__ import annotations

import json
import math
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from formats.renderers import FORMAT_REGISTRY


def tokenize(text: str, url: str = "http://127.0.0.1:8099") -> list[int]:
    req = urllib.request.Request(
        f"{url}/tokenize",
        data=json.dumps({"content": text, "add_special": False}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())["tokens"]


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (dx * dy) if dx * dy > 0 else 0.0


def ranks(vals: list[float]) -> list[float]:
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(xs: list[float], ys: list[float]) -> float:
    return pearson(ranks(xs), ranks(ys))


def main():
    tasks = json.loads(Path("bench/tasks.json").read_text())
    recs = [json.loads(l) for l in Path("results/round1_direct.jsonl").read_text().splitlines() if l.strip()]

    screen_ids = {"algo_01", "algo_02", "bugfix_01", "bugfix_02", "refactor_01", "refactor_02", "agent_01", "agent_02"}
    pass8 = defaultdict(list)
    pass20 = defaultdict(list)
    for r in recs:
        pass20[r["format"]].append(1 if r["passed"] else 0)
        if r["task_id"] in screen_ids:
            pass8[r["format"]].append(1 if r["passed"] else 0)

    # Pre-tokenize starter codes to isolate pure spec tokens
    starter_toks = {}
    starter_chars = {}
    for t in tasks:
        sc = (t.get("starter_code") or "").strip()
        starter_toks[t["id"]] = len(tokenize(sc)) if sc else 0
        starter_chars[t["id"]] = len(sc)

    rows = []
    for fmt, fn in FORMAT_REGISTRY.items():
        tot_sys_tok = tot_usr_tok = tot_spec_tok = tot_spec_chars = tot_non_ascii = tot_high_id = 0
        for t in tasks:
            sp, up = fn(t)
            st = tokenize(sp)
            ut = tokenize(up)
            tot_sys_tok += len(st)
            tot_usr_tok += len(ut)
            spec_tok = max(1, len(ut) - starter_toks[t["id"]])
            spec_chr = max(1, len(up) - starter_chars[t["id"]])
            tot_spec_tok += spec_tok
            tot_spec_chars += spec_chr
            tot_non_ascii += sum(1 for ch in (sp + up) if ord(ch) > 127)
            # High-ID / rare tokens (>100k in vocab, excluding special >=200k)
            tot_high_id += sum(1 for tid in (st + ut) if 100000 <= tid < 200000)
        n = len(tasks)
        avg_sys = tot_sys_tok / n
        avg_usr = tot_usr_tok / n
        avg_spec_tok = tot_spec_tok / n
        avg_spec_chr = tot_spec_chars / n
        chars_per_tok = avg_spec_chr / avg_spec_tok
        avg_non_ascii = tot_non_ascii / n
        rare_pct = 100.0 * tot_high_id / max(1, tot_sys_tok + tot_usr_tok)
        p8 = 100.0 * sum(pass8[fmt]) / len(pass8[fmt]) if pass8[fmt] else None
        p20 = 100.0 * sum(pass20[fmt]) / len(pass20[fmt]) if len(pass20[fmt]) == 20 else None
        rows.append({
            "format": fmt,
            "pass8_pct": round(p8, 1) if p8 is not None else None,
            "pass20_pct": round(p20, 1) if p20 is not None else None,
            "avg_sys_tok": round(avg_sys, 1),
            "avg_usr_tok": round(avg_usr, 1),
            "avg_spec_tok": round(avg_spec_tok, 1),
            "avg_spec_chars": round(avg_spec_chr, 1),
            "spec_chars_per_tok": round(chars_per_tok, 2),
            "non_ascii_chars": round(avg_non_ascii, 1),
            "rare_tok_pct": round(rare_pct, 2),
        })

    rows.sort(key=lambda r: (r["pass8_pct"] or 0, r["spec_chars_per_tok"]), reverse=True)
    print(f"{'FORMAT':22s} {'P8%':6s} {'P20%':6s} {'SysT':6s} {'SpecT':6s} {'SpecCh':7s} {'Ch/Tok':6s} {'NonAsc':6s} {'Rare%':6s}")
    print("-" * 82)
    for r in rows:
        p20s = f"{r['pass20_pct']:5.1f}" if r["pass20_pct"] is not None else "    -"
        print(
            f"{r['format']:22s} {r['pass8_pct']:5.1f}  {p20s}  {r['avg_sys_tok']:5.1f}  {r['avg_spec_tok']:5.1f}  "
            f"{r['avg_spec_chars']:6.0f}  {r['spec_chars_per_tok']:5.2f}  {r['non_ascii_chars']:5.1f}  {r['rare_tok_pct']:5.2f}"
        )

    # Correlations against 8-task pass rate
    y = [r["pass8_pct"] for r in rows]
    print("\n=== CORRELATIONS WITH 8-TASK PASS RATE (N=22 formats) ===")
    for col in ["avg_sys_tok", "avg_spec_tok", "avg_spec_chars", "spec_chars_per_tok", "non_ascii_chars", "rare_tok_pct"]:
        x = [r[col] for r in rows]
        print(f"  {col:20s}: Pearson r={pearson(x, y):+.3f}  Spearman rho={spearman(x, y):+.3f}")

    out_path = Path("probe/tokenize_audit_results.json")
    out_path.write_text(json.dumps(rows, indent=2))
    print(f"\nSaved -> {out_path}")


if __name__ == "__main__":
    main()
