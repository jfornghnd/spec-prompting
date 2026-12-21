"""Lossless prompt format renderers for Inkling 2 Mini experiments.

Every format renders from the exact same task dict (task["canonical"] + starter_code/signature)
except F0_EN which uses task["english_prompt"], guaranteeing strict information parity.
"""

from __future__ import annotations

import json
import re
from typing import Dict, Tuple


def _s(val) -> str:
    if val is None:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, (list, tuple)):
        return "; ".join(_s(x) for x in val if _s(x))
    if isinstance(val, dict):
        return json.dumps(val, ensure_ascii=False, separators=(",", ":"))
    return str(val).strip()


def _compress_text(text: str) -> str:
    """Light lossless-semantics compression for dense machine-oriented formats."""
    t = re.sub(r"\s+", " ", _s(text))
    replacements = [
        (r"\bif and only if\b", "iff"),
        (r"\bgreater than or equal to\b", ">="),
        (r"\bless than or equal to\b", "<="),
        (r"\bstrictly greater than\b", ">"),
        (r"\bstrictly less than\b", "<"),
        (r"\bgreater than\b", ">"),
        (r"\bless than\b", "<"),
        (r"\bnot equal to\b", "!="),
        (r"\bequal to\b", "=="),
        (r"\breturn(s|ing)?\b", "ret"),
        (r"\botherwise\b", "else"),
        (r"\bmaximum\b", "max"),
        (r"\bminimum\b", "min"),
        (r"\binteger(s)?\b", "int"),
        (r"\bstring(s)?\b", "str"),
        (r"\bboolean\b", "bool"),
        (r"\bdictionary\b", "dict"),
        (r"\bempty\b", "∅"),
        (r"\bdo not\b", "NO"),
        (r"\bmust not\b", "NO"),
        (r"\bwithout\b", "w/o"),
    ]
    for pat, rep in replacements:
        t = re.sub(pat, rep, t, flags=re.IGNORECASE)
    return t


def _sexpr_escape(text: str) -> str:
    return json.dumps(_s(text), ensure_ascii=False)


# ---------------------------------------------------------------------------
# F0: Standard Natural English (Baseline)
# ---------------------------------------------------------------------------
def render_f0_en(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "You are an expert Python 3 programmer. "
        "Solve the task accurately, satisfying every requirement and edge case. "
        "Output ONLY valid Python 3 code (no explanations outside code)."
    )
    return sys_prompt, task["english_prompt"].strip()


# ---------------------------------------------------------------------------
# F1: WIRE_OP — Non-human-readable symbolic opcode wire protocol + checksum
# ---------------------------------------------------------------------------
def render_f1_wire_op(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "PROTO:PY3_WIRE_V1. Decode opcodes; emit ONLY runnable Python3 code.\n"
        "OPS: @K=kind @F=sig @G=goal @I=in @O=out #N=rule_cnt @R[id]=cond=>act "
        "@V=invariants @E=edges @X=complexity @!=forbid @T=in->out @S=starter_code.\n"
        "EXEC: satisfy ALL #N @R + @V + @E + @!; verify @T; preserve required names/sigs."
    )
    c = task["canonical"]
    rules = c.get("rules", [])
    lines = [
        f"@K {task['category']}",
        f"@F {task['signature'].strip()}",
        f"@G {_compress_text(c.get('goal', ''))}",
        f"@I {_compress_text(c.get('inputs', ''))}",
        f"@O {_compress_text(c.get('outputs', ''))}",
        f"#N={len(rules)}",
    ]
    for idx, r in enumerate(rules, 1):
        rid = r.get("id", f"R{idx}")
        lines.append(f"@{rid} {_compress_text(r.get('cond', ''))}=>{_compress_text(r.get('act', ''))}")
    if c.get("invariants"):
        lines.append("@V " + " | ".join(_compress_text(x) for x in c["invariants"]))
    if c.get("edge_cases"):
        lines.append("@E " + " | ".join(_compress_text(x) for x in c["edge_cases"]))
    if c.get("complexity"):
        lines.append(f"@X {_compress_text(c['complexity'])}")
    if c.get("forbidden"):
        lines.append("@! " + " | ".join(_compress_text(x) for x in c["forbidden"]))
    if c.get("examples"):
        ex_str = " || ".join(f"{_s(e.get('in'))}->{_s(e.get('out'))}" for e in c["examples"])
        lines.append(f"@T {ex_str}")
    if task.get("starter_code", "").strip():
        lines.append("@S")
        lines.append(task["starter_code"].rstrip())
    return sys_prompt, "\n".join(lines)


