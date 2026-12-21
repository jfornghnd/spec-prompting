# Winning Rust Coding Prompt Formats (`F28`, `F29`, `F26`) — Exportable Specification

Self-contained specification and reference implementation of the three highest-performing structured prompt formats for Rust code generation, bugfixing, and refactoring, validated across 6 models (3 independent labs + dense baselines) under paired task-cluster permutation testing (`bench/rust_tasks.json`, Rust edition 2021, `std` only, `rustc --edition 2021 --test`, `temp=0.6`, 3 seeds).

---

## 0. Empirical Summary (Rust Benchmark vs. Standard English Prose `F0_EN_PROSE`)

| Format | Pooled Δ vs. Prose | Cluster `W/L` | Task-Cluster Perm `p` | Best Model Scores (3 seeds / 18 runs) | Best Use Case |
|---|---:|---:|---:|---|---|
| **`F28_LANG_NATIVE_SPEC`** | **+20.4 pp** | **8W / 0L** | **`0.0078`** | Gemma-4 **100%** (18/18), Inkling-2-Mini **94.4%** (17/18), Qwen4 **94.4%** (17/18) | Default all-rounder (greenfield + bugfix/refactor); native Rust syntax + `#[cfg(test)]` examples |
| **`F29_DIFF_PATCH_TRS`** | **+25.0 pp** | **6W / 0L** | **`0.0312`** | Qwen4 **100%** (18/18, leanest at **398 avg ctok**), Inkling-2-Mini **88.9%** (16/18) | Bugfixes, refactors, and Qwen4 / Swift-Inkling; explicit `MUST` / `MUST_NOT` / `PRESERVE` diff framing |
| **`F26_TRS_SEMANTIC_ROUTER`** | **+16.7 pp** | **11W / 0L** | **`0.0010`** | Gemma-4 **100%** (18/18), Qwen4 **94.4%** (17/18), Inkling & Swift-Inkling **83.3%** (15/18) | Cross-model reliability (beat Prose on 4/4 MoE models with zero task regressions) |

> **Selection rule of thumb:**
> - **Default / general Rust:** `F28_LANG_NATIVE_SPEC` (zero format-switching tax for Rust types/lifetimes; `#[cfg(test)]` embeds runnable example contracts).
> - **Bugfix / refactor / Qwen4:** `F29_DIFF_PATCH_TRS` (leads with `[STARTER]` and frames rules as `MUST` / `MUST_NOT` / `PRESERVE`).
> - **Model-agnostic TRS / multi-model pipelines:** `F26_TRS_SEMANTIC_ROUTER`.

---

## 1. Canonical Input Schema (Shared by All 3 Formats)

All three formats are **pure ASCII, lossless, and deterministic** functions of the same structured task object:

```json
{
  "lang": "rust",
  "category": "algo | bugfix | refactor | agent",
  "signature": "pub fn rle_encode(data: &[u8]) -> Vec<u8>",
  "fn_name": "rle_encode",
  "starter_code": "",
  "canonical": {
    "goal": "One-sentence operational goal.",
    "inputs": { "arg_name": "type and domain constraints" },
    "outputs": "Return type and normal-form shape.",
    "rules": [
      { "id": "R1", "cond": "precondition / state match", "act": "mandatory action / transition" }
    ],
    "invariants": ["Always-true property"],
    "edge_cases": ["Boundary condition that must resolve exactly"],
    "forbidden": ["External crates (std only)", "unsafe code"],
    "complexity": "O(n) time.",
    "examples": [
      { "in": "rle_encode(&[255u8])", "out": "vec![255u8, 1, 255]" }
    ]
  }
}
```

