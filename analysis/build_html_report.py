"""Build a standalone, zero-dependency, interactive HTML report:
PROMPT_FORMAT_PLAYBOOK.html

Computes every single cell directly from the raw JSONL datasets in results/
plus the audit summaries and the separate Grok pilot and complexity reports.
"""
from __future__ import annotations

import base64
import glob
import html
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
from formats.renderers import FORMAT_REGISTRY  # noqa: E402

RESULTS = REPO_ROOT / "results"
OUT_HTML = REPO_ROOT / "PROMPT_FORMAT_PLAYBOOK.html"

LANGUAGES = [
    ("python", "Python", "Core Py20 / CL-62"),
    ("rust", "Rust", "Rust6 (ed. 2021)"),
    ("tauri", "Tauri v2", "Rust <-> TS IPC"),
    ("cpp", "C++20", "GCC 13 + UBSan"),
    ("go", "Go", "Go 1.22 -race"),
    ("typescript", "TypeScript", "Strict TS + Node"),
    ("react", "React", "TSX + jsdom"),
    ("threejs", "Three.js", "3D Scene Logic"),
    ("postgres", "PostgreSQL", "PG 16 Live DB"),
    ("java", "Java 21", "OpenJDK 21"),
    ("bash", "Bash 5", "POSIX / Bash 5"),
    ("js", "JavaScript", "ES2022 Node"),
    ("sql", "SQLite SQL", "Declarative SQL"),
]

SHORT_FMT = {
    "F0_EN_PROSE": "Prose",
    "F3_HOARE_FORMAL": "F3 Hoare",
    "F5_MINJSON_NATIVE": "F5 MinJSON",
    "F14_TRS_REWRITE": "F14 TRS",
    "F14_PLUS_XML_CLEAN": "F14+XML",
    "F26_TRS_SEMANTIC_ROUTER": "F26 Router",
    "F27_TRS_POLYGLOT_V3": "F27 Polyglot",
    "F28_LANG_NATIVE_SPEC": "F28 Native",
    "F29_DIFF_PATCH_TRS": "F29 Diff-TRS",
    "F30_ULTRA_COMPACT_DENSE": "F30 Compact",
    "F31_HYBRID_NATIVE_TRS": "F31 Hybrid",
    "F32_CONTRACT_IR_SSA": "F32 SSA-IR",
    "F33_ADVERSARIAL_SPEC_TEST": "F33 Adv-Test",
    "F34_PROLOG_HORN_CLAUSES": "F34 Prolog",
    "F35_TABLE_TRUTH_MATRIX": "F35 TruthTbl",
    "F36_MATHEMATICAL_PIECEWISE": "F36 Piecewise",
}

BADGE_CODE = {
    "F0_EN_PROSE": "PROSE",
    "F3_HOARE_FORMAL": "F3",
    "F5_MINJSON_NATIVE": "F5",
    "F14_TRS_REWRITE": "F14",
    "F14_PLUS_XML_CLEAN": "F14x",
    "F26_TRS_SEMANTIC_ROUTER": "F26",
    "F27_TRS_POLYGLOT_V3": "F27",
    "F28_LANG_NATIVE_SPEC": "F28",
    "F29_DIFF_PATCH_TRS": "F29",
    "F30_ULTRA_COMPACT_DENSE": "F30",
    "F31_HYBRID_NATIVE_TRS": "F31",
    "F32_CONTRACT_IR_SSA": "F32",
    "F33_ADVERSARIAL_SPEC_TEST": "F33",
    "F34_PROLOG_HORN_CLAUSES": "F34",
    "F35_TABLE_TRUTH_MATRIX": "F35",
    "F36_MATHEMATICAL_PIECEWISE": "F36",
}

ALL_SPECS_CATALOG = [
    ("F0_EN_PROSE", "Baseline", "Baseline", "Standard natural-language English specification paragraph with function signature and examples (the control condition)."),
    ("F1_WIRE_OP", "Early Structured (F1–F7)", "Early Test", "Compact opcode-style wire table mapping symbolic operation tags (IN, OUT, OP, ERR) to terse clauses."),
    ("F2_EXEC_STUB", "Early Structured (F1–F7)", "Early Test", "Executable skeleton stub with inline TODO comments summarizing the required behavior."),
    ("F3_HOARE_FORMAL", "Early Structured (F1–F7)", "Strong / Niche", "Formal Hoare-logic triple contract specifying explicit Preconditions, Postconditions, and Loop/State Invariants; strong on 1.76-bit Bonsai CL-81 (+7.4 pp) and Qwen3-14B."),
    ("F4_SEXPR_AST", "Early Structured (F1–F7)", "Early Test", "Lisp-like S-expression abstract syntax tree encoding of types, branches, and return constraints."),
    ("F5_MINJSON_NATIVE", "Early Structured (F1–F7)", "Exploratory (JS)", "Flat, minified JSON object with fn, sig, rules, invariants, and cases keys — exploratory +2.6 pp (p = 0.41, n.s.) across all 15 local JS models (+20.4 pp on an earlier 3-model subset, cluster p = 0.375)."),
    ("F6_MATRIX_GATE", "Early Structured (F1–F7)", "Early Test", "Tabular truth-gate / condition-action matrix mapping input predicates to output states."),
    ("F7_SIGIL_PACK", "Early Structured (F1–F7)", "Early Test", "Dense ASCII sigil-prefixed line format (&, !, ?, ->) compressing constraints into minimal tokens."),
    ("F8_ALGEBRA_IR", "Exotic / Ultra-Compressed (F8–F15)", "Failed / Avoid", "Unicode mathematical-symbol algebra IR (∀, ∃, ⇒, ¬). Severely fragmented BPE tokenizers (1.72 ch/tok) and starved semantic experts (~50% collapse)."),
    ("F9_MICROCODE_IR", "Exotic / Ultra-Compressed (F8–F15)", "Failed / Avoid", "Alien ultra-compressed microcode shorthand (REG/OP/JMP style). Worst performer in the study (~37.5%) — proved over-compression destroys comprehension."),
    ("F10_BITPACK_U64", "Exotic / Ultra-Compressed (F8–F15)", "Failed / Avoid", "Packed uint64 hex flag masks and bitfield constraint tables. Cute but degraded comprehension (~62.5%) vs lossless human-readable ASCII."),
    ("F11_TENSOR_COO", "Exotic / Ultra-Compressed (F8–F15)", "Failed / Avoid", "Sparse coordinate (COO) tensor representation of rule indices and dependencies (~62.5%)."),
    ("F12_CODEX_WILD", "Exotic / Ultra-Compressed (F8–F15)", "Experimental", "Wild card hybrid mixing pseudo-assembly labels, pipe-delimited contracts, and terse state checks."),
    ("F13_PROLOG_HORN", "Exotic / Ultra-Compressed (F8–F15)", "Early Test", "First-generation Prolog Horn-clause prototype (later refined into the breakout F34_PROLOG_HORN_CLAUSES)."),
    ("F14_TRS_REWRITE", "Exotic / Ultra-Compressed (F8–F15)", "Top Winner", "Pure-ASCII Term-Rewriting System: PATTERN => ACTION rules, invariants, and explicit _|_ forbidden list. Dominates Inkling-2-Mini (+16.7 pp Py, 90% TDD), SQL (3x), C++20, and Optical Vision (+10 pp)."),
    ("F14_PLUS_XML_CLEAN", "Exotic / Ultra-Compressed (F8–F15)", "Strong / Niche", "F14 TRS wrapped in clean semantic XML section tags (<spec>, <rules>, <forbid>) without stripping inline code comments."),
    ("F15_CLAUDE_WILD", "Exotic / Ultra-Compressed (F8–F15)", "Failed / Avoid", "Stack-based macro-Forth RPN specification language. Fun orthogonal test, but too out-of-distribution (~50%)."),
    ("F16_XML_MINJSON_EXEC", "XML & Router Iterations (F16–F26)", "Iteration", "Combined XML envelopes with embedded MinJSON contracts and executable assertion blocks."),
    ("F17_MINJSON_SEMANTIC", "XML & Router Iterations (F16–F26)", "Iteration", "MinJSON augmented with a plain-English semantic summary field to keep prose experts engaged."),
    ("F18_TRS_XML", "XML & Router Iterations (F16–F26)", "Iteration", "Early XML-tagged TRS variant used to ablate tag overhead vs bare ASCII brackets."),
    ("F19_HOARE_ASCII", "XML & Router Iterations (F16–F26)", "Iteration", "Pure-ASCII Hoare contract replacing Unicode logic glyphs with ASCII equivalents (ALL, EXISTS, =>)."),
    ("F20_XML_MINJSON_V2", "XML & Router Iterations (F16–F26)", "Iteration", "Refined XML + MinJSON schema with explicit starter-code preservation boundaries."),
    ("F21_TRS_STATEFUL", "XML & Router Iterations (F16–F26)", "Iteration", "State-machine TRS explicitly tracking STATE_IN -> STATE_OUT transitions for stateful/agent tasks."),
    ("F22_HOARE_ASCII_CLEAN", "XML & Router Iterations (F16–F26)", "Iteration", "Cleaned ASCII Hoare contract removing comment-ban instructions that had hurt code readability."),
    ("F23_ROUTER_OPT_TRS", "XML & Router Iterations (F16–F26)", "Iteration", "First MoE-router-informed TRS designed from static embedding projections before live 48-layer tracing."),
    ("F24_TRS_ADAPTIVE", "XML & Router Iterations (F16–F26)", "Iteration", "Category-adaptive TRS switching headers dynamically across algo, bugfix, refactor, and agent tasks."),
    ("F25_TRS_CLEAN_SYS", "XML & Router Iterations (F16–F26)", "Iteration", "Minimal system-prompt TRS ablation testing zero system boilerplate vs explicit role framing."),
    ("F26_TRS_SEMANTIC_ROUTER", "XML & Router Iterations (F16–F26)", "Top Winner (Frontier)", "Pure-ASCII [SIG]/[GOAL]/[R#] ~> transition spec + [FORBID]. Cuts frontier Poly8 thinking tokens on 15/19 reasoning tiers (14 Holm) and output on 17/20 (15 Holm) at -0.38 pp (95% CI [-1.25, +0.44]); underperforms Prose on complex local Track 1 tasks."),
    ("F27_TRS_POLYGLOT_V3", "Frontier & Experimental (F27–F36)", "Strong / Niche", "Polyglot TRS calibrated for tight thinking budgets — beat Prose by +20.0 pp at b=384 thinking tokens on Inkling-2-Mini."),
    ("F28_LANG_NATIVE_SPEC", "Frontier & Experimental (F27–F36)", "Top Winner", "Embeds the full contract inside native doc-comments (///, JSDoc, GoDoc) + typed stub + examples. Tied #1 on V2 Track 1 pilot (98.1%, within 1 pass of Prose 96.3%) and level with M_PLUS Markdown on CL-53 (67.2% excl. Swift truncation)."),
    ("F29_DIFF_PATCH_TRS", "Frontier & Experimental (F27–F36)", "Top Winner", "Separates [STARTER] from [DEFECT_CONSTRAINTS: MUST / MUST_NOT / PRESERVE]. Useful for starter-code bugfixes/refactors (small pooled diff-churn reduction); avoid on pure-dense Qwen2.5-Coder-14B Rust."),
    ("F30_ULTRA_COMPACT_DENSE", "Frontier & Experimental (F27–F36)", "Strong / Niche", "Lossless ultra-compact pure-ASCII density stress test. Hit 94.4% Inkling Rust & 91.4% Muse CL-62, but lagged slightly on verbose multi-invariant Python."),
    ("F31_HYBRID_NATIVE_TRS", "Frontier & Experimental (F27–F36)", "Strong / Niche", "Hybrid pairing a native language signature/docblock with compact inline TRS rewrite rules; tied #1 on Bonsai Py20 (+15.0 pp)."),
    ("F32_CONTRACT_IR_SSA", "Frontier & Experimental (F27–F36)", "Strong / Niche", "Static Single Assignment (SSA) intermediate-representation contract with numbered immutable bindings; won Qwen3-8B CL-62 Python (+16.1 pp, p = 0.0059)."),
    ("F33_ADVERSARIAL_SPEC_TEST", "Frontier & Experimental (F27–F36)", "Strong / Niche", "Spec framed around explicit adversarial edge-case assertions and counter-examples that candidate code must survive."),
    ("F34_PROLOG_HORN_CLAUSES", "Frontier & Experimental (F27–F36)", "Top Winner", "Refined declarative Prolog Horn clauses (head :- guard1, guard2.). Pooled +12.9 pp (p = 0.0051) on 4B–8B models, #1 on React (+5.6 pp local), and tied #1 on Muse Tauri v2 (77.8%)."),
    ("F35_TABLE_TRUTH_MATRIX", "Frontier & Experimental (F27–F36)", "Strong / Niche", "Markdown condition-outcome truth table enumerating every input partition and edge case; #1 on Qwen3-4B CL-62 (+22.6 pp, p = 0.0007)."),
    ("F36_MATHEMATICAL_PIECEWISE", "Frontier & Experimental (F27–F36)", "Niche (Short Py)", "Pure-ASCII mathematical piecewise spec + invariant footer. +10.7 pp vs P_RAW on 4B–8B CL-53 (p=0.027; +2.5 pp vs M_PLUS Markdown, n.s.); underperforms Prose on complex local Track 1 (-13.9 to -26.9 pp) and increases Claude-Sonnet thinking (+15-17%)."),
    ("OPTICAL_PNG_BMP", "Multimodal Optical Vision", "Experimental", "Prompt text rendered into PNG vs uncompressed BMP images across 4 local VLM variants. All 232 PNG/BMP pairs produced 100% identical binary pass/fail outcomes; Optical F14 beat Optical Prose +10.0 pp (85% vs 75%) on Muse-Glimmer-VL."),
]


def load_rows(
    files: List[str],
    suite_filter: Optional[str] = None,
    lang_filter: Optional[str] = None,
    exclude_prefix: Optional[str] = None,
) -> List[Dict[str, Any]]:
    seen: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    for fn in files:
        p = RESULTS / fn
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("finish_reason") == "error":
                continue
            if suite_filter and r.get("suite") != suite_filter:
                continue
            if lang_filter:
                rl = r.get("lang") or ""
                if rl != lang_filter:
                    continue
            tid = r.get("task_id", "")
            if exclude_prefix and tid.startswith(exclude_prefix):
                continue
            k = (
                r.get("model_tag", ""),
                r.get("format", ""),
                tid,
                r.get("seed", r.get("trial", 0)),
            )
            seen[k] = r
    return list(seen.values())


def summarize_cell(rows: List[Dict[str, Any]], is_frontier: bool = False) -> Optional[Dict[str, Any]]:
    if not rows:
        return None
    by_f: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_f[r["format"]].append(r)
    if "F0_EN_PROSE" not in by_f:
        return None

    stats: Dict[str, Dict[str, Any]] = {}
    for f, rs in by_f.items():
        n = len(rs)
        p = sum(1 for r in rs if r.get("passed"))
        th_vals = [r.get("thinking_tokens", r.get("reasoning_chars", 0)) or 0 for r in rs]
        ot_vals = [r.get("output_tokens", r.get("completion_tokens", 0)) or 0 for r in rs]
        el_vals = [r.get("elapsed_s", 0) or 0 for r in rs]
        stats[f] = {
            "fmt": f,
            "short": SHORT_FMT.get(f, f),
            "code": BADGE_CODE.get(f, f),
            "passed": p,
            "n": n,
            "rate": round(100.0 * p / n, 1),
            "avg_think": round(sum(th_vals) / n, 0),
            "avg_out": round(sum(ot_vals) / n, 0),
            "avg_s": round(sum(el_vals) / n, 1),
        }

    prose = stats["F0_EN_PROSE"]
    struct_cands = [s for f, s in stats.items() if f != "F0_EN_PROSE"]
    if not struct_cands:
        return None

    # Best structured format: highest pass rate; tie-break by lowest thinking tokens, then lowest output tokens, then canonical priority
    prio = {
        "F28_LANG_NATIVE_SPEC": 0,
        "F26_TRS_SEMANTIC_ROUTER": 1,
        "F14_TRS_REWRITE": 2,
        "F29_DIFF_PATCH_TRS": 3,
        "F34_PROLOG_HORN_CLAUSES": 4,
        "F36_MATHEMATICAL_PIECEWISE": 5,
        "F5_MINJSON_NATIVE": 6,
    }
    struct_cands.sort(
        key=lambda s: (
            -s["rate"],
            s["avg_think"] if s["avg_think"] > 0 else 999999,
            s["avg_out"] if s["avg_out"] > 0 else 999999,
            prio.get(s["fmt"], 99),
        )
    )
    best_s = struct_cands[0]
    delta_pp = round(best_s["rate"] - prose["rate"], 1)
    think_delta_pct: Optional[float] = None
    if prose["avg_think"] > 0 and best_s["avg_think"] > 0:
        think_delta_pct = round(100.0 * (best_s["avg_think"] - prose["avg_think"]) / prose["avg_think"], 1)
    lat_delta_pct: Optional[float] = None
    if prose["avg_s"] > 0 and best_s["avg_s"] > 0:
        lat_delta_pct = round(100.0 * (best_s["avg_s"] - prose["avg_s"]) / prose["avg_s"], 1)
    out_delta_pct: Optional[float] = None
    if prose["avg_out"] > 0 and best_s["avg_out"] > 0:
        out_delta_pct = round(100.0 * (best_s["avg_out"] - prose["avg_out"]) / prose["avg_out"], 1)

    # Recommendation logic:
    # - If best structured beats Prose (> 0 pp): recommend best structured
    # - If tied (== 0 pp) and frontier/thinking model with thinking savings (< -1%): recommend best structured (efficiency win!)
    # - If tied (== 0 pp) and non-thinking with >0% pass rate: recommend best structured (or tie)
    # - If Prose beats all structured (< 0 pp): honestly recommend Prose!
    if delta_pp > 0:
        rec = best_s
        verdict = "win"
    elif delta_pp == 0 and best_s["rate"] > 0 and (think_delta_pct is not None and think_delta_pct <= -1.0):
        rec = best_s
        verdict = "pareto"
    elif delta_pp == 0 and best_s["rate"] > 0:
        rec = best_s
        verdict = "tie"
    elif delta_pp == 0 and best_s["rate"] == 0:
        rec = prose
        verdict = "floor"
    else:
        rec = prose
        verdict = "prose"

    all_sorted = sorted(stats.values(), key=lambda s: (-s["rate"], s["avg_think"], s["avg_out"]))
    return {
        "verdict": verdict,
        "rec_fmt": rec["fmt"],
        "rec_short": rec["short"],
        "rec_code": rec["code"],
        "rec_rate": rec["rate"],
        "prose_rate": prose["rate"],
        "best_struct_fmt": best_s["fmt"],
        "best_struct_short": best_s["short"],
        "best_struct_code": best_s["code"],
        "best_struct_rate": best_s["rate"],
        "delta_pp": delta_pp,
        "think_delta_pct": think_delta_pct,
        "lat_delta_pct": lat_delta_pct,
        "out_delta_pct": out_delta_pct,
        "prose_think": prose["avg_think"],
        "best_think": best_s["avg_think"],
        "prose_out": prose["avg_out"],
        "best_out": best_s["avg_out"],
        "prose_s": prose["avg_s"],
        "best_s": best_s["avg_s"],
        "n_total": sum(s["n"] for s in stats.values()),
        "all_formats": all_sorted,
    }


