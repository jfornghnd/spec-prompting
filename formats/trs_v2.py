"""Workstream B: TRS 2.0, Router-Guided TRS, and clean confound ablations (pure ASCII, NO comment suppression)."""

from __future__ import annotations

from typing import Callable, Dict, Tuple

_KINDS = (
    "KIND algo:write fn. bugfix:repair base to meet spec. "
    "refactor:evolve base(v1); spec overrides v1. "
    "agent:write fn using the API class in base; class is predefined, never alter it."
)
_EMIT = "Emit ONLY complete runnable Python3 code with the exact signature."


def _get_prose(task: dict) -> str:
    if "english_prose" in task and task["english_prose"].strip():
        return task["english_prose"].strip()
    from formats.renderers import _get_extra
    return _get_extra(task["id"], "prose")


def _parts(task: dict):
    sig = task["signature"].strip()
    fn = task.get("fn_name") or sig[4:sig.index("(")]
    return task["canonical"], sig, fn, task["category"], (task.get("starter_code") or "").rstrip()


# ------------------------------------------------------------------ Confound control: Prose + _KINDS
def render_f0_en_prose_kinds(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "You are an expert Python 3 programmer. "
        "Solve the task accurately, satisfying every requirement and edge case.\n"
        f"{_KINDS}\n"
        f"{_EMIT}"
    )
    return sys_prompt, _get_prose(task)