### Mandatory Authoring Laws (Causally Proven via Controlled A/B, `p = 0.0156`)
When authoring specs by hand (or converting tickets/PRDs into these formats), enforce these two rules — violating either causes deterministic model failures:
1. **Closed-World Forbidden-List Rule:** Because all three formats declare an explicit ban slot (`FORBID:` / `MUST_NOT` / `[FORBID]`), **every** negative constraint or call-budget ban (e.g., *"do not mutate input"*, *"do not call `api.list()` more than once"*) **must** appear in the `forbidden` list — not buried only inside a rule body. Models treat the ban list as exhaustive.
2. **Sequential Rule-Order Literalism:** Models compile `[R1] .. [Rn]` top-to-bottom as literal control flow. Always order **early-return guards and base cases first** (`R1`, `R2`), followed by main loop / state-transition logic (`R3+`), never at the bottom.
3. **Deterministic Construction Only:** Construct these specs programmatically or via a strong model/human author. Do **not** ask a small/distilled target model to self-translate prose into TRS before coding (empirically drops accuracy `-12.5` to `-27.5 pp`).

---

## 2. Format #1: `F28_LANG_NATIVE_SPEC`

Renders the entire contract natively inside Rust comments, `///` rustdoc comments, a `todo!()` stub (for `algo`) or verbatim starter code (for `bugfix`/`refactor`/`agent`), and a `#[cfg(test)] mod spec_examples` block using `assert_eq!`.

### System Prompt (Exact)
```text
The spec is written natively in Rust (edition 2021, std only): its comments and doc comments are the contract. GOAL = purpose, ARG/param = input, RETURNS = return value, RULE Rn: when cond -> act = mandatory, INV = invariant, EDGE = edge case that must hold exactly, FORBID = never do, COST = complexity bound. The example asserts must pass.
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Rust (edition 2021, std only) code with the exact signature. No main fn, no tests.
```

### User Prompt Grammar (Rust)

**Case A — Greenfield (`starter_code` empty):**
```rust
// TARGET: Rust (edition 2021, std only) | KIND: <kind> | <task_line>
// RULE R1: when <cond> -> <act>
// RULE R2: when <cond> -> <act>
// INV: <invariant>
// EDGE: <edge_case>
// FORBID: <forbidden>
// COST: <complexity>
/// GOAL: <goal>
/// ARG <name>: <type_and_desc>
/// RETURNS: <outputs>
<signature> {
    todo!()
}

#[cfg(test)]
mod spec_examples {
    use super::*;
    #[test]
    fn examples() {
        assert_eq!(<ex.in>, <ex.out>);
    }
}
```

**Case B — Existing Starter Code (`bugfix`, `refactor`, or `agent`):**
```rust
// TARGET: Rust (edition 2021, std only) | KIND: <kind> | <task_line> | TARGET SIGNATURE: <signature>
// GOAL: <goal>
// ARG <name>: <type_and_desc>
// RETURNS: <outputs>
// RULE R1: when <cond> -> <act>
// INV: <invariant>
// EDGE: <edge_case>
// FORBID: <forbidden>
// COST: <complexity>
<verbatim starter_code>

#[cfg(test)]
mod spec_examples {
    use super::*;
    #[test]
    fn examples() {
        assert_eq!(<ex.in>, <ex.out>);
    }
}
```

Where `<task_line>` is:
- `algo`: `Write fn from scratch.`
- `bugfix`: `BASE violates the spec: find and fix every defect; keep the signature and all behaviour the spec does not change.`
- `refactor`: `BASE is v1: evolve it into the spec; the spec overrides v1 wherever they differ.`
- `agent`: `BASE defines the API class: keep it unchanged and implement fn on top of it.`