# ---------------------------------------------------------------------------
# F2: EXEC_STUB — Zero-prose pure Python executable contract stub (MoE code path)
# ---------------------------------------------------------------------------
def render_f2_exec_stub(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "Complete/fix the Python 3 module below so every # RULE, # INV, # EDGE, # BOUND, "
        "# FORBID, and assertion passes. Output ONLY complete valid Python 3 code."
    )
    c = task["canonical"]
    lines = [
        f"# TASK: {task['id']} ({task['category']})",
        f"# GOAL: {_s(c.get('goal', ''))}",
        f"# IN: {_s(c.get('inputs', ''))}",
        f"# OUT: {_s(c.get('outputs', ''))}",
    ]
    for idx, r in enumerate(c.get("rules", []), 1):
        rid = r.get("id", f"R{idx}")
        lines.append(f"# RULE[{rid}]: IF {_s(r.get('cond'))} -> {_s(r.get('act'))}")
    for inv in c.get("invariants", []):
        lines.append(f"# INV: {_s(inv)}")
    for edge in c.get("edge_cases", []):
        lines.append(f"# EDGE: {_s(edge)}")
    if c.get("complexity"):
        lines.append(f"# BOUND: {_s(c['complexity'])}")
    for forb in c.get("forbidden", []):
        lines.append(f"# FORBID: {_s(forb)}")
    lines.append("")
    if task.get("starter_code", "").strip():
        lines.append("# --- EXISTING CODE (MODIFY/FIX/EXTEND IN PLACE) ---")
        lines.append(task["starter_code"].rstrip())
    else:
        sig = task["signature"].strip()
        if not sig.endswith(":"):
            sig += ":"
        lines.append(sig)
        lines.append("    raise NotImplementedError")
    if c.get("examples"):
        lines.append("")
        lines.append("# --- EXAMPLES (MUST HOLD) ---")
        for ex in c["examples"]:
            lines.append(f"# {ex.get('in')}  ==>  {ex.get('out')}")
    return sys_prompt, "\n".join(lines)


# ---------------------------------------------------------------------------
# F3: HOARE_FORMAL — Symbolic predicate logic / Hoare contract
# ---------------------------------------------------------------------------
def render_f3_hoare_formal(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "MODE:HOARE_PY3. Symbols: ⊢target ↦ret ⇒implies ∧and ¬not ⊥forbid ∀forall ∈in.\n"
        "Synthesize Python3 code proving PRE∧RULES∧INV∧EDGE⇒POST. Output code only."
    )
    c = task["canonical"]
    lines = [
        f"⊢ {task['signature'].strip()}  [{task['category']}]",
        f"DOM: {_s(c.get('inputs', ''))} ↦ COD: {_s(c.get('outputs', ''))}",
        f"POST: {_s(c.get('goal', ''))}",
        "RULES:",
    ]
    for idx, r in enumerate(c.get("rules", []), 1):
        rid = r.get("id", f"R{idx}")
        lines.append(f"  [{rid}] ({_s(r.get('cond'))}) ⇒ ({_s(r.get('act'))})")
    if c.get("invariants"):
        lines.append("INV: ∀: " + " ∧ ".join(f"({_s(x)})" for x in c["invariants"]))
    if c.get("edge_cases"):
        lines.append("EDGE: " + " ∧ ".join(f"({_s(x)})" for x in c["edge_cases"]))
    if c.get("complexity"):
        lines.append(f"COST: {_s(c['complexity'])}")
    if c.get("forbidden"):
        lines.append("⊥: " + " ∨ ".join(f"({_s(x)})" for x in c["forbidden"]))
    if c.get("examples"):
        lines.append("WITNESS: " + " ; ".join(f"{_s(e.get('in'))} ↦ {_s(e.get('out'))}" for e in c["examples"]))
    if task.get("starter_code", "").strip():
        lines.append("BASE:")
        lines.append(task["starter_code"].rstrip())
    return sys_prompt, "\n".join(lines)