# ------------------------------------------------------------------ Clean XML ablation (NO comment ban)
def render_f14_plus_xml_clean(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DECODE XML term-rewriting spec -> Python3. One item per line inside each tag.\n"
        "<sig>Kind+Def <goal>Target <terms>arg : type <nf>ReturnShape "
        "<rules>[Rn] LHS ~> RHS (mandatory) <guards>NF!=invariant | CRIT=edge | _|_=forbidden | STEPS=cost "
        "<reduce>call ~>* value <base>code.\n"
        f"{_KINDS}\nImplement the reduction to normal form. {_EMIT}"
    )
    c, sig, fn, kind, src = _parts(task)
    terms = "\n".join(f"TERM {k} : {v}" for k, v in c["inputs"].items())
    rules = "\n".join(f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"])
    guards = (
        [f"NF! {x}" for x in c["invariants"]]
        + [f"CRIT {x}" for x in c["edge_cases"]]
        + [f"_|_ {x}" for x in c["forbidden"]]
        + [f"STEPS {c['complexity']}"]
    )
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


# ------------------------------------------------------------------ F21: Stateful / Priority-Ordered TRS (Wall-Breaker)
def render_f21_trs_stateful(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DECODE stateful term-rewriting spec -> Python3. One item per line.\n"
        "SIG Def. TERM arg : type. GOAL. NF = exact return value shape.\n"
        "ORDER = strict rule precedence; every [Rn] LHS ~> RHS overrides standard conventions/priors if they conflict.\n"
        "NF! = invariant of every reachable state. CRIT = critical edge/boundary, must resolve verbatim.\n"
        "_|_ = forbidden step. STEPS = complexity bound. call ~>* value = exact witness reduction. BASE = starter.\n"
        f"{_KINDS}\n"
        "Materialize explicit state variables cleanly before stepping transitions; obey exact associativity, tie-breakers, and ORDER. "
        f"{_EMIT}"
    )
    c, sig, fn, kind, src = _parts(task)
    rids = " > ".join(r["id"] for r in c["rules"])
    out = [
        f"SIG {kind} {sig}",
        f"GOAL {c['goal']}",
        f"ORDER {rids} (strict; spec overrides defaults/priors)",
    ]
    out += [f"TERM {k} : {v}" for k, v in c["inputs"].items()]
    out.append(f"NF {c['outputs']}")
    out += [f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"]]
    out += [f"NF! {x}" for x in c["invariants"]]
    out += [f"CRIT {x}" for x in c["edge_cases"]]
    out += [f"_|_ {x}" for x in c["forbidden"]]
    out.append(f"STEPS {c['complexity']}")
    out += [f"{e['in']} ~>* {e['out']}" for e in c["examples"]]
    if src:
        out.append(f"BASE <<\n{src}\n>>")
    out.append(f"REDUCE {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F22: Pure-ASCII Hoare Contract (NO comment ban)
def render_f22_hoare_ascii_clean(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "MODE:HOARE_ASCII_PY3. Pure-ASCII formal contract, one clause per line.\n"
        "TARGET Kind+Def | DOM arg : type | COD return | POST goal | "
        "[Rn] (PRE) => (POST) mandatory transition | INV always_true | EDGE critical_case | "
        "FORBID never_do | COST bound | WITNESS call => result | BASE starter.\n"
        f"{_KINDS}\n"
        f"Prove every [Rn], INV, EDGE, FORBID, COST, and WITNESS holds. {_EMIT}"
    )
    c, sig, fn, kind, src = _parts(task)
    out = [f"TARGET {kind} {sig}", f"POST {c['goal']}"]
    out += [f"DOM {k} : {v}" for k, v in c["inputs"].items()]
    out.append(f"COD {c['outputs']}")
    out += [f"[{r['id']}] ({r['cond']}) => ({r['act']})" for r in c["rules"]]
    out += [f"INV {x}" for x in c["invariants"]]
    out += [f"EDGE {x}" for x in c["edge_cases"]]
    out += [f"FORBID {x}" for x in c["forbidden"]]
    out.append(f"COST {c['complexity']}")
    out += [f"WITNESS {e['in']} => {e['out']}" for e in c["examples"]]
    if src:
        out.append(f"BASE <<\n{src}\n>>")
    out.append(f"PROVE {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F23: Weight-Mined Router-Optimal TRS 2.0
# Uses top code-expert-aligned single tokens mined from blk.6..17.ffn_gate_inp.weight:
# '[', ']', ':', '>', '=', '///', '!!', '??', '|', '##' — avoids prose-routed keywords ('rule', 'example', 'output', 'code')
def render_f23_router_opt_trs(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "/// PROTOCOL:TRS_CODE_ROUTER_V2 ///\n"
        "DECODE pure-ASCII operational transitions -> Python3.\n"
        "[SIG] kind : def | [GOAL] target | [IN] arg : type | [NF] return_shape | "
        "[R#] cond ~> act (mandatory ordered transition) | [!!] invariant | [??] critical_edge | "
        "[!=] forbidden | [##] complexity | [==] call ~>* expected | [BASE] starter.\n"
        f"{_KINDS}\n"
        f"Implement exact reduction to [NF]. {_EMIT}"
    )
    c, sig, fn, kind, src = _parts(task)
    out = [
        "///",
        f"[SIG] {kind} : {sig}",
        f"[GOAL] {c['goal']}",
    ]
    out += [f"[IN] {k} : {v}" for k, v in c["inputs"].items()]
    out.append(f"[NF] {c['outputs']}")
    out.append("///")
    out += [f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"]]
    out.append("///")
    out += [f"[!!] {x}" for x in c["invariants"]]
    out += [f"[??] {x}" for x in c["edge_cases"]]
    out += [f"[!=] {x}" for x in c["forbidden"]]
    out.append(f"[##] {c['complexity']}")
    out += [f"[==] {e['in']} ~>* {e['out']}" for e in c["examples"]]
    if src:
        out.append("/// [BASE]")
        out.append(src)
    out.append(f"/// [REDUCE] {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F24: Adaptive TRS (bare TRS for greenfield, XML-isolated TRS when starter code exists)
def render_f24_trs_adaptive(task: dict) -> Tuple[str, str]:
    from formats.weird_claude import render_f14_trs_rewrite
    if (task.get("starter_code") or "").strip():
        return render_f14_plus_xml_clean(task)
    return render_f14_trs_rewrite(task)


TRS_V2_REGISTRY: Dict[str, Callable[[dict], Tuple[str, str]]] = {
    "F0_EN_PROSE_KINDS": render_f0_en_prose_kinds,
    "F14_PLUS_XML_CLEAN": render_f14_plus_xml_clean,
    "F21_TRS_STATEFUL": render_f21_trs_stateful,
    "F22_HOARE_ASCII_CLEAN": render_f22_hoare_ascii_clean,
    "F23_ROUTER_OPT_TRS": render_f23_router_opt_trs,
    "F24_TRS_ADAPTIVE": render_f24_trs_adaptive,
}