### Complete Rendered Example (`F28` — `bugfix`)
```rust
// TARGET: Rust (edition 2021, std only) | KIND: bugfix | BASE violates the spec: find and fix every defect; keep the signature and all behaviour the spec does not change. | TARGET SIGNATURE: pub fn moving_max(v: &[i64], k: usize) -> Vec<i64>
// GOAL: Return the maximum of every window of k consecutive elements.
// ARG v: slice of i64.
// ARG k: window length.
// RETURNS: A Vec of the window maxima, in window order.
// RULE R1: when k == 0 or k > v.len() -> return an empty Vec
// RULE R2: when otherwise -> there are v.len() - k + 1 windows, the window starting at index i covering v[i..i + k], and entry i of the result is that window's maximum
// RULE R3: when computing the maxima -> use a monotonic deque of indices so each element is pushed and popped at most once; an index must leave the front as soon as it falls out of the current window
// INV: The result length is v.len() - k + 1 whenever 1 <= k <= v.len().
// INV: The function never panics.
// EDGE: Empty v returns an empty Vec.
// EDGE: Equal values and negative values are handled like any others.
// FORBID: External crates (std only)
// FORBID: unsafe code
// COST: O(v.len()) time.
use std::collections::VecDeque;

fn window_count(n: usize, k: usize) -> usize {
    n - k
}

pub fn moving_max(v: &[i64], k: usize) -> Vec<i64> {
    let mut out = Vec::with_capacity(window_count(v.len(), k));
    let mut dq: VecDeque<usize> = VecDeque::new();
    for i in 0..v.len() {
        while let Some(&back) = dq.back() {
            if v[back] <= v[i] { dq.pop_back(); } else { break; }
        }
        dq.push_back(i);
        if let Some(&front) = dq.front() {
            if front + k < i { dq.pop_front(); }
        }
        if i >= k {
            out.push(v[*dq.front().unwrap()]);
        }
    }
    out
}

#[cfg(test)]
mod spec_examples {
    use super::*;
    #[test]
    fn examples() {
        assert_eq!(moving_max(&[1, 3, 2, 5, 4], 2), vec![3i64, 3, 5, 5]);
        assert_eq!(moving_max(&[5, 4, 3, 2, 1], 2), vec![5i64, 4, 3, 2]);
    }
}
```

---

## 3. Format #2: `F29_DIFF_PATCH_TRS`

Separates **mutation tasks** (`bugfix` / `refactor`) from **synthesis tasks** (`algo` / `agent`). For `bugfix` and `refactor`, it places `/// [STARTER]` first and reframes rules into `[DEFECT_CONSTRAINTS]` (`MUST`, `MUST_NOT`, and an explicit `PRESERVE` rule), preventing destructive rewrites and cutting completion tokens.

### System Prompt (Exact)
```text
/// PROTOCOL:DIFF_PATCH_TRS /// target=Rust (edition 2021, std only)
bugfix/refactor: [STARTER] code to patch | [CONTRACT] signature, goal, inputs, return | [DEFECT_CONSTRAINTS] MUST = change STARTER until it holds, MUST_NOT = forbidden, PRESERVE = keep as is | [INVARIANTS] always true | [VERIFY] EDGE must hold, COST bound, call => expected.
algo/agent: [CONTRACT] | [API] given code, keep unchanged | [TRANSITIONS] cond ~> act, mandatory | [INVARIANTS] | [VERIFY] (same meaning; MUST_NOT lines are in [VERIFY]).
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Rust (edition 2021, std only) code with the exact signature. No main fn, no tests.
```

### User Prompt Grammar

**Case A — `bugfix` or `refactor`:**
```text
/// [STARTER]
<verbatim starter_code>
///
[CONTRACT]
SIG <kind> : <signature>
GOAL <goal>
IN <arg> : <type_and_desc>
RETURN <outputs>
///
[DEFECT_CONSTRAINTS]
MUST [R1] when <cond> : <act>
MUST_NOT <forbidden>
PRESERVE <preserve_line>
///
[INVARIANTS]
INV <invariant>
///
[VERIFY]
EDGE <edge_case>
COST <complexity>
<ex.in> => <ex.out>
/// [EMIT] <fn_name>
```
Where `<preserve_line>` is:
- `bugfix`: `the signature and every STARTER behaviour not contradicted by a MUST line`
- `refactor`: `v1 behaviour only where no MUST line overrides it; the signature is the one in [CONTRACT]`