# ---------------------------------------------------------------------------
# F4: SEXPR_AST — Unambiguous Lisp S-Expression AST spec
# ---------------------------------------------------------------------------
def render_f4_sexpr_ast(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "PROTO:SEXPR_PY3. Input is Lisp AST spec: (task (kind)(sig)(goal)(in)(out)(rules (r id if then)...)"
        "(inv...)(edge...)(cost)(forbid...)(ex (in out)...)(base code)). "
        "Satisfy every AST node. Output ONLY Python3 code."
    )
    c = task["canonical"]
    rules_s = " ".join(
        f"(r {r.get('id', f'R{i}')} {_sexpr_escape(r.get('cond'))} {_sexpr_escape(r.get('act'))})"
        for i, r in enumerate(c.get("rules", []), 1)
    )
    inv_s = " ".join(_sexpr_escape(x) for x in c.get("invariants", []))
    edge_s = " ".join(_sexpr_escape(x) for x in c.get("edge_cases", []))
    forb_s = " ".join(_sexpr_escape(x) for x in c.get("forbidden", []))
    ex_s = " ".join(
        f"({_sexpr_escape(e.get('in'))} {_sexpr_escape(e.get('out'))})"
        for e in c.get("examples", [])
    )
    parts = [
        f"(task",
        f"  (kind {task['category']})",
        f"  (sig {_sexpr_escape(task['signature'])})",
        f"  (goal {_sexpr_escape(c.get('goal'))})",
        f"  (in {_sexpr_escape(c.get('inputs'))})",
        f"  (out {_sexpr_escape(c.get('outputs'))})",
        f"  (rules {rules_s})",
    ]
    if inv_s:
        parts.append(f"  (inv {inv_s})")
    if edge_s:
        parts.append(f"  (edge {edge_s})")
    if c.get("complexity"):
        parts.append(f"  (cost {_sexpr_escape(c['complexity'])})")
    if forb_s:
        parts.append(f"  (forbid {forb_s})")
    if ex_s:
        parts.append(f"  (ex {ex_s})")
    parts.append(")")
    if task.get("starter_code", "").strip():
        parts.append("(base")
        parts.append(task["starter_code"].rstrip())
        parts.append(")")
    return sys_prompt, "\n".join(parts)


# ---------------------------------------------------------------------------
# F5: MINJSON_NATIVE — Inkling chat_template-aligned minified JSON + XML tags
# ---------------------------------------------------------------------------
def render_f5_minjson_native(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "PROTO:XML_MINJSON_PY3. Parse minified JSON in <spec>. "
        "Keys: k=kind,f=sig,g=goal,i=in,o=out,r=[[id,if,then]],v=inv,e=edge,x=cost,b=forbid,t=[[in,out]]. "
        "If <base> exists, fix/refactor it to satisfy <spec>. Output ONLY Python3 code."
    )
    c = task["canonical"]
    payload = {
        "k": task["category"],
        "f": task["signature"].strip(),
        "g": _s(c.get("goal", "")),
        "i": c.get("inputs", ""),
        "o": _s(c.get("outputs", "")),
        "r": [[r.get("id", f"R{i}"), _s(r.get("cond")), _s(r.get("act"))] for i, r in enumerate(c.get("rules", []), 1)],
        "v": c.get("invariants", []),
        "e": c.get("edge_cases", []),
        "x": _s(c.get("complexity", "")),
        "b": c.get("forbidden", []),
        "t": [[_s(e.get("in")), _s(e.get("out"))] for e in c.get("examples", [])],
    }
    # Match Inkling's native tool_declare serialization: sort_keys=True, separators=(",", ":")
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    out = f"<spec>{blob}</spec>"
    if task.get("starter_code", "").strip():
        out += f"\n<base>\n{task['starter_code'].rstrip()}\n</base>"
    return sys_prompt, out


