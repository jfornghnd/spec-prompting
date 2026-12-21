"""F27-F30 frontier formats: language-aware (python / rust / javascript / sql), pure ASCII, lossless.

Every renderer reads only task["canonical"], task["signature"], task["starter_code"], task["category"],
task.get("lang", "python") and task.get("fn_name"), and is deterministic.
Lossless: F27/F28/F29 keep every canonical string verbatim. F30 is telegraphic: outside quoted or backticked
spans it drops articles (the/a/an before a lowercase word) and maps at most/at least/greater than/less than/
otherwise to <=, >=, >, <, else; repeated word runs become macros (~A, ~B ...) that expand back exactly.
No rule, invariant, edge case, forbidden item, example or starter line is ever dropped.
"""
from __future__ import annotations

import re
from typing import Callable, Dict, List, Tuple

from formats.weird_claude import _factor

# lang -> (display name used in sys prompts, code fence tag, extra emit rule)
_LANG = {
    "python": ("Python3", "python", ""),
    "rust": ("Rust (edition 2021, std only)", "rust", " No main fn, no tests."),
    "javascript": ("JavaScript (Node.js ES2022, stdlib only)", "javascript", " Top-level declarations only; no exports, no tests."),
    "sql": ("SQL", "sql", ""),
    "cpp": ("C++20 (stdlib only)", "cpp", " Include all required standard headers. No main() function, no tests."),
    "go": ("Go 1.22 (stdlib only, package task)", "go", " Start with 'package task' and required imports. No tests."),
    "typescript": ("TypeScript (strict mode, Node.js stdlib only)", "typescript", " Use named exports for required symbols. No tests."),
    "react": ("React TypeScript TSX", "tsx", " Import React/hooks from 'react' and use named exports. No tests."),
    "threejs": ("Three.js ESM JavaScript (Node.js + 'three')", "javascript", " Import * as THREE from 'three' and use named exports. No tests."),
    "postgres": ("PostgreSQL 16 SQL", "sql", " Output ONLY a single PostgreSQL SELECT or WITH ... SELECT query."),
    "java": ("Java 21 (JDK stdlib only)", "java", " Define 'public class Solution' with all helpers nested inside. No package declaration, no test main."),
    "bash": ("Bash 5 (GNU coreutils)", "bash", " Start with '#!/usr/bin/env bash' and 'set -euo pipefail'. Output ONLY the script."),
    "tauri": ("Tauri v2 Rust (edition 2021, serde/serde_json/tokio + crate::tauri_v2)", "rust", " Use crate::tauri_v2 types as specified. No main fn, no tests."),
}

_KINDS = ("KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | "
          "refactor: evolve BASE (v1) into the spec; spec overrides v1 | "
          "agent: write fn using the API class in BASE; that class is predefined, never alter it.")


def _ctx(task: dict):
    lang = task.get("lang", "python")
    name, fence, extra = _LANG.get(lang, (lang, lang, ""))
    sig = task["signature"].strip()
    fn = task.get("fn_name") or re.split(r"[\s(]", sig.split("fn ", 1)[-1].split("def ", 1)[-1].split("function ", 1)[-1])[0]
    src = (task.get("starter_code") or "").rstrip("\n")
    emit = f"Emit ONLY complete runnable {name} code with the exact signature.{extra}"
    return task["canonical"], sig, fn, task["category"], src, lang, name, fence, emit


def _task_line(kind: str) -> str:
    return {
        "bugfix": "BASE violates the spec: find and fix every defect; keep the signature and all behaviour the spec does not change.",
        "refactor": "BASE is v1: evolve it into the spec; the spec overrides v1 wherever they differ.",
        "agent": "BASE defines the API class: keep it unchanged and implement fn on top of it.",
    }.get(kind, "Write fn from scratch.")