def build_model_matrix() -> List[Dict[str, Any]]:
    """Build exact 25-model x 13-language matrix from raw JSONLs."""
    model_defs = [
        # --- Frontier Cloud (Neon & Helium above GPT) ---
        {
            "id": "neon_medium",
            "name": "Neon-Medium",
            "url": "https://deepmind.google/models/gemini/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Google DeepMind Reasoning (Medium)",
            "note": "100% pass rate on Core 4-suite, Tauri & Poly8 Prose; structured specs (F26/F29/F34) cut thinking tokens -8% to -16% and Rust diff churn -14.7%.",
            "sources": {
                "python": (["neon_medium_4suites_3trials.jsonl"], "python_core", None, None),
                "rust": (["neon_medium_4suites_3trials.jsonl"], "rust", None, None),
                "js": (["neon_medium_4suites_3trials.jsonl"], "js", None, None),
                "sql": (["neon_medium_4suites_3trials.jsonl"], "sql", None, None),
                "tauri": (["neon_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "neon_medium_poly8.jsonl",
            },
        },
        {
            "id": "neon_low",
            "name": "Neon-Low",
            "url": "https://deepmind.google/models/gemini/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Google DeepMind Reasoning (Low)",
            "note": "100% Core & Tauri, 99.0% Poly8 Prose; F14/F26/F34 cut thinking tokens -8% to -13% and latency -10% to -14%.",
            "sources": {
                "python": (["neon_low_4suites_3trials.jsonl"], "python_core", None, None),
                "rust": (["neon_low_4suites_3trials.jsonl"], "rust", None, None),
                "js": (["neon_low_4suites_3trials.jsonl"], "js", None, None),
                "sql": (["neon_low_4suites_3trials.jsonl"], "sql", None, None),
                "tauri": (["neon_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "neon_low_poly8.jsonl",
            },
        },
        {
            "id": "helium_medium",
            "name": "Helium-Medium",
            "url": "https://deepmind.google/models/gemini/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Google DeepMind Reasoning (Medium)",
            "note": "All 5/5 structured specs beat Prose on Poly8 accuracy, thinking tokens & latency simultaneously.",
            "sources": {
                "python": (["helium_medium_4suites_3trials.jsonl"], "python_core", None, None),
                "rust": (["helium_medium_4suites_3trials.jsonl"], "rust", None, None),
                "js": (["helium_medium_4suites_3trials.jsonl"], "js", None, None),
                "sql": (["helium_medium_4suites_3trials.jsonl"], "sql", None, None),
                "tauri": (["helium_medium_tauri_v2_v2.jsonl"], None, None, None),
                "poly8": "helium_medium_poly8.jsonl",
            },
        },
        {
            "id": "helium_low",
            "name": "Helium-Low",
            "url": "https://deepmind.google/models/gemini/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Google DeepMind Reasoning (Low)",
            "note": "Within-effort Poly8 thinking tokens cut -13.6% on F26 (p=0.0014) and -13.8% on F28; 100% Tauri v2 across all formats. Combining Low effort + F28 matches Medium+Prose at lower latency.",
            "sources": {
                "python": (["helium_low_4suites_3trials.jsonl"], "python_core", None, None),
                "rust": (["helium_low_4suites_3trials.jsonl"], "rust", None, None),
                "js": (["helium_low_4suites_3trials.jsonl"], "js", None, None),
                "sql": (["helium_low_4suites_3trials.jsonl"], "sql", None, None),
                "tauri": (["helium_low_tauri_v2_v2.jsonl"], None, None, None),
                "poly8": "helium_low_poly8.jsonl",
            },
        },
        {
            "id": "gpt62_sol_medium",
            "name": "GPT-6.2-Sol (Medium)",
            "url": "https://openai.com/codex/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "OpenAI Codex Reasoning (Medium)",
            "note": "F26 ties Prose at 95.8% Poly8 while slashing thinking tokens -35.6% (p=0.0001) & latency -13.1%!",
            "sources": {
                "python": (["codex_sol_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["codex_sol_medium_4suites.jsonl"], "rust", None, None),
                "js": (["codex_sol_medium_4suites.jsonl"], "js", None, None),
                "sql": (["codex_sol_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["codex_sol_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "codex_sol_medium_poly8.jsonl",
            },
        },
        {
            "id": "gpt62_sol_low",
            "name": "GPT-6.2-Sol (Low)",
            "url": "https://openai.com/codex/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "OpenAI Codex Reasoning (Low)",
            "note": "72/72 (100%) Tauri v2 & 379/380 Core4; F29 cuts Core output -13.6%; F14/F26 match Prose at 93.8% Poly8.",
            "sources": {
                "python": (["codex_sol_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["codex_sol_low_4suites.jsonl"], "rust", None, None),
                "js": (["codex_sol_low_4suites.jsonl"], "js", None, None),
                "sql": (["codex_sol_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["codex_sol_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "codex_sol_low_poly8.jsonl",
            },
        },
        {
            "id": "gpt61_terra_medium",
            "name": "GPT-6.1-Terra (Medium)",
            "url": "https://openai.com/codex/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "OpenAI Codex Reasoning (Medium)",
            "note": "F14/F36 rescue Tauri v2 +16.7 pp (100% vs 83.3%) and win Poly8 (+1.1 pp, -33.3% thinking tokens, p=0.0002).",
            "sources": {
                "python": (["codex_terra_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["codex_terra_medium_4suites.jsonl"], "rust", None, None),
                "js": (["codex_terra_medium_4suites.jsonl"], "js", None, None),
                "sql": (["codex_terra_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["codex_terra_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "codex_terra_medium_poly8.jsonl",
            },
        },
        {
            "id": "gpt61_terra_low",
            "name": "GPT-6.1-Terra (Low)",
            "url": "https://openai.com/codex/",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "OpenAI Codex Reasoning (Low)",
            "note": "Within-effort Poly8 thinking tokens cut -68.1% on F26 (p=0.0001) & -49.8% on F34 (p=0.0018); all 5 structured specs hit 100% Tauri v2 vs 83.3% Prose.",
            "sources": {
                "python": (["codex_terra_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["codex_terra_low_4suites.jsonl"], "rust", None, None),
                "js": (["codex_terra_low_4suites.jsonl"], "js", None, None),
                "sql": (["codex_terra_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["codex_terra_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "codex_terra_low_poly8.jsonl",
            },
        },
        {
            "id": "grok_47_medium",
            "name": "Grok-4.7 (Medium)",
            "url": "https://x.ai/grok",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "xAI Grok Reasoning (Medium)",
            "note": "All 5/5 structured specs significantly cut Poly8 thinking tokens (-23% to -29%, p=0.0001), latency (-25.3%), and billed USD cost (-15.9% on F26, p<0.001).",
            "sources": {
                "python": (["grok_47_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["grok_47_medium_4suites.jsonl"], "rust", None, None),
                "js": (["grok_47_medium_4suites.jsonl"], "js", None, None),
                "sql": (["grok_47_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["grok_47_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "grok_47_medium_poly8.jsonl",
            },
        },
        {
            "id": "grok_47_low",
            "name": "Grok-4.7 (Low)",
            "url": "https://x.ai/grok",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "xAI Grok Reasoning (Low)",
            "note": "All 5/5 structured specs significantly cut Poly8 thinking tokens (-26% to -33%, p=0.0001), latency (-22.3%), and USD cost (-11.7% on F26, p<0.001).",
            "sources": {
                "python": (["grok_47_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["grok_47_low_4suites.jsonl"], "rust", None, None),
                "js": (["grok_47_low_4suites.jsonl"], "js", None, None),
                "sql": (["grok_47_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["grok_47_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "grok_47_low_poly8.jsonl",
            },
        },
        {
            "id": "grok_46_medium",
            "name": "Grok-4.6 (Medium)",
            "url": "https://x.ai/grok",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "xAI Grok Reasoning (Medium)",
            "note": "4/5 structured specs significantly cut Poly8 thinking tokens (F26 -28.7%, p=0.0008; output -22.0%; USD cost -8.0%, p=0.001).",
            "sources": {
                "python": (["grok_46_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["grok_46_medium_4suites.jsonl"], "rust", None, None),
                "js": (["grok_46_medium_4suites.jsonl"], "js", None, None),
                "sql": (["grok_46_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["grok_46_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "grok_46_medium_poly8.jsonl",
            },
        },
        {
            "id": "grok_46_low",
            "name": "Grok-4.6 (Low)",
            "url": "https://x.ai/grok",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "xAI Grok Reasoning (Low)",
            "note": "Minimal thinking budget at Low effort; F26 cuts Poly8 output tokens -8.3% (p=0.043) at matched accuracy.",
            "sources": {
                "python": (["grok_46_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["grok_46_low_4suites.jsonl"], "rust", None, None),
                "js": (["grok_46_low_4suites.jsonl"], "js", None, None),
                "sql": (["grok_46_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["grok_46_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "grok_46_low_poly8.jsonl",
            },
        },
        {
            "id": "claude_opus56_medium",
            "name": "Claude-Opus-5.6 (Medium)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Medium)",
            "note": "100% Tauri v2 across all formats; exact 95.8% Poly8 across all 6 formats while F26 cuts thinking -19.9% (p=0.0001), output -7.7%, latency -8.4%.",
            "sources": {
                "python": (["claude_opus56_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_opus56_medium_4suites.jsonl"], "rust", None, None),
                "js": (["claude_opus56_medium_4suites.jsonl"], "js", None, None),
                "sql": (["claude_opus56_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_opus56_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_opus56_medium_poly8.jsonl",
            },
        },
        {
            "id": "claude_opus56_low",
            "name": "Claude-Opus-5.6 (Low)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Low)",
            "note": "100% Tauri v2; 4/5 structured specs significantly cut Poly8 thinking tokens (F26 -23.5%, p=0.0001; output -8.9%; latency -9.7%, p=0.0004).",
            "sources": {
                "python": (["claude_opus56_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_opus56_low_4suites.jsonl"], "rust", None, None),
                "js": (["claude_opus56_low_4suites.jsonl"], "js", None, None),
                "sql": (["claude_opus56_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_opus56_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_opus56_low_poly8.jsonl",
            },
        },
        {
            "id": "claude_sonnet56_medium",
            "name": "Claude-Sonnet-5.6 (Medium)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Medium)",
            "note": "97.9% Poly8 ceiling; F26 cuts thinking -13.2% (p=0.001) & latency -6.4% (p=0.003). Caveat: F36 Piecewise increases Sonnet thinking +14.9%.",
            "sources": {
                "python": (["claude_sonnet56_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_sonnet56_medium_4suites.jsonl"], "rust", None, None),
                "js": (["claude_sonnet56_medium_4suites.jsonl"], "js", None, None),
                "sql": (["claude_sonnet56_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_sonnet56_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_sonnet56_medium_poly8.jsonl",
            },
        },
        {
            "id": "claude_sonnet56_low",
            "name": "Claude-Sonnet-5.6 (Low)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Low)",
            "note": "96.9-97.9% Poly8; F26 cuts thinking -16.0% (p=0.0044), output -8.2%, latency -7.2% (p=0.003). Caveat: F36 increases Sonnet thinking +16.6%.",
            "sources": {
                "python": (["claude_sonnet56_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_sonnet56_low_4suites.jsonl"], "rust", None, None),
                "js": (["claude_sonnet56_low_4suites.jsonl"], "js", None, None),
                "sql": (["claude_sonnet56_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_sonnet56_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_sonnet56_low_poly8.jsonl",
            },
        },
        {
            "id": "claude_opus55_medium",
            "name": "Claude-Opus-5.5 (Medium)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Medium)",
            "note": "Previous-generation Anthropic flagship evaluated across all 13 languages & 6 Poly8 formats for generational comparison.",
            "sources": {
                "python": (["claude_opus55_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_opus55_medium_4suites.jsonl"], "rust", None, None),
                "js": (["claude_opus55_medium_4suites.jsonl"], "js", None, None),
                "sql": (["claude_opus55_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_opus55_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_opus55_medium_poly8.jsonl",
            },
        },
        {
            "id": "claude_opus55_low",
            "name": "Claude-Opus-5.5 (Low)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Low)",
            "note": "Previous-generation Anthropic flagship at Low effort across all 13 languages.",
            "sources": {
                "python": (["claude_opus55_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_opus55_low_4suites.jsonl"], "rust", None, None),
                "js": (["claude_opus55_low_4suites.jsonl"], "js", None, None),
                "sql": (["claude_opus55_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_opus55_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_opus55_low_poly8.jsonl",
            },
        },
        {
            "id": "claude_sonnet55_medium",
            "name": "Claude-Sonnet-5.5 (Medium)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Medium)",
            "note": "Previous-generation Anthropic Sonnet at Medium effort across all 13 languages.",
            "sources": {
                "python": (["claude_sonnet55_medium_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_sonnet55_medium_4suites.jsonl"], "rust", None, None),
                "js": (["claude_sonnet55_medium_4suites.jsonl"], "js", None, None),
                "sql": (["claude_sonnet55_medium_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_sonnet55_medium_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_sonnet55_medium_poly8.jsonl",
            },
        },
        {
            "id": "claude_sonnet55_low",
            "name": "Claude-Sonnet-5.5 (Low)",
            "url": "https://www.anthropic.com/claude",
            "tier": "frontier",
            "tier_label": "Frontier Cloud",
            "arch": "Anthropic Claude Reasoning (Low)",
            "note": "Previous-generation Anthropic Sonnet at Low effort across all 13 languages.",
            "sources": {
                "python": (["claude_sonnet55_low_4suites.jsonl"], "python_core", None, None),
                "rust": (["claude_sonnet55_low_4suites.jsonl"], "rust", None, None),
                "js": (["claude_sonnet55_low_4suites.jsonl"], "js", None, None),
                "sql": (["claude_sonnet55_low_4suites.jsonl"], "sql", None, None),
                "tauri": (["claude_sonnet55_low_tauri_v2.jsonl"], None, None, None),
                "poly8": "claude_sonnet55_low_poly8.jsonl",
            },
        },
        # --- 26B-35B Local Flagships ---
        {
            "id": "muse_glimmer_30b",
            "name": "Muse-Glimmer-1.5-30B",
            "url": "https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B",
            "tier": "flagship",
            "tier_label": "26B-35B Local Flagship",
            "arch": "30B Dense + DFlash2",
            "note": "RUNAWAY LOCAL #1 across all 13 languages. Use F28 for Poly8/Tauri, F26 for pure Rust (avoids doc-mirroring), F29 for low-effort reasoning.",
            "sources": {
                "python": (["d3_muse_glimmer_30b_dense_py20_t06.jsonl"], None, None, None),
                "rust": (["d3_muse_glimmer_30b_dense_rust_t06.jsonl"], None, None, None),
                "js": (["d3_muse_glimmer_30b_dense_js_t06.jsonl"], None, None, None),
                "sql": (["d3_muse_glimmer_30b_dense_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_muse_glimmer_30b_t06.jsonl"], None, None, None),
                "poly8": "poly8_muse_glimmer_30b_t06.jsonl",
            },
        },
        {
            "id": "gemma4_26b",
            "name": "Gemma-4-26B-A4B",
            "url": "https://huggingface.co/google/gemma-4-26B-A4B-it",
            "tier": "flagship",
            "tier_label": "26B-35B Local Flagship",
            "arch": "4B/26B MoE + PLE",
            "note": "#2 Local overall. F29 wins Python (+11.7 pp), F26/F28 hit 100% Rust (+22.2 pp), F5 wins JS (+27.8 pp), F34 wins Poly8 (+2.8 pp).",
            "sources": {
                "python": (["w4_gemma4_py20_9fmt_t06.jsonl"], None, None, None),
                "rust": (["w4_gemma4_rust_t06.jsonl"], None, None, None),
                "js": (["w4_gemma4_js_t06.jsonl"], None, None, None),
                "sql": (["w4_gemma4_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_gemma4_26b_t06.jsonl"], None, None, None),
                "poly8": "poly8_gemma4_26b_t06.jsonl",
            },
        },
        {
            "id": "qwen4_35b",
            "name": "Qwen4-35B-A3B",
            "url": "https://huggingface.co/Qwen/Qwen4-35B-A3B",
            "tier": "flagship",
            "tier_label": "26B-35B Local Flagship",
            "arch": "3B/35B MoE + Engram",
            "note": "F29 hits 100% Rust (+33.3 pp); F14 boosts SQL (+11.1 pp); Prose competitive on zero-think Poly8 (use F26/F34 for cleaner hygiene).",
            "sources": {
                "python": (["d3_qwen4_35b_a3b_t06.jsonl", "w3_qwen4_py20_f27_f30_t06.jsonl"], None, None, None),
                "rust": (["a1_qwen4_rust_t06.jsonl", "w3_qwen4_rust_f27_f30_t06.jsonl"], None, None, None),
                "js": (["a1_qwen4_js_t06.jsonl", "w3_qwen4_js_f27_f30_t06.jsonl"], None, None, None),
                "sql": (["w3_qwen4_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen4_35b_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen4_35b_t06.jsonl",
            },
        },
        {
            "id": "inkling_2_mini",
            "name": "Inkling-2-Mini (Stock)",
            "url": "https://huggingface.co/thinkingmachines/Inkling-2-Mini",
            "tier": "flagship",
            "tier_label": "26B-35B Local Flagship",
            "arch": "3.4B/26B 3x Looped MoE",
            "note": "Massive TRS beneficiary: F14 wins Python (+16.7 pp), SQL (3x), Poly8 (+4.2 pp), Tauri (+11.1 pp); F28 hits 94.4% Rust.",
            "sources": {
                "python": (["ws_c1_multiseed_t06.jsonl", "d2_inkling_f26_t06_clean.jsonl", "w3_inkling_py20_f27_f30_t06.jsonl"], None, None, None),
                "rust": (["a1_inkling_rust_t06.jsonl", "w3_inkling_rust_f27_f30_t06.jsonl"], None, None, None),
                "js": (["a1_inkling_js_t06.jsonl", "w3_inkling_js_f27_f30_t06.jsonl"], None, None, None),
                "sql": (["w3_inkling_sql_9fmt_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_inkling_2_mini_t06.jsonl"], None, None, None),
                "poly8": "poly8_inkling_2_mini_t06.jsonl",
            },
        },
        {
            "id": "swift_inkling",
            "name": "Swift-Inkling-2-Mini",
            "url": "https://huggingface.co/ukisai/Swift-Inkling-2-Mini",
            "tier": "flagship",
            "tier_label": "26B-35B Local Flagship",
            "arch": "3.4B/26B Distilled Looped MoE",
            "note": "F29 sets the zero-think Core Py20 record (76.7%, 95% pass@3); F26 wins Rust (83.3%) and JS.",
            "sources": {
                "python": (["d3_swift_inkling_t06.jsonl", "w3_swift_py20_f27_f30_t06.jsonl"], None, None, None),
                "rust": (["a1_swift_rust_t06.jsonl"], None, None, None),
                "js": (["a1_swift_js_t06.jsonl"], None, None, None),
                "sql": (["w3_swift_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_swift_inkling_t06.jsonl"], None, None, None),
                "poly8": "poly8_swift_inkling_t06.jsonl",
            },
        },
        {
            "id": "zero_cool_mini",
            "name": "Zero-Cool-Mini",
            "url": "https://huggingface.co/Blackfrost-Research/Zero-Cool-Mini",
            "tier": "flagship",
            "tier_label": "26B-35B Local Flagship",
            "arch": "3.4B/26B Security-FT MoE",
            "note": "F14 & F5 recover +13.3 pp of security fine-tuning tax on Python; F5 wins JS (+11.1 pp).",
            "sources": {
                "python": (["d3_zero_cool_mini_t06.jsonl"], None, None, None),
                "rust": (["a1_zerocool_rust_t06.jsonl"], None, None, None),
                "js": (["a1_zerocool_js_t06.jsonl"], None, None, None),
                "sql": (["d3_zero_cool_mini_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_zero_cool_mini_t06.jsonl"], None, None, None),
                "poly8": "poly8_zero_cool_mini_t06.jsonl",
            },
        },
        # --- Specialized / Quantized / SSM ---
        {
            "id": "qwen38_27b_base",
            "name": "Qwen3.8-27B-Base",
            "url": "https://huggingface.co/Qwen/Qwen3.8-27B",
            "tier": "specialized",
            "tier_label": "Quantized / Coder / SSM",
            "arch": "27B Dense (4-bit)",
            "note": "F14 boosts Rust +11.1 pp (83.3%); strong Prose baseline on Py20 and CL-62.",
            "sources": {
                "python": (["d3_qwen38_27b_base_py20_t06.jsonl"], None, None, None),
                "rust": (["d3_qwen38_27b_base_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_qwen38_27b_base_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_qwen38_27b_base_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen38_27b_base_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen38_27b_base_t06.jsonl",
            },
        },
        {
            "id": "qwen38_27b_coder",
            "name": "Qwen3.8-27B-Coder",
            "url": "https://huggingface.co/mradermacher/Qwen3.8-27B-Fable-5-Coding-Distilled-GGUF",
            "tier": "specialized",
            "tier_label": "Quantized / Coder / SSM",
            "arch": "27B Coding-Distilled",
            "note": "88.9% Rust on Prose & F29; F26 recovers +8.1 pp on external CL-62 Python (85.5% vs 77.4%).",
            "sources": {
                "python": (["cl81_d3_qwen38_27b_coder_all15_t06.jsonl"], None, None, "rs_"),
                "rust": (["d3_qwen38_27b_coder_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_qwen38_27b_coder_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_qwen38_27b_coder_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen38_27b_coder_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen38_27b_coder_t06.jsonl",
            },
        },
        {
            "id": "bonsai_27b",
            "name": "Ternary-Bonsai-2.5-27B",
            "url": "https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF",
            "tier": "specialized",
            "tier_label": "Quantized / Coder / SSM",
            "arch": "1.76-bit Ternary (Q2_0)",
            "note": "QUANTIZATION RECOVERY STAR: F26/F3 recover 50-100% of 1.76-bit loss (+15.0 pp Py20, +16.7 pp Rust matching 4-bit!).",
            "sources": {
                "python": (["d3_bonsai_27b_py20_t06.jsonl"], None, None, None),
                "rust": (["d3_bonsai_27b_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_bonsai_27b_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_bonsai_27b_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_bonsai_27b_t06.jsonl"], None, None, None),
                "poly8": "poly8_bonsai_27b_t06.jsonl",
            },
        },
        {
            "id": "gptoss_20b",
            "name": "GPT-OSS-20B-MoE",
            "url": "https://huggingface.co/openai/gpt-oss-20b",
            "tier": "specialized",
            "tier_label": "Quantized / Coder / SSM",
            "arch": "OpenAI 20B MoE",
            "note": "Structured wins across Core & CL-81: F29 (+6.7 pp Py20), F26 (+5.6 pp Rust6), F28 (+8.6 pp CL-81).",
            "sources": {
                "python": (["d3_gptoss_20b_py20_t06.jsonl"], None, None, None),
                "rust": (["d3_gptoss_20b_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_gptoss_20b_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_gptoss_20b_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_gptoss_20b_t06.jsonl"], None, None, None),
                "poly8": "poly8_gptoss_20b_t06.jsonl",
            },
        },
        {
            "id": "nemotron_cascade3",
            "name": "Nemotron-Cascade-3-30B",
            "url": "https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B",
            "tier": "specialized",
            "tier_label": "Quantized / Coder / SSM",
            "arch": "NVIDIA Hybrid Mamba-2 SSM + MoE",
            "note": "SSM BOUNDARY: F26 wins compact CL-81 (+4.9 pp) & F29 doubles Py20, but keep Prose on long zero-think Rust/Poly8 (or enable <think>).",
            "sources": {
                "python": (["d3_nemotron_cascade3_30b_py20_t06.jsonl"], None, None, None),
                "rust": (["d3_nemotron_cascade3_30b_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_nemotron_cascade3_30b_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_nemotron_cascade3_30b_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_nemotron_cascade3_30b_t06.jsonl"], None, None, None),
                "poly8": "poly8_nemotron_cascade3_30b_t06.jsonl",
            },
        },
        # --- 4B-14B Small / Mid Dense ---
        {
            "id": "gemma4_12b",
            "name": "Gemma-4-12B-Dense",
            "url": "https://huggingface.co/google/gemma-4-12B-it",
            "tier": "small",
            "tier_label": "4B-14B Small / Mid Dense",
            "arch": "12B Pure Dense",
            "note": "0 structured formats lost on Poly8 (F26 +6.9 pp, F28 +5.5 pp); F26 matches 26B MoE on CL-62 Python (82.3%, +8.1 pp)!",
            "sources": {
                "python": (["cl62py_gemma4_12b_dense_all15_t06.jsonl"], None, None, None),
                "rust": (["d3_gemma4_12b_dense_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_gemma4_12b_dense_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_gemma4_12b_dense_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_gemma4_12b_dense_t06.jsonl"], None, None, None),
                "poly8": "poly8_gemma4_12b_dense_t06.jsonl",
            },
        },
        {
            "id": "qwen3_14b",
            "name": "Qwen3-14B-Dense",
            "url": "https://huggingface.co/Qwen/Qwen3-14B",
            "tier": "small",
            "tier_label": "4B-14B Small / Mid Dense",
            "arch": "14B Pure Dense",
            "note": "F3/F28 boost CL-62 Python (+6.5 pp) and Poly8 (+1.4 pp); keep Prose on Tauri.",
            "sources": {
                "python": (["cl62py_qwen3_14b_dense_all15_t06.jsonl"], None, None, None),
                "rust": (["d3_qwen3_14b_dense_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_qwen3_14b_dense_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_qwen3_14b_dense_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen3_14b_dense_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen3_14b_dense_t06.jsonl",
            },
        },
        {
            "id": "qwen25_coder_14b",
            "name": "Qwen2.5-Coder-14B",
            "url": "https://huggingface.co/Qwen/Qwen2.5-Coder-14B-Instruct",
            "tier": "small",
            "tier_label": "4B-14B Small / Mid Dense",
            "arch": "14.8B Pure Dense Coder",
            "note": "Pure Dense dissociation: avoid synthetic F29 (-33.3 pp Rust); F28 is architecture-safe (exact tie at 61.1% Rust).",
            "sources": {
                "python": (["d3_qwen25_coder_14b_py20_full_t06.jsonl"], None, None, None),
                "rust": (["d3_qwen25_coder_14b_dense_rust_t06.jsonl"], None, None, None),
                "js": (["d3_qwen25_coder_14b_js6_full_t06.jsonl"], None, None, None),
                "sql": (["d3_qwen25_coder_14b_sql6_full_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen25_coder_14b_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen25_coder_14b_t06.jsonl",
            },
        },
        {
            "id": "qwen3_8b",
            "name": "Qwen3-8B-Dense",
            "url": "https://huggingface.co/Qwen/Qwen3-8B",
            "tier": "small",
            "tier_label": "4B-14B Small / Mid Dense",
            "arch": "8.2B Pure Dense",
            "note": "Prose finished DEAD LAST (15/15) on CL-62 Python (+16.1 pp, p=0.0059); F14 doubles Poly8 (8.3% vs 4.2%).",
            "sources": {
                "python": (["cl62py_qwen3_8b_dense_all15_t06.jsonl"], None, None, None),
                "rust": (["d3_qwen3_8b_dense_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_qwen3_8b_dense_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_qwen3_8b_dense_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen3_8b_dense_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen3_8b_dense_t06.jsonl",
            },
        },
        {
            "id": "gemma4_e4b",
            "name": "Gemma-4-E4B-Dense",
            "url": "https://huggingface.co/google/gemma-4-E4B-it",
            "tier": "small",
            "tier_label": "4B-14B Small / Mid Dense",
            "arch": "4.5B Edge Dense",
            "note": "Prose finished DEAD LAST (15/15) on CL-62 Python: F36 Piecewise jumped +24.2 pp (64.5% vs 40.3%, p=0.0004)!",
            "sources": {
                "python": (["cl62py_gemma4_e4b_all15_t06.jsonl"], None, None, None),
                "rust": (["d3_gemma4_e4b_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_gemma4_e4b_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_gemma4_e4b_sql_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_gemma4_e4b_dense_t06.jsonl"], None, None, None),
                "poly8": "poly8_gemma4_e4b_dense_t06.jsonl",
            },
        },
        {
            "id": "qwen3_4b",
            "name": "Qwen3-4B-Dense",
            "url": "https://huggingface.co/Qwen/Qwen3-4B",
            "tier": "small",
            "tier_label": "4B-14B Small / Mid Dense",
            "arch": "4B Edge Dense",
            "note": "Prose finished DEAD LAST (15/15) on CL-62 Python: F35/F36 jumped +22.6 pp (51.6% vs 29.0%, p=0.0007)!",
            "sources": {
                "python": (["cl62py_qwen3_4b_dense_all15_t06.jsonl"], None, None, None),
                "rust": (["d3_qwen3_4b_dense_rust6_t06.jsonl"], None, None, None),
                "js": (["d3_qwen3_4b_dense_js6_t06.jsonl"], None, None, None),
                "sql": (["d3_qwen3_4b_dense_sql6_t06.jsonl"], None, None, None),
                "tauri": (["poly9_tauri_qwen3_4b_dense_t06.jsonl"], None, None, None),
                "poly8": "poly8_qwen3_4b_dense_t06.jsonl",
            },
        },
    ]

    poly8_langs = ["cpp", "go", "typescript", "react", "threejs", "postgres", "java", "bash"]
    out_models = []
    for m in model_defs:
        is_frontier = m["tier"] == "frontier"
        cells: Dict[str, Optional[Dict[str, Any]]] = {}
        srcs = m["sources"]
        for lg_key, _, _ in LANGUAGES:
            if lg_key in poly8_langs and "poly8" in srcs:
                rows = load_rows([srcs["poly8"]], lang_filter=lg_key)
                cells[lg_key] = summarize_cell(rows, is_frontier=is_frontier)
            elif lg_key in srcs:
                flist, sf, lf, excl = srcs[lg_key]
                rows = load_rows(flist, suite_filter=sf, lang_filter=lf, exclude_prefix=excl)
                cells[lg_key] = summarize_cell(rows, is_frontier=is_frontier)
            else:
                cells[lg_key] = None
        out_models.append({
            "id": m["id"],
            "name": m["name"],
            "url": m.get("url", ""),
            "tier": m["tier"],
            "tier_label": m["tier_label"],
            "arch": m["arch"],
            "note": m["note"],
            "cells": cells,
        })
    return out_models


def grok_chart(path: str, alt: str) -> str:
    """Keep the two study figures usable in a downloaded Playbook."""
    data = base64.b64encode((REPO_ROOT / path).read_bytes()).decode("ascii")
    return (
        '<div class="table-wrap">'
        f'<img src="data:image/png;base64,{data}" alt="{html.escape(alt)}" '
        'style="display:block;width:100%;min-width:780px;height:auto"></div>'
    )


def grok_table(report: str, heading: str) -> str:
    """Render the first plain Markdown table following the supplied heading."""
    source = (REPO_ROOT / report).read_text(encoding="utf-8")
    section = source.split(heading + "\n", 1)[1]
    rows = []
    for line in section.splitlines():
        if line.startswith("|"):
            rows.append(line.strip("|").split("|"))
        elif rows or line.startswith("#"):
            break
    if len(rows) < 3 or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError(f"Invalid Grok table in {report} under {heading}")

    def render_row(cells: List[str], tag: str) -> str:
        body = "".join(f"<{tag}>{html.escape(cell.strip())}</{tag}>" for cell in cells)
        return f"<tr>{body}</tr>"

    header = render_row(rows[0], "th")
    body = "".join(render_row(row, "td") for row in rows[2:])
    return f'<div class="table-wrap"><table><thead>{header}</thead><tbody>{body}</tbody></table></div>'


def main() -> None:
    audit = json.loads((RESULTS / "master_13lang_audit.json").read_text(encoding="utf-8"))
    qual_path = RESULTS / "code_quality_audit_full.json"
    if not qual_path.exists():
        qual_path = REPO_ROOT / "reports" / "code_quality_audit_full.json"
    qual = json.loads(qual_path.read_text(encoding="utf-8"))
    v2_path = REPO_ROOT / "v2" / "results" / "v2_master_summary.json"
    v2_data = json.loads(v2_path.read_text(encoding="utf-8")) if v2_path.exists() else {}
    models = [m for m in build_model_matrix() if any(v is not None for v in m["cells"].values())]

    # Count total clean rows locally
    total_files = len(glob.glob(str(RESULTS / "*.jsonl")))
    total_clean = 0
    for f in glob.glob(str(RESULTS / "*.jsonl")):
        for ln in open(f, encoding="utf-8"):
            if ln.strip():
                try:
                    if json.loads(ln).get("finish_reason") != "error":
                        total_clean += 1
                except Exception:
                    pass

    payload = {
        "total_files": total_files,
        "total_clean": total_clean,
        "languages": [{"key": k, "name": n, "sub": s} for k, n, s in LANGUAGES],
        "models": models,
        "audit": audit,
        "quality": qual,
    }

    # Build HTML tables for the tabbed deep-dive sections
    def esc(x: Any) -> str:
        return html.escape(str(x))

    # Map model display prefixes to verified URLs for deep-dive tables
    MODEL_URL_MAP = [
        ("Neon", "https://deepmind.google/models/gemini/"),
        ("Helium", "https://deepmind.google/models/gemini/"),
        ("GPT-6.2-Sol", "https://openai.com/codex/"),
        ("GPT-6.1-Terra", "https://openai.com/codex/"),
        ("Grok-4", "https://x.ai/grok"),
        ("Claude-", "https://www.anthropic.com/claude"),
        ("Muse-Glimmer", "https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B"),
        ("Gemma4-26B", "https://huggingface.co/google/gemma-4-26B-A4B-it"),
        ("Gemma-4-26B", "https://huggingface.co/google/gemma-4-26B-A4B-it"),
        ("Gemma4-12B", "https://huggingface.co/google/gemma-4-12B-it"),
        ("Gemma-4-12B", "https://huggingface.co/google/gemma-4-12B-it"),
        ("Gemma4-E4B", "https://huggingface.co/google/gemma-4-E4B-it"),
        ("Gemma-4-E4B", "https://huggingface.co/google/gemma-4-E4B-it"),
        ("Qwen4-35B", "https://huggingface.co/Qwen/Qwen4-35B-A3B"),
        ("Swift-Inkling", "https://huggingface.co/ukisai/Swift-Inkling-2-Mini"),
        ("Zero-Cool", "https://huggingface.co/Blackfrost-Research/Zero-Cool-Mini"),
        ("Inkling-2-Mini", "https://huggingface.co/thinkingmachines/Inkling-2-Mini"),
        ("Qwen3.8-27B-Coder", "https://huggingface.co/mradermacher/Qwen3.8-27B-Fable-5-Coding-Distilled-GGUF"),
        ("Qwen3.8-27B-Base", "https://huggingface.co/Qwen/Qwen3.8-27B"),
        ("Ternary-Bonsai", "https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF"),
        ("GPT-OSS-20B", "https://huggingface.co/openai/gpt-oss-20b"),
        ("Nemotron-Cascade-3", "https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B"),
        ("Qwen2.5-Coder-14B", "https://huggingface.co/Qwen/Qwen2.5-Coder-14B-Instruct"),
        ("Qwen3-14B", "https://huggingface.co/Qwen/Qwen3-14B"),
        ("Qwen3-8B", "https://huggingface.co/Qwen/Qwen3-8B"),
        ("Qwen3-4B", "https://huggingface.co/Qwen/Qwen3-4B"),
    ]

    def link_model(label: str) -> str:
        for pat, url in MODEL_URL_MAP:
            if pat.lower() in label.lower():
                return f"<a class='model-link' href='{esc(url)}' target='_blank' rel='noopener noreferrer'>{esc(label)}</a>"
        return f"<strong>{esc(label)}</strong>"

    # Poly8 Model table HTML
    poly8_rows_html = []
    for mname, d in audit["poly8"].items():
        fmts = d["formats"]
        def _c(f: str) -> str:
            if f not in fmts: return "<td class='num muted'>—</td>"
            r = fmts[f]["rate"]
            cls = "num best-val" if f == d["best_struct"] and d["delta_pp"] > 0 else "num"
            return f"<td class='{cls}'>{r:.1f}%</td>"
        delta = d["delta_pp"]
        dcls = "pos" if delta > 0 else ("neg" if delta < 0 else "neu")
        poly8_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(mname)}</td>"
            f"<td class='num muted'>{d['n']}</td>"
            f"{_c('F0_EN_PROSE')}{_c('F14_TRS_REWRITE')}{_c('F26_TRS_SEMANTIC_ROUTER')}"
            f"{_c('F28_LANG_NATIVE_SPEC')}{_c('F34_PROLOG_HORN_CLAUSES')}{_c('F36_MATHEMATICAL_PIECEWISE')}"
            f"<td><span class='pill pill-{dcls}'>{esc(SHORT_FMT.get(d['best_struct'], d['best_struct']))} ({delta:+.1f} pp)</span></td>"
            f"<td class='num muted'>{d['perm']['p_two_sided']:.4f}</td></tr>"
        )

    poly8_lang_html = []
    for lg, d in audit["poly8_by_lang_local"].items():
        fmts = d["formats"]
        delta = d["delta_pp"]
        dcls = "pos" if delta > 0 else ("neg" if delta < 0 else "neu")
        def _cl(f: str) -> str:
            if f not in fmts: return "<td class='num muted'>—</td>"
            r = fmts[f]["rate"]
            cls = "num best-val" if f == d["best_struct"] and delta > 0 else "num"
            return f"<td class='{cls}'>{r:.1f}%</td>"
        poly8_lang_html.append(
            f"<tr><td class='sticky-col'><strong>{esc(lg.upper())}</strong></td>"
            f"<td class='num muted'>{d['n']}</td>"
            f"{_cl('F0_EN_PROSE')}{_cl('F14_TRS_REWRITE')}{_cl('F26_TRS_SEMANTIC_ROUTER')}"
            f"{_cl('F28_LANG_NATIVE_SPEC')}{_cl('F34_PROLOG_HORN_CLAUSES')}{_cl('F36_MATHEMATICAL_PIECEWISE')}"
            f"<td><span class='pill pill-{dcls}'>{esc(SHORT_FMT.get(d['best_struct'], d['best_struct']))} ({delta:+.1f} pp)</span></td></tr>"
        )

    # Tauri v2 table HTML
    tauri_rows_html = []
    for mname, d in audit["tauri_v2"].items():
        fmts = d["formats"]
        delta = d["delta_pp"]
        dcls = "pos" if delta > 0 else ("neg" if delta < 0 else "neu")
        def _ct(f: str) -> str:
            if f not in fmts: return "<td class='num muted'>—</td>"
            r = fmts[f]["rate"]
            cls = "num best-val" if f == d["best_struct"] and delta > 0 else "num"
            return f"<td class='{cls}'>{r:.1f}%</td>"
        tauri_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(mname)}</td>"
            f"<td class='num muted'>{d['n']}</td>"
            f"{_ct('F0_EN_PROSE')}{_ct('F14_TRS_REWRITE')}{_ct('F26_TRS_SEMANTIC_ROUTER')}"
            f"{_ct('F28_LANG_NATIVE_SPEC')}{_ct('F34_PROLOG_HORN_CLAUSES')}{_ct('F36_MATHEMATICAL_PIECEWISE')}"
            f"<td><span class='pill pill-{dcls}'>{esc(SHORT_FMT.get(d['best_struct'], d['best_struct']))} ({delta:+.1f} pp)</span></td></tr>"
        )

    # Frontier Pareto + Thinking Token P-values
    frontier_rows_html = []
    for label, d in audit["frontier_pareto"].items():
        fmts = d["formats"]
        pr = fmts.get("F0_EN_PROSE", {"rate": 0, "avg_think": 0, "avg_s": 0})
        bf = d["best_struct"]
        bs = fmts.get(bf, pr)
        acc_d = bs["rate"] - pr["rate"]
        th_d = d["think_delta_pct"]
        lat_d = round(100.0 * (bs["avg_s"] - pr["avg_s"]) / pr["avg_s"], 1) if pr["avg_s"] else 0.0
        tcls = "pos" if th_d < 0 else "neg"
        acls = "pos" if acc_d > 0 else "neu"
        frontier_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(label)}</td>"
            f"<td class='num muted'>{d['n']}</td>"
            f"<td class='num'>{pr['rate']:.1f}%</td>"
            f"<td><span class='pill pill-{acls}'>{esc(SHORT_FMT.get(bf, bf))} {bs['rate']:.1f}% ({acc_d:+.1f} pp)</span></td>"
            f"<td class='num'>{pr['avg_think']:.0f}</td>"
            f"<td class='num'><strong>{bs['avg_think']:.0f}</strong></td>"
            f"<td><span class='pill pill-{tcls}'>{th_d:+.1f}%</span></td>"
            f"<td class='num'>{pr['avg_s']:.1f}s &rarr; <strong>{bs['avg_s']:.1f}s</strong> ({lat_d:+.1f}%)</td></tr>"
        )

    think_p_html = []
    for key, res in audit["thinking_token_tests"].items():
        parts = key.split(" :: ")
        p_val = res["p_two_sided"]
        sig = "pill-pos" if p_val < 0.05 else "pill-neu"
        think_p_html.append(
            f"<tr><td class='sticky-col'>{link_model(parts[0])}</td>"
            f"<td>{esc(parts[1])}</td><td><code>{esc(parts[2])}</code></td>"
            f"<td class='num muted'>{res['n_tasks']}</td>"
            f"<td class='num'>{res['mean_b']}</td><td class='num'><strong>{res['mean_a']}</strong></td>"
            f"<td><span class='pill pill-pos'>{res['pct_change']:+.1f}%</span></td>"
            f"<td><span class='pill {sig}'>p = {p_val:.4f}</span></td></tr>"
        )

    # CL-62 Capacity Inversion table
    cl62_rows_html = []
    for mname, d in audit["cl62_scaling"].items():
        delta = d["delta_pp"]
        dcls = "pos" if delta > 0 else ("neg" if delta < 0 else "neu")
        rcls = "pill-neg" if d["prose_rank"] == d["n_formats"] else "pill-neu"
        pval = d["perm"]["p_two_sided"]
        pcls = "pill-pos" if pval < 0.05 and delta > 0 else "pill-neu"
        cl62_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(mname)}</td>"
            f"<td class='num muted'>{d['n']}</td>"
            f"<td class='num'>{d['prose']:.1f}%</td>"
            f"<td><span class='pill {rcls}'>#{d['prose_rank']} / {d['n_formats']}</span></td>"
            f"<td><strong>{esc(SHORT_FMT.get(d['best_struct'], d['best_struct']))}</strong> ({d['best_rate']:.1f}%)</td>"
            f"<td><span class='pill pill-{dcls}'>{delta:+.1f} pp</span></td>"
            f"<td><span class='pill {pcls}'>p = {pval:.4f}</span></td></tr>"
        )

    # Ablations table
    ab_rows_html = []
    for label, d in audit["ablations"].items():
        delta = d["delta_pp"]
        dcls = "pos" if delta > 0 else ("neg" if delta < 0 else "neu")
        ab_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(label)}</td>"
            f"<td class='num muted'>{d['n']}</td>"
            f"<td class='num'>{d['prose']:.1f}%</td>"
            f"<td><strong>{esc(SHORT_FMT.get(d['best_struct'], d['best_struct']))}</strong> ({d['best_rate']:.1f}%)</td>"
            f"<td><span class='pill pill-{dcls}'>{delta:+.1f} pp</span></td>"
            f"<td class='num muted'>p = {d['perm']['p_two_sided']:.4f}</td></tr>"
        )

    # Optical Vision table
    vis_rows_html = []
    for label, cells in audit["optical_vision"].items():
        tds = "".join(f"<td class='num'>{esc(c)}</td>" for c in cells)
        vis_rows_html.append(f"<tr><td class='sticky-col'>{link_model(label)}</td>{tds}</tr>")

    # Code quality highlights table
    qual_rows_html = []
    qual_picks = [
        ("Poly8 (8 Langs): Neon-Medium (Frontier)", "poly8"),
        ("Poly8 (8 Langs): Helium-Medium (Frontier)", "poly8"),
        ("Poly8 (8 Langs): Helium-Low (Frontier)", "poly8"),
        ("Poly8 (8 Langs): GPT-6.2-Sol-Medium (Frontier)", "poly8"),
        ("Poly8 (8 Langs): GPT-6.1-Terra-Low (Frontier)", "poly8"),
        ("Poly8 (8 Langs): Grok-4.7-Medium (Frontier)", "poly8"),
        ("Poly8 (8 Langs): Claude-Opus-5.6-Medium (Frontier)", "poly8"),
        ("Poly8 (8 Langs): Claude-Sonnet-5.6-Medium (Frontier)", "poly8"),
        ("Poly8 (8 Langs): Claude-Opus-5.5-Medium (Frontier)", "poly8"),
        ("Tauri v2: Neon-Medium (Frontier)", "poly8"),
        ("Tauri v2: Helium-Low (Frontier)", "poly8"),
        ("Tauri v2: GPT-6.2-Sol-Medium (Frontier)", "poly8"),
        ("Tauri v2: Grok-4.7-Medium (Frontier)", "poly8"),
        ("Tauri v2: Claude-Opus-5.6-Medium (Frontier)", "poly8"),
        ("Tauri v2: Muse-Glimmer-30B-Dense", "poly8"),
        ("Rust6: Neon-Medium (Frontier)", "rust"),
        ("Rust6: Helium-Low (Frontier)", "rust"),
        ("Rust6: GPT-6.2-Sol-Medium (Frontier)", "rust"),
        ("Rust6: Grok-4.7-Medium (Frontier)", "rust"),
        ("Rust6: Claude-Opus-5.6-Medium (Frontier)", "rust"),
        ("Rust6: Ternary-Bonsai-2.5-27B (1.76b)", "rust"),
        ("Held-Out Py12: Helium-Medium (Frontier)", "py"),
        ("CL-81 Py: Muse-Glimmer-30B (3-seed)", "py"),
        ("CL-19 Rust: Gemma4-26B-A4B (3-seed)", "rust"),
        ("Poly8 (8 Langs): Muse-Glimmer-30B-Dense", "poly8"),
        ("Poly8 (8 Langs): Qwen3.8-27B-Base", "poly8"),
        ("Poly8 (8 Langs): Qwen3.8-27B-Coder", "poly8"),
        ("Poly8 (8 Langs): Ternary-Bonsai-2.5-27B", "poly8"),
        ("Poly8 (8 Langs): Qwen4-35B-A3B", "poly8"),
        ("Poly8 (8 Langs): Inkling-2-Mini", "poly8"),
    ]
    for qlabel, qtype in qual_picks:
        qd = qual.get(qlabel)
        if not qd or "F0_EN_PROSE" not in qd:
            continue
        pr = qd["F0_EN_PROSE"]
        cands = [(f, s) for f, s in qd.items() if f != "F0_EN_PROSE" and f in SHORT_FMT]
        if not cands:
            continue
        if qtype == "rust":
            bf, bs = max(cands, key=lambda kv: (kv[1].get("zero_warn_pct") or 0, -(kv[1].get("avg_diff_churn") or 9)))
            m1 = f"0-warn: {pr.get('zero_warn_pct')}% &rarr; <strong>{bs.get('zero_warn_pct')}%</strong>"
            m2 = f"Cmt: {pr['avg_comment_ratio']:.2f} &rarr; <strong>{bs['avg_comment_ratio']:.2f}</strong>"
        elif qtype == "py":
            bf, bs = max(cands, key=lambda kv: (kv[1].get("clean_lint_pct") or 0, -(kv[1].get("avg_cyclomatic") or 99)))
            m1 = f"Clean AST Lint: {pr.get('clean_lint_pct')}% &rarr; <strong>{bs.get('clean_lint_pct')}%</strong>"
            m2 = f"SLOC: {pr['avg_sloc']:.1f} &rarr; <strong>{bs['avg_sloc']:.1f}</strong>"
        else:
            bf, bs = max(cands, key=lambda kv: (kv[1].get("clean_hygiene_pct") or 0, -(kv[1].get("avg_diff_churn") or 9)))
            m1 = f"Clean Hygiene: {pr.get('clean_hygiene_pct')}% &rarr; <strong>{bs.get('clean_hygiene_pct')}%</strong>"
            m2 = f"SLOC: {pr['avg_sloc']:.1f} &rarr; <strong>{bs['avg_sloc']:.1f}</strong>"
        pch = pr.get("avg_diff_churn")
        bch = bs.get("avg_diff_churn")
        ch_str = f"{pch:.3f} &rarr; <strong>{bch:.3f}</strong>" if (pch is not None and bch is not None) else "—"
        qual_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(qlabel)}</td>"
            f"<td><span class='pill pill-pos'>{esc(SHORT_FMT.get(bf, bf))}</span></td>"
            f"<td>{m1}</td><td>{m2}</td><td>Diff Churn: {ch_str}</td></tr>"
        )

    # All-4-Lab Frontier Cross-Lab Within-Effort Efficiency Table (F26 vs Complete Prose)
    def fmt_p_html(pv: float) -> str:
        return "p&lt;0.001" if pv < 0.001 else f"p={pv:.4f}"

    crosslab_rows_html = []
    crosslab_data = audit.get("frontier_crosslab_poly8", {})
    cls_sum = audit.get("frontier_crosslab_summary", {})
    n_reasoning_tiers = sum(1 for d in crosslab_data.values() if d["think"]["mean_b"] > 0)
    n_f26_think_sig = cls_sum.get("f26_think_nominal_down", 0)
    n_f26_think_holm = cls_sum.get("f26_think_holm_down", 0)
    n_f26_out_sig = cls_sum.get("f26_out_nominal_down", 0)
    n_f26_out_holm = cls_sum.get("f26_out_holm_down", 0)
    n_f26_tot_up = cls_sum.get("f26_total_sig_up", 0)
    n_f26_tot_down = cls_sum.get("f26_total_sig_down", 0)
    tot_pairs_down = cls_sum.get("all5_nominal_down", 0)
    tot_pairs_up = cls_sum.get("all5_nominal_up", 0)
    tot_pairs_all = cls_sum.get("all5_measurable", 95)
    pooled_acc = cls_sum.get("pooled_f26_acc", {"delta_pp": -0.38, "ci95": [-1.25, 0.44], "p_two_sided": 0.42})

    for mname, d in crosslab_data.items():
        th = d["think"]
        ip = d.get("input", {"pct_change": 0.0})
        ot = d["output"]
        tt = d.get("total_in_out", {"pct_change": 0.0, "p_two_sided": 1.0})
        lt = d["latency"]
        cs = d.get("cost")
        if th["mean_b"] <= 0:
            th_td = "<td class='num muted'>n.a.</td>"
        else:
            th_cls = "pos" if (th["pct_change"] < 0 and th["p_two_sided"] < 0.05) else ("neg" if (th["pct_change"] > 0 and th["p_two_sided"] < 0.05) else "neu")
            th_td = f"<td><span class='pill pill-{th_cls}'>{th['pct_change']:+.1f}% ({fmt_p_html(th['p_two_sided'])})</span></td>"
        ot_cls = "pos" if (ot["pct_change"] < 0 and ot["p_two_sided"] < 0.05) else "neu"
        tt_cls = "pos" if (tt["pct_change"] < 0 and tt["p_two_sided"] < 0.05) else ("neg" if (tt["pct_change"] > 0 and tt["p_two_sided"] < 0.05) else "neu")
        lt_cls = "pos" if (lt["pct_change"] < 0 and lt["p_two_sided"] < 0.05) else "neu"
        if cs and cs.get("mean_b", 0) > 0:
            cs_cls = "pos" if (cs["pct_change"] < 0 and cs["p_two_sided"] < 0.05) else ("neg" if (cs["pct_change"] > 0 and cs["p_two_sided"] < 0.05) else "neu")
            cs_td = f"<td><span class='pill pill-{cs_cls}'>{cs['pct_change']:+.1f}% ({fmt_p_html(cs['p_two_sided'])})</span></td>"
        else:
            cs_td = "<td class='num muted'>—</td>"
        crosslab_rows_html.append(
            f"<tr><td class='sticky-col'>{link_model(mname)}</td>"
            f"<td class='num'>{d['f26_acc']:.1f}% <span class='muted'>vs {d['prose_acc']:.1f}%</span></td>"
            f"{th_td}"
            f"<td class='num muted'>{ip['pct_change']:+.1f}%</td>"
            f"<td><span class='pill pill-{ot_cls}'>{ot['pct_change']:+.1f}% ({fmt_p_html(ot['p_two_sided'])})</span></td>"
            f"<td><span class='pill pill-{tt_cls}'>{tt['pct_change']:+.1f}% ({fmt_p_html(tt['p_two_sided'])})</span></td>"
            f"<td><span class='pill pill-{lt_cls}'>{lt['pct_change']:+.1f}% ({fmt_p_html(lt['p_two_sided'])})</span></td>"
            f"{cs_td}"
            f"<td class='num'><strong>{d['sig_down_of_5']}/5</strong>"
            + (f" <span class='muted'>(up {d['sig_up_of_5']})</span>" if d.get("sig_up_of_5") else "")
            + "</td></tr>"
        )

    # V2 Tables (ALL Track 2 cohorts, ALL 3 Track 1 cohorts, Clean CL-53 + M_PLUS + Swift truncation, Strictly Matched Official vs T=0.6)
    v2_t2_html = []
    t2_arms = ["D0", "D0_RETRY", "SCHEMA_E5", "D1", "D2", "D3"]
    for mname, d in v2_data.get("track2_boxd_t0", {}).get("models", {}).items():
        arms = d.get("arms", {})
        is_pool = mname.startswith("POOLED")
        lbl = "<strong>Pooled Local 6 Models (T=0.0, 72/arm)</strong>" if is_pool else f"T=0.0: {link_model(mname)}"
        tds = []
        for a in t2_arms:
            if a in arms:
                s = arms[a]
                cls = "num best-val" if (is_pool and a in ("D1", "D2", "D3")) else "num"
                tds.append(f"<td class='{cls}'>{s['rate']:.1f}% <span class='muted'>({s['passed']}/{s['n']})</span></td>")
            else:
                tds.append("<td class='num muted'>—</td>")
        v2_t2_html.append(f"<tr><td class='sticky-col'>{lbl}</td>{''.join(tds)}</tr>")
    t2_t10_pool = v2_data.get("track2_boxd_t10", {}).get("models", {}).get("POOLED_6_MODELS_T10")
    if t2_t10_pool:
        arms = t2_t10_pool.get("arms", {})
        tds = [f"<td class='num{' best-val' if a in ('D1','D2') else ''}'>{arms[a]['rate']:.1f}% <span class='muted'>({arms[a]['passed']}/{arms[a]['n']})</span></td>" if a in arms else "<td class='num muted'>—</td>" for a in t2_arms]
        v2_t2_html.append(f"<tr><td class='sticky-col'><strong>Pooled Local 6 Models (Official T=1.0, 72/arm)</strong></td>{''.join(tds)}</tr>")

    v2_t1_html = []
    t1_arms = ["P", "M", "M+", "E5", "F26", "F28", "F36"]
    for mname, d in v2_data.get("track1_pilot", {}).items():
        arms = d.get("arms", {})
        is_pool = mname.startswith("POOLED")
        lbl = "<strong>Pilot Pooled (3 strong models, 54/arm)</strong>" if is_pool else f"Pilot: {link_model(mname)}"
        tds = [f"<td class='num{' best-val' if is_pool and a in ('M+','F28') else ''}'>{arms[a]['rate']:.1f}%</td>" if a in arms else "<td class='num muted'>—</td>" for a in t1_arms]
        v2_t1_html.append(f"<tr><td class='sticky-col'>{lbl}</td><td class='num muted'>{d['n']}</td>{''.join(tds)}</tr>")
    for cname, d in v2_data.get("track1_local_cohorts", {}).items():
        arms = d.get("arms", {})
        tds = [f"<td class='num{' best-val' if a == 'P' else ''}'><strong>{arms[a]['rate']:.1f}%</strong></td>" if a in arms else "<td class='num muted'>—</td>" for a in t1_arms]
        v2_t1_html.append(f"<tr><td class='sticky-col'><strong>{esc(cname)} (108/arm)</strong></td><td class='num muted'>{d['n']}</td>{''.join(tds)}</tr>")

    v2_cl53_html = []
    cl53_arms = ["P_RAW", "M_PLUS", "E5_CONTRACT", "F26_ROUTER", "F28_NATIVE", "F36_PIECEWISE"]
    for mname, d in v2_data.get("cl53_clean", {}).get("models", {}).items():
        arms = d.get("arms", {})
        pm = d.get("perm_best", {"delta_pp": 0.0, "p_two_sided": 1.0})
        dcls = "pos" if (pm["delta_pp"] > 0 and pm["p_two_sided"] < 0.05) else ("neg" if pm["delta_pp"] < 0 else "neu")
        tds = []
        for a in cl53_arms:
            if a in arms:
                star = "*" if (mname == "Swift-Inkling-2-Mini" and a in ("F28_NATIVE", "F36_PIECEWISE")) else ""
                tds.append(f"<td class='num'>{arms[a]['rate']:.1f}%{star}</td>")
            else:
                tds.append("<td class='num muted'>—</td>")
        v2_cl53_html.append(
            f"<tr><td class='sticky-col'>{link_model(mname)}</td><td class='muted'>{esc(d['sampling'])}</td>"
            f"<td class='num muted'>{d['n']}</td>{''.join(tds)}"
            f"<td><span class='pill pill-{dcls}'>{esc(d['best'])} ({pm['delta_pp']:+.1f} pp, {fmt_p_html(pm['p_two_sided'])})</span></td></tr>"
        )
    for pname, d in v2_data.get("cl53_clean", {}).get("pooled", {}).items():
        arms = d.get("arms", {})
        perms = d.get("perms", {})
        best_a = max(perms, key=lambda a: perms[a]["delta_pp"]) if perms else "NONE"
        pm = perms.get(best_a, {"delta_pp": 0.0, "p_two_sided": 1.0, "p_holm": 1.0})
        dcls = "pos" if (pm["delta_pp"] > 0 and pm["p_two_sided"] < 0.05) else "neu"
        tds = [f"<td class='num'><strong>{arms[a]['rate']:.1f}%</strong></td>" if a in arms else "<td class='num muted'>—</td>" for a in cl53_arms]
        v2_cl53_html.append(
            f"<tr><td class='sticky-col'><strong>{esc(pname)}</strong></td><td class='muted'>Official</td>"
            f"<td class='num muted'>{d['n']}</td>{''.join(tds)}"
            f"<td><span class='pill pill-{dcls}'>{esc(best_a)} ({pm['delta_pp']:+.1f} pp, {fmt_p_html(pm['p_two_sided'])}, Holm={pm.get('p_holm', 1.0):.3f})</span></td></tr>"
        )

    v2_off_html = []
    for mname, d in v2_data.get("official_sampling_py20", {}).items():
        off_s = d.get("official", {})
        t06_s = d.get("t06", {})
        off_pr, off_f26 = off_s.get("F0_EN_PROSE", {"rate": 0.0})["rate"], off_s.get("F26_TRS_SEMANTIC_ROUTER", {"rate": 0.0})["rate"]
        t06_pr, t06_f26 = t06_s.get("F0_EN_PROSE", {"rate": 0.0})["rate"], t06_s.get("F26_TRS_SEMANTIC_ROUTER", {"rate": 0.0})["rate"]
        sh = d.get("shift_pp", 0.0)
        scls = "pos" if sh > 1.0 else ("neg" if sh < -1.0 else "neu")
        v2_off_html.append(
            f"<tr><td class='sticky-col'>{link_model(mname)}</td><td class='muted'>{esc(d['sampling'])}</td>"
            f"<td class='num muted'>{d.get('matched_n', 300)}</td>"
            f"<td class='num'>{t06_pr:.1f}% / {t06_f26:.1f}% <span class='muted'>({t06_f26 - t06_pr:+.1f})</span></td>"
            f"<td class='num'>{off_pr:.1f}% / {off_f26:.1f}% <span class='muted'>({off_f26 - off_pr:+.1f})</span></td>"
            f"<td><span class='pill pill-{scls}'>{sh:+.2f} pp ({d.get('t06_passed',0)}&rarr;{d.get('official_passed',0)})</span></td></tr>"
        )

    # Auto-render Section 3 Playbook Examples directly from formats/renderers.py (zero drift!)
    sample_algo = {
        "id": "sample_discount",
        "lang": "python",
        "category": "algo",
        "title": "Normalize discount rate",
        "fn_name": "normalize_discount",
        "signature": "def normalize_discount(raw_pct: float, vip: bool = False) -> float:",
        "starter_code": "",
        "canonical": {
            "goal": "Convert a percentage discount to a fraction in [0.0, 0.50] with a +0.05 VIP bonus, always clamped to [0.0, 0.50] and rounded to 4 decimals.",
            "inputs": {"raw_pct": "float raw percentage in [0, 100]", "vip": "bool whether customer is VIP"},
            "outputs": "float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals",
            "rules": [
                {"id": "R1", "cond": "math.isnan(raw_pct) or raw_pct <= 0", "act": "return 0.0 immediately"},
                {"id": "R2", "cond": "raw_pct > 0 and vip is True", "act": "return round(min(0.50, raw_pct / 100.0 + 0.05), 4)"},
                {"id": "R3", "cond": "raw_pct > 0 and vip is False", "act": "return round(min(0.50, raw_pct / 100.0), 4)"},
            ],
            "invariants": ["Always returns a finite float in [0.0, 0.50]"],
            "edge_cases": ["raw_pct = 50.0, vip = True -> 0.5"],
            "complexity": "O(1)",
            "forbidden": ["Raise on negative or NaN inputs", "Return values > 0.50"],
            "examples": [{"in": "normalize_discount(10.0, True)", "out": "0.15"}],
        },
        "english_prose": (
            "Write a Python function `def normalize_discount(raw_pct: float, vip: bool = False) -> float:` "
            "that converts a raw percentage discount in [0, 100] to a decimal fraction capped at 0.50. "
            "If `raw_pct` is NaN or <= 0, return 0.0 immediately. Otherwise compute `raw_pct / 100.0`, "
            "add 0.05 when `vip` is True, clamp the result to [0.0, 0.50], and round to 4 decimal places. "
            "Never raise on negative/NaN inputs and never return > 0.50. Example: `normalize_discount(10.0, True) == 0.15`."
        ),
    }
    sample_bugfix = dict(sample_algo)
    sample_bugfix["category"] = "bugfix"
    sample_bugfix["starter_code"] = (
        "def normalize_discount(raw_pct: float, vip: bool = False) -> float:\n"
        "    rate = raw_pct / 100.0\n"
        "    if vip:\n"
        "        rate += 0.05\n"
        "    return round(rate, 4)\n"
    )
    ex_prose_txt = esc(sample_algo["english_prose"])
    ex_f28_txt = esc(FORMAT_REGISTRY["F28_LANG_NATIVE_SPEC"](sample_algo)[1])
    ex_f26_txt = esc(FORMAT_REGISTRY["F26_TRS_SEMANTIC_ROUTER"](sample_algo)[1])
    ex_f14_txt = esc(FORMAT_REGISTRY["F14_TRS_REWRITE"](sample_algo)[1])
    ex_f29_txt = esc(FORMAT_REGISTRY["F29_DIFF_PATCH_TRS"](sample_bugfix)[1])
    ex_f34_txt = esc("\n\n".join(FORMAT_REGISTRY["F34_PROLOG_HORN_CLAUSES"](sample_algo)))
    agent_guide = (REPO_ROOT / "README-FOR-AGENTS.md").read_text(encoding="utf-8")
    cli_section = agent_guide.split("#### Single-turn Grok CLI example", 1)[1]
    grok_cli = esc(cli_section.split("```bash\n", 1)[1].split("\n```", 1)[0])
    ex_f36_txt = esc(FORMAT_REGISTRY["F36_MATHEMATICAL_PIECEWISE"](sample_algo)[1])

    # Complete Spec Catalog rows (F0..F36 + Optical)
    spec_cat_html = []
    for code, fam, status, desc in ALL_SPECS_CATALOG:
        if "Top Winner" in status:
            scls = "pill-pos"
        elif "Strong" in status:
            scls = "pill-pareto"
        elif "Failed" in status:
            scls = "pill-neg"
        elif "Experimental" in status:
            scls = "pill-warn"
        else:
            scls = "pill-neu"
        spec_cat_html.append(
            f"<tr><td class='sticky-col'><code><strong>{esc(code)}</strong></code></td>"
            f"<td class='muted' style='white-space:nowrap'>{esc(fam)}</td>"
            f"<td><span class='pill {scls}'>{esc(status)}</span></td>"
            f"<td>{esc(desc)}</td></tr>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>spec-prompting — Prompt Spec Playbook (13 Languages, {len(models)} Models, {total_clean:,} Graded Runs)</title>
<style>
  :root {{
    --bg: #0b1020;
    --bg-elev: #12192e;
    --bg-card: #172038;
    --bg-hover: #1e2a4a;
    --border: #263356;
    --text: #e6edf7;
    --muted: #93a4c3;
    --accent: #60a5fa;
    --accent-2: #a78bfa;
    --pos-bg: rgba(16, 185, 129, 0.16);
    --pos-bd: rgba(16, 185, 129, 0.45);
    --pos-tx: #34d399;
    --pareto-bg: rgba(56, 189, 248, 0.16);
    --pareto-bd: rgba(56, 189, 248, 0.45);
    --pareto-tx: #38bdf8;
    --neg-bg: rgba(248, 113, 113, 0.14);
    --neg-bd: rgba(248, 113, 113, 0.42);
    --neg-tx: #f87171;
    --neu-bg: rgba(148, 163, 184, 0.12);
    --neu-bd: rgba(148, 163, 184, 0.30);
    --neu-tx: #cbd5e1;
    --warn-bg: rgba(251, 191, 36, 0.14);
    --warn-bd: rgba(251, 191, 36, 0.42);
    --warn-tx: #fbbf24;
    --code-bg: #090e1c;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  }}
  [data-theme="light"] {{
    --bg: #f6f8fc;
    --bg-elev: #ffffff;
    --bg-card: #ffffff;
    --bg-hover: #f1f5fb;
    --border: #dce3f0;
    --text: #0f172a;
    --muted: #475569;
    --accent: #2563eb;
    --accent-2: #7c3aed;
    --pos-bg: rgba(16, 185, 129, 0.13);
    --pos-bd: rgba(5, 150, 105, 0.35);
    --pos-tx: #047857;
    --pareto-bg: rgba(2, 132, 199, 0.12);
    --pareto-bd: rgba(2, 132, 199, 0.35);
    --pareto-tx: #0369a1;
    --neg-bg: rgba(220, 38, 38, 0.10);
    --neg-bd: rgba(220, 38, 38, 0.32);
    --neg-tx: #b91c1c;
    --neu-bg: rgba(100, 116, 139, 0.10);
    --neu-bd: rgba(100, 116, 139, 0.25);
    --neu-tx: #334155;
    --warn-bg: rgba(217, 119, 6, 0.12);
    --warn-bd: rgba(217, 119, 6, 0.35);
    --warn-tx: #b45309;
    --code-bg: #f1f5f9;
    --shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.55;
  }}
  .container {{ max-width: 1520px; margin: 0 auto; padding: 24px 24px 72px; }}
  header.hero {{
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.18), rgba(124, 58, 237, 0.16) 55%, rgba(16, 185, 129, 0.12));
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 28px 32px;
    box-shadow: var(--shadow);
    margin-bottom: 24px;
    position: relative;
  }}
  .hero-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; flex-wrap: wrap; }}
  .eyebrow {{
    display: inline-block;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 8px;
  }}
  h1 {{ margin: 0 0 10px; font-size: clamp(24px, 3vw, 34px); line-height: 1.18; letter-spacing: -0.02em; }}
  .subtitle {{ margin: 0; max-width: 880px; color: var(--muted); font-size: 15.5px; }}
  .theme-btn {{
    background: var(--bg-card);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }}
  .theme-btn:hover {{ background: var(--bg-hover); }}

  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px;
    margin-top: 22px;
  }}
  .kpi {{
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 15px 18px;
  }}
  .kpi-num {{ font-size: 26px; font-weight: 800; letter-spacing: -0.02em; }}
  .kpi-num.pos {{ color: var(--pos-tx); }}
  .kpi-num.pareto {{ color: var(--pareto-tx); }}
  .kpi-label {{ font-size: 12.5px; color: var(--muted); margin-top: 4px; }}

  .section {{
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 24px 26px;
    margin-bottom: 24px;
    box-shadow: var(--shadow);
  }}
  .section h2 {{ margin: 0 0 6px; font-size: 20px; letter-spacing: -0.01em; }}
  .section-sub {{ margin: 0 0 18px; color: var(--muted); font-size: 14px; }}

  /* Quick Finder */
  .finder-grid {{
    display: grid;
    grid-template-columns: minmax(260px, 340px) 1fr;
    gap: 20px;
    align-items: start;
  }}
  @media (max-width: 860px) {{ .finder-grid {{ grid-template-columns: 1fr; }} }}
  .finder-controls {{
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }}
  label.ctl-lbl {{ display: block; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px; }}
  select.ctl, input.ctl {{
    width: 100%;
    padding: 10px 12px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--text);
    font-size: 14px;
    font-weight: 600;
  }}
  .finder-result {{
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px 22px;
    min-height: 200px;
  }}
  .rec-header {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 8px; }}
  .rec-title {{ font-size: 18px; font-weight: 800; }}
  .rec-badge-hero {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 8px 16px;
    border-radius: 12px;
    font-size: 16px;
    font-weight: 800;
    letter-spacing: -0.01em;
    border: 2px solid transparent;
  }}
  .rec-badge-hero.pill-pos {{
    background: var(--pos-bg);
    border-color: var(--pos-tx);
    color: var(--pos-tx);
    box-shadow: 0 0 18px rgba(16, 185, 129, 0.22);
  }}
  .rec-badge-hero.pill-pareto {{
    background: var(--pareto-bg);
    border-color: var(--pareto-tx);
    color: var(--pareto-tx);
    box-shadow: 0 0 18px rgba(56, 189, 248, 0.25);
  }}
  .rec-badge-hero.pill-neg {{
    background: var(--neg-bg);
    border-color: var(--neg-tx);
    color: var(--neg-tx);
    box-shadow: 0 0 14px rgba(248, 113, 113, 0.18);
  }}
  .rec-badge-hero.pill-neu {{
    background: var(--neu-bg);
    border-color: var(--neu-bd);
    color: var(--neu-tx);
  }}
  .rec-meta {{ font-size: 13px; color: var(--muted); margin-bottom: 8px; }}
  .lookup-callouts {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
    gap: 8px;
    margin: 8px 0 12px;
  }}
  .lstat {{
    border-radius: 10px;
    padding: 7px 10px;
    border: 1px solid var(--border);
    background: var(--bg);
    display: flex;
    flex-direction: column;
    gap: 1px;
  }}
  .lstat.good {{
    background: var(--pos-bg);
    border-color: var(--pos-bd);
    box-shadow: 0 0 0 1px rgba(16, 185, 129, 0.14) inset;
  }}
  .lstat.pareto {{
    background: var(--pareto-bg);
    border-color: var(--pareto-bd);
    box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.16) inset;
  }}
  .lstat.warn {{
    background: var(--warn-bg);
    border-color: var(--warn-bd);
  }}
  .lstat.neg {{
    background: var(--neg-bg);
    border-color: var(--neg-bd);
  }}
  .lstat-k {{
    font-size: 9.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
  }}
  .lstat-v {{
    font-size: 17px;
    font-weight: 800;
    line-height: 1.15;
    letter-spacing: -0.02em;
    color: var(--text);
  }}
  .lstat.good .lstat-v {{ color: var(--pos-tx); }}
  .lstat.pareto .lstat-v {{ color: var(--pareto-tx); }}
  .lstat.warn .lstat-v {{ color: var(--warn-tx); }}
  .lstat.neg .lstat-v {{ color: var(--neg-tx); }}
  .lstat-sub {{
    font-size: 11px;
    font-weight: 600;
    color: var(--text);
    opacity: 0.85;
  }}
  .bar-row {{ display: grid; grid-template-columns: 135px 1fr 140px; gap: 10px; align-items: center; margin-bottom: 7px; font-size: 13px; }}
  .bar-track {{ height: 10px; border-radius: 99px; background: var(--bg); overflow: hidden; border: 1px solid var(--border); }}
  .bar-fill {{ height: 100%; border-radius: 99px; background: var(--accent); }}
  .bar-fill.prose {{ background: var(--muted); opacity: 0.7; }}
  .bar-fill.best {{ background: var(--pos-tx); }}

  /* Filter toolbar */
  .toolbar {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin-bottom: 14px; }}
  .btn-group {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .fbtn {{
    padding: 7px 13px;
    border-radius: 99px;
    border: 1px solid var(--border);
    background: var(--bg-card);
    color: var(--muted);
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }}
  .fbtn.active, .fbtn:hover {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .search-box {{ width: 240px; max-width: 100%; }}

  /* Legend */
  .legend {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 12.5px; color: var(--muted); margin-bottom: 12px; align-items: center; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; vertical-align: middle; }}

  /* Tables */
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: middle; }}
  thead th {{
    background: var(--bg-card);
    font-size: 11.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted);
    position: sticky;
    top: 0;
    z-index: 2;
    white-space: nowrap;
  }}
  .sticky-col {{
    position: sticky;
    left: 0;
    background: var(--bg-elev);
    z-index: 1;
    border-right: 1px solid var(--border);
    min-width: 185px;
  }}
  thead .sticky-col {{ background: var(--bg-card); z-index: 3; }}
  tbody tr:hover td {{ background: var(--bg-hover); }}
  tbody tr:hover td.sticky-col {{ background: var(--bg-hover); }}
  .tier-sep td {{
    background: var(--bg-card) !important;
    font-size: 11.5px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--accent);
    padding: 7px 12px;
  }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .muted {{ color: var(--muted); }}
  .best-val {{ font-weight: 800; color: var(--pos-tx); }}
  a.model-link {{ color: var(--text); font-weight: 700; text-decoration: none; border-bottom: 1px dashed var(--accent); }}
  a.model-link:hover {{ color: var(--accent); border-bottom-style: solid; }}

  /* Matrix Cells */
  td.mcell {{
    text-align: center;
    cursor: pointer;
    padding: 6px 5px;
    min-width: 86px;
    transition: transform 0.08s ease;
  }}
  td.mcell:hover {{ outline: 2px solid var(--accent); outline-offset: -2px; }}
  .mc-box {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    border-radius: 8px;
    padding: 5px 4px;
    border: 1px solid transparent;
    line-height: 1.2;
  }}
  .mc-win {{ background: var(--pos-bg); border-color: var(--pos-bd); }}
  .mc-pareto {{ background: var(--pareto-bg); border-color: var(--pareto-bd); }}
  .mc-tie {{ background: var(--neu-bg); border-color: var(--neu-bd); }}
  .mc-prose {{ background: var(--neg-bg); border-color: var(--neg-bd); }}
  .mc-floor {{ background: transparent; opacity: 0.45; }}
  .mc-badge {{ font-size: 11.5px; font-weight: 800; letter-spacing: 0.02em; }}
  .mc-win .mc-badge {{ color: var(--pos-tx); }}
  .mc-pareto .mc-badge {{ color: var(--pareto-tx); }}
  .mc-prose .mc-badge {{ color: var(--neg-tx); }}
  .mc-rate {{ font-size: 11px; color: var(--text); font-weight: 600; margin-top: 2px; }}
  .mc-delta {{ font-size: 10.5px; color: var(--muted); margin-top: 1px; }}
  .mc-win .mc-delta {{ color: var(--pos-tx); }}
  .mc-pareto .mc-delta {{ color: var(--pareto-tx); }}
  .mc-prose .mc-delta {{ color: var(--neg-tx); }}
  .mc-empty {{ color: var(--muted); opacity: 0.35; font-size: 12px; }}

  /* Pills */
  .pill {{
    display: inline-block;
    padding: 3px 8px;
    border-radius: 99px;
    font-size: 11.5px;
    font-weight: 700;
    border: 1px solid transparent;
    white-space: nowrap;
  }}
  .pill-pos {{ background: var(--pos-bg); border-color: var(--pos-bd); color: var(--pos-tx); }}
  .pill-pareto {{ background: var(--pareto-bg); border-color: var(--pareto-bd); color: var(--pareto-tx); }}
  .pill-neg {{ background: var(--neg-bg); border-color: var(--neg-bd); color: var(--neg-tx); }}
  .pill-neu {{ background: var(--neu-bg); border-color: var(--neu-bd); color: var(--neu-tx); }}
  .pill-warn {{ background: var(--warn-bg); border-color: var(--warn-bd); color: var(--warn-tx); }}

  /* Spec Cards */
  .spec-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .spec-card {{
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 15px 16px;
  }}
  .spec-card h3 {{ margin: 0 0 6px; font-size: 15px; display: flex; align-items: center; gap: 8px; }}
  .spec-card p {{ margin: 0 0 8px; font-size: 13px; color: var(--muted); }}
  .spec-use {{ font-size: 12px; font-weight: 600; color: var(--text); }}

  /* Code Example Tabs */
  .tabs {{ display: flex; flex-wrap: wrap; gap: 6px; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 14px; }}
  .tab-btn {{
    padding: 8px 14px;
    border-radius: 9px;
    border: 1px solid var(--border);
    background: var(--bg-card);
    color: var(--muted);
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
  }}
  .tab-btn.active {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .tab-panel {{ display: none; }}
  .tab-panel.active {{ display: block; }}
  pre.code-sample {{
    margin: 0;
    background: var(--code-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    overflow-x: auto;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 12.5px;
    line-height: 1.5;
    color: var(--text);
  }}

  /* Caveat cards */
  .caveat-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }}
  .caveat {{
    background: var(--warn-bg);
    border: 1px solid var(--warn-bd);
    border-radius: 12px;
    padding: 15px 17px;
  }}
  .caveat h3 {{ margin: 0 0 6px; font-size: 14.5px; color: var(--warn-tx); }}
  .caveat p {{ margin: 0; font-size: 13px; color: var(--text); }}

  .footer {{ text-align: center; color: var(--muted); font-size: 12.5px; margin-top: 28px; }}
  @media print {{
    .theme-btn, .toolbar, .finder-controls {{ display: none !important; }}
    body {{ background: #fff; color: #000; }}
    .section {{ box-shadow: none; break-inside: avoid; }}
  }}
</style>
</head>
<body>
<div class="container">

  <!-- HERO -->
  <header class="hero">
    <div class="hero-top">
      <div>
        <span class="eyebrow">spec-prompting &middot; Empirical Playbook &middot; 2026-12-30 &middot; <a class="model-link" href="https://github.com/jfornghnd/spec-prompting" target="_blank" rel="noopener noreferrer">GitHub</a></span>
        <h1>Structured Prompt Specs That Cut Frontier Reasoning &amp; Output Tokens</h1>
        <p class="subtitle">
          Across <strong>4 frontier labs (20 tiers, 48 polyglot tasks)</strong>, compiling coding prompts into pure-ASCII specs (<code>F26</code>) cuts within-effort thinking tokens <strong>-8% to -68%</strong>, output tokens <strong>-5% to -22%</strong>, and latency <strong>-6% to -25%</strong> with a pooled pass-rate difference of (<code>{pooled_acc['delta_pp']:+.2f} pp</code>, <code>p = {pooled_acc['p_two_sided']:.2f}</code>) &mdash; though longer spec headers can raise total <code>input + output</code> tokens on some models. For weaker local sub-agents on messy issues, having a lead clarify the task into clean Markdown or a contract boosts pass rates <strong>+18 to +24 pp</strong> (while formal notation itself does not beat clean expanded Markdown for local accuracy). Backed by <strong>{total_clean:,} retained V1 compiler-verified runs</strong> (<code>53,374</code> in the <code>37 &times; 13</code> matrix) + V2 controlled suites across <strong>{len(models)} model tiers and 13 languages</strong>.
        </p>
      </div>
      <button class="theme-btn" id="themeToggle" type="button">Switch to Light Theme</button>
    </div>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-num pareto">{n_f26_think_sig} / {n_reasoning_tiers} Frontier Tiers</div>
        <div class="kpi-label"><strong>Within-effort Poly8 efficiency (All 4 Labs):</strong> <code>F26</code> cuts thinking tokens (<code>{n_f26_think_holm}</code> Holm) &amp; output on <code>{n_f26_out_sig}/20</code> (<code>{n_f26_out_holm}</code> Holm) at <code>{pooled_acc['delta_pp']:+.2f} pp</code> (95% CI <code>[{pooled_acc['ci95'][0]:+.2f}, {pooled_acc['ci95'][1]:+.2f}]</code>). Caveat: <code>in+out</code> total tokens rose on <code>{n_f26_tot_up}/20</code> tiers due to longer inputs.</div>
      </div>
      <div class="kpi">
        <div class="kpi-num pos">+19.4 to +23.6 pp</div>
        <div class="kpi-label"><strong>V2 Lead Clarification (12 mini-repos, 6 local models):</strong> Replicated at both <code>T=0.0</code> (<code>55.6% &rarr; 75.0–79.2%</code>) and <code>T=1.0</code> (<code>70.8% &rarr; 91.7%</code>, <code>p &le; 0.008</code>). Well-structured Markdown (<code>D1</code>) matches ASCII specs (<code>D3</code>).</div>
      </div>
      <div class="kpi">
        <div class="kpi-num pos">+10.7 pp (p = 0.027)</div>
        <div class="kpi-label"><strong>Clean Matched-System CL-53 (4B–8B):</strong> <code>F36</code> <code>52.8%</code> vs <code>P_RAW</code> <code>42.1%</code> (<code>+5.9 pp</code> all-9 <code>M_PLUS</code>, <code>p=0.012</code>). Clarity drives the lift: no notation beat <code>M_PLUS</code> Markdown with identical facts.</div>
      </div>
      <div class="kpi">
        <div class="kpi-num">{len(models)} Tiers &times; 13 Langs</div>
        <div class="kpi-label">Google <code>Neon</code>/<code>Helium</code>, OpenAI <code>GPT-6.2/6.1</code>, xAI <code>Grok-4.7/4.6</code>, Anthropic <code>Claude Opus/Sonnet 5.6/5.5</code> + 17 local models (<code>4B–35B</code>)</div>
      </div>
    </div>
  </header>

  <!-- 1. INTERACTIVE QUICK FINDER -->
  <section class="section" id="finder">
    <h2>1. Instant Lookup: Find Your Model &amp; Language</h2>
    <p class="section-sub">Select your model and language (or click any cell in the Master Matrix below) to get an immediate spec recommendation and full breakdown of every format tested.</p>
    <div class="finder-grid">
      <div class="finder-controls">
        <div>
          <label class="ctl-lbl" for="selModel">Your Model</label>
          <select class="ctl" id="selModel"></select>
        </div>
        <div>
          <label class="ctl-lbl" for="selLang">Your Programming Language</label>
          <select class="ctl" id="selLang"></select>
        </div>
        <div id="modelArchBox" style="font-size:12.5px; color:var(--muted); border-top:1px solid var(--border); padding-top:10px;"></div>
      </div>
      <div class="finder-result" id="finderResult"></div>
    </div>
  </section>

  <!-- 2. GLANCEABLE MASTER MATRIX -->
  <section class="section" id="matrix">
    <h2>2. Master Lookup Matrix: Highest Observed Spec per Cell (Exploratory)</h2>
    <p class="section-sub">
      Every cell shows the <strong>highest-observed spec</strong>, its <strong>pass rate</strong>, and its <strong>delta vs. complete acceptance-spec English prose (<code>F0_EN_PROSE</code>)</strong> (or within-effort thinking-token savings on frontier models tied on accuracy).
      <strong>Exploratory discipline:</strong> each Poly8/Tauri cell has <code>6</code> tasks; taking <code>max(5 specs) - Prose</code> per cell produces ~<code>+3.2 pp</code> by random chance alone (shuffle test across 17 local models). Use Section 4's pooled <code>p</code>-values for validated claims. <strong>Click any cell</strong> to inspect every format tested.
    </p>

    <div class="toolbar">
      <div class="btn-group" id="tierFilters">
        <button class="fbtn active" data-tier="all" type="button">All Models ({len(models)})</button>
        <button class="fbtn" data-tier="frontier" type="button">Frontier Cloud</button>
        <button class="fbtn" data-tier="flagship" type="button">26B–35B Local Flagships</button>
        <button class="fbtn" data-tier="specialized" type="button">Quantized / Coder / SSM</button>
        <button class="fbtn" data-tier="small" type="button">4B–14B Small / Mid Dense</button>
      </div>
      <input class="ctl search-box" id="modelSearch" type="search" placeholder="Filter models (e.g. Helium, Muse, Gemma, Qwen)...">
    </div>

    <div class="legend">
      <span><i class="dot" style="background:var(--pos-tx)"></i>Structured Spec Beats Prose (+pp accuracy)</span>
      <span><i class="dot" style="background:var(--pareto-tx)"></i>Tied Accuracy + Lower Thinking Tokens / Latency</span>
      <span><i class="dot" style="background:var(--neu-tx)"></i>Exact Accuracy Tie</span>
      <span><i class="dot" style="background:var(--neg-tx)"></i>Keep English Prose (Prose won this cell)</span>
      <span><span class="muted">&mdash;</span> Not tested in this suite</span>
    </div>

    <div class="table-wrap">
      <table id="masterMatrix">
        <thead>
          <tr>
            <th class="sticky-col">Model</th>
            {"".join(f"<th style='text-align:center'>{esc(n)}<br><span style='font-weight:500;opacity:0.75;font-size:10px'>{esc(s)}</span></th>" for _, n, s in LANGUAGES)}
          </tr>
        </thead>
        <tbody id="matrixBody"></tbody>
      </table>
    </div>
  </section>

  <!-- 3. SPEC FIELD GUIDE -->
  <section class="section" id="specs">
    <h2>3. Plain-English Guide to the Winning Prompt Specs</h2>
    <p class="section-sub">
      All winning specs share two rules discovered in our experiments: <strong>100% pure ASCII</strong> (never Unicode math symbols) and <strong>100% lossless</strong> (never omit an edge case or ban).
      They are actually <em>easier</em> for engineers to audit than long paragraphs of prose.
    </p>

    <div class="spec-grid">
      <div class="spec-card">
        <h3><span class="pill pill-pos">F28 Native</span> Language-Native Spec</h3>
        <p>Writes the specification inside the target language's own doc-comments (<code>///</code> in Rust, JSDoc in TS, GoDoc in Go) plus typed signatures and concrete assertion examples.</p>
        <div class="spec-use">Best for: Frontier Cloud (<code>Helium-Low/Med</code>), 8-language Polyglot, Tauri v2, and Pure Dense models.</div>
      </div>
      <div class="spec-card">
        <h3><span class="pill pill-pos">F26 Router</span> Semantic-Router TRS</h3>
        <p>Pure-ASCII <code>[SIG]</code> / <code>[GOAL]</code> / <code>[R#] cond ~&gt; act</code> transitions + <code>[INV]</code> + <code>[FORBID]</code>.</p>
        <div class="spec-use">Best for: Frontier reasoning Poly8 thinking/output cuts (15/19 tiers). Avoid on complex local Track 1 specs.</div>
      </div>
      <div class="spec-card">
        <h3><span class="pill pill-pos">F14 TRS</span> Term-Rewriting Rules</h3>
        <p>Compact state transitions (<code>[Rn] LHS ~&gt; RHS</code>), invariants (<code>NF!</code>), and forbidden rules (<code>_|_</code>).</p>
        <div class="spec-use">Best for: Frontier thinking cuts (e.g. <code>GPT-6.1-Terra</code>), compact SQL/TDD specs, and Optical Vision prompting.</div>
      </div>
      <div class="spec-card">
        <h3><span class="pill pill-pareto">F29 Diff-TRS</span> Defect-Constraint Patch Spec</h3>
        <p>Explicitly separates <code>[STARTER]</code> code from <code>MUST</code> / <code>MUST_NOT</code> / <code>PRESERVE</code> constraints for surgical repairs.</p>
        <div class="spec-use">Best for: Bugfixes &amp; refactors with starter code (small pooled diff-churn reduction); avoid on <code>Qwen2.5-Coder-14B</code> Rust.</div>
      </div>
      <div class="spec-card">
        <h3><span class="pill pill-pos">F34 / F36</span> Prolog Horn &amp; Piecewise Math</h3>
        <p><code>F34</code> encodes rules as Prolog Horn clauses; <code>F36</code> writes pure-ASCII piecewise branches.</p>
        <div class="spec-use">Best for: Short single-function Python on 4B–8B models (<code>+10.7 pp</code> vs <code>P_RAW</code>). Avoid on complex local tasks &amp; <code>Claude-Sonnet</code>.</div>
      </div>
      <div class="spec-card">
        <h3><span class="pill pill-neu">M+ / Markdown</span> Structured Markdown</h3>
        <p>Clean plain-English headings, typed inputs/outputs, ordered rules, invariants, and edge cases in standard Markdown.</p>
        <div class="spec-use">Key finding: Matches or beats specialized ASCII notation on both V2 Track 2 (<code>91.7%</code> at T=1.0) and Clean <code>CL-53</code> (<code>67.3%</code>).</div>
      </div>
    </div>

    <div class="tabs" data-tabgroup="examples">
      <button class="tab-btn active" data-tab="ex-prose" type="button">F0: English Prose (Baseline)</button>
      <button class="tab-btn" data-tab="ex-f28" type="button">F28: Language-Native (Exact)</button>
      <button class="tab-btn" data-tab="ex-f26" type="button">F26: Semantic-Router (Exact)</button>
      <button class="tab-btn" data-tab="ex-f14" type="button">F14: TRS Rewrite (Exact)</button>
      <button class="tab-btn" data-tab="ex-f29" type="button">F29: Diff-Patch Bugfix (Exact)</button>
      <button class="tab-btn" data-tab="ex-f34" type="button">F34: Horn clauses + legend</button>
      <button class="tab-btn" data-tab="ex-f36" type="button">F36: Piecewise Math (Exact)</button>
    </div>
    <p class="section-sub" style="margin-bottom:10px;font-size:12.5px;">Every spec tab below is auto-rendered directly from <code>formats/renderers.py</code> on the exact same task (zero hand-written drift from evaluated wire syntax).</p>
    <div class="tab-panel active" id="ex-prose"><pre class="code-sample">{ex_prose_txt}</pre></div>
    <div class="tab-panel" id="ex-f28"><pre class="code-sample">{ex_f28_txt}</pre></div>
    <div class="tab-panel" id="ex-f26"><pre class="code-sample">{ex_f26_txt}</pre></div>
    <div class="tab-panel" id="ex-f14"><pre class="code-sample">{ex_f14_txt}</pre></div>
    <div class="tab-panel" id="ex-f29"><pre class="code-sample">{ex_f29_txt}</pre></div>
    <div class="tab-panel" id="ex-f34"><pre class="code-sample">{ex_f34_txt}</pre></div>
    <div class="tab-panel" id="ex-f36"><pre class="code-sample">{ex_f36_txt}</pre></div>
  </section>

  <!-- 4. DEEP-DIVE COMPARISON TABLES -->
  <section class="section" id="deepdive">
    <h2>4. Full Benchmark Comparison Tables (All 13 Languages &amp; Experiments)</h2>
    <p class="section-sub">Switch tabs to inspect raw pass rates, thinking-token savings, permutation <code>p</code>-values, quantization recovery, optical vision, and objective code quality.</p>

    <div class="tabs" data-tabgroup="tables">
      <button class="tab-btn active" data-tab="tb-pareto" type="button">All-4-Lab Frontier Efficiency</button>
      <button class="tab-btn" data-tab="tb-grok" type="button">Grok efficiency</button>
      <button class="tab-btn" data-tab="tb-v2" type="button">V2 Delegation &amp; Official Sampling</button>
      <button class="tab-btn" data-tab="tb-poly8" type="button">Poly8 (8 Languages)</button>
      <button class="tab-btn" data-tab="tb-tauri" type="button">Tauri v2 (Rust &harr; TS)</button>
      <button class="tab-btn" data-tab="tb-scaling" type="button">4B&rarr;35B Scaling Law</button>
      <button class="tab-btn" data-tab="tb-ablations" type="button">Quantization &amp; SSM Ablations</button>
      <button class="tab-btn" data-tab="tb-quality" type="button">Objective Code Quality</button>
      <button class="tab-btn" data-tab="tb-vision" type="button">4-Lab Optical Vision</button>
    </div>

    <div class="tab-panel active" id="tb-pareto">
      <h3 style="margin:0 0 8px;font-size:15.5px;">All-4-Lab Frontier Poly8 Within-Effort Efficiency Matrix (<code>F26</code> vs. Complete Prose, 48 Tasks)</h3>
      <p class="section-sub" style="margin-bottom:12px;">Every comparison is strictly <strong>within the same effort tier</strong> (task-cluster sign-flip permutation, 10,000 draws; <code>Sol-Low</code> has 0 thinking tokens = <code>n.a.</code>). Pooled accuracy delta: <code>{pooled_acc['delta_pp']:+.2f} pp</code> (95% CI <code>[{pooled_acc['ci95'][0]:+.2f}, {pooled_acc['ci95'][1]:+.2f}]</code>, <code>p={pooled_acc['p_two_sided']:.3f}</code>). <strong>Net token caveat:</strong> <code>F26</code> lengthens input prompts (+19.4% on Claude), so recorded <code>in+out</code> total tokens <em>increased</em> significantly on <strong>{n_f26_tot_up}/20 tiers</strong> (all 8 Claude tiers +5.7% to +12.5%) and fell on {n_f26_tot_down}/20. On billed USD, Grok-4.7/4.6-Med saved -8% to -16% while <code>Sonnet-5.5-Low</code> cost <strong>+6.6% more</strong> (<code>p&lt;0.001</code>). Also avoid <code>F36</code> on <code>Claude-Sonnet</code> (+15–17% thinking).</p>
      <div class="table-wrap" style="margin-bottom:22px;">
        <table>
          <thead><tr>
            <th class="sticky-col">Frontier Tier (Poly8, 48 Tasks)</th><th class="num">F26 vs Prose Acc</th>
            <th>Thinking &Delta; (p)</th><th class="num">Input &Delta;</th><th>Output &Delta; (p)</th><th>Total (In+Out) &Delta; (p)</th><th>Latency &Delta; (p)</th>
            <th>Billed Cost &Delta; (p)</th><th class="num">Sig Think Down / 5</th>
          </tr></thead>
          <tbody>{"".join(crosslab_rows_html)}</tbody>
        </table>
      </div>
      <p style="margin:-14px 0 20px;font-size:12.5px;color:var(--muted);line-height:1.55;">
        <strong>Grok 4.7 Medium</strong> used 23.9% less reasoning with F26 on Poly8 and 2.1% more on 17 matched V2 Python tasks. The Grok efficiency tab compares F34 and F26 across 1,728 additional Python calls and explains historical cache accounting.<br>
        <strong>CLI scaffolding note:</strong> Each lab ran through its native CLI (<code>claude</code> stripped to <code>~2.3k</code> input tokens via <code>--system-prompt</code> / <code>--setting-sources ""</code>; <code>grok</code>, <code>codex</code>, and <code>helium</code> retained <code>~15&ndash;21k</code> of built-in CLI scaffolding and user skills). Because <code>Input &Delta;</code>, <code>Total (In+Out) &Delta;</code>, and <code>Billed Cost &Delta;</code> depend on that denominator, read every percentage strictly <strong>within</strong> its row &mdash; do not compare raw inputs or dollars across CLIs. In absolute tokens per task, <code>F26</code> adds <code>~+250</code> to <code>+450</code> input tokens (<code>Claude</code> <code>+454</code>, <code>Codex</code> <code>+246</code>), which is easily outweighed by large output cuts on heavy reasoners (<code>Grok-4.7-Med</code> <code>-3,300</code> out, <code>Grok-4.7-Low</code> <code>-1,208</code> out) but exceeds smaller output cuts on concise reasoners (<code>Claude-Opus-5.6-Med</code> <code>-173</code> out, <code>GPT-6.2-Sol-Med</code> <code>-197</code> out).
      </p>
      <h3 style="margin:0 0 10px;font-size:15.5px;">Within-Effort Accuracy + Thinking Tokens + Latency Across Frontier Cloud Suites</h3>
      <div class="table-wrap" style="margin-bottom:20px;">
        <table>
          <thead><tr>
            <th class="sticky-col">Model &amp; Suite</th><th class="num">N</th><th class="num">Prose Acc</th>
            <th>Highest-Observed Spec</th><th class="num">Prose Think</th><th class="num">Struct Think</th>
            <th>Think &Delta;</th><th class="num">Latency (Prose &rarr; Struct)</th>
          </tr></thead>
          <tbody>{"".join(frontier_rows_html)}</tbody>
        </table>
      </div>
      <h3 style="margin:0 0 10px;font-size:15.5px;">Paired Task-Cluster Permutation Tests on Thinking Tokens &amp; Latency</h3>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Model &amp; Suite</th><th>Spec vs Prose</th><th>Metric</th><th class="num">Tasks</th>
            <th class="num">Prose Mean</th><th class="num">Struct Mean</th><th>Change</th><th>Two-Sided p</th>
          </tr></thead>
          <tbody>{"".join(think_p_html)}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-grok">
      <h3>Choosing a Grok configuration</h3>
      <p class="section-sub">For self-contained coding, start with <strong>4.7 Low + F34</strong> for a balance of pass rate and total tokens. On Poly8, 4.6 Low with prose had the lowest estimated total. Medium F26 had the highest observed Grok pass rate. Each of the 48 tasks has equal weight here. Output includes thinking and estimated totals include cache reads.</p>
      {grok_table("README.md", "#### Selected Grok configurations on Poly8")}
      <p class="section-sub">At fixed 4.7 Low effort, F34 saved <strong>3.9% of total tokens</strong> versus prose. Compared with 4.7 Medium prose, Low F34 saved 77.6% of thinking, 72.4% of output, <strong>27.6% of estimated total tokens</strong> and 51.65% of reported cost. Both passed 91.7%. The latter comparison changes effort and format together.</p>
      <details>
        <summary style="cursor:pointer">Task routing and single-turn CLI example</summary>
        {grok_table("README-FOR-AGENTS.md", "### Grok delegation")}
        <p class="section-sub">Save the F34 legend and task together as <code>task.f34</code>. The F34 example tab above shows both parts. Replace the example with your own requirements.</p>
        <pre class="code-sample">{grok_cli}</pre>
        <p class="section-sub">This shortened instruction and escalation from Low to Medium after a failed check are proposed practices. Neither was tested end to end. Keep tools and multiple turns available for repository work.</p>
      </details>
      <h3>Grok 4.7 Medium · 1,728 calls across two controlled studies</h3>
      <p class="section-sub"><strong>F34 Horn clauses used less reasoning on average than both English and F26 transition rules.</strong>
        The tasks covered integer sequences, text and inventories in Python. Each format passed 575 of 576 assignments.
        F34 reduced average CLI-reported cost by about 2.9% versus English in each study.</p>
      {grok_table("README.md", "#### Measured totals on Python command tasks")}
      <p class="section-sub">These are arithmetic means across the two Medium studies. For F34, input averaged 22,673 tokens, about 91% of the total. F34 saved only 0.35% in full tokens versus prose on these tasks. The Low recommendation draws on Poly8.</p>
      <h3>First study · 96 command sets</h3>
      <p class="section-sub">Each set grew from 4 to 8 to 12 commands. Half the sets read the original input each time. The other half read the last result.
        Changes compare geometric means of reasoning tokens plus one. The last column adjusts for seven tests. The middle contrast tests whether eight commands gave a greater saving than the endpoints. Neither format showed a clear eight-command optimum.</p>
      {grok_table("grok_complexity/RESULTS.md", "## Seven planned comparisons")}
      {grok_chart("grok_complexity/complexity.png", "F34 saved 20.2%, 8.9% and 8.5% versus English at 4, 8 and 12 commands. F26 saved about 6% to 7% at all three levels.")}
      <h3>Matched replication · 144 new command sets</h3>
      <p class="section-sub">Each set ran in both modes. The exploratory F26 dependency shift shrank from 14.1% to 2.9% (p = 0.579). The first row is the primary test. The last column adjusts the remaining four tests together. Positive shifts mean higher relative reasoning use with dependencies or at 12 commands.</p>
      {grok_table("grok_complexity/matched/RESULTS.md", "## Planned replication tests")}
      <p class="section-sub">Across both modes, F34 used 17.3% less reasoning than English and 10.3% less than F26. These averages are descriptive. The results support trying F34 for similar tasks. They do not establish a command-count threshold for switching formats.</p>
      {grok_chart("grok_complexity/matched/complexity.png", "Matched F34 reductions versus English were 20.3%, 17.3% and 14.1% at 4, 8 and 12 commands.")}
      <p class="section-sub"><a class="model-link" href="https://github.com/jfornghnd/spec-prompting/tree/main/grok_complexity">Study designs, response archives, metrics and reproduction instructions</a></p>
      <h3>Earlier exploratory pilot · 120 attempts</h3>
      <p class="section-sub"><strong>The Poly8 reasoning savings did not carry over to complex Python.</strong>
        F26 used 2.1% more reasoning than the full English contract on 17 matched tasks. On fresh tasks, F34 used 17.1% less than F26.
        Five of six families favored F34, but the exact test was inconclusive. Increasing the command count produced no consistent trend.</p>
      <h3>Five exploratory experiments</h3>
      <p class="section-sub">Changes compare the first format with the second. The tests and bootstrap intervals use 18 V2 tasks or six fresh families as sampling units, with incomplete pairs omitted. The exact p-values are unadjusted. With six families, bootstrap intervals can be unstable.</p>
      {grok_table("grok_pilot/RESULTS.md", "## Paired reasoning comparisons")}
      <h3>Pass counts and average usage</h3>
      <p class="section-sub">The 120 attempts are separate from V1. Pfull is continuous English with the complete E5 contract. E5 uses ordered English, F26 uses transition rules and F34 uses Horn clauses. The 8-command rows reuse fresh calls for the system prompt comparison.
        Two calls on <code>p1_09</code> timed out. They count as failures and have no usage data. Paired comparisons above use matched tasks, so their percentages can differ from ratios of the means below.</p>
      {grok_table("grok_pilot/RESULTS.md", "## Per-call means")}
      <p class="section-sub">All three V2 formats failed a disputed test on <code>p1_01</code>. Excluding it and requiring all three responses leaves 16 tasks, with F26 using 4.6% more reasoning than continuous English.</p>
      <h3>What the CLI counted</h3>
      <p class="section-sub">The system prompt override removed an average of 1,042 input tokens across 12 prompts and left 22,609. Both arms used the CLI. All 118 returned responses counted cache reads separately. The table below applies that convention to V1 as a sensitivity check. Original provider totals were unavailable.</p>
      {grok_table("grok_pilot/CACHE.md", "## Archived Poly8 sensitivity to cache accounting")}
      <p class="section-sub"><a class="model-link" href="https://github.com/jfornghnd/spec-prompting/tree/main/grok_pilot">Read the design, results and attempt logs on GitHub</a></p>
    </div>

    <div class="tab-panel" id="tb-v2">
      <h3 style="margin:0 0 8px;font-size:15.5px;">V2 Track 2: Realistic Issue &amp; Short-Chat Delegation (12 Python Mini-Repos, 1 Target File Each)</h3>
      <p class="section-sub" style="margin-bottom:12px;">On weak local workers (4B–27B), a frontier lead handoff (<code>GPT-6.2-Sol-Medium</code>, 0/36 flagged code blocks) lifts pass rates ~<strong>+20 pp</strong> under both <code>T=0.0</code> (<code>55.6% &rarr; 75.0–79.2%</code>, <code>p &le; 0.004</code>) and <code>T=1.0</code> (<code>70.8% &rarr; 91.7%</code>, <code>p &le; 0.008</code>), while a visible-only retry adds <code>+0.0 pp</code>. <strong>Key nuances:</strong> (1) Markdown (<code>D1</code>) matched or beat ASCII spec (<code>D3</code>: +4.2 pp at T=0, -2.8 pp at T=1.0); (2) strong workers already hit <strong>35/36 (97.2%)</strong> without a handoff; (3) writing a handoff cost ~17.5k lead tokens vs ~17.3k for <code>Sol</code> to solve 12/12 directly — delegation pays off when amortizing one spec or using cheaper local workers.</p>
      <div class="table-wrap" style="margin-bottom:22px;">
        <table>
          <thead><tr>
            <th class="sticky-col">Cohort / Local Sub-Agent</th><th class="num">D0 Direct</th><th class="num">D0 Retry</th>
            <th class="num">Schema E5</th><th class="num">D1 Lead&rarr;MD</th><th class="num">D2 Lead&rarr;Contract</th><th class="num">D3 Lead&rarr;ASCII Spec</th>
          </tr></thead>
          <tbody>{"".join(v2_t2_html)}</tbody>
        </table>
      </div>

      <h3 style="margin:0 0 8px;font-size:15.5px;">V2 Track 1: 7-Arm English-to-Spec Spectrum (18 Complex Python Tasks — All 3 Cohorts)</h3>
      <p class="section-sub" style="margin-bottom:12px;">In the strong-model pilot, Prose (<code>96.3%</code>, 52/54) is already near ceiling, tied within 1 pass of <code>M+</code>/<code>F28</code> (<code>98.1%</code>, 53/54, exact <code>p=1.0</code>). Across <strong>both 6-model local cohorts</strong>, plain Prose achieves the highest or joint-highest pass rate while <code>F26</code> (<code>-10.2</code> to <code>-16.7 pp</code>, <code>p &le; 0.008</code>) and <code>F36</code> (<code>-13.9</code> to <code>-26.9 pp</code>, <code>p &le; 0.012</code>) significantly underperform Prose.</p>
      <div class="table-wrap" style="margin-bottom:22px;">
        <table>
          <thead><tr>
            <th class="sticky-col">Cohort / Model</th><th class="num">N</th><th class="num">P (Prose)</th><th class="num">M (MD)</th>
            <th class="num">M+ (Exp MD)</th><th class="num">E5</th><th class="num">F26</th><th class="num">F28</th><th class="num">F36</th>
          </tr></thead>
          <tbody>{"".join(v2_t1_html)}</tbody>
        </table>
      </div>

      <h3 style="margin:0 0 8px;font-size:15.5px;">Clean CL-53 Ablation (9-ID-Filtered, Matched System Prompt, Zero Doubled Negatives)</h3>
      <p class="section-sub" style="margin-bottom:12px;"><code>P_RAW</code> is the original external prose; the fair test of <em>notation vs. clarity</em> is each arm against <code>M_PLUS</code> Markdown (same canonical facts): across all 9 models, <strong>no notation beat <code>M_PLUS</code> (67.3%)</strong> (<code>F26</code> -0.2 pp, <code>p=1.0</code>; <code>F36</code> -1.7 pp, <code>p=0.37</code>). <em>*Swift-Inkling truncation note:</em> all 35 <code>F28</code> failures and 25 <code>F36</code> rows hit the 3,072-token cap (excl. Swift, pooled <code>F28</code> = 67.2%). Neither pooled winner vs <code>P_RAW</code> survives Holm over 5 arms.</p>
      <div class="table-wrap" style="margin-bottom:22px;">
        <table>
          <thead><tr>
            <th class="sticky-col">Model</th><th>Sampling</th><th class="num">N</th><th class="num">P_RAW</th><th class="num">M_PLUS</th>
            <th class="num">E5</th><th class="num">F26</th><th class="num">F28</th><th class="num">F36</th><th>Best vs P_RAW (p / Holm)</th>
          </tr></thead>
          <tbody>{"".join(v2_cl53_html) or "<tr><td colspan='10' class='muted'>CL-53 data unavailable.</td></tr>"}</tbody>
        </table>
      </div>

      <h3 style="margin:0 0 8px;font-size:15.5px;">Cross-Run Official Sampling (<code>T=1.0</code>) vs. Historical Unified <code>T=0.6</code> (PY20, Matched Keys Only)</h3>
      <p class="section-sub" style="margin-bottom:12px;"><strong>Confound disclosure:</strong> descriptive cross-run comparison (NOT a pure temperature ablation). Historical <code>T=0.6</code> used raw prefill &amp; 2,048 max tokens; official <code>T=1.0</code> used chat completions &amp; 3,072 max tokens (and <code>Muse</code> switched <code>nothink &rarr; low</code>). Computed strictly on matched <code>(task, format, seed)</code> keys. Note: <code>Ternary-Bonsai F26</code> (+15.0 pp at T=0.6) did <em>not</em> replicate at T=1.0 (-5.0 pp).</p>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Model</th><th>Official Flags</th><th class="num">Matched N</th><th class="num">T=0.6 Prose / F26</th>
            <th class="num">Official Prose / F26</th><th>Matched Shift (T=0.6 &rarr; Official)</th>
          </tr></thead>
          <tbody>{"".join(v2_off_html) or "<tr><td colspan='6' class='muted'>Official-sampling data unavailable.</td></tr>"}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-poly8">
      <h3 style="margin:0 0 10px;font-size:15.5px;">By Model (C++20, Go -race, Strict TS, React, Three.js, PostgreSQL 16, Java 21, Bash 5)</h3>
      <div class="table-wrap" style="margin-bottom:20px;">
        <table>
          <thead><tr>
            <th class="sticky-col">Model</th><th class="num">N</th><th class="num">Prose</th>
            <th class="num">F14</th><th class="num">F26</th><th class="num">F28</th>
            <th class="num">F34</th><th class="num">F36</th><th>Best Structured</th><th class="num">p-val</th>
          </tr></thead>
          <tbody>{"".join(poly8_rows_html)}</tbody>
        </table>
      </div>
      <h3 style="margin:0 0 10px;font-size:15.5px;">By Language (All 17 Local Models Pooled)</h3>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Language</th><th class="num">N</th><th class="num">Prose</th>
            <th class="num">F14</th><th class="num">F26</th><th class="num">F28</th>
            <th class="num">F34</th><th class="num">F36</th><th>Best Structured vs Prose</th>
          </tr></thead>
          <tbody>{"".join(poly8_lang_html)}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-tauri">
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Model</th><th class="num">N</th><th class="num">Prose</th>
            <th class="num">F14</th><th class="num">F26</th><th class="num">F28</th>
            <th class="num">F34</th><th class="num">F36</th><th>Best Structured</th>
          </tr></thead>
          <tbody>{"".join(tauri_rows_html)}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-scaling">
      <p class="section-sub" style="margin-bottom:12px;">External 62-task Python benchmark (<code>cartridge-looper</code>) across 15 formats. The smaller the model, the larger the gain from structured specs — Prose placed <strong>dead last (15/15)</strong> on all three 4B–8B dense models (pooled <code>F36 +17.20 pp, p = 0.0002</code>).</p>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Model (Size)</th><th class="num">N</th><th class="num">Prose</th>
            <th>Prose Rank</th><th>Best Structured</th><th>Delta vs Prose</th><th>Cluster p-val</th>
          </tr></thead>
          <tbody>{"".join(cl62_rows_html)}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-ablations">
      <p class="section-sub" style="margin-bottom:12px;">1.76-bit Ternary quantization recovery (<code>Ternary-Bonsai-2.5-27B</code>), Base vs Coder distillation (<code>Qwen3.8-27B</code>), OpenAI <code>GPT-OSS-20B-MoE</code>, and NVIDIA Hybrid Mamba-2 SSM (<code>Nemotron-Cascade-3</code>).</p>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Model &amp; Suite</th><th class="num">N</th><th class="num">Prose</th>
            <th>Best Structured</th><th>Delta vs Prose</th><th class="num">Cluster p-val</th>
          </tr></thead>
          <tbody>{"".join(ab_rows_html)}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-quality">
      <p class="section-sub" style="margin-bottom:12px;">Deterministic automated audits on <strong>passing solutions only</strong> (zero LLM-judge bias): real <code>rustc -D warnings</code>, Python AST McCabe complexity &amp; lint, language hygiene smells, and surgical bugfix diff churn.</p>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Model &amp; Suite</th><th>Best Quality Spec</th><th>Primary Quality Metric</th><th>Secondary Metric</th><th>Diff Minimalism (Lower = Cleaner)</th>
          </tr></thead>
          <tbody>{"".join(qual_rows_html)}</tbody>
        </table>
      </div>
    </div>

    <div class="tab-panel" id="tb-vision">
      <p class="section-sub" style="margin-bottom:12px;">Rendering the prompt text into <code>PNG</code> vs uncompressed <code>BMP</code> images across 4 local VLM variants. <strong>All 232 paired PNG/BMP runs produced 100% identical pass/fail outcomes</strong> (6/232 differed in extracted code); optical <code>F14</code> beat optical Prose by <strong>+10.0 pp</strong> on <code>Muse-Glimmer-1.5-30B-VL</code>.</p>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th class="sticky-col">Vision Model</th><th class="num">Py20 PNG Prose</th><th class="num">Py20 BMP Prose</th>
            <th class="num">Py20 PNG F14</th><th class="num">Py20 BMP F14</th><th class="num">Rust6 PNG Prose</th>
            <th class="num">Rust6 BMP Prose</th><th class="num">Rust6 PNG F14</th><th class="num">Rust6 BMP F14</th>
          </tr></thead>
          <tbody>{"".join(vis_rows_html)}</tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- 5. HONEST BOUNDARIES & GUARDRAILS -->
  <section class="section" id="guardrails">
    <h2>5. Honest Boundaries: When NOT to Use Structured Specs</h2>
    <p class="section-sub">Six empirical boundaries and caveats uncovered across {total_clean:,} V1 runs and V2 suites.</p>
    <div class="caveat-grid">
      <div class="caveat">
        <h3>1. 3D Spatial Geometry (Three.js) on Local Zero-Think Models</h3>
        <p>Local models dropped <strong>-12.0 pp</strong> on average (range -10.8 to -14.1 pp) on Three.js when 3D coordinate/camera prose was compressed into symbolic rules (frontier models hit 240/240 on Prose/F14/F28/F34/F36 and 239/240 on F26). Keep natural prose for local 3D geometry.</p>
      </div>
      <div class="caveat">
        <h3>2. Hybrid Mamba-2 SSM Without &lt;think&gt; (Nemotron-Cascade-3)</h3>
        <p>While <code>F26</code>/<code>M_PLUS</code> boosted compact <code>CL-53</code> (+13.2 pp), disabling <code>&lt;think&gt;</code> on long multi-constraint Rust/Poly8 caused Prose to beat dense specs.</p>
      </div>
      <div class="caveat">
        <h3>3. Complex Local Multi-Part Specs (V2 Track 1)</h3>
        <p>Across both 6-model local Track 1 cohorts (18 tasks, 108/arm), plain Prose outperformed <code>F26</code> (-10.2 to -16.7 pp, <code>p &le; 0.008</code>) and <code>F36</code> (-13.9 to -26.9 pp, <code>p &le; 0.012</code>). Use Markdown or Prose for complex local tasks.</p>
      </div>
      <div class="caveat">
        <h3>4. Never Paraphrase With a Weak Local Model</h3>
        <p>Small-model self-compilation degraded pass rates (e.g. Swift-Inkling <code>-17.5</code> to <code>-27.5 pp</code>, with heavy truncation). Construct structured specs deterministically or via a frontier lead.</p>
      </div>
      <div class="caveat">
        <h3>5. Complete Prose Edges Out Local Poly8 &amp; Tauri Accuracy</h3>
        <p>When your prose prompt is already a <em>complete acceptance specification</em>, pooled local Poly8 pass rates slightly favor Prose (<code>34.1%</code> vs <code>31.4–32.6%</code>). Local accuracy gains come from clarifying <em>messy/underspecified</em> issues (Track 2: ~<code>+20 pp</code>), where Markdown matches ASCII notation.</p>
      </div>
      <div class="caveat">
        <h3>6. Provider Input Overhead, Tauri v2 &amp; Sonnet F36</h3>
        <p><code>F26</code> increases recorded <code>input + output</code> total tokens on 11/20 frontier tiers (all 8 Claude tiers) and raised <code>Sonnet-5.5-Low</code> USD cost +6.6% (<code>p&lt;0.001</code>). <code>Claude-Sonnet</code> spent +15–17% more thinking on <code>F36</code>, and 17/20 frontier tiers spent more thinking on Tauri v2 structured specs.</p>
      </div>
    </div>
  </section>

  <!-- 6. COMPLETE CATALOG OF ALL SPECS EVALUATED -->
  <section class="section" id="catalog">
    <h2>6. Complete Catalog of Every Prompt Spec We Tried (F0&ndash;F36 + Optical)</h2>
    <p class="section-sub">A concise summary of all {len(ALL_SPECS_CATALOG)} prompt formats evaluated across the research campaign — from our natural English baseline and top-performing lossless specs to exotic/compressed formats that failed.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="sticky-col">Spec ID</th>
            <th>Family</th>
            <th>Verdict</th>
            <th>What It Looks Like &amp; Empirical Takeaway</th>
          </tr>
        </thead>
        <tbody>{"".join(spec_cat_html)}</tbody>
      </table>
    </div>
  </section>

  <div class="footer">
    <a class="model-link" href="https://github.com/jfornghnd/spec-prompting" target="_blank" rel="noopener noreferrer">github.com/jfornghnd/spec-prompting</a> &middot;
    Generated automatically from <strong>{total_clean:,} clean verified program executions</strong> across <strong>{len(models)} models</strong>, <strong>13 languages/frameworks</strong>, and <strong>{len(ALL_SPECS_CATALOG)} prompt specs</strong> &middot; Zero external dependencies (works offline).
  </div>
</div>

<script>
const DATA = {json.dumps(payload)};

const selModel = document.getElementById('selModel');
const selLang = document.getElementById('selLang');
const modelArchBox = document.getElementById('modelArchBox');
const finderResult = document.getElementById('finderResult');
const matrixBody = document.getElementById('matrixBody');
const modelSearch = document.getElementById('modelSearch');

// Populate dropdowns
DATA.models.forEach(m => {{
  const o = document.createElement('option');
  o.value = m.id;
  o.textContent = `${{m.name}} (${{m.tier_label}})`;
  selModel.appendChild(o);
}});
DATA.languages.forEach(l => {{
  const o = document.createElement('option');
  o.value = l.key;
  o.textContent = `${{l.name}} — ${{l.sub}}`;
  selLang.appendChild(o);
}});

// Default to Helium-Low + Go (great showcase) or Muse-Glimmer + Rust
selModel.value = 'helium_low';
selLang.value = 'bash';

function renderFinder() {{
  const m = DATA.models.find(x => x.id === selModel.value) || DATA.models[0];
  const lg = DATA.languages.find(x => x.key === selLang.value) || DATA.languages[0];
  const cell = m.cells[lg.key];

  const mLink = m.url
    ? `<a class="model-link" href="${{m.url}}" target="_blank" rel="noopener noreferrer">${{m.name}}</a>`
    : m.name;

  modelArchBox.innerHTML = `<strong>Model:</strong> ${{mLink}}<br><strong>Architecture:</strong> ${{m.arch}}<br><strong>Key Takeaway:</strong> ${{m.note}}`;

  if (!cell) {{
    // Suggest closest fallback language we DO have for this model
    const avail = DATA.languages.filter(x => m.cells[x.key]).map(x => `<button class="fbtn" style="padding:4px 10px" onclick="selectPair('${{m.id}}','${{x.key}}')">${{x.name}}</button>`).join(' ');
    finderResult.innerHTML = `
      <div class="rec-header"><div class="rec-title">${{mLink}} &times; ${{lg.name}}</div><span class="pill pill-neu">Not directly benchmarked</span></div>
      <p class="rec-meta">This exact model/language pair wasn't part of this matrix. Pick one of the benchmarked languages for <strong>${{m.name}}</strong>:</p>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px;">${{avail}}</div>
      <p style="font-size:13px;color:var(--muted);margin:0;"><strong>General rule of thumb:</strong> Use <strong>F28 Native</strong> for Frontier Cloud / Polyglot, <strong>F26 Router</strong> for 12B–30B Local, or <strong>F36 Piecewise</strong> for 4B–8B Small Dense.</p>
    `;
    return;
  }}

  let badgeClass = 'pill-pos';
  let headline = `Use ${{cell.rec_short}}`;
  let summaryLine = `Exploratory cell observation: <strong>${{cell.rec_short}}</strong> hit <strong>${{cell.rec_rate.toFixed(1)}}%</strong> vs. <strong>${{cell.prose_rate.toFixed(1)}}%</strong> complete English prose.`;

  if (cell.verdict === 'pareto') {{
    badgeClass = 'pill-pareto';
    const latAlsoDown = cell.lat_delta_pct !== null && cell.lat_delta_pct <= -1.0;
    headline = latAlsoDown ? `Use ${{cell.rec_short}} (Efficiency Win)` : `Use ${{cell.rec_short}} (Lower Thinking)`;
    summaryLine = latAlsoDown
      ? `Matched complete prose at <strong>${{cell.rec_rate.toFixed(1)}}%</strong> while cutting both thinking tokens and wall-clock latency.`
      : `Matched complete prose at <strong>${{cell.rec_rate.toFixed(1)}}%</strong> while cutting thinking tokens (wall-clock latency was flat or higher on this cell).`;
  }} else if (cell.verdict === 'tie') {{
    badgeClass = 'pill-neu';
    headline = `Tie: ${{cell.rec_short}} or Prose`;
    summaryLine = `Both hit <strong>${{cell.rec_rate.toFixed(1)}}%</strong> pass rate.`;
  }} else if (cell.verdict === 'prose') {{
    badgeClass = 'pill-neg';
    headline = `Keep English Prose`;
    summaryLine = `Complete English prose (<strong>${{cell.prose_rate.toFixed(1)}}%</strong>) outperformed the best structured spec (${{cell.best_struct_short}} at ${{cell.best_struct_rate.toFixed(1)}}%, <strong>+${{Math.abs(cell.delta_pp).toFixed(1)}} pp</strong> prose advantage) on this cell.`;
  }} else if (cell.verdict === 'floor') {{
    badgeClass = 'pill-neu';
    headline = `Task Above Model Floor (0%)`;
    summaryLine = `All tested specs scored 0% on this benchmark for this small model — upgrade to a larger model tier.`;
  }}

  // Prominent high-contrast metric callout tiles (always unambiguous which arm is compared!)
  const fmtInt = v => Math.round(v).toLocaleString();
  const calloutCards = [];
  const isProseWin = cell.verdict === 'prose';
  if (isProseWin) {{
    calloutCards.push(`
      <div class="lstat neg">
        <span class="lstat-k">Prose Pass Rate</span>
        <span class="lstat-v">${{cell.prose_rate.toFixed(1)}}%</span>
        <span class="lstat-sub">vs ${{cell.best_struct_code}} ${{cell.best_struct_rate.toFixed(1)}}% (+${{Math.abs(cell.delta_pp).toFixed(1)}} pp Prose)</span>
      </div>
    `);
  }} else {{
    const accCls = cell.delta_pp > 0 ? 'good' : (cell.verdict === 'pareto' ? 'pareto' : '');
    const accSign = cell.delta_pp > 0 ? '+' : '';
    calloutCards.push(`
      <div class="lstat ${{accCls}}">
        <span class="lstat-k">Pass Rate (${{cell.rec_code}})</span>
        <span class="lstat-v">${{cell.rec_rate.toFixed(1)}}%</span>
        <span class="lstat-sub">vs ${{cell.prose_rate.toFixed(1)}}% Prose (${{accSign}}${{cell.delta_pp.toFixed(1)}} pp)</span>
      </div>
    `);
  }}

  const altPrefix = isProseWin ? `${{cell.best_struct_code}} ` : '';
  if (cell.think_delta_pct !== null && cell.prose_think > 0) {{
    const thCls = cell.think_delta_pct <= -1 ? 'pareto' : (cell.think_delta_pct >= 5 ? 'warn' : '');
    const thSign = cell.think_delta_pct > 0 ? '+' : '';
    const thVerb = cell.think_delta_pct < 0 ? `${{altPrefix}}Thinking Saved` : `${{altPrefix}}Thinking Change`;
    calloutCards.push(`
      <div class="lstat ${{thCls}}">
        <span class="lstat-k">${{thVerb}}</span>
        <span class="lstat-v">${{thSign}}${{cell.think_delta_pct.toFixed(1)}}%</span>
        <span class="lstat-sub">Prose ${{fmtInt(cell.prose_think)}} &rarr; ${{cell.best_struct_code}} ${{fmtInt(cell.best_think)}}</span>
      </div>
    `);
  }}

  if (cell.lat_delta_pct !== null && cell.prose_s > 0 && cell.best_s > 0) {{
    const ltCls = cell.lat_delta_pct <= -3 ? 'good' : (cell.lat_delta_pct >= 5 ? 'warn' : '');
    const ltSign = cell.lat_delta_pct > 0 ? '+' : '';
    const ltLabel = cell.lat_delta_pct < 0 ? `${{altPrefix}}Latency Faster` : `${{altPrefix}}Latency Change`;
    calloutCards.push(`
      <div class="lstat ${{ltCls}}">
        <span class="lstat-k">${{ltLabel}}</span>
        <span class="lstat-v">${{ltSign}}${{cell.lat_delta_pct.toFixed(1)}}%</span>
        <span class="lstat-sub">Prose ${{cell.prose_s.toFixed(1)}}s &rarr; ${{cell.best_struct_code}} ${{cell.best_s.toFixed(1)}}s</span>
      </div>
    `);
  }}

  if (cell.out_delta_pct !== null && cell.prose_out > 0 && cell.best_out > 0 && (cell.think_delta_pct === null || cell.prose_think === 0)) {{
    const otCls = cell.out_delta_pct <= -3 ? 'pareto' : '';
    const otSign = cell.out_delta_pct > 0 ? '+' : '';
    calloutCards.push(`
      <div class="lstat ${{otCls}}">
        <span class="lstat-k">${{altPrefix}}Output Tokens</span>
        <span class="lstat-v">${{otSign}}${{cell.out_delta_pct.toFixed(1)}}%</span>
        <span class="lstat-sub">Prose ${{fmtInt(cell.prose_out)}} &rarr; ${{cell.best_struct_code}} ${{fmtInt(cell.best_out)}}</span>
      </div>
    `);
  }}

  calloutCards.push(`
    <div class="lstat">
      <span class="lstat-k">Exploratory Cell</span>
      <span class="lstat-v">N = ${{cell.n_total}}</span>
      <span class="lstat-sub">graded runs (${{cell.all_formats.length}} specs)</span>
    </div>
  `);

  const bars = cell.all_formats.map(s => {{
    const isProse = s.fmt === 'F0_EN_PROSE';
    const isBest = s.fmt === cell.rec_fmt && !isProse;
    const fillCls = isProse ? 'prose' : (isBest ? 'best' : '');
    const tokNote = s.avg_think > 0 ? ` &middot; ${{fmtInt(s.avg_think)}} thk` : '';
    return `
      <div class="bar-row">
        <div style="font-weight:${{isBest || isProse ? 700 : 500}};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${{s.short}}</div>
        <div class="bar-track"><div class="bar-fill ${{fillCls}}" style="width:${{Math.max(s.rate, 1)}}%"></div></div>
        <div class="num" style="font-size:12px;"><strong>${{s.rate.toFixed(1)}}%</strong> <span class="muted">(${{s.passed}}/${{s.n}}${{tokNote}})</span></div>
      </div>`;
  }}).join('');

  finderResult.innerHTML = `
    <div class="rec-header">
      <div class="rec-title">${{mLink}} &times; ${{lg.name}}</div>
      <span class="rec-badge-hero ${{badgeClass}}">&#9733; ${{headline}}</span>
    </div>
    <div class="rec-meta">${{summaryLine}}</div>
    <div class="lookup-callouts">${{calloutCards.join('')}}</div>
    <div>${{bars}}</div>
  `;
}}

function selectPair(mid, lkey) {{
  selModel.value = mid;
  selLang.value = lkey;
  renderFinder();
  document.getElementById('finder').scrollIntoView({{ behavior: 'smooth', block: 'start' }});
}}
window.selectPair = selectPair;

selModel.addEventListener('change', renderFinder);
selLang.addEventListener('change', renderFinder);

// Render Master Matrix
let activeTier = 'all';
function renderMatrix() {{
  const q = modelSearch.value.trim().toLowerCase();
  const tiers = [
    ['frontier', 'Frontier Cloud Reasoning Models'],
    ['flagship', '26B–35B Local Flagship Models'],
    ['specialized', 'Quantized / Coding-Distilled / Hybrid Mamba-2 SSM'],
    ['small', '4B–14B Small & Mid Dense Models'],
  ];
  let html = '';
  tiers.forEach(([tkey, tlabel]) => {{
    if (activeTier !== 'all' && activeTier !== tkey) return;
    const ms = DATA.models.filter(m => m.tier === tkey && (!q || m.name.toLowerCase().includes(q) || m.arch.toLowerCase().includes(q)));
    if (!ms.length) return;
    html += `<tr class="tier-sep"><td colspan="${{DATA.languages.length + 1}}">${{tlabel}}</td></tr>`;
    ms.forEach(m => {{
      const mAnchor = m.url
        ? `<a class="model-link" href="${{m.url}}" target="_blank" rel="noopener noreferrer">${{m.name}}</a>`
        : `<strong>${{m.name}}</strong>`;
      let tds = `<td class="sticky-col">${{mAnchor}}<div style="font-size:11px;color:var(--muted)">${{m.arch}}</div></td>`;
      DATA.languages.forEach(lg => {{
        const c = m.cells[lg.key];
        if (!c) {{
          tds += `<td class="mcell" onclick="selectPair('${{m.id}}','${{lg.key}}')"><span class="mc-empty">&mdash;</span></td>`;
          return;
        }}
        let subLine = '';
        if (c.verdict === 'win') subLine = `+${{c.delta_pp.toFixed(1)}} pp`;
        else if (c.verdict === 'pareto') subLine = `${{c.think_delta_pct.toFixed(0)}}% thk`;
        else if (c.verdict === 'prose') subLine = `${{c.delta_pp.toFixed(1)}} pp`;
        else if (c.verdict === 'tie') subLine = `tie`;
        else subLine = `0%`;
        const tip = `${{m.name}} on ${{lg.name}}: Rec ${{c.rec_short}} (${{c.rec_rate}}%) vs Prose (${{c.prose_rate}}%). Click for full breakdown.`;
        tds += `<td class="mcell" title="${{tip}}" onclick="selectPair('${{m.id}}','${{lg.key}}')">
          <div class="mc-box mc-${{c.verdict}}">
            <span class="mc-badge">${{c.rec_code}}</span>
            <span class="mc-rate">${{c.rec_rate.toFixed(0)}}%</span>
            <span class="mc-delta">${{subLine}}</span>
          </div>
        </td>`;
      }});
      html += `<tr>${{tds}}</tr>`;
    }});
  }});
  matrixBody.innerHTML = html || `<tr><td colspan="${{DATA.languages.length + 1}}" style="text-align:center;padding:24px;" class="muted">No models match "${{q}}".</td></tr>`;
}}

document.querySelectorAll('#tierFilters .fbtn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#tierFilters .fbtn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    activeTier = btn.dataset.tier;
    renderMatrix();
  }});
}});
modelSearch.addEventListener('input', renderMatrix);

// Tabs wiring
document.querySelectorAll('.tabs').forEach(tg => {{
  const btns = tg.querySelectorAll('.tab-btn');
  btns.forEach(btn => {{
    btn.addEventListener('click', () => {{
      btns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const targetId = btn.dataset.tab;
      btns.forEach(b => {{
        const p = document.getElementById(b.dataset.tab);
        if (p) p.classList.toggle('active', b.dataset.tab === targetId);
      }});
    }});
  }});
}});

// Theme toggle
const themeToggle = document.getElementById('themeToggle');
themeToggle.addEventListener('click', () => {{
  const root = document.documentElement;
  const isDark = root.getAttribute('data-theme') === 'dark';
  root.setAttribute('data-theme', isDark ? 'light' : 'dark');
  themeToggle.textContent = isDark ? 'Switch to Dark Theme' : 'Switch to Light Theme';
}});

renderFinder();
renderMatrix();
</script>
</body>
</html>
"""
    for path in (OUT_HTML, REPO_ROOT / "docs" / "index.html"):
        path.parent.mkdir(exist_ok=True)
        path.write_text(html_doc, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html_doc):,} bytes) | Models={len(models)} | Clean rows={total_clean:,}")


if __name__ == "__main__":
    main()
