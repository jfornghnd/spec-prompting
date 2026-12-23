"""V2 Mechanical Twin Renderer & Adversarial Fact-Parity Validator.

Renders the 5 Track 1 arms (P, M, M+, E5, F36) from a single task obligation ledger:
  - P   : Continuous narrative prose containing ONLY explicit core clauses
  - M   : Exact same explicit core clauses in clean Markdown bullets (M - P = layout)
  - M+  : M + frozen logically entailed edge cases (M+ - M = explicit expansion)
  - E5  : Mechanically rendered ordered plain-English contract (E5 - M+ = slotting)
  - F36 : Mechanically rendered pure-ASCII piecewise twin of E5 (F36 - E5 = notation)

E5 and F36 are rendered mechanically from the EXACT same ordered fact table in identical
condition -> action order with matched evaluation legends and an identical shared system prompt.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

SHARED_SYSTEM_PROMPT = (
    "You are a precise software engineer. Implement the exact requested Python 3 code "
    "using the Python standard library only. Return only a single fenced ```python code block "
    "with no surrounding prose or commentary."
)

# Matched evaluation legends (same semantics, matched brevity)
E5_LEGEND = (
    "Contract semantics: Evaluate rules strictly top-to-bottom; the first matching rule applies. "
    "All invariants must always hold, and all listed prohibitions are exhaustive."
)
F36_LEGEND = (
    "Spec semantics: Evaluate CASE rules strictly top-to-bottom; the first matching CASE applies. "
    "All INV rules must always hold, and all FORBID entries are exhaustive."
)

TRACK1_ARMS = ("P", "M", "M+", "E5", "F36", "F26", "F28")

INVENTED_COMPLEXITY_PAT = re.compile(
    r"O\(n\)\s+or\s+clean\s+standard\s+solution", re.IGNORECASE
)


def is_pure_ascii(text: str) -> bool:
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def _format_examples_md(examples: List[Dict[str, str]]) -> str:
    if not examples:
        return ""
    lines = ["## Examples"]
    for i, ex in enumerate(examples, 1):
        lines.append(f"- Example {i}: `{ex['input']}` -> `{ex['output']}`")
    return "\n".join(lines)


def _format_examples_f36(examples: List[Dict[str, str]]) -> str:
    if not examples:
        return ""
    lines = ["[EXAMPLES]"]
    for i, ex in enumerate(examples, 1):
        lines.append(f"  EX{i}: {ex['input']} => {ex['output']}")
    return "\n".join(lines)


def _format_starter(starter: str, heading: str) -> str:
    if not (starter or "").strip():
        return ""
    return f"{heading}\n```python\n{starter.strip()}\n```"


def render_track1_arm(task: Dict[str, Any], arm: str) -> Tuple[str, str]:
    """Return (system_prompt, user_prompt) for one of P, M, M+, E5, F36."""
    if arm not in TRACK1_ARMS:
        raise ValueError(f"Unknown Track 1 arm: {arm}")

    sig = task["signature"].strip()
    starter = (task.get("starter_code") or "").strip()
    core_rules = list(task["core_clauses"])
    entailed_rules = list(task["entailed_clauses"])
    invariants = list(task.get("invariants", []))
    forbids = list(task.get("forbids", []))
    examples = list(task.get("examples", []))

    explicit_inv = [x for x in invariants if x.get("explicit", True)]
    entailed_inv = [x for x in invariants if not x.get("explicit", True)]
    explicit_forbid = [x for x in forbids if x.get("explicit", True)]
    entailed_forbid = [x for x in forbids if not x.get("explicit", True)]

    if arm == "P":
        parts = [task["narrative_p"].strip()]
        if starter:
            parts.append(_format_starter(starter, "Existing code to repair/modify:"))
        return SHARED_SYSTEM_PROMPT, "\n\n".join(parts)

    if arm in ("M", "M+"):
        lines = [
            f"# Task: {task['title'].strip()}",
            "",
            "## Signature",
            "```python",
            sig,
            "```",
            "",
            f"## Goal\n{task['goal'].strip()}",
            "",
            "## Requirements",
        ]
        for c in core_rules:
            lines.append(f"- {c['english_clause'].strip()}")
        if arm == "M+" and entailed_rules:
            lines.append("")
            lines.append("## Explicit Edge Cases and Boundary Rules")
            for c in entailed_rules:
                lines.append(f"- {c['english_clause'].strip()}")

        inv_list = explicit_inv + (entailed_inv if arm == "M+" else [])
        if inv_list:
            lines.append("")
            lines.append("## Invariants")
            for inv in inv_list:
                lines.append(f"- {inv['text'].strip()}")

        forbid_list = explicit_forbid + (entailed_forbid if arm == "M+" else [])
        if forbid_list:
            lines.append("")
            lines.append("## Constraints")
            for fb in forbid_list:
                lines.append(f"- Do not: {fb['text'].strip()}")

        ex_block = _format_examples_md(examples)
        if ex_block:
            lines.append("")
            lines.append(ex_block)
        if starter:
            lines.append("")
            lines.append(_format_starter(starter, "## Starter Code"))
        return SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    # Ordered fact table shared IDENTICALLY by E5 and F36
    # Use task["ordered_rule_ids"] if provided, else core_rules + entailed_rules
    all_rules_by_id = {r["id"]: r for r in (core_rules + entailed_rules)}
    order = task.get("ordered_rule_ids") or [r["id"] for r in (core_rules + entailed_rules)]
    ordered_rules = [all_rules_by_id[rid] for rid in order]
    all_inv = explicit_inv + entailed_inv
    all_forbid = explicit_forbid + entailed_forbid

    if arm == "E5":
        lines = [
            f"Task: {task['title'].strip()}",
            f"Goal: {task['goal'].strip()}",
            E5_LEGEND,
            "",
            "Signature:",
            "```python",
            sig,
            "```",
            "",
            "Ordered Rules (apply first matching rule):",
        ]
        for idx, r in enumerate(ordered_rules, 1):
            lines.append(f"{idx}. [{r['id']}] If {r['condition_en'].strip()}, then {r['action_en'].strip()}.")
        if all_inv:
            lines.append("")
            lines.append("Invariants (must always hold):")
            for inv in all_inv:
                lines.append(f"- [{inv['id']}] {inv['text'].strip()}")
        if all_forbid:
            lines.append("")
            lines.append("Prohibitions (exhaustive forbid list):")
            for fb in all_forbid:
                lines.append(f"- [{fb['id']}] MUST NOT {fb['text'].strip()}")
        if examples:
            lines.append("")
            lines.append("Examples:")
            for i, ex in enumerate(examples, 1):
                lines.append(f"- Example {i}: {ex['input']} produces {ex['output']}")
        if starter:
            lines.append("")
            lines.append(_format_starter(starter, "Starter Code:"))
        return SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    # arm == "F26": Lossless Pure-ASCII Semantic Router TRS (exact same full facts, zero telegraphic loss)
    if arm == "F26":
        lines = [
            f"Intent: {task['title'].strip()} -- {task['goal'].strip()}",
            "",
            "[SIG]",
            sig,
            "",
            "[RULES]",
        ]
        for idx, r in enumerate(ordered_rules, 1):
            lines.append(f"  {idx}. [{r['id']}] WHEN {r['condition_en'].strip()} => {r['action_en'].strip()}")
        if all_inv:
            lines.append("")
            lines.append("[INV]")
            for inv in all_inv:
                lines.append(f"  - [{inv['id']}] {inv['text'].strip()}")
        if all_forbid:
            lines.append("")
            lines.append("[FORBID]")
            for fb in all_forbid:
                lines.append(f"  - [{fb['id']}] {fb['text'].strip()}")
        ex_block = _format_examples_f36(examples)
        if ex_block:
            lines.append("")
            lines.append(ex_block)
        if starter:
            lines.append("")
            lines.append(_format_starter(starter, "[STARTER]"))
        return SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()

    # arm == "F28": Lossless Python-Native Docstring & Typed-Stub Spec (exact same full facts)
    if arm == "F28":
        doc_lines = [
            f"{task['title'].strip()}: {task['goal'].strip()}",
            "",
            "Rules:",
        ]
        for idx, r in enumerate(ordered_rules, 1):
            doc_lines.append(f"  {idx}. [{r['id']}] {r['english_clause'].strip()}")
        if all_inv:
            doc_lines.append("")
            doc_lines.append("Invariants:")
            for inv in all_inv:
                doc_lines.append(f"  - [{inv['id']}] {inv['text'].strip()}")
        if all_forbid:
            doc_lines.append("")
            doc_lines.append("Forbidden:")
            for fb in all_forbid:
                doc_lines.append(f"  - [{fb['id']}] Do not {fb['text'].strip()}")
        if examples:
            doc_lines.append("")
            doc_lines.append("Examples:")
            for ex in examples:
                doc_lines.append(f"  >>> {ex['input']}")
                doc_lines.append(f"  {ex['output']}")
        indented_doc = "\n".join("    " + ln if ln else "" for ln in doc_lines)
        stub = f"{sig}\n    \"\"\"\n{indented_doc}\n    \"\"\"\n    raise NotImplementedError"
        parts = [f"Implement the function specified in the docstring below:\n```python\n{stub}\n```"]
        if starter:
            parts.append(_format_starter(starter, "Existing code to repair/modify:"))
        return SHARED_SYSTEM_PROMPT, "\n\n".join(parts)

    # arm == "F36": 100% Pure-ASCII Mechanical Piecewise Twin of E5
    lines = [
        f"[TASK] {task['title'].strip()}",
        f"[GOAL] {task['goal'].strip()}",
        f"[LEGEND] {F36_LEGEND}",
        "",
        "[SIG]",
        sig,
        "",
        "[PIECEWISE_RULES]",
    ]
    for idx, r in enumerate(ordered_rules, 1):
        lines.append(f"  {idx}. [{r['id']}] CASE {r['condition_ascii'].strip()} => {r['action_ascii'].strip()}")
    if all_inv:
        lines.append("")
        lines.append("[INV]")
        for inv in all_inv:
            lines.append(f"  - [{inv['id']}] {inv['text_ascii'].strip()}")
    if all_forbid:
        lines.append("")
        lines.append("[FORBID]")
        for fb in all_forbid:
            lines.append(f"  - [{fb['id']}] NOT({fb['text_ascii'].strip()})")
    ex_block = _format_examples_f36(examples)
    if ex_block:
        lines.append("")
        lines.append(ex_block)
    if starter:
        lines.append("")
        lines.append(_format_starter(starter, "[STARTER]"))
    return SHARED_SYSTEM_PROMPT, "\n".join(lines).strip()


def render_schema_e5_track2(task: Dict[str, Any]) -> str:
    """Render mechanical SCHEMA_E5 contract for a Track 2 mini-repo task."""
    ft = task["schema_fact_table"]
    lines = [
        f"Specification for {task['title'].strip()}",
        E5_LEGEND,
        "",
        f"Target file(s): {', '.join(task['target_files'])}",
        f"Public interface: {ft['signature'].strip()}",
        "",
        "Ordered Rules (apply first matching rule):",
    ]
    for idx, r in enumerate(ft["rules"], 1):
        lines.append(f"{idx}. [{r['id']}] If {r['condition_en'].strip()}, then {r['action_en'].strip()}.")
    if ft.get("invariants"):
        lines.append("")
        lines.append("Invariants:")
        for inv in ft["invariants"]:
            lines.append(f"- [{inv['id']}] {inv['text'].strip()}")
    if ft.get("forbids"):
        lines.append("")
        lines.append("Prohibitions:")
        for fb in ft["forbids"]:
            lines.append(f"- [{fb['id']}] MUST NOT {fb['text'].strip()}")
    return "\n".join(lines).strip()


# ---------------------------------------------------------------------------
# Adversarial Fact-Parity & Integrity Validator
# ---------------------------------------------------------------------------
INEQ_TOKENS = re.compile(r"(<=|>=|!=|==|<|>)")
NEG_TOKENS = re.compile(r"\b(not|never|no|must not|cannot|without|forbid)\b", re.IGNORECASE)


def validate_track1_task(task: Dict[str, Any]) -> List[str]:
    """Return list of validation errors (empty = PASS)."""
    errs: List[str] = []
    tid = task.get("id", "<missing-id>")

    # 1. Required fields & non-empty core/entailed split
    for req in ("id", "title", "goal", "signature", "narrative_p", "core_clauses",
                "entailed_clauses", "reference_solution", "test_code"):
        if not task.get(req):
            errs.append(f"{tid}: missing or empty required field '{req}'")
    if errs:
        return errs

    # 2. Signature must NOT be a private helper scraped from reference code
    sig = task["signature"].strip()
    m_sig = re.match(r"^(?:def|class)\s+([A-Za-z_]\w*)", sig)
    if not m_sig:
        errs.append(f"{tid}: signature does not start with def/class: {sig[:60]}")
    else:
        pub_name = m_sig.group(1)
        if pub_name.startswith("_"):
            errs.append(f"{tid}: signature exposes private helper '{pub_name}'")
        if pub_name not in task["narrative_p"]:
            errs.append(f"{tid}: public name '{pub_name}' absent from narrative_p")

    # 3. Render all 5 arms and check invariants
    rendered = {}
    for arm in TRACK1_ARMS:
        sys_p, usr_p = render_track1_arm(task, arm)
        if sys_p != SHARED_SYSTEM_PROMPT:
            errs.append(f"{tid}: arm {arm} broke shared system prompt invariant")
        if INVENTED_COMPLEXITY_PAT.search(usr_p):
            errs.append(f"{tid}: arm {arm} contains invented complexity boilerplate")
        rendered[arm] = usr_p

    # 4. Pure ASCII check on F36
    if not is_pure_ascii(rendered["F36"]):
        non_ascii = sorted(set(ch for ch in rendered["F36"] if ord(ch) >= 128))
        errs.append(f"{tid}: F36 contains non-ASCII chars: {non_ascii[:10]}")

    # 5. Mechanical twin exact order & ID parity between E5 and F36
    e5_ids = re.findall(r"\[([A-Za-z0-9_]+)\]", rendered["E5"])
    f36_ids = re.findall(r"\[([A-Za-z0-9_]+)\]", rendered["F36"])
    # Strip F36 section headers from IDs
    f36_section_headers = {"TASK", "GOAL", "LEGEND", "SIG", "PIECEWISE_RULES", "INV", "FORBID", "EXAMPLES", "STARTER"}
    f36_fact_ids = [x for x in f36_ids if x not in f36_section_headers]
    if e5_ids != f36_fact_ids:
        errs.append(f"{tid}: E5/F36 fact ID/order mismatch: E5={e5_ids} vs F36={f36_fact_ids}")

    # 6. Check every rule in E5 vs F36 preserves inequality operators and negation polarity
    all_rules = list(task["core_clauses"]) + list(task["entailed_clauses"])
    for r in all_rules:
        en_txt = r["condition_en"] + " " + r["action_en"]
        as_txt = r["condition_ascii"] + " " + r["action_ascii"]
        en_ineq = INEQ_TOKENS.findall(en_txt)
        as_ineq = INEQ_TOKENS.findall(as_txt)
        if en_ineq and as_ineq and en_ineq != as_ineq:
            errs.append(f"{tid}/{r['id']}: inequality mismatch E5={en_ineq} vs F36={as_ineq}")
        # Polarity check if explicit numeric/boolean negation present
        en_neg = bool(NEG_TOKENS.search(en_txt))
        as_neg = bool(NEG_TOKENS.search(as_txt) or "!=" in as_txt)
        if en_neg != as_neg:
            errs.append(f"{tid}/{r['id']}: negation polarity mismatch between E5 and F36")

    # 7. Entailed clauses must actually add new facts (M+ strictly longer than M)
    if len(task["entailed_clauses"]) < 2:
        errs.append(f"{tid}: need >= 2 entailed_clauses to test M+ - M expansion")
    if len(rendered["M+"]) <= len(rendered["M"]):
        errs.append(f"{tid}: M+ is not strictly more explicit than M")

    # 8. Core explicit facts must be represented in narrative_p (check key clause anchors)
    for c in task["core_clauses"]:
        for kw in c.get("parity_keywords", []):
            if kw.lower() not in task["narrative_p"].lower():
                errs.append(f"{tid}/{c['id']}: core parity keyword '{kw}' missing from narrative_p")

    # 9. Public examples must be disjoint from hidden test inputs (check declared hidden_literals)
    for ex in task.get("examples", []):
        ex_in = ex.get("input", "").strip()
        if ex_in and ex_in in task["test_code"]:
            errs.append(f"{tid}: public example input '{ex_in[:60]}' appears verbatim in hidden test_code")

    return errs


def run_validator_negative_controls(sample_task: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Adversarial self-test: verify validator catches deliberate corruptions."""
    import copy
    report: List[str] = []
    ok = True

    # 1. Clean task must pass
    clean_errs = validate_track1_task(sample_task)
    if clean_errs:
        return False, [f"Clean sample task failed validation: {clean_errs}"]

    # 2. Flipped inequality in F36 must be caught
    t_ineq = copy.deepcopy(sample_task)
    flipped = False
    for r in t_ineq["core_clauses"] + t_ineq["entailed_clauses"]:
        if "<=" in r["condition_ascii"]:
            r["condition_ascii"] = r["condition_ascii"].replace("<=", "<", 1)
            flipped = True
            break
        if ">=" in r["condition_ascii"]:
            r["condition_ascii"] = r["condition_ascii"].replace(">=", ">", 1)
            flipped = True
            break
        if "<" in r["condition_ascii"]:
            r["condition_ascii"] = r["condition_ascii"].replace("<", "<=", 1)
            flipped = True
            break
    if flipped:
        if not validate_track1_task(t_ineq):
            ok = False
            report.append("FAIL: validator missed flipped inequality")
        else:
            report.append("PASS: caught flipped inequality")

    # 3. Dropped negation must be caught
    t_neg = copy.deepcopy(sample_task)
    t_neg["core_clauses"][0]["condition_en"] = "value is not empty"
    t_neg["core_clauses"][0]["condition_ascii"] = "len(value) == 0"
    if not validate_track1_task(t_neg):
        ok = False
        report.append("FAIL: validator missed dropped negation")
    else:
        report.append("PASS: caught dropped negation")

    # 4. Private helper signature must be caught
    t_priv = copy.deepcopy(sample_task)
    t_priv["signature"] = "def _private_helper(x):"
    if not validate_track1_task(t_priv):
        ok = False
        report.append("FAIL: validator missed private helper signature")
    else:
        report.append("PASS: caught private helper signature")

    # 5. Invented complexity boilerplate must be caught
    t_comp = copy.deepcopy(sample_task)
    t_comp["narrative_p"] += "\nTarget O(n) or clean standard solution."
    if not validate_track1_task(t_comp):
        ok = False
        report.append("FAIL: validator missed invented complexity boilerplate")
    else:
        report.append("PASS: caught invented complexity boilerplate")

    # 6. Non-ASCII glyph in F36 must be caught
    t_uni = copy.deepcopy(sample_task)
    t_uni["core_clauses"][0]["condition_ascii"] += " \u2264 5"
    if not validate_track1_task(t_uni):
        ok = False
        report.append("FAIL: validator missed non-ASCII glyph in F36")
    else:
        report.append("PASS: caught non-ASCII glyph in F36")

    return ok, report


def prompt_hash(sys_prompt: str, user_prompt: str) -> str:
    return hashlib.sha256((sys_prompt + "\n---\n" + user_prompt).encode("utf-8")).hexdigest()[:16]
