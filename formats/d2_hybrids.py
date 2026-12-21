"""D2 hybrids: F14 TRS body with a prose-scrubbed sys header (F25), and F23 router layout with semantic tags (F26).

Pure ASCII, lossless, deterministic from canonical + signature + starter_code. No comment ban.
"""
from __future__ import annotations

from typing import Callable, Dict, Tuple

from formats.trs_v2 import _EMIT as _EMIT_F23, _KINDS as _KINDS_F23

# Same semantics as _KINDS/_EMIT, minus the words rule(s)/example/output/code/is/with/as/in.
_KINDS_CLEAN = ("KIND algo: write fn | bugfix: repair BASE to meet spec | refactor: evolve BASE (v1); spec overrides v1 | "
                "agent: write fn using API class from BASE; class = predefined, never alter it.")
_EMIT_CLEAN = "Emit ONLY complete runnable Python3 source; exact signature."


def _parts(task: dict):
    sig = task["signature"].strip()
    fn = task.get("fn_name") or sig[sig.index("fn ") + 3 if "fn " in sig else 4:sig.index("(")]
    return task["canonical"], sig, fn, task["category"], (task.get("starter_code") or "").rstrip("\n")


# ------------------------------------------------------------------ F25
def render_f25_trs_clean_sys(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "/// DECODE term-rewriting spec > Python3 | one item per line ///\n"
        "SIG kind def | TERM arg : type | GOAL target | NF = normal-form shape (return value) | "
        "[Rn] LHS ~> RHS = when state matches LHS, step to RHS (mandatory) | "
        "NF! = invariant of every reachable state | CRIT = critical pair/edge, must resolve exactly | "
        "_|_ = forbidden step | STEPS = cost bound | call ~>* value = full reduction | "
        "BASE << >> = starter source | REDUCE fn = target.\n"
        f"{_KINDS_CLEAN}\n"
        f"Implement reduction to normal form. {_EMIT_CLEAN}"
    )
    c, sig, fn, kind, src = _parts(task)
    out = [f"SIG {kind} {sig}", f"GOAL {c['goal']}"]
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
    return sys_prompt, "\n".join(out) + f"\nREDUCE {fn}"


# ------------------------------------------------------------------ F26
def render_f26_trs_semantic_router(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "/// PROTOCOL:TRS_CODE_ROUTER_V3 ///\n"
        "DECODE pure-ASCII operational transitions -> Python3.\n"
        "[SIG] kind : def | [GOAL] target | [IN] arg : type | [NF] return_shape | "
        "[R#] cond ~> act (mandatory ordered transition) | [INV] invariant | [CRIT] critical_edge | "
        "[FORBID] forbidden | [STEPS] complexity | [REDUCE_EX] call ~>* expected | [BASE] starter.\n"
        f"{_KINDS_F23}\n"
        f"Implement exact reduction to [NF]. {_EMIT_F23}"
    )
    c, sig, fn, kind, src = _parts(task)
    out = ["///", f"[SIG] {kind} : {sig}", f"[GOAL] {c['goal']}"]
    out += [f"[IN] {k} : {v}" for k, v in c["inputs"].items()]
    out.append(f"[NF] {c['outputs']}")
    out.append("///")
    out += [f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"]]
    out.append("///")
    out += [f"[INV] {x}" for x in c["invariants"]]
    out += [f"[CRIT] {x}" for x in c["edge_cases"]]
    out += [f"[FORBID] {x}" for x in c["forbidden"]]
    out.append(f"[STEPS] {c['complexity']}")
    out += [f"[REDUCE_EX] {e['in']} ~>* {e['out']}" for e in c["examples"]]
    if src:
        out.append("/// [BASE]")
        out.append(src)
    out.append(f"/// [REDUCE] {fn}")
    return sys_prompt, "\n".join(out)


D2_HYBRID_REGISTRY: Dict[str, Callable[[dict], Tuple[str, str]]] = {
    "F25_TRS_CLEAN_SYS": render_f25_trs_clean_sys,
    "F26_TRS_SEMANTIC_ROUTER": render_f26_trs_semantic_router,
}