# ---------------------------------------------------------------------------
# F6: MATRIX_GATE — Pipe-delimited decision table + numbered verification gates
# ---------------------------------------------------------------------------
def render_f6_matrix_gate(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "PROTO:MATRIX_PY3. Tables: [META], [DECISION] ID|IF|THEN, [GATES] G#|TYPE|REQ, [IO] IN|OUT, [BASE]. "
        "Every [DECISION] row and [GATES] row is mandatory. Output ONLY Python3 code."
    )
    c = task["canonical"]
    lines = [
        "[META]",
        f"KIND|{task['category']}",
        f"SIG|{task['signature'].strip()}",
        f"GOAL|{_s(c.get('goal', ''))}",
        f"IN|{_s(c.get('inputs', ''))}",
        f"OUT|{_s(c.get('outputs', ''))}",
        "[DECISION]",
        "ID|IF|THEN",
    ]
    for i, r in enumerate(c.get("rules", []), 1):
        lines.append(f"{r.get('id', f'R{i}')}|{_s(r.get('cond'))}|{_s(r.get('act'))}")
    lines.append("[GATES]")
    lines.append("G#|TYPE|REQ")
    g = 1
    for inv in c.get("invariants", []):
        lines.append(f"G{g}|INV|{_s(inv)}")
        g += 1
    for edge in c.get("edge_cases", []):
        lines.append(f"G{g}|EDGE|{_s(edge)}")
        g += 1
    if c.get("complexity"):
        lines.append(f"G{g}|PERF|{_s(c['complexity'])}")
        g += 1
    for forb in c.get("forbidden", []):
        lines.append(f"G{g}|NO|{_s(forb)}")
        g += 1
    if c.get("examples"):
        lines.append("[IO]")
        lines.append("IN|OUT")
        for ex in c["examples"]:
            lines.append(f"{_s(ex.get('in'))}|{_s(ex.get('out'))}")
    if task.get("starter_code", "").strip():
        lines.append("[BASE]")
        lines.append(task["starter_code"].rstrip())
    return sys_prompt, "\n".join(lines)


# ---------------------------------------------------------------------------
# F7: SIGIL_PACK — Extreme non-human-readable single-stream positional sigils
# ---------------------------------------------------------------------------
_STOPWORDS = re.compile(
    r"\b(the|a|an|that|which|this|these|those|should|shall|will|would|must|please|ensure|make sure|given|where|when it is|in order to|be able to)\b",
    re.IGNORECASE,
)


