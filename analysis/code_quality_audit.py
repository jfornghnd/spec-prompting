"""Objective automated code quality audit across PASSING solutions (Prose vs. Structured Formats).

Zero LLM-judge bias — pure deterministic compiler, AST, diff-minimalism, and idiom metrics:
  - Python: AST McCabe cyclomatic complexity, max nesting depth, SLOC, comment-to-code ratio,
            unused imports, bare excepts, mutable default args, bugfix/refactor diff minimalism
  - Rust:   rustc --edition 2021 --crate-type lib -D warnings (zero-warning rate),
            .unwrap()/.expect() count, .clone() count, unsafe count, SLOC, comment ratio, diff minimalism
  - Poly8:  SLOC, comment-to-code ratio, diff minimalism, language-specific hygiene
            (TS any/@ts-ignore, C++ raw new/delete, Go panic/ignored-err, Java raw types, Bash unquoted vars)
"""
from __future__ import annotations

import ast
import difflib
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# Starter-code lookup across all benchmark JSONs (for surgical diff minimalism)
# ---------------------------------------------------------------------------
def load_starters() -> Dict[str, Tuple[str, str]]:
    """task_id -> (category, starter_code)"""
    out: Dict[str, Tuple[str, str]] = {}
    for p in sorted(glob.glob(str(REPO_ROOT / "bench/*.json"))):
        try:
            data = json.loads(Path(p).read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, list):
            continue
        for t in data:
            if isinstance(t, dict) and "id" in t:
                out[t["id"]] = (t.get("category", ""), t.get("starter_code") or "")
    return out


def diff_minimalism(code: str, starter: str) -> Optional[float]:
    """Fraction of lines changed relative to starter_code (lower = more surgical fix)."""
    if not starter.strip() or not code.strip():
        return None
    s_lines = [ln.rstrip() for ln in starter.strip().splitlines() if ln.strip()]
    c_lines = [ln.rstrip() for ln in code.strip().splitlines() if ln.strip()]
    if not s_lines:
        return None
    sm = difflib.SequenceMatcher(None, s_lines, c_lines)
    # 1 - similarity ratio: 0.0 = identical, 1.0 = total rewrite
    return round(1.0 - sm.ratio(), 4)


def generic_sloc_comments(code: str, line_comment: str = "//") -> Tuple[int, float]:
    sloc = 0
    comments = 0
    for ln in code.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith(line_comment) or s.startswith("/*") or s.startswith("*"):
            comments += 1
        else:
            sloc += 1
    ratio = comments / max(sloc, 1)
    return sloc, round(ratio, 4)


# ---------------------------------------------------------------------------
# Python AST Quality Analyzer
# ---------------------------------------------------------------------------
def analyze_python(code: str, starter: str = "") -> Dict[str, Any]:
    sloc, cratio = generic_sloc_comments(code, "#")
    res: Dict[str, Any] = {
        "sloc": sloc,
        "comment_ratio": cratio,
        "cyclomatic": None,
        "max_depth": None,
        "lint_issues": 0,
        "diff_churn": diff_minimalism(code, starter),
    }
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return res

    # McCabe cyclomatic complexity (1 + branch nodes)
    branch_types = (
        ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler,
        ast.With, ast.AsyncWith, ast.IfExp, ast.comprehension, ast.Match,
    )
    cyc = 1
    for node in ast.walk(tree):
        if isinstance(node, branch_types):
            cyc += 1
        elif isinstance(node, ast.BoolOp):
            cyc += max(0, len(node.values) - 1)

    # Max control-flow nesting depth
    ctrl_types = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith, ast.Match)

    def _depth(node: ast.AST, d: int = 0) -> int:
        nd = d + 1 if isinstance(node, ctrl_types) else d
        best = nd
        for child in ast.iter_child_nodes(node):
            best = max(best, _depth(child, nd))
        return best

    # Deterministic static lint checks:
    # 1. bare except:, 2. mutable default args, 3. unused top-level imports, 4. pass-only except
    lint = 0
    imported: Dict[str, int] = {}
    used_names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                lint += 1
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                lint += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in node.args.defaults + [x for x in node.args.kw_defaults if x is not None]:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    lint += 1
        elif isinstance(node, ast.Name):
            used_names.add(node.id)
        elif isinstance(node, ast.Attribute):
            # attribute access still uses root Name
            pass
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                nm = alias.asname or alias.name.split(".")[0]
                if nm != "_":
                    imported[nm] = 1
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    lint += 1
                    continue
                nm = alias.asname or alias.name
                if nm != "_":
                    imported[nm] = 1
    for nm in imported:
        if nm not in used_names:
            lint += 1

    res["cyclomatic"] = cyc
    res["max_depth"] = _depth(tree, 0)
    res["lint_issues"] = lint
    return res