# ------------------------------------------------------------------ F27
def render_f27_trs_polyglot_v3(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"/// PROTOCOL:TRS_POLYGLOT_V3 /// target={name}\n"
        "Sections split by ///. [SIG] kind : signature | [SPEC] goal | [IN] arg : type | [NF] return shape | "
        "[BUG] or [TASK] what to do with BASE | /// [BASE] verbatim starter | "
        "[Rn] cond ~> act = mandatory rewrite whenever cond holds | [INV] always true | "
        "[EDGE] edge case, must hold exactly | [CRIT] forbidden, never do | [COST] complexity bound | "
        "[EX] call ~>* expected.\n"
        f"{_KINDS}\n{emit}"
    )
    out = ["///", f"[SIG] {kind} : {sig}", f"[SPEC] {c['goal']}"]
    out += [f"[IN] {k} : {v}" for k, v in c["inputs"].items()]
    out.append(f"[NF] {c['outputs']}")
    out.append(f"[{'BUG' if kind == 'bugfix' else 'TASK'}] {_task_line(kind)}")
    if src:
        out += ["/// [BASE]", src]
    out.append("/// [RULES]")
    out += [f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"]]
    out.append("/// [CHECKS]")
    out += [f"[INV] {x}" for x in c["invariants"]]
    out += [f"[EDGE] {x}" for x in c["edge_cases"]]
    out += [f"[CRIT] {x}" for x in c["forbidden"]]
    out.append(f"[COST] {c['complexity']}")
    out += [f"[EX] {e['in']} ~>* {e['out']}" for e in c["examples"]]
    out.append(f"/// [REDUCE] {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F28
def _comment(prefix: str, tag: str, text: str) -> List[str]:
    lines = str(text).split("\n")
    return [f"{prefix}{tag}{lines[0]}"] + [f"{prefix}  {ln}" for ln in lines[1:]]


def _contract_items(c: dict) -> List[Tuple[str, str]]:
    items = [(f"RULE {r['id']}: when ", f"{r['cond']} -> {r['act']}") for r in c["rules"]]
    items += [("INV: ", x) for x in c["invariants"]]
    items += [("EDGE: ", x) for x in c["edge_cases"]]
    items += [("FORBID: ", x) for x in c["forbidden"]]
    items.append(("COST: ", c["complexity"]))
    return items


def render_f28_lang_native_spec(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"The spec is written natively in {name}: its comments and doc comments are the contract. "
        "GOAL = purpose, ARG/param = input, RETURNS = return value, RULE Rn: when cond -> act = mandatory, "
        "INV = invariant, EDGE = edge case that must hold exactly, FORBID = never do, COST = complexity bound. "
        "The example asserts must pass.\n"
        f"{_KINDS}\n{emit}"
    )
    head = f"TARGET: {name} | KIND: {kind} | {_task_line(kind)}"
    if src:
        head += f" | TARGET SIGNATURE: {sig}"
    doc = [("GOAL: ", c["goal"])] + [(f"ARG {k}: ", v) for k, v in c["inputs"].items()] + [("RETURNS: ", c["outputs"])]
    items = _contract_items(c)
    out: List[str] = []
    if lang == "python":
        out.append(f"# {head}")
        for tag, text in items:
            out += _comment("# ", tag, text)
        if src:
            for tag, text in doc:
                out += _comment("# ", tag, text)
            out.append(src)
        else:
            body = [f"GOAL: {c['goal']}", "", "Args:"] + [f"    {k}: {v}" for k, v in c["inputs"].items()]
            body += ["", "Returns:", f"    {c['outputs']}"]
            out.append(sig)
            out.append('    r"""' + "\n".join(("    " + b) if b and i else b for i, b in enumerate(body)))
            out.append('    """')
            out.append("    ...")
        out.append("")
        out.append("# EXAMPLES (must pass):")
        out += [f"assert ({e['in']}) == ({e['out']})" for e in c["examples"]]
    elif lang in ("rust", "tauri"):
        out.append(f"// {head}")
        if src:
            for tag, text in doc:
                out += _comment("// ", tag, text)
        for tag, text in items:
            out += _comment("// ", tag, text)
        if src:
            out.append(src)
        else:
            for tag, text in doc:
                out += _comment("/// ", tag, text)
            out += [sig + " {", "    todo!()", "}"]
        out += ["", "#[cfg(test)]", "mod spec_examples {", "    use super::*;", "    #[test]", "    fn examples() {"]
        out += [f"        assert_eq!({e['in']}, {e['out']});" for e in c["examples"]]
        out += ["    }", "}"]
    elif lang == "javascript":
        out.append(f"// {head}")
        for tag, text in items:
            out += _comment("// ", tag, text)
        if src:
            for tag, text in doc:
                out += _comment("// ", tag, text)
            out.append(src)
        else:
            jsdoc = [("", c["goal"])] + [(f"@param {k} ", v) for k, v in c["inputs"].items()] + [("@returns ", c["outputs"])]
            if any("*/" in t for _, t in jsdoc):  # cannot live inside /** */ verbatim
                for tag, text in jsdoc:
                    out += _comment("// ", tag, text)
            else:
                out.append("/**")
                for tag, text in jsdoc:
                    out += _comment(" * ", tag, text)
                out.append(" */")
            out += [sig + " {", "  throw new Error('TODO');", "}"]
        out += ["", "// EXAMPLES (node:assert/strict, must pass):", "async function specExamples() {"]
        out += [f"  assert.deepStrictEqual({e['in']}, {e['out']});" for e in c["examples"]]
        out.append("}")
    elif lang in ("cpp", "go", "java", "typescript", "react", "threejs"):
        out.append(f"// {head}")
        for tag, text in items:
            out += _comment("// ", tag, text)
        if src:
            for tag, text in doc:
                out += _comment("// ", tag, text)
            out.append(src)
        else:
            for tag, text in doc:
                out += _comment("/// " if lang == "cpp" else "// ", tag, text)
            if lang == "go":
                out += ["package task", "", sig + " {", "\tpanic(\"TODO\")", "}"]
            elif lang == "java":
                out += ["public class Solution {", f"    // {sig}", "}"]
            elif lang == "cpp":
                out += [sig + " {", "    // TODO", "}"]
            else:
                out += [sig + " {", "  throw new Error('TODO');", "}"]
        if c["examples"]:
            out += ["", "// EXAMPLES (must pass):"]
            out += [f"//   {e['in']} => {e['out']}" for e in c["examples"]]
    elif lang == "bash":
        out.append("#!/usr/bin/env bash")
        out.append(f"# {head}")
        for tag, text in doc:
            out += _comment("# ", tag, text)
        for tag, text in items:
            out += _comment("# ", tag, text)
        if src:
            out.append(src)
        else:
            out += ["set -euo pipefail", f"# CLI: {sig}", "# TODO"]
        if c["examples"]:
            out += ["", "# EXAMPLES (must pass):"]
            out += [f"#   {e['in']} => {e['out']}" for e in c["examples"]]
    else:  # sql, postgres, and any other language with -- comments
        out.append(f"-- {head}")
        out += _comment("-- ", "SPEC GOAL: ", c["goal"])
        for k, v in c["inputs"].items():
            out += _comment("-- ", f"SCHEMA {k}: ", v)
        out += _comment("-- ", "RETURNS: ", c["outputs"])
        for tag, text in items:
            out += _comment("-- ", tag, text)
        out.append(sig)
        if src:
            out.append(src)
        for e in c["examples"]:
            out += _comment("-- ", "EXPECT: ", f"{e['in']} => {e['out']}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F29
def render_f29_diff_patch_trs(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    sys_prompt = (
        f"/// PROTOCOL:DIFF_PATCH_TRS /// target={name}\n"
        "bugfix/refactor: [STARTER] code to patch | [CONTRACT] signature, goal, inputs, return | "
        "[DEFECT_CONSTRAINTS] MUST = change STARTER until it holds, MUST_NOT = forbidden, PRESERVE = keep as is | "
        "[INVARIANTS] always true | [VERIFY] EDGE must hold, COST bound, call => expected.\n"
        "algo/agent: [CONTRACT] | [API] given code, keep unchanged | [TRANSITIONS] cond ~> act, mandatory | "
        "[INVARIANTS] | [VERIFY] (same meaning; MUST_NOT lines are in [VERIFY]).\n"
        f"{_KINDS}\n{emit}"
    )
    contract = ["[CONTRACT]", f"SIG {kind} : {sig}", f"GOAL {c['goal']}"]
    contract += [f"IN {k} : {v}" for k, v in c["inputs"].items()]
    contract.append(f"RETURN {c['outputs']}")
    inv = ["[INVARIANTS]"] + [f"INV {x}" for x in c["invariants"]]
    verify = ["[VERIFY]"] + [f"EDGE {x}" for x in c["edge_cases"]] + [f"COST {c['complexity']}"]
    verify += [f"{e['in']} => {e['out']}" for e in c["examples"]]
    out: List[str] = []
    if kind in ("bugfix", "refactor"):
        out += ["/// [STARTER]", src or "(none)", "///"] + contract + ["///", "[DEFECT_CONSTRAINTS]"]
        out += [f"MUST [{r['id']}] when {r['cond']} : {r['act']}" for r in c["rules"]]
        out += [f"MUST_NOT {x}" for x in c["forbidden"]]
        if kind == "bugfix":
            out.append("PRESERVE the signature and every STARTER behaviour not contradicted by a MUST line")
        else:
            out.append("PRESERVE v1 behaviour only where no MUST line overrides it; the signature is the one in [CONTRACT]")
        out += ["///"] + inv + ["///"] + verify
    else:
        out += ["///"] + contract
        if src:
            out += ["/// [API]", src]
        out += ["///", "[TRANSITIONS]"] + [f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"]]
        out += ["///"] + inv + ["///"] + verify + [f"MUST_NOT {x}" for x in c["forbidden"]]
    out.append(f"/// [EMIT] {fn}")
    return sys_prompt, "\n".join(out)


# ------------------------------------------------------------------ F30
_PROTECT = re.compile(r"(`[^`]*`|\"[^\"]*\"|'[^'\s][^']*')")
_KEEP_A = {"is", "are", "and", "or", "has", "was", "if", "in", "not", "to", "with", "then", "of"}
_PHRASES = [(r"\bat most\b", "<="), (r"\bat least\b", ">="), (r"\bgreater than\b", ">"), (r"\bless than\b", "<"),
            (r"\b[Oo]therwise\b", "else")]
_KIND_DENSE = {
    "algo": "write fn from scratch",
    "bugfix": "BASE is buggy: fix it to meet spec",
    "refactor": "BASE is v1: evolve it to spec; spec overrides v1",
    "agent": "BASE has API class: keep it unchanged, write fn using it",
}


def _art(m: re.Match) -> str:
    return m.group(0) if m.group(1) in _KEEP_A else m.group(1)


def _dense(s: str) -> str:
    """Telegraphic rewrite outside quoted/backticked spans: drop articles, comparison phrases -> symbols."""
    parts = _PROTECT.split(s)
    out = []
    for i, p in enumerate(parts):
        if not i % 2:
            p = re.sub(r"\b[Tt]he ", "", p)
            p = re.sub(r"\b(?:a|an|An|A) ([a-z]{2,})", _art, p)
            for pat, rep in _PHRASES:
                p = re.sub(pat, rep, p)
        out.append(p)
    return "".join(out)


def render_f30_ultra_compact_dense(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src, lang, name, fence, emit = _ctx(task)
    extra = _LANG.get(lang, ("", "", ""))[2]
    sys_prompt = (
        f"DENSE spec->{name}; articles omitted; ': ~X t ;' macro, expand inline. "
        "K kind,S sig,G goal,I.arg=type,O=return,Rn:if=>then (mandatory),!inv,?edge,X:never,C=cost,E:call=>out,BASE<< >>. "
        f"{kind}: {_KIND_DENSE.get(kind, kind)}. Emit only {name} code, exact sig.{extra}"
    )
    d = _dense
    body = [f"G {d(c['goal'])}"] + [f"I.{k}={d(v)}" for k, v in c["inputs"].items()] + [f"O={d(c['outputs'])}"]
    body += [f"{r['id']}:{d(r['cond'])}=>{d(r['act'])}" for r in c["rules"]]
    body += [f"!{d(x)}" for x in c["invariants"]] + [f"?{d(x)}" for x in c["edge_cases"]]
    body += [f"X:{d(x)}" for x in c["forbidden"]] + [f"C={d(c['complexity'])}"]
    macros, body = _factor(body)
    out = [f": {n} {p} ;" for n, p in macros] + [f"K {kind} S {sig}"] + body
    out += [f"E:{e['in']}=>{e['out']}" for e in c["examples"]]
    if src:
        out.append(f"BASE<<\n{src}\n>>")
    return sys_prompt, "\n".join(out)


F27_F30_REGISTRY: Dict[str, Callable[[dict], Tuple[str, str]]] = {
    "F27_TRS_POLYGLOT_V3": render_f27_trs_polyglot_v3,
    "F28_LANG_NATIVE_SPEC": render_f28_lang_native_spec,
    "F29_DIFF_PATCH_TRS": render_f29_diff_patch_trs,
    "F30_ULTRA_COMPACT_DENSE": render_f30_ultra_compact_dense,
}
