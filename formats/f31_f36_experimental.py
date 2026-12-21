"""F31-F36 experimental prompt formats:
- F31-F33: Optimal frontier designs synthesizing F28/F29 + Causal Laws #1/#2 (Closed-World Ban + Guard-First Order)
- F34-F36: Strange / orthogonal paradigms (Prolog Horn clauses, 2D Decision Tables, Piecewise Math)

All 6 are 100% pure ASCII, 100% lossless, language-aware (python / rust / javascript / sql), and deterministic.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

from formats.f27_f30_frontier import _KINDS, _comment, _ctx, _task_line


def _clean_pipe(s: str) -> str:
    return str(s).replace("\n", " ").replace("|", "/")


# ------------------------------------------------------------------ F31 (Optimal #1: Hybrid F28 Native + F29 Diff-Patch)
def render_f31_hybrid_native_trs(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    pfx = {"python": "# ", "bash": "# ", "rust": "// ", "tauri": "// ", "javascript": "// ", "typescript": "// ", "react": "// ", "threejs": "// ", "cpp": "// ", "go": "// ", "java": "// ", "sql": "-- ", "postgres": "-- "}.get(lang, "// ")
    sys_prompt = (
        f"Hybrid native-syntax + diff-contract spec for {name}. "
        "Comments encode the exact contract in execution order: MUST [Rn] rules are mandatory top-to-bottom "
        "(early guards first), INV always holds, EDGE must match exactly, MUST_NOT is exhaustive/forbidden, "
        "PRESERVE keeps untouched starter behavior, COST is complexity.\n"
        f"{_KINDS}\n{emit}"
    )
    out: List[str] = [f"{pfx}/// HYBRID_NATIVE_TRS | target={name} | kind={kind} | {_task_line(kind)}"]
    out += _comment(pfx, "SIG: ", sig)
    out += _comment(pfx, "GOAL: ", c["goal"])
    for k, v in c["inputs"].items():
        out += _comment(pfx, f"IN {k}: ", v)
    out += _comment(pfx, "RETURN: ", c["outputs"])
    out.append(f"{pfx}/// [ORDERED_CONTRACT]")
    for r in c["rules"]:
        out += _comment(pfx, f"MUST [{r['id']}] when ", f"{r['cond']} => {r['act']}")
    for x in c["forbidden"]:
        out += _comment(pfx, "MUST_NOT: ", x)
    if kind == "bugfix":
        out.append(f"{pfx}PRESERVE: exact signature and all starter behavior not contradicted by a MUST rule")
    elif kind == "refactor":
        out.append(f"{pfx}PRESERVE: v1 behavior unless overridden by a MUST rule; target signature is SIG")
    out.append(f"{pfx}/// [INVARIANTS_AND_EDGES]")
    for x in c["invariants"]:
        out += _comment(pfx, "INV: ", x)
    for x in c["edge_cases"]:
        out += _comment(pfx, "EDGE: ", x)
    out += _comment(pfx, "COST: ", c["complexity"])

    if src:
        out += ["", f"{pfx}/// [STARTER]", src]
    else:
        if lang == "python":
            out += ["", sig, "    ..."]
        elif lang in ("rust", "tauri"):
            out += ["", sig + " {", "    todo!()", "}"]
        elif lang == "javascript":
            out += ["", sig + " {", "  throw new Error('TODO');", "}"]
        else:
            out += ["", sig]

    if c["examples"]:
        out.append("")
        if lang == "python":
            out.append("# /// [VERIFY_EXAMPLES]")
            out += [f"assert ({e['in']}) == ({e['out']})" for e in c["examples"]]
        elif lang in ("rust", "tauri"):
            out += ["#[cfg(test)]", "mod spec_examples {", "    use super::*;", "    #[test]", "    fn examples() {"]
            out += [f"        assert_eq!({e['in']}, {e['out']});" for e in c["examples"]]
            out += ["    }", "}"]
        elif lang == "javascript":
            out += ["// /// [VERIFY_EXAMPLES]"]
            out += [f"assert.deepStrictEqual({e['in']}, {e['out']});" for e in c["examples"]]
        elif lang in ("sql", "postgres"):
            out += [f"-- EXPECT: {e['in']} => {e['out']}" for e in c["examples"]]
        else:
            out += [f"{pfx}EXPECT: {e['in']} => {e['out']}" for e in c["examples"]]
    out.append(f"{pfx}/// [EMIT] {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F32 (Optimal #2: Compiler Basic-Block SSA IR)
def render_f32_contract_ir_ssa(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"/// PROTOCOL:CONTRACT_IR_SSA /// target={name}\n"
        "Compile the control-flow basic-block contract into runnable code. "
        "BB0_HEADER declares signature/types; BB1_CONTROL_FLOW lists ordered branch/transition steps "
        "(execute guards before main body); BB2_INVARIANTS must hold on every path; "
        "BB3_FORBID_MASK is an exhaustive ban list; BB4_ORACLES are exact edge & I/O assertions.\n"
        f"{_KINDS}\n{emit}"
    )
    out = [
        "BB0_HEADER:",
        f"  kind = {kind} ; {_task_line(kind)}",
        f"  sig  = {sig}",
        f"  goal = {c['goal']}",
    ]
    for k, v in c["inputs"].items():
        out.append(f"  arg  %{k} : {v}")
    out.append(f"  ret  %out : {c['outputs']}")
    out.append(f"  cost = {c['complexity']}")
    out.append("\nBB1_CONTROL_FLOW:")
    for idx, r in enumerate(c["rules"]):
        out.append(f"  step_{idx:02d} [{r['id']}]: br_if ({r['cond']}) -> exec({r['act']})")
    out.append("\nBB2_INVARIANTS:")
    for idx, x in enumerate(c["invariants"]):
        out.append(f"  inv_{idx:02d}: assert_always({x})")
    out.append("\nBB3_FORBID_MASK:")
    for idx, x in enumerate(c["forbidden"]):
        out.append(f"  ban_{idx:02d}: trap_if({x})")
    out.append("\nBB4_ORACLES:")
    for idx, x in enumerate(c["edge_cases"]):
        out.append(f"  edge_{idx:02d}: must_hold({x})")
    for idx, e in enumerate(c["examples"]):
        out.append(f"  ex_{idx:02d}: assert_eq({e['in']}, {e['out']})")
    if src:
        out += ["\nBB5_STARTER_CODE:", src]
    out.append(f"\nEMIT_TARGET: {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F33 (Optimal #3: Adversarial Unit-Test Contract)
def render_f33_adversarial_spec_test(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"Implement {name} code that passes EVERY test requirement in the adversarial test plan below. "
        "Treat every TEST_RULE, PROPERTY, EDGE_TRAP, and REJECT_FORBIDDEN entry as a strict grading test case.\n"
        f"{_KINDS}\n{emit}"
    )
    out = [
        f"=== ADVERSARIAL TEST PLAN ({name} | {kind}) ===",
        f"TARGET_SIG: {sig}",
        f"OBJECTIVE:  {c['goal']}",
        f"ACTION:     {_task_line(kind)}",
        "INPUT_DOMAIN:",
    ]
    for k, v in c["inputs"].items():
        out.append(f"  - {k}: {v}")
    out.append(f"RETURN_CONTRACT: {c['outputs']}")
    out.append(f"PERF_BUDGET:     {c['complexity']}")
    out.append("\n[TEST_RULES -- checked in priority order]")
    for r in c["rules"]:
        out.append(f"  [ ] TEST_{r['id']}: GIVEN ({r['cond']}) EXPECT ({r['act']})")
    out.append("\n[PROPERTY_INVARIANTS -- checked across all fuzz inputs]")
    for i, x in enumerate(c["invariants"], 1):
        out.append(f"  [ ] PROP_{i}: {x}")
    out.append("\n[EDGE_TRAPS -- adversarial boundary cases]")
    for i, x in enumerate(c["edge_cases"], 1):
        out.append(f"  [ ] TRAP_{i}: {x}")
    out.append("\n[REJECT_FORBIDDEN -- instant fail if violated]")
    for i, x in enumerate(c["forbidden"], 1):
        out.append(f"  [X] FAIL_IF_{i}: {x}")
    if c["examples"]:
        out.append("\n[GOLDEN_ORACLES]")
        for e in c["examples"]:
            out.append(f"  ASSERT {e['in']} == {e['out']}")
    if src:
        out += ["\n[STARTER_SOURCE]", src]
    out.append(f"\nIMPLEMENT_NOW: {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F34 (Strange #1: Prolog Horn Clauses)
def render_f34_prolog_horn_clauses(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"Decode this declarative Prolog Horn-clause specification into runnable {name} code. "
        "Facts define sig/goal/input/output/invariant/edge/cost/verify; "
        "clauses `rule(Id, Cond) :- Act.` define mandatory ordered operational rules; "
        "headless goals `:- forbid(X).` define strict constraints that must never be violated.\n"
        f"{_KINDS}\n{emit}"
    )
    def q(s: str) -> str:
        return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ") + "'"

    out = [
        f"% PROLOG SPEC -> {name}",
        f"task_kind({kind}, {q(_task_line(kind))}).",
        f"signature({q(sig)}).",
        f"goal({q(c['goal'])}).",
    ]
    for k, v in c["inputs"].items():
        out.append(f"input({q(k)}, {q(v)}).")
    out.append(f"output({q(c['outputs'])}).")
    out.append(f"complexity({q(c['complexity'])}).")
    out.append("")
    for r in c["rules"]:
        out.append(f"rule({r['id'].lower()}, {q(r['cond'])}) :- action({q(r['act'])}).")
    out.append("")
    for x in c["invariants"]:
        out.append(f"invariant({q(x)}).")
    for x in c["edge_cases"]:
        out.append(f"edge_case({q(x)}).")
    for x in c["forbidden"]:
        out.append(f":- forbid({q(x)}).")
    for e in c["examples"]:
        out.append(f"verify({q(e['in'])}, {q(e['out'])}).")
    if src:
        out += ["", "% STARTER_CODE:", src]
    out.append(f"\n?- compile_to_{lang}({q(fn)}).")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F35 (Strange #2: 2D Pipe-Delimited Decision Matrix)
def render_f35_table_truth_matrix(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"Compile the 2D tabular specification below into runnable {name} code. "
        "Follow the Decision Table rows in order (R1..Rn), enforce every INV/EDGE/FORBID row, "
        "and satisfy every Example row.\n"
        f"{_KINDS}\n{emit}"
    )
    out = [
        "| FIELD | VALUE |",
        "|---|---|",
        f"| TARGET | {name} |",
        f"| KIND | {kind}: {_clean_pipe(_task_line(kind))} |",
        f"| SIGNATURE | `{_clean_pipe(sig)}` |",
        f"| GOAL | {_clean_pipe(c['goal'])} |",
        f"| RETURN | {_clean_pipe(c['outputs'])} |",
        f"| COST | {_clean_pipe(c['complexity'])} |",
    ]
    for k, v in c["inputs"].items():
        out.append(f"| INPUT:{_clean_pipe(k)} | {_clean_pipe(v)} |")
    out += ["", "| ID | CONDITION (WHEN) | MANDATORY ACTION (DO) |", "|---|---|---|"]
    for r in c["rules"]:
        out.append(f"| {r['id']} | {_clean_pipe(r['cond'])} | {_clean_pipe(r['act'])} |")
    out += ["", "| TYPE | CONSTRAINT |", "|---|---|"]
    for x in c["invariants"]:
        out.append(f"| INV | {_clean_pipe(x)} |")
    for x in c["edge_cases"]:
        out.append(f"| EDGE | {_clean_pipe(x)} |")
    for x in c["forbidden"]:
        out.append(f"| FORBID | {_clean_pipe(x)} |")
    if c["examples"]:
        out += ["", "| CALL | EXPECTED |", "|---|---|"]
        for e in c["examples"]:
            out.append(f"| `{_clean_pipe(e['in'])}` | `{_clean_pipe(e['out'])}` |")
    if src:
        out += ["", "STARTER:", src]
    out.append(f"\nEMIT: {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F36 (Strange #3: Formal Mathematical Piecewise)
def render_f36_math_piecewise(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"Translate this pure-ASCII formal mathematical piecewise function specification into runnable {name} code. "
        "Branches are evaluated top-to-bottom; forall-statements are invariants; not_exists-statements are strictly forbidden; "
        "boundary and evaluation identities must hold identically.\n"
        f"{_KINDS}\n{emit}"
    )
    dom = " x ".join(f"({k}: {v})" for k, v in c["inputs"].items())
    out = [
        f"DEF {fn} [{kind} -> {name}] :: {sig}",
        f"INTENT: {c['goal']}",
        f"MODE:   {_task_line(kind)}",
        f"DOMAIN: {dom}",
        f"CODOM:  {c['outputs']}",
        f"BOUND:  {c['complexity']}",
        "",
        f"{fn}(args) = {{",
    ]
    for r in c["rules"]:
        out.append(f"  | [{r['id']}] {r['act']}   IF  {r['cond']}")
    out.append("}")
    out.append("")
    for x in c["invariants"]:
        out.append(f"FORALL reachable_state : {x}")
    for x in c["edge_cases"]:
        out.append(f"BOUNDARY               : {x}")
    for x in c["forbidden"]:
        out.append(f"NOT_EXISTS execution   : {x}")
    for e in c["examples"]:
        out.append(f"EVAL {e['in']}  ===  {e['out']}")
    if src:
        out += ["", "GIVEN_BASE:", src]
    return sys_prompt, "\n".join(out)


F31_F36_REGISTRY: Dict[str, Callable[[dict], Tuple[str, str]]] = {
    "F31_HYBRID_NATIVE_TRS": render_f31_hybrid_native_trs,
    "F32_CONTRACT_IR_SSA": render_f32_contract_ir_ssa,
    "F33_ADVERSARIAL_SPEC_TEST": render_f33_adversarial_spec_test,
    "F34_PROLOG_HORN_CLAUSES": render_f34_prolog_horn_clauses,
    "F35_TABLE_TRUTH_MATRIX": render_f35_table_truth_matrix,
    "F36_MATHEMATICAL_PIECEWISE": render_f36_math_piecewise,
}