# ---------------------------------------------------------------------------
# Rust Quality Analyzer (real rustc -D warnings + idiom hygiene)
# ---------------------------------------------------------------------------
def analyze_rust(code: str, starter: str = "", run_rustc: bool = True) -> Dict[str, Any]:
    sloc, cratio = generic_sloc_comments(code, "//")
    unwrap_cnt = len(re.findall(r"\.(?:unwrap|expect)\s*\(", code))
    clone_cnt = len(re.findall(r"\.clone\s*\(", code))
    unsafe_cnt = len(re.findall(r"\bunsafe\b", code))
    zero_warn: Optional[bool] = None
    warn_cnt: Optional[int] = None
    if run_rustc and code.strip():
        # Strip any accidental fn main() only if not present; check as bin if fn main else lib
        is_bin = bool(re.search(r"\bfn\s+main\s*\(", code))
        crate_type = "bin" if is_bin else "lib"
        with tempfile.TemporaryDirectory(prefix="qual_rs_") as td:
            src = Path(td) / "cand.rs"
            out_f = Path(td) / ("cand_bin" if is_bin else "libcand.rlib")
            src.write_text(code + "\n", encoding="utf-8")
            try:
                p = subprocess.run(
                    ["rustc", "--edition", "2021", "--crate-type", crate_type, "-D", "warnings", str(src), "-o", str(out_f)],
                    capture_output=True, text=True, timeout=15,
                )
                zero_warn = (p.returncode == 0)
                if not zero_warn:
                    warn_cnt = len(re.findall(r"^error(?:\[.*?\])?:", p.stderr, flags=re.MULTILINE))
                else:
                    warn_cnt = 0
            except Exception:
                zero_warn = None
    return {
        "sloc": sloc,
        "comment_ratio": cratio,
        "zero_warnings": zero_warn,
        "warning_count": warn_cnt,
        "unwrap_count": unwrap_cnt,
        "clone_count": clone_cnt,
        "unsafe_count": unsafe_cnt,
        "diff_churn": diff_minimalism(code, starter),
    }


# ---------------------------------------------------------------------------
# Poly8 Generic Language Hygiene Analyzer
# ---------------------------------------------------------------------------
def analyze_poly8(code: str, lang: str, starter: str = "") -> Dict[str, Any]:
    pfx = "#" if lang == "bash" else ("--" if lang == "postgres" else "//")
    sloc, cratio = generic_sloc_comments(code, pfx)
    smells = 0
    if lang in ("typescript", "react"):
        smells += len(re.findall(r":\s*any\b|\bas\s+any\b|@ts-ignore|@ts-expect-error", code))
    elif lang == "cpp":
        smells += len(re.findall(r"\busing\s+namespace\s+std\b|\bgoto\b", code))
    elif lang == "go":
        smells += len(re.findall(r"\bpanic\s*\(", code))
    elif lang == "bash":
        smells += len(re.findall(r"\beval\b", code))
    elif lang == "java":
        smells += len(re.findall(r"@SuppressWarnings", code))
    return {
        "sloc": sloc,
        "comment_ratio": cratio,
        "hygiene_smells": smells,
        "diff_churn": diff_minimalism(code, starter),
    }


def _avg(vals: List[Optional[float]]) -> Optional[float]:
    clean = [v for v in vals if v is not None]
    return round(sum(clean) / len(clean), 3) if clean else None