**Case B — `algo` or `agent`:**
```text
///
[CONTRACT]
SIG <kind> : <signature>
GOAL <goal>
IN <arg> : <type_and_desc>
RETURN <outputs>
/// [API]              # <-- omit section if no starter_code
<verbatim starter_code>
///
[TRANSITIONS]
[R1] <cond> ~> <act>
///
[INVARIANTS]
INV <invariant>
///
[VERIFY]
EDGE <edge_case>
COST <complexity>
<ex.in> => <ex.out>
MUST_NOT <forbidden>
/// [EMIT] <fn_name>
```

### Complete Rendered Example (`F29` — `algo`)
```text
///
[CONTRACT]
SIG algo : pub fn rle_encode(data: &[u8]) -> Vec<u8>
GOAL Encode bytes with a run-length scheme that uses 0xFF as an escape marker.
IN data : byte slice, possibly empty.
RETURN The encoded bytes as a Vec<u8>.
///
[TRANSITIONS]
[R1] splitting the input ~> scan data left to right into maximal runs of equal bytes; a run of byte b with length n is encoded on its own, and runs never merge across different bytes
[R2] encoding a run ~> split it into chunks from the left, each of length k = min(remaining, 255), and encode the chunks in order
[R3] a chunk has k >= 4, or its byte b is 0xFF ~> emit the three bytes [0xFF, k as u8, b]
[R4] a chunk has k <= 3 and b is not 0xFF ~> emit b literally k times
///
[INVARIANTS]
INV The output never contains a literal 0xFF except as an escape marker or as the byte inside an escape triple.
INV A chunk length is never 0.
///
[VERIFY]
EDGE Empty input gives an empty Vec.
EDGE A single 0xFF byte becomes [0xFF, 1, 0xFF].
COST O(len(data)) time.
rle_encode(b"aabbbbc") => vec![97u8, 97, 255, 4, 98, 99]
rle_encode(&[255u8]) => vec![255u8, 1, 255]
MUST_NOT External crates (std only)
MUST_NOT unsafe code
/// [EMIT] rle_encode
```

---

## 4. Format #3: `F26_TRS_SEMANTIC_ROUTER`

A uniform Term-Rewriting System (TRS) layout split by `///` router dividers with semantic bracketed tags (`[SIG]`, `[GOAL]`, `[IN]`, `[NF]`, `[Rn]`, `[INV]`, `[CRIT]`, `[FORBID]`, `[STEPS]`, `[REDUCE_EX]`, `/// [BASE]`, `/// [REDUCE]`). Achieved **11W/0L (`p = 0.0010`)** across all 4 MoE models on Rust.

### System Prompt (Exact, Rust-Adapted)
```text
/// PROTOCOL:TRS_CODE_ROUTER_V3 ///
DECODE pure-ASCII operational transitions -> Rust (edition 2021, std only).
[SIG] kind : def | [GOAL] target | [IN] arg : type | [NF] return_shape | [R#] cond ~> act (mandatory ordered transition) | [INV] invariant | [CRIT] critical_edge | [FORBID] forbidden | [STEPS] complexity | [REDUCE_EX] call ~>* expected | [BASE] starter.
KIND algo:write fn. bugfix:repair base to meet spec. refactor:evolve base(v1); spec overrides v1. agent:write fn using the API class in base; class is predefined, never alter it.
Implement exact reduction to [NF]. Emit ONLY complete runnable Rust (edition 2021, std only) code with the exact signature.
```

### User Prompt Grammar (All Task Kinds)
```text
///
[SIG] <kind> : <signature>
[GOAL] <goal>
[IN] <arg> : <type_and_desc>
[NF] <outputs>
///
[R1] <cond> ~> <act>
[R2] <cond> ~> <act>
///
[INV] <invariant>
[CRIT] <edge_case>
[FORBID] <forbidden>
[STEPS] <complexity>
[REDUCE_EX] <ex.in> ~>* <ex.out>
/// [BASE]             # <-- omit section if no starter_code
<verbatim starter_code>
/// [REDUCE] <fn_name>
```