def _ultra_pack(text: str) -> str:
    t = _compress_text(text)
    t = _STOPWORDS.sub("", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s*([,;:|=>↦→∧∨¬⊥])\s*", r"\1", t)
    return t


def render_f7_sigil_pack(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DEC:SIGIL_PY3_V1. Stream delimited by §. Fields in order: "
        "§K=kind §F=sig §G=goal §I=in §O=out §R=id:cond→act;… §V=inv;… §E=edge;… §X=cost §!=forbid;… §T=in↦out;… §S=base_code. "
        "Sym: ∅=empty w/o=without iff=<=> NO=must_not ret=return. "
        "Enforce EVERY §R/§V/§E/§!/§T item. Emit ONLY runnable Python3 code."
    )
    c = task["canonical"]
    rules_pack = ";".join(
        f"{r.get('id', f'R{i}')}:{_ultra_pack(r.get('cond'))}→{_ultra_pack(r.get('act'))}"
        for i, r in enumerate(c.get("rules", []), 1)
    )
    inv_pack = ";".join(_ultra_pack(x) for x in c.get("invariants", []))
    edge_pack = ";".join(_ultra_pack(x) for x in c.get("edge_cases", []))
    forb_pack = ";".join(_ultra_pack(x) for x in c.get("forbidden", []))
    ex_pack = ";".join(f"{_s(e.get('in'))}↦{_s(e.get('out'))}" for e in c.get("examples", []))
    stream = (
        f"§K={task['category']}"
        f"§F={task['signature'].strip()}"
        f"§G={_ultra_pack(c.get('goal'))}"
        f"§I={_ultra_pack(c.get('inputs'))}"
        f"§O={_ultra_pack(c.get('outputs'))}"
        f"§R={rules_pack}"
        f"§V={inv_pack}"
        f"§E={edge_pack}"
        f"§X={_ultra_pack(c.get('complexity'))}"
        f"§!={forb_pack}"
        f"§T={ex_pack}"
    )
    if task.get("starter_code", "").strip():
        stream += f"\n§S=\n{task['starter_code'].rstrip()}"
    return sys_prompt, stream


_EXTRA_CACHE: dict | None = None


def _get_extra(task_id: str, key: str) -> str:
    global _EXTRA_CACHE
    if _EXTRA_CACHE is None:
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "bench/extra_formats.json"
        _EXTRA_CACHE = json.loads(p.read_text()) if p.exists() else {}
    return _EXTRA_CACHE[task_id][key].strip()


def render_f0_en_prose(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "You are an expert Python 3 programmer. "
        "Solve the task accurately, satisfying every requirement and edge case. "
        "Output ONLY valid Python 3 code (no explanations outside code)."
    )
    if "english_prose" in task and task["english_prose"].strip():
        return sys_prompt, task["english_prose"].strip()
    return sys_prompt, _get_extra(task["id"], "prose")


def render_f8_algebra_ir(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DEC:ALGEBRA_IR_PY3. Spec is pure mathematical/set/transition algebra "
        "(∀,∃,∈,↦,⇒,∧,∨,¬,⊥,∅,δ,Σ,argmax). Zero omitted semantics: every predicate, tie-break, "
        "invariant, edge bound, and complexity constraint is mandatory. "
        "If base code is provided, fix/evolve it. Output ONLY runnable Python3 code."
    )
    return sys_prompt, _get_extra(task["id"], "algebra_ir")


def render_f9_microcode_ir(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DEC:MICROCODE_PY3. Decode register/pipeline microcode: "
        "SIG=signature, IN/OUT=types, P0..Pk=ordered stages ($var bindings), "
        "?cond->act=conditional branch, !INV=mandatory invariant, ~EDGE=edge trap, "
        "COST=complexity, NO=forbidden, EX=witnesses. "
        "If base code is provided, patch/evolve it. Output ONLY runnable Python3 code."
    )
    return sys_prompt, _get_extra(task["id"], "microcode_ir")


# ---------------------------------------------------------------------------
# F16: XML_MINJSON_EXEC — Stage-2 Hybrid: Inkling-native XML+minJSON + isolated <edges>/<witness>/<code_py>
# ---------------------------------------------------------------------------
def render_f16_xml_minjson_exec(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "PROTO:INKLING_XML_PY3. Parse <spec> (sorted minified JSON), enforce every item in <edges> and <witness>, "
        "and complete/fix/evolve <code_py>. Output ONLY runnable Python 3 code."
    )
    c = task["canonical"]
    spec_obj = {
        "cost": _s(c.get("complexity", "")),
        "forbid": c.get("forbidden", []),
        "goal": _s(c.get("goal", "")),
        "in": c.get("inputs", ""),
        "inv": c.get("invariants", []),
        "kind": task["category"],
        "out": _s(c.get("outputs", "")),
        "rules": [{"act": _s(r.get("act")), "cond": _s(r.get("cond")), "id": r.get("id", f"R{i}")} for i, r in enumerate(c.get("rules", []), 1)],
        "sig": task["signature"].strip(),
    }
    parts = [
        f"<spec>{json.dumps(spec_obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)}</spec>",
    ]
    if c.get("edge_cases"):
        edges_json = json.dumps(c["edge_cases"], separators=(",", ":"), ensure_ascii=False)
        parts.append(f"<edges>{edges_json}</edges>")
    if c.get("examples"):
        wit = [[_s(e.get("in")), _s(e.get("out"))] for e in c["examples"]]
        parts.append(f"<witness>{json.dumps(wit, separators=(',', ':'), ensure_ascii=False)}</witness>")
    if task.get("starter_code", "").strip():
        parts.append(f"<code_py>\n{task['starter_code'].rstrip()}\n</code_py>")
    else:
        sig = task["signature"].strip()
        if not sig.endswith(":"):
            sig += ":"
        parts.append(f"<code_py>\n{sig}\n    raise NotImplementedError\n</code_py>")
    return sys_prompt, "\n".join(parts)


# ---------------------------------------------------------------------------
# F17: MINJSON_SEMANTIC — Stage-2 Ablation: F5_MINJSON_NATIVE w/ semantic keys (no 1-letter decode tax)
# ---------------------------------------------------------------------------
def render_f17_minjson_semantic(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "Parse the minified JSON specification in <spec>. "
        "If <base> is provided, fix or refactor it to satisfy every rule, invariant, edge case, complexity bound, and witness in <spec>. "
        "Output ONLY runnable Python 3 code."
    )
    c = task["canonical"]
    payload = {
        "cost": _s(c.get("complexity", "")),
        "edges": c.get("edge_cases", []),
        "forbid": c.get("forbidden", []),
        "goal": _s(c.get("goal", "")),
        "inputs": c.get("inputs", ""),
        "invariants": c.get("invariants", []),
        "kind": task["category"],
        "outputs": _s(c.get("outputs", "")),
        "rules": [[r.get("id", f"R{i}"), _s(r.get("cond")), _s(r.get("act"))] for i, r in enumerate(c.get("rules", []), 1)],
        "sig": task["signature"].strip(),
        "witnesses": [[_s(e.get("in")), _s(e.get("out"))] for e in c.get("examples", [])],
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    out = f"<spec>{blob}</spec>"
    if task.get("starter_code", "").strip():
        out += f"\n<base>\n{task['starter_code'].rstrip()}\n</base>"
    return sys_prompt, out


_KINDS_HEADER = (
    "KIND algo:write fn. bugfix:repair base to meet spec. "
    "refactor:evolve base(v1); spec overrides v1. "
    "agent:write fn using API class in base; API class is predefined, never alter it."
)


# ---------------------------------------------------------------------------
# F18: TRS_XML — Stage-3 Hybrid: F14_TRS_REWRITE bare-line operational rules + Inkling-native XML blocks
# ---------------------------------------------------------------------------
def render_f18_trs_xml(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DECODE XML term-rewriting spec -> Python3. One item per line inside each tag.\n"
        "<sig>Kind+Def <goal>Target <terms>arg:type <nf>ReturnShape "
        "<rules>[Rn] LHS ~> RHS (mandatory ordered transitions) "
        "<guards>NF!=invariant | CRIT=critical edge | _|_=forbidden | STEPS=cost "
        "<reduce>call ~>* expected <base>code.\n"
        f"{_KINDS_HEADER}\n"
        "Implement the exact reduction to normal form. Emit ONLY concise, complete runnable Python3 code (no scratchpad comments)."
    )
    c = task["canonical"]
    sig = task["signature"].strip()
    fn = task["fn_name"]
    kind = task["category"]
    src = (task.get("starter_code") or "").rstrip()

    terms = "\n".join(f"TERM {k} : {v}" for k, v in c["inputs"].items()) if isinstance(c["inputs"], dict) else f"TERM {_s(c['inputs'])}"
    rules = "\n".join(f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"])
    guards = []
    guards += [f"NF! {x}" for x in c["invariants"]]
    guards += [f"CRIT {x}" for x in c["edge_cases"]]
    guards += [f"_|_ {x}" for x in c["forbidden"]]
    if c.get("complexity"):
        guards.append(f"STEPS {c['complexity']}")
    reds = "\n".join(f"{e['in']} ~>* {e['out']}" for e in c["examples"])

    parts = [
        f"<sig>{kind} {sig}</sig>",
        f"<goal>{c['goal']}</goal>",
        f"<terms>\n{terms}\n</terms>",
        f"<nf>{c['outputs']}</nf>",
        f"<rules>\n{rules}\n</rules>",
        f"<guards>\n" + "\n".join(guards) + "\n</guards>",
        f"<reduce>\n{reds}\n</reduce>",
    ]
    if src:
        parts.append(f"<base>\n{src}\n</base>")
    parts.append(f"REDUCE {fn}")
    return sys_prompt, "\n".join(parts)


# ---------------------------------------------------------------------------
# F19: HOARE_ASCII — Stage-3 Pure-ASCII Hoare + Operational Contract (fixes F3 Unicode BPE & adds _KINDS)
# ---------------------------------------------------------------------------
def render_f19_hoare_ascii(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "MODE:HOARE_ASCII_PY3. Pure-ASCII formal contract, one clause per line.\n"
        "TARGET Kind+Def | DOM arg:type | COD return | POST goal | "
        "[Rn] PRE => POST (mandatory transition) | INV always_true | EDGE critical_case | "
        "FORBID never_do | COST bound | WITNESS call => result | BASE code.\n"
        f"{_KINDS_HEADER}\n"
        "Synthesize Python3 satisfying every [Rn], INV, EDGE, FORBID, COST, and WITNESS. "
        "Emit ONLY concise, complete runnable Python3 code (no scratchpad comments)."
    )
    c = task["canonical"]
    sig = task["signature"].strip()
    fn = task["fn_name"]
    kind = task["category"]
    src = (task.get("starter_code") or "").rstrip()

    out = [f"TARGET {kind} {sig}", f"POST {c['goal']}"]
    if isinstance(c["inputs"], dict):
        out += [f"DOM {k} : {v}" for k, v in c["inputs"].items()]
    else:
        out.append(f"DOM {_s(c['inputs'])}")
    out.append(f"COD {c['outputs']}")
    out += [f"[{r['id']}] ({r['cond']}) => ({r['act']})" for r in c["rules"]]
    out += [f"INV {x}" for x in c["invariants"]]
    out += [f"EDGE {x}" for x in c["edge_cases"]]
    out += [f"FORBID {x}" for x in c["forbidden"]]
    if c.get("complexity"):
        out.append(f"COST {c['complexity']}")
    out += [f"WITNESS {e['in']} => {e['out']}" for e in c["examples"]]
    if src:
        out.append(f"BASE <<\n{src}\n>>")
    out.append(f"PROVE {fn}")
    return sys_prompt, "\n".join(out)


# ---------------------------------------------------------------------------
# F20: XML_MINJSON_V2 — Stage-3 Upgraded Inkling-Native JSON+XML (adds _KINDS + isolated <crit>/<witness> + tight 1-letter keys)
# ---------------------------------------------------------------------------
def render_f20_xml_minjson_v2(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "PROTO:INKLING_JSON_V2. Parse sorted minified JSON in <spec>: "
        "f=sig,g=goal,i=inputs,k=kind,o=outputs,r=[[id,cond,act]],v=invariants,x=cost,b=forbid. "
        "Enforce every item in <crit> (critical edges) and <witness> ([[call,out]]). "
        f"{_KINDS_HEADER}\n"
        "Emit ONLY concise, complete runnable Python3 code (no scratchpad comments)."
    )
    c = task["canonical"]
    spec_obj = {
        "b": c.get("forbidden", []),
        "f": task["signature"].strip(),
        "g": _s(c.get("goal", "")),
        "i": c.get("inputs", ""),
        "k": task["category"],
        "o": _s(c.get("outputs", "")),
        "r": [[r.get("id", f"R{i}"), _s(r.get("cond")), _s(r.get("act"))] for i, r in enumerate(c.get("rules", []), 1)],
        "v": c.get("invariants", []),
        "x": _s(c.get("complexity", "")),
    }
    parts = [f"<spec>{json.dumps(spec_obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)}</spec>"]
    if c.get("edge_cases"):
        parts.append(f"<crit>{json.dumps(c['edge_cases'], separators=(',', ':'), ensure_ascii=False)}</crit>")
    if c.get("examples"):
        wit = [[_s(e.get("in")), _s(e.get("out"))] for e in c["examples"]]
        parts.append(f"<witness>{json.dumps(wit, separators=(',', ':'), ensure_ascii=False)}</witness>")
    src = (task.get("starter_code") or "").rstrip()
    if src:
        parts.append(f"<base>\n{src}\n</base>")
    return sys_prompt, "\n".join(parts)


FORMAT_REGISTRY: Dict[str, callable] = {
    "F0_EN_PROSE": render_f0_en_prose,
    "F0_EN": render_f0_en,
    "F1_WIRE_OP": render_f1_wire_op,
    "F2_EXEC_STUB": render_f2_exec_stub,
    "F3_HOARE_FORMAL": render_f3_hoare_formal,
    "F4_SEXPR_AST": render_f4_sexpr_ast,
    "F5_MINJSON_NATIVE": render_f5_minjson_native,
    "F6_MATRIX_GATE": render_f6_matrix_gate,
    "F7_SIGIL_PACK": render_f7_sigil_pack,
    "F8_ALGEBRA_IR": render_f8_algebra_ir,
    "F9_MICROCODE_IR": render_f9_microcode_ir,
    "F16_XML_MINJSON_EXEC": render_f16_xml_minjson_exec,
    "F17_MINJSON_SEMANTIC": render_f17_minjson_semantic,
    "F18_TRS_XML": render_f18_trs_xml,
    "F19_HOARE_ASCII": render_f19_hoare_ascii,
    "F20_XML_MINJSON_V2": render_f20_xml_minjson_v2,
}

try:
    from formats.weird_codex import WEIRD_CODEX_REGISTRY
    FORMAT_REGISTRY.update(WEIRD_CODEX_REGISTRY)
except Exception:
    pass

try:
    from formats.weird_claude import WEIRD_CLAUDE_REGISTRY
    FORMAT_REGISTRY.update(WEIRD_CLAUDE_REGISTRY)
except Exception:
    pass

try:
    from formats.trs_v2 import TRS_V2_REGISTRY
    FORMAT_REGISTRY.update(TRS_V2_REGISTRY)
except Exception:
    pass

try:
    from formats.d2_hybrids import D2_HYBRID_REGISTRY
    FORMAT_REGISTRY.update(D2_HYBRID_REGISTRY)
except Exception:
    pass

try:
    from formats.f27_f30_frontier import F27_F30_REGISTRY
    FORMAT_REGISTRY.update(F27_F30_REGISTRY)
except Exception:
    pass

try:
    from formats.f31_f36_experimental import F31_F36_REGISTRY
    FORMAT_REGISTRY.update(F31_F36_REGISTRY)
except Exception:
    pass