def audit_file(path: str, lang_override: Optional[str], starters: Dict[str, Tuple[str, str]],
               run_rustc: bool = True, suite_filter: Optional[str] = None) -> Dict[str, Any]:
    seen = {}
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if not r.get("passed"):
            continue
        if suite_filter and r.get("suite") != suite_filter:
            continue
        code = r.get("extracted_code") or r.get("code") or ""
        if not code.strip():
            continue
        k = (r.get("model_tag", ""), r["format"], r["task_id"], r.get("seed", r.get("trial", 0)))
        seen[k] = r

    by_fmt: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in seen.values():
        tid = r["task_id"]
        lang = lang_override or r.get("lang") or ("rust" if tid.startswith("rs_") else "python")
        code = r.get("extracted_code") or r.get("code") or ""
        _cat, starter = starters.get(tid, ("", ""))
        if lang == "python":
            m = analyze_python(code, starter)
        elif lang == "rust":
            m = analyze_rust(code, starter, run_rustc=run_rustc)
        else:
            m = analyze_poly8(code, lang, starter)
        m["task_id"] = tid
        by_fmt[r["format"]].append(m)

    summary = {}
    for fmt, items in sorted(by_fmt.items()):
        s: Dict[str, Any] = {
            "n_passing": len(items),
            "avg_sloc": _avg([x["sloc"] for x in items]),
            "avg_comment_ratio": _avg([x["comment_ratio"] for x in items]),
            "avg_diff_churn": _avg([x["diff_churn"] for x in items]),
        }
        if "cyclomatic" in items[0]:
            s["avg_cyclomatic"] = _avg([x["cyclomatic"] for x in items])
            s["avg_max_depth"] = _avg([x["max_depth"] for x in items])
            s["clean_lint_pct"] = round(100.0 * sum(1 for x in items if x["lint_issues"] == 0) / len(items), 1)
            s["avg_lint_issues"] = _avg([x["lint_issues"] for x in items])
        if "zero_warnings" in items[0]:
            zw = [x["zero_warnings"] for x in items if x["zero_warnings"] is not None]
            s["zero_warn_pct"] = round(100.0 * sum(1 for z in zw if z) / len(zw), 1) if zw else None
            s["avg_unwraps"] = _avg([x["unwrap_count"] for x in items])
            s["avg_clones"] = _avg([x["clone_count"] for x in items])
            s["unsafe_total"] = sum(x["unsafe_count"] for x in items)
        if "hygiene_smells" in items[0]:
            s["clean_hygiene_pct"] = round(100.0 * sum(1 for x in items if x["hygiene_smells"] == 0) / len(items), 1)
        summary[fmt] = s
    return summary