### Complete Rendered Example (`F26` — `algo`)
```text
///
[SIG] algo : pub fn rle_encode(data: &[u8]) -> Vec<u8>
[GOAL] Encode bytes with a run-length scheme that uses 0xFF as an escape marker.
[IN] data : byte slice, possibly empty.
[NF] The encoded bytes as a Vec<u8>.
///
[R1] splitting the input ~> scan data left to right into maximal runs of equal bytes; a run of byte b with length n is encoded on its own, and runs never merge across different bytes
[R2] encoding a run ~> split it into chunks from the left, each of length k = min(remaining, 255), and encode the chunks in order
[R3] a chunk has k >= 4, or its byte b is 0xFF ~> emit the three bytes [0xFF, k as u8, b]
[R4] a chunk has k <= 3 and b is not 0xFF ~> emit b literally k times
///
[INV] The output never contains a literal 0xFF except as an escape marker or as the byte inside an escape triple.
[INV] A chunk length is never 0.
[CRIT] Empty input gives an empty Vec.
[CRIT] A single 0xFF byte becomes [0xFF, 1, 0xFF].
[FORBID] External crates (std only)
[FORBID] unsafe code
[STEPS] O(len(data)) time.
[REDUCE_EX] rle_encode(b"aabbbbc") ~>* vec![97u8, 97, 255, 4, 98, 99]
[REDUCE_EX] rle_encode(&[255u8]) ~>* vec![255u8, 1, 255]
/// [REDUCE] rle_encode
```

---

## 5. Standalone Zero-Dependency Python Reference Renderer

Drop this script into any project to deterministically render Rust prompts in `F28`, `F29`, or `F26`:

```python
from __future__ import annotations
import re
from typing import List, Tuple

RUST_NAME = "Rust (edition 2021, std only)"
RUST_EMIT = f"Emit ONLY complete runnable {RUST_NAME} code with the exact signature. No main fn, no tests."
KINDS_LONG = (
    "KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | "
    "refactor: evolve BASE (v1) into the spec; spec overrides v1 | "
    "agent: write fn using the API class in BASE; that class is predefined, never alter it."
)
KINDS_COMPACT = (
    "KIND algo:write fn. bugfix:repair base to meet spec. refactor:evolve base(v1); "
    "spec overrides v1. agent:write fn using the API class in base; class is predefined, never alter it."
)

def _parts(task: dict):
    c = task["canonical"]
    sig = task["signature"].strip()
    fn = task.get("fn_name") or re.split(r"[\s(<]", sig.split("fn ", 1)[-1])[0]
    kind = task["category"]
    src = (task.get("starter_code") or "").rstrip("\n")
    return c, sig, fn, kind, src

def _task_line(kind: str) -> str:
    return {
        "bugfix": "BASE violates the spec: find and fix every defect; keep the signature and all behaviour the spec does not change.",
        "refactor": "BASE is v1: evolve it into the spec; the spec overrides v1 wherever they differ.",
        "agent": "BASE defines the API class: keep it unchanged and implement fn on top of it.",
    }.get(kind, "Write fn from scratch.")

def _comment(prefix: str, tag: str, text: str) -> List[str]:
    lines = str(text).split("\n")
    return [f"{prefix}{tag}{lines[0]}"] + [f"{prefix}  {ln}" for ln in lines[1:]]

def render_f28_rust(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src = _parts(task)
    sys_prompt = (
        f"The spec is written natively in {RUST_NAME}: its comments and doc comments are the contract. "
        "GOAL = purpose, ARG/param = input, RETURNS = return value, RULE Rn: when cond -> act = mandatory, "
        "INV = invariant, EDGE = edge case that must hold exactly, FORBID = never do, COST = complexity bound. "
        "The example asserts must pass.\n"
        f"{KINDS_LONG}\n{RUST_EMIT}"
    )
    head = f"TARGET: {RUST_NAME} | KIND: {kind} | {_task_line(kind)}"
    if src:
        head += f" | TARGET SIGNATURE: {sig}"
    doc = [("GOAL: ", c["goal"])] + [(f"ARG {k}: ", v) for k, v in c["inputs"].items()] + [("RETURNS: ", c["outputs"])]
    items = [(f"RULE {r['id']}: when ", f"{r['cond']} -> {r['act']}") for r in c["rules"]]
    items += [("INV: ", x) for x in c["invariants"]]
    items += [("EDGE: ", x) for x in c["edge_cases"]]
    items += [("FORBID: ", x) for x in c["forbidden"]]
    items.append(("COST: ", c["complexity"]))
    out = [f"// {head}"]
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
    return sys_prompt, "\n".join(out)

def render_f29_rust(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src = _parts(task)
    sys_prompt = (
        f"/// PROTOCOL:DIFF_PATCH_TRS /// target={RUST_NAME}\n"
        "bugfix/refactor: [STARTER] code to patch | [CONTRACT] signature, goal, inputs, return | "
        "[DEFECT_CONSTRAINTS] MUST = change STARTER until it holds, MUST_NOT = forbidden, PRESERVE = keep as is | "
        "[INVARIANTS] always true | [VERIFY] EDGE must hold, COST bound, call => expected.\n"
        "algo/agent: [CONTRACT] | [API] given code, keep unchanged | [TRANSITIONS] cond ~> act, mandatory | "
        "[INVARIANTS] | [VERIFY] (same meaning; MUST_NOT lines are in [VERIFY]).\n"
        f"{KINDS_LONG}\n{RUST_EMIT}"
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
        preserve = (
            "PRESERVE the signature and every STARTER behaviour not contradicted by a MUST line"
            if kind == "bugfix"
            else "PRESERVE v1 behaviour only where no MUST line overrides it; the signature is the one in [CONTRACT]"
        )
        out += [preserve, "///"] + inv + ["///"] + verify
    else:
        out += ["///"] + contract
        if src:
            out += ["/// [API]", src]
        out += ["///", "[TRANSITIONS]"] + [f"[{r['id']}] {r['cond']} ~> {r['act']}" for r in c["rules"]]
        out += ["///"] + inv + ["///"] + verify + [f"MUST_NOT {x}" for x in c["forbidden"]]
    out.append(f"/// [EMIT] {fn}")
    return sys_prompt, "\n".join(out)

def render_f26_rust(task: dict) -> Tuple[str, str]:
    c, sig, fn, kind, src = _parts(task)
    sys_prompt = (
        "/// PROTOCOL:TRS_CODE_ROUTER_V3 ///\n"
        f"DECODE pure-ASCII operational transitions -> {RUST_NAME}.\n"
        "[SIG] kind : def | [GOAL] target | [IN] arg : type | [NF] return_shape | "
        "[R#] cond ~> act (mandatory ordered transition) | [INV] invariant | [CRIT] critical_edge | "
        "[FORBID] forbidden | [STEPS] complexity | [REDUCE_EX] call ~>* expected | [BASE] starter.\n"
        f"{KINDS_COMPACT}\n"
        f"Implement exact reduction to [NF]. Emit ONLY complete runnable {RUST_NAME} code with the exact signature."
    )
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
        out += ["/// [BASE]", src]
    out.append(f"/// [REDUCE] {fn}")
    return sys_prompt, "\n".join(out)
```

---

## 6. Inference / Prefill Note

In our evaluation harness, assistant generation is prefilled directly into a Rust code block (` ```rust\n `) with stop sequence `"\n```"` (plus model EOS), so the model emits raw compilable Rust code with zero prose wrapper. If using a standard chat API without assistant prefill, keep the system prompt's `Emit ONLY complete runnable Rust ...` line and extract the largest ```` ```rust ```` block from the reply.
