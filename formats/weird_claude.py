"""Three unusual lossless prompt formats: Horn clauses, term rewriting, and macro-compressed postfix.

Each renderer uses only canonical + signature + starter_code + category, and is deterministic.
F13 and F14 keep every canonical string verbatim. F15 drops the word "the" and factors
repeated phrases into per-task macros, which expand back exactly.
"""
from __future__ import annotations

import re
from typing import Callable, Dict, List, Tuple

_KINDS = ("KIND algo:write fn. bugfix:repair base to meet spec. refactor:evolve base(v1); spec overrides v1. "
          "agent:write fn using the API class in base; class is predefined, never alter it.")
_EMIT = "Emit ONLY complete runnable Python3 code with the exact signature."


def _parts(task: dict):
    sig = task["signature"].strip()
    return task["canonical"], sig, task.get("fn_name") or sig[4:sig.index("(")], task["category"], task.get("starter_code") or ""


# ------------------------------------------------------------------ F13
def render_f13_prolog_horn(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DECODE Horn-clause spec -> Python3. Strings are raw (no escapes); one fact per line.\n"
        "sig(Kind,Def) goal(G) in(Arg,Type) out(Y) rule(Id,Cond,Act): Cond holds => Act is mandatory. "
        "inv(always true) edge(must handle) forbid(never do) cost(bound) ex(Call,Result) base(code).\n"
        f"{_KINDS}\nProve ok/1: every clause must hold. {_EMIT}"
    )
    c, sig, fn, kind, src = _parts(task)
    q = lambda s: '"' + s + '"'
    out = [f"sig({kind},{q(sig)}).", f"goal({q(c['goal'])})."]
    out += [f"in({k},{q(v)})." for k, v in c["inputs"].items()]
    out.append(f"out({q(c['outputs'])}).")
    out += [f"rule({r['id'].lower()},{q(r['cond'])},{q(r['act'])})." for r in c["rules"]]
    out += [f"inv({q(x)})." for x in c["invariants"]]
    out += [f"edge({q(x)})." for x in c["edge_cases"]]
    out += [f"forbid({q(x)})." for x in c["forbidden"]]
    out.append(f"cost({q(c['complexity'])}).")
    out += [f"ex({q(e['in'])},{q(e['out'])})." for e in c["examples"]]
    out += ["step(X,A) :- rule(_,C,A), holds(C,X).",
            "bad(P) :- forbid(F), does(P,F).",
            "bad(P) :- inv(I), \\+ keeps(P,I).",
            "bad(P) :- edge(E), \\+ handles(P,E).",
            "bad(P) :- ex(I,O), \\+ eval(P,I,O).",
            f"ok({fn}) :- forall(step(X,A), does({fn},A)), \\+ bad({fn}), cost(B), within({fn},B)."]
    if src:
        out.append(f"base(<<PY\n{src}PY).")
    return sys_prompt, "\n".join(out) + f"\n?- ok({fn})."


# ------------------------------------------------------------------ F14
def render_f14_trs_rewrite(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DECODE term-rewriting spec -> Python3. One item per line.\n"
        "SIG Def. TERM arg : type. GOAL. NF = shape of the normal form (return value). "
        "[Rn] LHS ~> RHS: when state matches LHS, step to RHS (mandatory). "
        "NF! = invariant of every reachable state. CRIT = critical pair/edge, must resolve as stated. "
        "_|_ = forbidden step. STEPS = cost bound. call ~>* value = full reduction. BASE = code.\n"
        f"{_KINDS}\nImplement the reduction to normal form. {_EMIT}"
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
        out.append(f"BASE <<\n{src}>>")
    return sys_prompt, "\n".join(out) + f"\nREDUCE {fn}"


# ------------------------------------------------------------------ F15
def _drop_the(s: str) -> str:
    return re.sub(r"\b[Tt]he ", "", s)


def _factor(lines: List[str]) -> Tuple[List[Tuple[str, str]], List[str]]:
    """Greedily replace repeated word n-grams by ~A, ~B, ... while that saves characters."""
    rows = [ln.split(" ") for ln in lines]
    macros: List[Tuple[str, str]] = []
    for code in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        name = "~" + code
        seen: Dict[Tuple[str, ...], int] = {}
        for n in range(1, 11):
            last: Dict[Tuple[str, ...], Tuple[int, int]] = {}
            for r, w in enumerate(rows):
                for i in range(len(w) - n + 1):
                    g = tuple(w[i:i + n])
                    if any(x.startswith("~") or x == "|" or not x for x in g):
                        continue
                    pr = last.get(g)
                    if pr and pr[0] == r and i < pr[1]:
                        continue
                    last[g] = (r, i + n)
                    seen[g] = seen.get(g, 0) + 1
        best, gain = None, 5
        for g, k in seen.items():
            size = len(" ".join(g))
            save = k * (size - len(name)) - (size + len(name) + 6)
            if k > 1 and (save > gain or (save == gain and best is not None and g < best)):
                best, gain = g, save
        if best is None:
            break
        macros.append((name, " ".join(best)))
        n = len(best)
        for r, w in enumerate(rows):
            new, i = [], 0
            while i < len(w):
                if tuple(w[i:i + n]) == best:
                    new.append(name)
                    i += n
                else:
                    new.append(w[i])
                    i += 1
            rows[r] = new
    return macros, [" ".join(w) for w in rows]


def render_f15_claude_wild(task: dict) -> Tuple[str, str]:
    sys_prompt = (
        "DECODE macro-Forth spec -> Python3. Postfix: operands first, LAST word of a line is its opcode.\n"
        ": ~X text ; defines macro ~X; expand every ~X inline to its text first. | separates operands.\n"
        "G goal. name | type I input. O return value. cond | act ?n rule n: cond true => do act (mandatory). "
        "! invariant. E edge case. N forbidden. C cost. call | result = example. "
        "S kind+signature. SRC<< >> base code.\n"
        f"{_KINDS}\n{_EMIT}"
    )
    c, sig, _, kind, src = _parts(task)
    t = _drop_the
    body = [f"{t(c['goal'])} G"]
    body += [f"{k} | {t(v)} I" for k, v in c["inputs"].items()]
    body.append(f"{t(c['outputs'])} O")
    body += [f"{t(r['cond'])} | {t(r['act'])} ?{r['id'][1:]}" for r in c["rules"]]
    body += [f"{t(x)} !" for x in c["invariants"]]
    body += [f"{t(x)} E" for x in c["edge_cases"]]
    body += [f"{t(x)} N" for x in c["forbidden"]]
    body.append(f"{t(c['complexity'])} C")
    macros, body = _factor(body)
    out = [f": {n} {p} ;" for n, p in macros] + [f"{kind} {sig} S"] + body
    out += [f"{e['in']} | {e['out']} =" for e in c["examples"]]
    if src:
        out.append(f"SRC<<\n{src}>>")
    return sys_prompt, "\n".join(out)


WEIRD_CLAUDE_REGISTRY: Dict[str, Callable[[dict], Tuple[str, str]]] = {
    "F13_PROLOG_HORN": render_f13_prolog_horn,
    "F14_TRS_REWRITE": render_f14_trs_rewrite,
    "F15_CLAUDE_WILD": render_f15_claude_wild,
}