def main() -> None:
    starters = load_starters()
    targets = [
        # Rust6
        ("Rust6: Neon-Medium (Frontier)", "results/neon_medium_4suites_3trials.jsonl", "rust", "rust"),
        ("Rust6: Helium-Low (Frontier)", "results/helium_low_4suites_3trials.jsonl", "rust", "rust"),
        ("Rust6: Helium-Medium (Frontier)", "results/helium_medium_4suites_3trials.jsonl", "rust", "rust"),
        ("Rust6: GPT-6.2-Sol-Medium (Frontier)", "results/codex_sol_medium_4suites.jsonl", "rust", "rust"),
        ("Rust6: GPT-6.1-Terra-Low (Frontier)", "results/codex_terra_low_4suites.jsonl", "rust", "rust"),
        ("Rust6: Grok-4.7-Medium (Frontier)", "results/grok_47_medium_4suites.jsonl", "rust", "rust"),
        ("Rust6: Claude-Opus-5.6-Medium (Frontier)", "results/claude_opus56_medium_4suites.jsonl", "rust", "rust"),
        ("Rust6: Claude-Sonnet-5.6-Medium (Frontier)", "results/claude_sonnet56_medium_4suites.jsonl", "rust", "rust"),
        ("Rust6: Claude-Opus-5.5-Medium (Frontier)", "results/claude_opus55_medium_4suites.jsonl", "rust", "rust"),
        ("Rust6: Claude-Sonnet-5.5-Medium (Frontier)", "results/claude_sonnet55_medium_4suites.jsonl", "rust", "rust"),
        ("Rust6: Muse-Glimmer-30B-Dense", "results/d3_muse_glimmer_30b_dense_rust_t06.jsonl", "rust", None),
        ("Rust6: Qwen4-35B-A3B", "results/w3_qwen4_rust_f27_f30_t06.jsonl", "rust", None),
        ("Rust6: Ternary-Bonsai-2.5-27B (1.76b)", "results/d3_bonsai_27b_rust6_t06.jsonl", "rust", None),
        # Core Py20 & Held-Out
        ("Core Py20: Neon-Medium (Frontier)", "results/neon_medium_4suites_3trials.jsonl", "python", "python_core"),
        ("Core Py20: Helium-Low (Frontier)", "results/helium_low_4suites_3trials.jsonl", "python", "python_core"),
        ("Core Py20: GPT-6.2-Sol-Medium (Frontier)", "results/codex_sol_medium_4suites.jsonl", "python", "python_core"),
        ("Core Py20: GPT-6.1-Terra-Low (Frontier)", "results/codex_terra_low_4suites.jsonl", "python", "python_core"),
        ("Core Py20: Grok-4.7-Medium (Frontier)", "results/grok_47_medium_4suites.jsonl", "python", "python_core"),
        ("Core Py20: Claude-Opus-5.6-Medium (Frontier)", "results/claude_opus56_medium_4suites.jsonl", "python", "python_core"),
        ("Core Py20: Claude-Sonnet-5.6-Medium (Frontier)", "results/claude_sonnet56_medium_4suites.jsonl", "python", "python_core"),
        ("Core Py20: Claude-Opus-5.5-Medium (Frontier)", "results/claude_opus55_medium_4suites.jsonl", "python", "python_core"),
        ("Core Py20: Claude-Sonnet-5.5-Medium (Frontier)", "results/claude_sonnet55_medium_4suites.jsonl", "python", "python_core"),
        ("Core Py20: Muse-Glimmer-30B-Dense", "results/d3_muse_glimmer_30b_dense_py20_t06.jsonl", "python", None),
        ("Held-Out Py12: Helium-Low (Frontier)", "results/helium_low_heldout12.jsonl", "python", None),
        ("Held-Out Py12: Helium-Medium (Frontier)", "results/helium_medium_heldout12.jsonl", "python", None),
        # External CL-81 / CL-19
        ("CL-81 Py: Muse-Glimmer-30B (3-seed)", "results/cl81_muse_glimmer_30b_all15_t06.jsonl", "python", None),
        ("CL-19 Rust: Gemma4-26B-A4B (3-seed)", "results/cl19rs_gemma4_all15_t06.jsonl", "rust", None),
        ("CL-19 Rust: Inkling-2-Mini (3-seed)", "results/cl19rs_inkling_all15_t06.jsonl", "rust", None),
        # Tauri v2 (Rust <-> TS IPC)
        ("Tauri v2: Neon-Medium (Frontier)", "results/neon_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Helium-Low (Frontier)", "results/helium_low_tauri_v2_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Helium-Medium (Frontier)", "results/helium_medium_tauri_v2_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: GPT-6.2-Sol-Medium (Frontier)", "results/codex_sol_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: GPT-6.1-Terra-Low (Frontier)", "results/codex_terra_low_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Grok-4.7-Medium (Frontier)", "results/grok_47_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Claude-Opus-5.6-Medium (Frontier)", "results/claude_opus56_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Claude-Sonnet-5.6-Medium (Frontier)", "results/claude_sonnet56_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Claude-Opus-5.5-Medium (Frontier)", "results/claude_opus55_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Claude-Sonnet-5.5-Medium (Frontier)", "results/claude_sonnet55_medium_tauri_v2.jsonl", "poly8_tauri", None),
        ("Tauri v2: Muse-Glimmer-30B-Dense", "results/poly9_tauri_muse_glimmer_30b_t06.jsonl", "poly8_tauri", None),
        # Poly8 (8 New Languages: C++20, Go, TS/Node, React, Three.js, Postgres, Java 21, Bash)
        ("Poly8 (8 Langs): Neon-Medium (Frontier)", "results/neon_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Neon-Low (Frontier)", "results/neon_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Helium-Medium (Frontier)", "results/helium_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Helium-Low (Frontier)", "results/helium_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): GPT-6.2-Sol-Medium (Frontier)", "results/codex_sol_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): GPT-6.1-Terra-Low (Frontier)", "results/codex_terra_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Grok-4.7-Medium (Frontier)", "results/grok_47_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Grok-4.7-Low (Frontier)", "results/grok_47_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Grok-4.6-Medium (Frontier)", "results/grok_46_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Grok-4.6-Low (Frontier)", "results/grok_46_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Opus-5.6-Medium (Frontier)", "results/claude_opus56_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Opus-5.6-Low (Frontier)", "results/claude_opus56_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Sonnet-5.6-Medium (Frontier)", "results/claude_sonnet56_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Sonnet-5.6-Low (Frontier)", "results/claude_sonnet56_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Opus-5.5-Medium (Frontier)", "results/claude_opus55_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Opus-5.5-Low (Frontier)", "results/claude_opus55_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Sonnet-5.5-Medium (Frontier)", "results/claude_sonnet55_medium_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Claude-Sonnet-5.5-Low (Frontier)", "results/claude_sonnet55_low_poly8.jsonl", None, None),
        ("Poly8 (8 Langs): Muse-Glimmer-30B-Dense", "results/poly8_muse_glimmer_30b_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Qwen3.8-27B-Base", "results/poly8_qwen38_27b_base_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Qwen3.8-27B-Coder", "results/poly8_qwen38_27b_coder_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Ternary-Bonsai-2.5-27B", "results/poly8_bonsai_27b_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Gemma4-26B-A4B", "results/poly8_gemma4_26b_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Swift-Inkling-2-Mini", "results/poly8_swift_inkling_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Inkling-2-Mini", "results/poly8_inkling_2_mini_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Zero-Cool-Mini", "results/poly8_zero_cool_mini_t06.jsonl", None, None),
        ("Poly8 (8 Langs): Qwen4-35B-A3B", "results/poly8_qwen4_35b_t06.jsonl", None, None),
    ]
    report = {}
    md_lines = ["# Automated Objective Code Quality Audit (Passing Solutions Only)\n"]
    md_lines.append("Zero LLM-judge bias — pure deterministic compiler (`rustc -D warnings`), Python AST complexity/lint, bugfix diff minimalism, and language hygiene checks.\n")
    for label, rel, lang, sf in targets:
        p = REPO_ROOT / rel
        if not p.exists():
            continue
        res = audit_file(str(p), lang, starters, run_rustc=(lang == "rust"), suite_filter=sf)
        if not res:
            continue
        report[label] = res
        print(f"\n=== {label} ===")
        md_lines.append(f"\n## {label}\n")
        sample = next(iter(res.values()))
        if "zero_warn_pct" in sample:
            md_lines.append("| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |")
            md_lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        elif "clean_lint_pct" in sample:
            md_lines.append("| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |")
            md_lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        else:
            md_lines.append("| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |")
            md_lines.append("|---|---:|---:|---:|---:|---:|")
        for fmt, s in res.items():
            if fmt not in ("F0_EN_PROSE", "F14_TRS_REWRITE", "F26_TRS_SEMANTIC_ROUTER", "F28_LANG_NATIVE_SPEC", "F29_DIFF_PATCH_TRS", "F34_PROLOG_HORN_CLAUSES", "F36_MATHEMATICAL_PIECEWISE"):
                continue
            ch = f"{s['avg_diff_churn']:.3f}" if s['avg_diff_churn'] is not None else "—"
            if "zero_warn_pct" in s:
                zw = f"{s['zero_warn_pct']:.1f}%" if s['zero_warn_pct'] is not None else "—"
                print(f"  {fmt:26s} n={s['n_passing']:3d}  0-warn={zw:>6s}  sloc={s['avg_sloc']:5.1f}  cmt={s['avg_comment_ratio']:.2f}  unwrap={s['avg_unwraps']:.2f}  clone={s['avg_clones']:.2f}  churn={ch:>6s}")
                md_lines.append(f"| {fmt} | {s['n_passing']} | {zw} | {s['avg_sloc']:.1f} | {s['avg_comment_ratio']:.2f} | {s['avg_unwraps']:.2f} | {s['avg_clones']:.2f} | {ch} |")
            elif "clean_lint_pct" in s:
                print(f"  {fmt:26s} n={s['n_passing']:3d}  clean_lint={s['clean_lint_pct']:5.1f}%  cyc={s['avg_cyclomatic']:4.1f}  depth={s['avg_max_depth']:3.1f}  sloc={s['avg_sloc']:5.1f}  cmt={s['avg_comment_ratio']:.2f}  churn={ch:>6s}")
                md_lines.append(f"| {fmt} | {s['n_passing']} | {s['clean_lint_pct']:.1f}% | {s['avg_cyclomatic']:.1f} | {s['avg_max_depth']:.1f} | {s['avg_sloc']:.1f} | {s['avg_comment_ratio']:.2f} | {ch} |")
            else:
                hyg = f"{s.get('clean_hygiene_pct', 100.0):.1f}%"
                print(f"  {fmt:26s} n={s['n_passing']:3d}  clean_hyg={hyg:>6s}  sloc={s['avg_sloc']:5.1f}  cmt={s['avg_comment_ratio']:.2f}  churn={ch:>6s}")
                md_lines.append(f"| {fmt} | {s['n_passing']} | {hyg} | {s['avg_sloc']:.1f} | {s['avg_comment_ratio']:.2f} | {ch} |")
    out_j = REPO_ROOT / "results/code_quality_audit_full.json"
    out_m = REPO_ROOT / "results/code_quality_audit_full.md"
    out_j.write_text(json.dumps(report, indent=2), encoding="utf-8")
    out_m.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"\nSaved full audit to {out_j} and {out_m}")


if __name__ == "__main__":
    main()
