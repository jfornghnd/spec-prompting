# README-FOR-AGENTS.md — Complete Sub-Agent Prompt Spec Engineering Manual

> **Audience:** Orchestrator agents, coding agents, and automated delegation pipelines.
> **Evidence Base:** `74,464` retained V1 real-compiler/runtime runs (`53,374` in the `37 × 13` matrix) + V2 controlled suites · `37` model tiers (**4 frontier labs** + **17 local models `4B–35B`**) · `13` languages/frameworks · `39` prompt specs · automated zero-LLM-judge code quality audits.

---

## 0. 30-Second Agent Cheat Sheet (Validated vs. Exploratory)

1. **VALIDATED — Poly8 Frontier Reasoning Efficiency (`Neon`, `Helium`, `GPT-6.2/6.1`, `Grok-4.7/4.6`, `Claude Opus/Sonnet 5.6`, `Opus 5.5`):** Emit **`F26_TRS_SEMANTIC_ROUTER`** (or `F28`/`F14`) with its exact system legend (Section 3). Cuts within-effort thinking tokens **`-7.7%` to `-68.1%`** (`15/19` reasoning tiers significant, `14` Holm; `55/95` measurable pairs down, `52` BH / `27` Holm vs `3` up) and output tokens **`-4.7%` to `-22.5%`** (`17/20`, `15` Holm) with a pooled pass-rate difference of `-0.38 pp` (`95% CI [-1.25, +0.44]`, `p=0.42`).
   - **Caveats:** Total `in+out` tokens *rose* on `11/20` tiers (all 8 Claude tiers `+5.7%` to `+12.5%`); `Claude-Sonnet-5.5-Low` billed USD rose `+6.6%` (`p<0.001`); **NEVER emit `F36` on `Claude-Sonnet-5.6` (`+15–17%` thinking)**; keep prose on `Tauri v2` if optimizing thinking tokens.
   - **Grok delegation.** Start with 4.7 Low + F34 for self-contained code. If absolute token count takes priority and lower pass rates are acceptable, 4.6 Low + prose used the fewest estimated tokens on Poly8. [Routing and CLI](#grok-delegation)
   - **Grok 4.7 Medium on Python command tasks.** Prefer `F34_PROLOG_HORN_CLAUSES` with its native legend when minimizing reasoning. It used 12.7% less reasoning than prose and 6.7% less than F26 in the [first study](grok_complexity/RESULTS.md). Both differences survived Holm correction. Average reported cost fell about 2.9% versus English. The [matched study](grok_complexity/matched/RESULTS.md) found no reliable dependency effect. Avoid switching at a fixed command count.
   - **Other complex Python tasks.** Preserve full English when supplied. On 17 matched [V2 pilot tasks](grok_pilot/RESULTS.md), F26 used 2.1% more reasoning than continuous English (p = 0.786). That panel did not evaluate F34.
2. **VALIDATED — Messy GitHub Issue / Short Chat → Local Sub-Agent (`4B–27B`, V2 Track 2):** Have a zero-leak frontier lead write a behavioral contract (`D1` Markdown or `D2` Contract or `D3` ASCII Spec) before invoking the local sub-agent. Lifts pass rate by **`+18.1` to `+23.6 pp`** (`T=0.0`: `55.6% → 75.0–79.2%`, `p <= 0.0042`; `T=1.0`: `70.8% → 88.9–91.7%`, `p <= 0.025`). **Use `D1` Markdown as the clean default** — `D3` ASCII spec did not beat `D1` (`+4.2 pp p=0.50` at `T=0.0`; `-2.8 pp p=0.75` at `T=1.0`). Do NOT delegate simple tasks if the lead itself is solving them directly (`Sol-Med` solved `12/12` directly in `~17.3k` tokens vs `~17.4–17.5k` lead tokens just to write a handoff).
3. **VALIDATED — Hard Keep-Prose Boundaries:**
   - **Local zero-think `Three.js` / 3D spatial geometry:** `-12.0 pp` mean drop (`-10.8` to `-14.1 pp`) under symbolic compression.
   - **Local complex multi-part Python (`V2 Track 1`):** Prose beat `F26` (`-10.2` to `-16.7 pp`, `p<=0.009`) and `F36` (`-13.9` to `-26.9 pp`, `p<=0.012`) on BOTH local 6-model cohorts.
   - **Local `Poly8` when you already have a complete acceptance-spec prose prompt:** Pooled local Prose (`34.1%`) slightly edges structured (`31.4–32.6%`; `F26` `-2.7 pp, p=0.018`).
   - **Zero-think Hybrid Mamba-2 SSM (`Nemotron-Cascade-3`):** Keep prose on long multi-constraint specs unless `<think>` is enabled.
4. **EXPLORATORY — Worth Trying (Not Multiplicity-Validated Across Suites):**
   - **`F29_DIFF_PATCH_TRS` on bugfix/refactor tasks with starter code:** Minimized diff churn (`-14.7%` on `Neon-Med` Rust; 100% 0-warn `rustc`); avoid `F29` on pure-dense `Qwen2.5-Coder-14B` Rust (`-33.3 pp`).
   - **Clean `M_PLUS` Markdown for small `4B–8B` single-function specs:** In clean matched-system-prompt `CL-53`, clarification (`M_PLUS`) lifted `4B–8B` `42.1% → 50.3%` and all-9 models `61.4% → 67.3%`; no formal notation (`F26`/`F28`/`F36`) beat `M_PLUS`.

---

## 1. Routing Policy (`validated_rules` vs. `exploratory_heuristics`)

```yaml
validated_routing_policy:
  # === FRONTIER CLOUD REASONING SUB-AGENTS (ALL 4 LABS — WITHIN-EFFORT THINKING/OUTPUT CUTS) ===
  google_deepmind:
    neon_med_and_low:
      efficiency:         F26_TRS_SEMANTIC_ROUTER  # -7.7% think (p<=0.021), -4.7..-7.2% out, -11.0% lat (Low, p=0.001)
      max_ceiling:        F0_EN_PROSE              # 99-100% Poly8 ceiling (+1..2pp over structured)
    helium_med_and_low:
      default:            F26_TRS_SEMANTIC_ROUTER  # or F28 (-12.1..-13.6% think, p<=0.0014; -7.9..-9.7% out; Helium-Low in+out -11.8% p=0.015)

  openai_codex:
    gpt62_sol_med:
      default:            F26_TRS_SEMANTIC_ROUTER  # -35.6% think (p<0.001), -14.7% out, -13.1% lat (p<0.001) at 95.8% tie
    gpt62_sol_low:
      default:            F0_EN_PROSE              # 0 thinking tokens at Low on Poly8; F26 adds +1.5% total tokens with no think cut
    gpt61_terra_med_and_low:
      default:            F14_TRS_REWRITE          # or F26/F34 (-33.5..-68.1% think, p<0.001; -8.6..-9.1% out; note Terra-Med F26 acc 89.6% vs 92.7%)

  xai_grok:
    grok_47_med_and_low:  # Poly8 defaults
      default:            F34_PROLOG_HORN_CLAUSES  # Lowest estimated 4.7 Poly8 total at Low
      accuracy_med:       F26_TRS_SEMANTIC_ROUTER  # Highest observed 4.7 Poly8 pass rate
      python_command_tasks_med: F34_PROLOG_HORN_CLAUSES  # Reasoning efficiency on 4, 8 and 12 commands
      complex_python_med: "For other tasks, keep full English when supplied. V2 tested F26 against prose."
      lowest_think:       F34_PROLOG_HORN_CLAUSES  # -29.1% (Med) / -32.6% (Low) think tokens
    grok_46_med:
      default:            F26_TRS_SEMANTIC_ROUTER  # 4/5 sig down! -28.7% think (p<0.001), -22.0% out, -8.0% USD (p=0.001)
    grok_46_low:
      default:            F0_EN_PROSE              # Lowest estimated total on Poly8

  anthropic_claude:
    opus_56_med_and_low:
      default:            F26_TRS_SEMANTIC_ROUTER  # 4/5 sig down! -19.9..-23.5% think (p<0.001), -7.7..-8.9% out, -8.4..-9.7% lat (Med 95.8% tie; Low 94.8% vs 95.8%)
      billing_note:       "Total in+out tokens rise +5.7..+6.1% (p<0.001) because F26 input is +19.4% longer; net USD delta is -2.9..-3.8% (n.s.)."
    sonnet_56_med_and_low:
      default:            F26_TRS_SEMANTIC_ROUTER  # -13.2..-16.0% think (p<=0.0044), -7.4..-8.2% out, -6.4..-7.2% lat (note Med acc 93.8% vs 97.9%)
      forbid:             F36_MATHEMATICAL_PIECEWISE # INCREASES Sonnet-5.6 thinking +14.9% (Med) / +16.6% (Low)!
    opus_55_med_and_low:
      default:            F26_TRS_SEMANTIC_ROUTER  # Low: -31.5% think (p=0.0025), -6.5% out; Med: -6.0% out (p=0.016), -5.6% USD (p=0.023)
    sonnet_55_med_and_low:
      default:            F0_EN_PROSE              # No significant think cut (+3.1..+3.7% n.s.); Sonnet-5.5-Low F26 billed USD +6.6% (p<0.001)!

  # === REALISTIC DELEGATION FROM MESSY ISSUES / SHORT CHATS (V2 TRACK 2) ===
  messy_issue_to_local_subagent:
    default:              D1_LEAD_MARKDOWN         # +19.4pp (T=0.0, p=0.0042) / +20.8pp (T=1.0, p=0.0073); matches or beats D3 ASCII spec!
    lead_choice:          "Use a zero-leak lead (e.g. GPT-6.2-Sol-Med: 0/36 code leaks) with explicit anti-paste directive."
    economics_guard:      "Skip delegation if the frontier lead can solve the single file directly (~17.3k direct vs ~17.4-17.5k handoff + worker)."

  hard_keep_prose_boundaries:
    - "Local zero-think Three.js / 3D spatial geometry (-12.0pp mean drop under symbolic compression)"
    - "Local complex multi-part Python (V2 Track 1: Prose beat F26/F36 by 10-27pp on both local cohorts)"
    - "Local Poly8 when you ALREADY have a complete acceptance-spec prose prompt (pooled Prose 34.1% vs 31.4-32.6%)"
    - "Zero-think Hybrid Mamba-2 SSM (Nemotron-Cascade-3-30B) on long multi-constraint specs"
    - "Dense Tauri v2 IPC specs on frontier models if optimizing thinking tokens (structured specs increase Tauri think tokens)"

exploratory_heuristics:
  grok_one_turn:
    model: grok-4.7
    reasoning_effort: low
    format: F34_PROLOG_HORN_CLAUSES
    output: code_only
    on_failed_verification: "Consider Medium after inspecting the failure and retry cost."
  bugfix_with_starter_code:
    worth_trying:         F29_DIFF_PATCH_TRS       # Lower diff churn on Core4/Rust (Neon-Med -14.7% churn, 100% 0-warn); avoid on Qwen2.5-Coder-14B Rust (-33.3pp)
  small_4b_to_8b_single_function:
    worth_trying:         M_PLUS_MARKDOWN          # Matched-sys CL-53: M_PLUS (50.3% 4B-8B, 67.3% all-9) matched all formal notations (F26/F28/F36)
  local_30b_muse_glimmer:
    official_sampling:    "Run with --reasoning-effort low, T=1.0, top_p=0.95, top_k=64 (95.8% PY20, 89.0% CL-53)"
    worth_trying:         F28_LANG_NATIVE_SPEC     # Highest observed local Poly8 (81.2% vs 77.8% Prose, p=0.27); F26 cuts reasoning chars -26..-30% on Py20
```

---

### Grok delegation

For one-turn implementations with all requirements supplied, use the following as a starting policy. [Poly8 token and pass-rate comparisons](README.md#choosing-a-grok-configuration) support the Low recommendation. The 1,728 Python command calls used Medium only.

| Priority or task | Model and effort | Format |
|---|---|---|
| Minimum total tokens, lower pass rate acceptable | 4.6 Low | Prose |
| General delegation, deterministic rules, data transformations | 4.7 Low | F34 |
| More reasoning for a difficult algorithm | 4.7 Medium | F34 |
| Highest observed Grok pass rate on Poly8 | 4.7 Medium | F26 |
| Dense Tauri integration or complete multi-part Python prompt | 4.7 Medium | Prose |

Verify the generated code. If a Low answer fails, inspect the failure before spending tokens on Medium. This escalation policy and the shortened CLI instruction below have not been tested end to end. Account for retries and any lead-agent prompt preparation separately.

#### Single-turn Grok CLI example

Save the F34 decoding legend and task body together as `task.f34`. The [repository renderer](formats/f31_f36_experimental.py) returns them in that order. Use the correct target language.

```bash
grok -m grok-4.7 --reasoning-effort low \
  --system-prompt "Implement the supplied specification. Return only complete runnable code." \
  --no-memory --no-subagents --disable-web-search \
  --max-turns 1 --tools "" --verbatim \
  --output-format json --prompt-file task.f34
```

The JSON envelope carries the code and usage. For interactive repository work, allow the tools and turns needed to read files, edit and test. In Grok CLI 1.0.116, use the reported total including cache reads. Thinking is included in output. The [context pilot](grok_pilot/RESULTS.md) still averaged 22,609 input tokens with the system override.

---

## 2. Practical Spec-Authoring Guidelines & Anti-Solution-Paste Lead Protocol

Based on our cross-format failures and targeted single-model (`Inkling-2-Mini`) checks:

1. **Keep Spec Syntax 100% Pure ASCII:** Avoid Unicode math/logic glyphs (`∀`, `∃`, `⇒`, `¬`, `≤`, `≠`). Use `ALL`, `EXISTS`, `~>`, `NOT`, `<=`, `!=`. In V1 `PY20`, Unicode `F8` fragmented BPE tokenizers (`1.72 ch/tok`) and dropped to **`~50%`**.
2. **Never Lossily Paraphrase With a Small Model:** Asking a small model to rewrite prose into a spec (`D5`) dropped **`-12.5` to `-27.5 pp`** by omitting edge cases. Construct specs deterministically from schemas/AST/tests or via a frontier lead agent.
3. **Mirror Implied Bans Into `[FORBID]` — Without Doubled Negatives:** When a spec includes `[FORBID]`, `_|_`, or `MUST_NOT`, models can treat that slot as exhaustive (in a targeted 2-task `Inkling-2-Mini` check on `PY_13`, mirroring an implied ban into `[FORBID]` raised pass rate from `0/5 → 5/5`). Always strip leading negation words (`do not`, `never`, `avoid`, `must not`) from the clause text so you never emit doubled negatives like `MUST_NOT do not allow ...`.
4. **Hoist Base-Case Guards to `R1`:** Models frequently compile numbered rules `R1..Rn` top-to-bottom as literal control flow (in a targeted `Inkling-2-Mini` check on `PY_11`, hoisting the base guard to `R1` raised pass rate from `3/5 → 5/5`). Always place empty-input, null, NaN, and boundary guards first.
5. **Do Not Ban Inline Comments:** Directives like `"no comments"` degraded reasoning and code quality without improving pass rates.

### Anti-Solution-Paste Lead Handoff Protocol (Observed in V2 Track 2)
When a frontier lead compiles a messy issue/chat into a spec for a weaker sub-agent, some leads spontaneously paste working code (`Neon-Low` leaked solutions in `13/36` handoffs, `8/12` on `D2`), breaking delegation isolation and wasting lead tokens. `GPT-6.2-Sol-Medium` leaked **`0/36`** when given this directive:
```text
Emit ONLY a behavioral specification (signatures, types, ordered rules, invariants, edge cases,
forbidden behaviors, and 1-3 I/O examples). NEVER write implementation bodies, pseudocode loops,
or diff patches that solve the task — the sub-agent must write the implementation.
```

---

## 3. Verbatim Wire Templates & System Legends (Auto-Generated From `formats/renderers.py`)

*Every template and system legend below is auto-generated directly from `formats/renderers.py` (`FORMAT_REGISTRY`) on an identical sample task so wire syntax never drifts from the evaluated code. For non-Python languages, replace `Python3` in the system legend with the target language/edition (see `adapt_sys_for_lang` in `runner/poly8_eval_runner.py`).*

### `F26_TRS_SEMANTIC_ROUTER` — Cross-Lab Frontier Within-Effort Thinking/Output Workhorse

**System prompt legend (exact):**
```text
/// PROTOCOL:TRS_CODE_ROUTER_V3 ///
DECODE pure-ASCII operational transitions -> Python3.
[SIG] kind : def | [GOAL] target | [IN] arg : type | [NF] return_shape | [R#] cond ~> act (mandatory ordered transition) | [INV] invariant | [CRIT] critical_edge | [FORBID] forbidden | [STEPS] complexity | [REDUCE_EX] call ~>* expected | [BASE] starter.
KIND algo:write fn. bugfix:repair base to meet spec. refactor:evolve base(v1); spec overrides v1. agent:write fn using the API class in base; class is predefined, never alter it.
Implement exact reduction to [NF]. Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
///
[SIG] algo : def normalize_discount(raw_pct: float, vip: bool = False) -> float:
[GOAL] Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.
[IN] raw_pct : float raw percentage in [0, 100]
[IN] vip : bool whether customer is VIP
[NF] float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals
///
[R1] math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0 ~> return 0.0
[R2] vip is True ~> return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)
[R3] otherwise ~> return round(min(raw_pct / 100.0, 0.50), 4)
///
[INV] Always returns a finite float in [0.0, 0.50]
[CRIT] raw_pct = 50.0, vip = True -> 0.5
[CRIT] raw_pct = -5.0, vip = True -> 0.0
[FORBID] Raise on negative or NaN inputs
[FORBID] Return values > 0.50
[STEPS] O(1)
[REDUCE_EX] normalize_discount(10.0, True) ~>* 0.15
/// [REDUCE] normalize_discount
```

### `F28_LANG_NATIVE_SPEC` — Language-Native Docstring Spec (Polyglot + V2 Track 1 Pilot Tie #1)

**System prompt legend (exact):**
```text
The spec is written natively in Python3: its comments and doc comments are the contract. GOAL = purpose, ARG/param = input, RETURNS = return value, RULE Rn: when cond -> act = mandatory, INV = invariant, EDGE = edge case that must hold exactly, FORBID = never do, COST = complexity bound. The example asserts must pass.
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
# TARGET: Python3 | KIND: algo | Write fn from scratch.
# RULE R1: when math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0 -> return 0.0
# RULE R2: when vip is True -> return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)
# RULE R3: when otherwise -> return round(min(raw_pct / 100.0, 0.50), 4)
# INV: Always returns a finite float in [0.0, 0.50]
# EDGE: raw_pct = 50.0, vip = True -> 0.5
# EDGE: raw_pct = -5.0, vip = True -> 0.0
# FORBID: Raise on negative or NaN inputs
# FORBID: Return values > 0.50
# COST: O(1)
def normalize_discount(raw_pct: float, vip: bool = False) -> float:
    r"""GOAL: Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.

    Args:
        raw_pct: float raw percentage in [0, 100]
        vip: bool whether customer is VIP

    Returns:
        float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals
    """
    ...

# EXAMPLES (must pass):
assert (normalize_discount(10.0, True)) == (0.15)
```

### `F14_TRS_REWRITE` — Compact Term-Rewriting Spec (SQL, Inkling-2-Mini, Optical Vision, TDD)

**System prompt legend (exact):**
```text
DECODE term-rewriting spec -> Python3. One item per line.
SIG Def. TERM arg : type. GOAL. NF = shape of the normal form (return value). [Rn] LHS ~> RHS: when state matches LHS, step to RHS (mandatory). NF! = invariant of every reachable state. CRIT = critical pair/edge, must resolve as stated. _|_ = forbidden step. STEPS = cost bound. call ~>* value = full reduction. BASE = code.
KIND algo:write fn. bugfix:repair base to meet spec. refactor:evolve base(v1); spec overrides v1. agent:write fn using the API class in base; class is predefined, never alter it.
Implement the reduction to normal form. Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
SIG algo def normalize_discount(raw_pct: float, vip: bool = False) -> float:
GOAL Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.
TERM raw_pct : float raw percentage in [0, 100]
TERM vip : bool whether customer is VIP
NF float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals
[R1] math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0 ~> return 0.0
[R2] vip is True ~> return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)
[R3] otherwise ~> return round(min(raw_pct / 100.0, 0.50), 4)
NF! Always returns a finite float in [0.0, 0.50]
CRIT raw_pct = 50.0, vip = True -> 0.5
CRIT raw_pct = -5.0, vip = True -> 0.0
_|_ Raise on negative or NaN inputs
_|_ Return values > 0.50
STEPS O(1)
normalize_discount(10.0, True) ~>* 0.15
REDUCE normalize_discount
```

### `F29_DIFF_PATCH_TRS` — Defect-Constraint Patch Spec — Algorithm/Greenfield Mode

**System prompt legend (exact):**
```text
/// PROTOCOL:DIFF_PATCH_TRS /// target=Python3
bugfix/refactor: [STARTER] code to patch | [CONTRACT] signature, goal, inputs, return | [DEFECT_CONSTRAINTS] MUST = change STARTER until it holds, MUST_NOT = forbidden, PRESERVE = keep as is | [INVARIANTS] always true | [VERIFY] EDGE must hold, COST bound, call => expected.
algo/agent: [CONTRACT] | [API] given code, keep unchanged | [TRANSITIONS] cond ~> act, mandatory | [INVARIANTS] | [VERIFY] (same meaning; MUST_NOT lines are in [VERIFY]).
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
///
[CONTRACT]
SIG algo : def normalize_discount(raw_pct: float, vip: bool = False) -> float:
GOAL Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.
IN raw_pct : float raw percentage in [0, 100]
IN vip : bool whether customer is VIP
RETURN float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals
///
[TRANSITIONS]
[R1] math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0 ~> return 0.0
[R2] vip is True ~> return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)
[R3] otherwise ~> return round(min(raw_pct / 100.0, 0.50), 4)
///
[INVARIANTS]
INV Always returns a finite float in [0.0, 0.50]
///
[VERIFY]
EDGE raw_pct = 50.0, vip = True -> 0.5
EDGE raw_pct = -5.0, vip = True -> 0.0
COST O(1)
normalize_discount(10.0, True) => 0.15
MUST_NOT Raise on negative or NaN inputs
MUST_NOT Return values > 0.50
/// [EMIT] normalize_discount
```

### `F29_DIFF_PATCH_TRS` — Defect-Constraint Patch Spec — Bugfix/Refactor Mode (Minimal Diff Churn)

**System prompt legend (exact):**
```text
/// PROTOCOL:DIFF_PATCH_TRS /// target=Python3
bugfix/refactor: [STARTER] code to patch | [CONTRACT] signature, goal, inputs, return | [DEFECT_CONSTRAINTS] MUST = change STARTER until it holds, MUST_NOT = forbidden, PRESERVE = keep as is | [INVARIANTS] always true | [VERIFY] EDGE must hold, COST bound, call => expected.
algo/agent: [CONTRACT] | [API] given code, keep unchanged | [TRANSITIONS] cond ~> act, mandatory | [INVARIANTS] | [VERIFY] (same meaning; MUST_NOT lines are in [VERIFY]).
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
/// [STARTER]
def normalize_discount(raw_pct: float, vip: bool = False) -> float:
    rate = raw_pct / 100.0
    if vip:
        rate += 0.05
    return round(rate, 4)
///
[CONTRACT]
SIG bugfix : def normalize_discount(raw_pct: float, vip: bool = False) -> float:
GOAL Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.
IN raw_pct : float raw percentage in [0, 100]
IN vip : bool whether customer is VIP
RETURN float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals
///
[DEFECT_CONSTRAINTS]
MUST [R1] when math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0 : return 0.0
MUST [R2] when vip is True : return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)
MUST [R3] when otherwise : return round(min(raw_pct / 100.0, 0.50), 4)
MUST_NOT Raise on negative or NaN inputs
MUST_NOT Return values > 0.50
PRESERVE the signature and every STARTER behaviour not contradicted by a MUST line
///
[INVARIANTS]
INV Always returns a finite float in [0.0, 0.50]
///
[VERIFY]
EDGE raw_pct = 50.0, vip = True -> 0.5
EDGE raw_pct = -5.0, vip = True -> 0.0
COST O(1)
normalize_discount(10.0, True) => 0.15
/// [EMIT] normalize_discount
```

### `F34_PROLOG_HORN_CLAUSES` — Declarative Prolog Horn-Clause Spec (Frontier Thinking Cuts)

**System prompt legend (exact):**
```text
Decode this declarative Prolog Horn-clause specification into runnable Python3 code. Facts define sig/goal/input/output/invariant/edge/cost/verify; clauses `rule(Id, Cond) :- Act.` define mandatory ordered operational rules; headless goals `:- forbid(X).` define strict constraints that must never be violated.
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
% PROLOG SPEC -> Python3
task_kind(algo, 'Write fn from scratch.').
signature('def normalize_discount(raw_pct: float, vip: bool = False) -> float:').
goal('Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.').
input('raw_pct', 'float raw percentage in [0, 100]').
input('vip', 'bool whether customer is VIP').
output('float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals').
complexity('O(1)').

rule(r1, 'math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0') :- action('return 0.0').
rule(r2, 'vip is True') :- action('return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)').
rule(r3, 'otherwise') :- action('return round(min(raw_pct / 100.0, 0.50), 4)').

invariant('Always returns a finite float in [0.0, 0.50]').
edge_case('raw_pct = 50.0, vip = True -> 0.5').
edge_case('raw_pct = -5.0, vip = True -> 0.0').
:- forbid('Raise on negative or NaN inputs').
:- forbid('Return values > 0.50').
verify('normalize_discount(10.0, True)', '0.15').

?- compile_to_python('normalize_discount').
```

### `F36_MATHEMATICAL_PIECEWISE` — Pure-ASCII Mathematical Piecewise Spec (V1 4B–8B Single-Fn Python; Avoid on Sonnet-5.6)

**System prompt legend (exact):**
```text
Translate this pure-ASCII formal mathematical piecewise function specification into runnable Python3 code. Branches are evaluated top-to-bottom; forall-statements are invariants; not_exists-statements are strictly forbidden; boundary and evaluation identities must hold identically.
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
DEF normalize_discount [algo -> Python3] :: def normalize_discount(raw_pct: float, vip: bool = False) -> float:
INTENT: Clamp a percentage discount to [0.0, 0.50] with a +0.05 VIP bonus capped at 0.50.
MODE:   Write fn from scratch.
DOMAIN: (raw_pct: float raw percentage in [0, 100]) x (vip: bool whether customer is VIP)
CODOM:  float normalized discount fraction in [0.0, 0.50] rounded to 4 decimals
BOUND:  O(1)

normalize_discount(args) = {
  | [R1] return 0.0   IF  math.isnan(raw_pct) or math.isinf(raw_pct) or raw_pct <= 0
  | [R2] return round(min(raw_pct / 100.0 + 0.05, 0.50), 4)   IF  vip is True
  | [R3] return round(min(raw_pct / 100.0, 0.50), 4)   IF  otherwise
}

FORALL reachable_state : Always returns a finite float in [0.0, 0.50]
BOUNDARY               : raw_pct = 50.0, vip = True -> 0.5
BOUNDARY               : raw_pct = -5.0, vip = True -> 0.0
NOT_EXISTS execution   : Raise on negative or NaN inputs
NOT_EXISTS execution   : Return values > 0.50
EVAL normalize_discount(10.0, True)  ===  0.15
```


### 13-Language Adaptation Table (`adapt_sys_for_lang` in `runner/poly8_eval_runner.py`)

| Language Key | Target Label in System Legend | Native Comment Syntax (`F28`) | Real Verification Toolchain Used |
|---|---|---|---|
| `python` | `Python3` | `#` + `r"""..."""` docstring | `python3` unittest / pytest assertions |
| `rust` | `Rust (edition 2021)` | `///` rustdoc + `//` | `rustc --edition 2021 --test` + `rustc -D warnings` |
| `js` | `JavaScript (ES2022 Node.js)` | `/** ... */` JSDoc | `node` ES2022 harness |
| `sql` | `SQLite3 SQL` | `--` | `sqlite3` in-memory execution + exact row compare |
| `cpp` | `C++20` | `///` / `//` | `g++ -std=c++20 -fsanitize=undefined` |
| `go` | `Go 1.22` | `//` GoDoc | `go test -race` |
| `typescript` | `TypeScript (strict Node.js)` | `/** ... */` TSDoc | `tsc --strict` + `node` runtime |
| `react` | `React 18 (TSX)` | `/** ... */` TSDoc | `tsc --strict` + `React` + `jsdom` DOM assertions |
| `threejs` | `Three.js (TypeScript/JS)` | `/** ... */` JSDoc | Headless `Three.js` math/scenegraph execution |
| `postgres` | `PostgreSQL 16 SQL` | `--` | Live ephemeral `PostgreSQL 16` (`statement_timeout=5s`) |
| `java` | `Java 21` | `/** ... */` Javadoc | `javac --release 21` + `java` assertions |
| `bash` | `Bash 5 (strict)` | `#` | `bash -euo pipefail` isolated temp sandbox |
| `tauri` | `Rust (edition 2021) Tauri v2 IPC` | `///` rustdoc | Headless `cargo test --offline` (`tauri_v2` shim) |

---

## 4. All-4-Lab Frontier Poly8 Efficiency Reference (All 20 Frontier Tiers)

### 4A. Within-Effort `F26_TRS_SEMANTIC_ROUTER` vs. Complete Prose (`48` Tasks, 10,000 Task-Cluster Permutations)

| Frontier Tier (Poly8, 48 Tasks) | `F26` vs Prose Acc | Thinking Δ (p) | Input Δ | Output Δ (p) | Total (In+Out) Δ (p) | Latency Δ (p) | Billed Cost Δ (p) | Sig Think ↓ / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Neon-Medium (Frontier) | 97.9% vs 100.0% | **-7.7%** (`p=0.021`) | +0.4% | **-7.2%** (`p=0.004`) | — | -5.3% (`p=0.146`) | — | `2/5` |
| Neon-Low (Frontier) | 97.9% vs 99.0% | **-7.7%** (`p=0.002`) | -5.9% | **-4.7%** (`p=0.008`) | — | -11.0% (`p=0.001`) | — | `3/5` |
| Helium-Medium (Frontier) | 94.8% vs 92.7% | **-12.1%** (`p=<0.001`) | +3.1% | **-9.7%** (`p=<0.001`) | — | -7.2% (`p=0.311`) | — | `4/5` |
| Helium-Low (Frontier) | 92.7% vs 92.7% | **-13.6%** (`p=0.001`) | -12.2% | **-7.9%** (`p=<0.001`) | — | -9.7% (`p=0.005`) | — | `4/5` |
| GPT-6.2-Sol-Medium (Frontier) | 95.8% vs 95.8% | **-35.6%** (`p=<0.001`) | +1.5% | **-14.7%** (`p=<0.001`) | — | -13.1% (`p=<0.001`) | — | `5/5` |
| GPT-6.2-Sol-Low (Frontier) | 93.8% vs 93.8% | n.a. | +1.5% | **+0.7%** (`p=0.723`) | — | -1.6% (`p=0.304`) | — | `0/5` |
| GPT-6.1-Terra-Medium (Frontier) | 89.6% vs 92.7% | **-33.5%** (`p=<0.001`) | +1.6% | **-9.1%** (`p=<0.001`) | — | -8.0% (`p=<0.001`) | — | `5/5` |
| GPT-6.1-Terra-Low (Frontier) | 90.6% vs 90.6% | **-68.1%** (`p=<0.001`) | +1.5% | **-8.6%** (`p=<0.001`) | — | -5.8% (`p=0.004`) | — | `5/5` |
| Grok-4.7-Medium (Frontier) | 94.7% vs 91.7% | **-23.9%** (`p<0.001`) | -2.0% | **-22.5%** (`p<0.001`) | -11.2% (`p<0.001`) | -25.3% (`p<0.001`) | -15.9% (`p<0.001`) | `5/5` |
| Grok-4.7-Low (Frontier) | 92.7% vs 91.7% | **-26.1%** (`p<0.001`) | -4.0% | **-21.9%** (`p<0.001`) | -8.6% (`p<0.001`) | -22.3% (`p<0.001`) | -11.7% (`p<0.001`) | `5/5` |
| Grok-4.6-Medium (Frontier) | 88.5% vs 89.6% | **-28.7%** (`p<0.001`) | +2.5% | **-22.0%** (`p<0.001`) | -2.7% (`p=0.157`) | -13.5% (`p=0.180`) | -8.0% (`p=0.001`) | `4/5` |
| Grok-4.6-Low (Frontier) | 82.3% vs 83.3% | **-62.7%** (`p=0.213`) | +1.2% | **-8.3%** (`p=0.043`) | +0.6% (`p=0.674`) | +7.2% (`p=0.708`) | -0.3% (`p=0.788`) | `0/5` |
| Claude-Opus-5.6-Medium (Frontier) | 95.8% vs 95.8% | **-19.9%** (`p=<0.001`) | +19.4% | **-7.7%** (`p=<0.001`) | — | -8.4% (`p=<0.001`) | -2.9% (`p=0.175`) | `4/5` |
| Claude-Opus-5.6-Low (Frontier) | 94.8% vs 95.8% | **-23.5%** (`p=<0.001`) | +19.4% | **-8.9%** (`p=<0.001`) | — | -9.7% (`p=<0.001`) | -3.8% (`p=0.064`) | `4/5` |
| Claude-Sonnet-5.6-Medium (Frontier) | 93.8% vs 97.9% | **-13.2%** (`p=0.001`) | +19.4% | **-7.4%** (`p=<0.001`) | — | -6.4% (`p=0.003`) | -2.6% (`p=0.163`) | `1/5` (↑1) |
| Claude-Sonnet-5.6-Low (Frontier) | 96.9% vs 96.9% | **-16.0%** (`p=0.004`) | +19.4% | **-8.2%** (`p=<0.001`) | — | -7.2% (`p=0.003`) | -1.5% (`p=0.509`) | `1/5` (↑1) |
| Claude-Opus-5.5-Medium (Frontier) | 95.8% vs 95.8% | **-5.8%** (`p=0.555`) | +19.4% | **-6.0%** (`p=0.016`) | — | -6.1% (`p=0.031`) | -5.6% (`p=0.023`) | `1/5` |
| Claude-Opus-5.5-Low (Frontier) | 95.8% vs 94.8% | **-31.5%** (`p=0.003`) | +19.4% | **-6.5%** (`p=<0.001`) | — | -6.1% (`p=<0.001`) | -0.2% (`p=0.855`) | `2/5` |
| Claude-Sonnet-5.5-Medium (Frontier) | 94.8% vs 95.8% | **+3.7%** (`p=0.674`) | +19.4% | **-1.3%** (`p=0.520`) | — | -0.7% (`p=0.783`) | -1.1% (`p=0.548`) | `0/5` (↑1) |
| Claude-Sonnet-5.5-Low (Frontier) | 95.8% vs 95.8% | **+3.1%** (`p=0.770`) | +19.4% | **+2.1%** (`p=0.365`) | — | +2.0% (`p=0.448`) | +6.6% (`p=<0.001`) | `0/5` |

**Grok cache accounting.** The V1 table uses the original runner’s input and total fields. Grok CLI 1.0.116 reported cache reads separately on all 118 follow-up responses. Applying that convention to V1 adds about 260 input tokens for F26 versus prose and changes the estimated total-token savings from 11.24% to **7.84%** on 4.7 Medium and from 8.55% to **3.24%** on Low. The archive lacks provider totals, so these [cache-inclusive estimates](grok_pilot/CACHE.md) are a sensitivity check. The reasoning and output measurements are unchanged.

*CLI scaffolding note: Each lab ran through its native CLI (`claude` stripped to `~2.3k` input tokens via `--system-prompt` / `--setting-sources ""`; `grok`, `codex`, and `helium` retained `~15–21k` of built-in CLI scaffolding and user skills). Because `Input Δ`, `Total (In+Out) Δ`, and `Billed Cost Δ` depend on that denominator, read every percentage strictly **within** its row — do not compare raw inputs or dollars across CLIs. In absolute tokens per task, `F26` adds `~+250` to `+450` input tokens (`Claude` `+454`, `Codex` `+246`), which is easily outweighed by large output cuts on heavy reasoners (`Grok-4.7-Med` `-3,300` out, `Grok-4.7-Low` `-1,208` out) but exceeds smaller output cuts on concise reasoners (`Claude-Opus-5.6-Med` `-173` out, `GPT-6.2-Sol-Med` `-197` out).*

### 4B. Full 5-Spec Thinking-Token Change Matrix (`F14`–`F36` vs. `F0_EN_PROSE`, Within-Effort)

| Frontier Tier (Poly8, 48 Tasks) | Prose Think | `F14` Δ | `F26` Δ | `F28` Δ | `F34` Δ | `F36` Δ | Cheapest Spec |
|---|---:|---:|---:|---:|---:|---:|---|
| Neon-Medium (Frontier) | 4735 | -7.0% | -7.7% | -2.5% | -12.3% | -2.5% | **`F34 Prolog` (-12.3%)** |
| Neon-Low (Frontier) | 1900 | -7.2% | -7.7% | +0.9% | -13.0% | -2.9% | **`F34 Prolog` (-13.0%)** |
| Helium-Medium (Frontier) | 2394 | -8.6% | -12.1% | -9.3% | -7.5% | -3.3% | **`F26 Router` (-12.1%)** |
| Helium-Low (Frontier) | 982 | -9.4% | -13.7% | -13.8% | -14.5% | -6.4% | **`F34 Prolog` (-14.5%)** |
| GPT-6.2-Sol-Medium (Frontier) | 485 | -37.1% | -35.7% | -22.9% | -23.7% | -14.6% | **`F14 TRS` (-37.1%)** |
| GPT-6.2-Sol-Low (Frontier) | 0 | n.a. | n.a. | n.a. | n.a. | n.a. | *(no thinking)* |
| GPT-6.1-Terra-Medium (Frontier) | 107 | -33.3% | -33.5% | -28.2% | -32.6% | -23.3% | **`F26 Router` (-33.5%)** |
| GPT-6.1-Terra-Low (Frontier) | 59 | -43.4% | -68.1% | -47.9% | -49.9% | -27.9% | **`F26 Router` (-68.1%)** |
| Grok-4.7-Medium (Frontier) | 13614 | -23.8% | -25.1% | -23.0% | -29.1% | -23.6% | **`F34 Prolog` (-29.1%)** |
| Grok-4.7-Low (Frontier) | 4527 | -25.6% | -26.1% | -20.0% | -32.6% | -22.1% | **`F34 Prolog` (-32.6%)** |
| Grok-4.6-Medium (Frontier) | 3195 | -22.6% | -28.7% | -21.1% | -17.0% | -10.3% | **`F26 Router` (-28.7%)** |
| Grok-4.6-Low (Frontier) | 91 | -19.1% | -62.7% | -46.5% | -23.4% | -29.5% | **`F26 Router` (-62.7%)** |
| Claude-Opus-5.6-Medium (Frontier) | 716 | -17.2% | -19.9% | -17.5% | -15.4% | -9.1% | **`F26 Router` (-19.9%)** |
| Claude-Opus-5.6-Low (Frontier) | 640 | -20.0% | -23.5% | -16.9% | -21.7% | -8.9% | **`F26 Router` (-23.5%)** |
| Claude-Sonnet-5.6-Medium (Frontier) | 803 | -1.5% | -13.2% | +4.9% | +0.3% | +14.9% | **`F26 Router` (-13.2%)** |
| Claude-Sonnet-5.6-Low (Frontier) | 569 | -4.2% | -16.0% | +3.7% | +4.4% | +16.6% | **`F26 Router` (-16.0%)** |
| Claude-Opus-5.5-Medium (Frontier) | 434 | -12.2% | -5.8% | -6.6% | -19.1% | +2.7% | **`F34 Prolog` (-19.1%)** |
| Claude-Opus-5.5-Low (Frontier) | 109 | -23.7% | -31.5% | -19.0% | -35.8% | -9.2% | **`F34 Prolog` (-35.8%)** |
| Claude-Sonnet-5.5-Medium (Frontier) | 350 | -5.2% | +3.7% | -1.5% | +13.5% | +17.3% | **`F14 TRS` (-5.2%)** |
| Claude-Sonnet-5.5-Low (Frontier) | 235 | -16.5% | +3.1% | -14.5% | +11.9% | +7.5% | **`F14 TRS` (-16.5%)** |

### 4C. Within-Effort vs. Cross-Effort Attribution (Do Not Conflate Effort Drops With Format Lift)

When dropping reasoning effort (`Medium → Low`) AND switching to `F26`, the effort-drop share `(Med+Prose → Low+Prose) / (Med+Prose → Low+F26)` varies sharply by model family:
- **`Neon`:** `95.1%` effort drop (`4,735 → 1,900`), `4.9%` format (`→ 1,754`)
- **`Helium`:** `91.3%` effort drop (`2,394 → 982`), `8.7%` format (`→ 848`)
- **`GPT-6.1-Terra`:** `54.6%` effort drop (`107 → 59`), `45.4%` format (`→ 19`)
- **`Claude-Opus-5.6`:** `33.7%` effort drop (`716 → 640`), `66.3%` format (`→ 490`)
- **`Claude-Sonnet-5.5`:** `106.8%` effort drop (`350 → 235`; `F26` slightly raised Low thinking to `242`)

Always evaluate format efficiency **within the exact same effort tier** (Tables 4A & 4B above).

---

## 5. V2 Controlled Experiments (Track 1, Track 2, Clean `CL-53` & Official Sampling)

### V2 Track 1: 7-Arm English-to-Spec Spectrum (18 Complex Python Tasks — All 3 Cohorts)

| Cohort / Model | N/arm | `P` Prose | `M` MD | `M+` Exp MD | `E5` Contract | `F26` Router | `F28` Native | `F36` Piecewise |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pilot: GPT-6.1-Terra-Low | 18 | 94.4% | 100.0% | 100.0% | 83.3% | 83.3% | 100.0% | 72.2% |
| Pilot: Helium-Low | 18 | 100.0% | 88.9% | 100.0% | 83.3% | 88.9% | 100.0% | 77.8% |
| Pilot: Muse-Glimmer-1.5-30B-Low | 18 | 94.4% | 94.4% | 94.4% | 88.9% | 83.3% | 94.4% | 61.1% |
| **Pilot Pooled (3 strong models)** | 54 | 96.3% | 94.4% | 98.1% | 85.2% | 85.2% | 98.1% | 70.4% |
| **Local 6 Models (T=0.0)** | 108 | **20.4%** | **17.6%** | **20.4%** | **12.0%** | **10.2%** | **20.4%** | **6.5%** |
| **Local 6 Models (Official T=1.0)** | 108 | **47.2%** | **34.3%** | **38.9%** | **33.3%** | **30.6%** | **42.6%** | **20.4%** |

*Key takeaway (exploratory — 18 reused pilot tasks): In the strong-model pilot, `P` Prose (`96.3%`, 52/54) is near ceiling, tied within 1 pass of `M+`/`F28` (`98.1%`, 53/54, exact `p=1.0`). Across BOTH 6-model local cohorts, Prose achieved the highest or joint-highest pass rate while `F26` (`T=0.0`: `-10.2 pp, p=0.0083`; `T=1.0`: `-16.7 pp, p=0.0066`) and `F36` (`T=0.0`: `-13.9 pp, p=0.0123`; `T=1.0`: `-26.9 pp, p=0.0002`) significantly underperformed Prose.*

### V2 Track 2: Realistic GitHub-Issue & Short-Chat Delegation (12 Python Mini-Repos, 1 Target File Each)

| Arm | Local 6 Models (`T=0.0`, 72/arm) | `T=0.0` vs `D0` (`p`) | Local 6 Models (`T=1.0`, 72/arm) | `T=1.0` vs `D0` (`p`) |
|---|---:|---:|---:|---:|
| `D0` Direct (raw issue/chat) | **55.6%** (40/72) | baseline | **70.8%** (51/72) | baseline |
| `D0_RETRY` (visible-only turn 2) | **55.6%** (40/72) | **+0.0 pp** (`1.0000`) | **72.2%** (52/72) | **+1.4 pp** (`1.0000`) |
| `SCHEMA_E5` (static schema header) | **66.7%** (48/72) | **+11.1 pp** (`0.0621`) | **87.5%** (63/72) | **+16.7 pp** (`0.0556`) |
| `D1` (0-leak Frontier Lead → Markdown) | **75.0%** (54/72) | **+19.4 pp** (`0.0042`) | **91.7%** (66/72) | **+20.8 pp** (`0.0073`) |
| `D2` (0-leak Frontier Lead → English Contract) | **77.8%** (56/72) | **+22.2 pp** (`0.0021`) | **91.7%** (66/72) | **+20.8 pp** (`0.0071`) |
| `D3` (0-leak Frontier Lead → Pure-ASCII Spec) | **79.2%** (57/72) | **+23.6 pp** (`0.0034`) | **88.9%** (64/72) | **+18.1 pp** (`0.0248`) |

*Key nuances (exploratory — 12 reused pilot tasks):* (1) **Clarification drives the lift, not ASCII notation:** `D3` vs. `D1` Markdown is `+4.2 pp` (`p=0.5021`) at `T=0.0` and **`-2.8 pp` (`p=0.7518`)** at `T=1.0` — clean Markdown matched or beat ASCII spec. (2) **Strong-worker ceiling & lead economics:** Stronger workers (`Helium-Low`, `Terra-Low`, `Muse-Glimmer-30B-Low`) already solved **`35/36` (`97.2%`)** directly (`D0`), and `GPT-6.2-Sol-Medium` solved **`12/12` directly** in ~`17,310` tokens vs. ~`17,364–17,512` lead tokens just to write a handoff (`+~2,500–2,600` worker tokens). Delegation only pays off when offloading execution to weaker/local workers or amortizing one spec across retries/subtasks.

### Clean Parity-Verified `CL-53` Ablation (Zero Signature Leaks, Zero Doubled Negatives, Matched System Prompt)

| Model | Sampling | `P_RAW` | `M_PLUS` | `E5` | `F26` | `F28` | `F36` | Best vs `P_RAW` (`p`) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 56.6% | 60.4% | 56.6% | 60.4% | 56.6% | 64.2% | `F36_PIECEWISE` (+7.5pp, `p=0.4380`) |
| Qwen3-4B-Dense | T=0.7, p=0.80, k=20 | 34.0% | 39.6% | 47.2% | 41.5% | 45.3% | 43.4% | `E5_CONTRACT` (+13.2pp, `p=0.0910`) |
| Qwen3-8B-Dense | T=0.7, p=0.80, k=20 | 35.8% | 50.9% | 49.1% | 52.8% | 50.9% | 50.9% | `F26_ROUTER` (+17.0pp, `p=0.0140`) |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 67.9% | 73.6% | 69.8% | 69.8% | 67.9% | 75.5% | `F36_PIECEWISE` (+7.5pp, `p=0.4504`) |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 81.1% | 83.0% | 81.1% | 83.0% | 81.1% | 81.1% | `M_PLUS` (+1.9pp, `p=1.0000`) |
| Swift-Inkling-2-Mini | T=0.6, p=0.95 | 58.5% | 71.7% | 62.3% | 69.8% | 34.0%* | 52.8%* | `M_PLUS` (+13.2pp, `p=0.1161`) |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95, k=20 | 77.4% | 69.8% | 75.5% | 73.6% | 79.2% | 73.6% | `F28_NATIVE` (+1.9pp, `p=1.0000`) |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95, k=64 (low) | 88.7% | 90.6% | 90.6% | 86.8% | 92.5% | 84.9% | `F28_NATIVE` (+3.8pp, `p=0.4990`) |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 52.8% | 66.0% | 66.0% | 66.0% | 64.2% | 64.2% | `M_PLUS` (+13.2pp, `p=0.0395`) |
| **Pooled Small 4B-8B (3 models)** | Official | **42.1%** | **50.3%** | **50.9%** | **51.6%** | **50.9%** | **52.8%** | **`F36_PIECEWISE` (+10.7pp, `p=0.0268`, Holm `0.1340`)** |
| **Pooled All 9 Models (2,862 runs)** | Official | **61.4%** | **67.3%** | **66.5%** | **67.1%** | **63.5%** | **65.6%** | **`M_PLUS` (+5.9pp, `p=0.0118`, Holm `0.0590`)** |
| **Pooled 8 Models excl. Swift-Inkling*** | Official | **61.8%** | **66.7%** | **67.0%** | **66.7%** | **67.2%** | **67.2%** | **`F28_NATIVE` (+5.4pp, `p=0.0334`, Holm `0.1670`)** |

*Notation vs. clarification (`vs. M_PLUS` Expanded Markdown with identical canonical facts):* All 9 models: `F26` `-0.2 pp` (`p=1.00`), `E5` `-0.8 pp` (`p=0.69`), `F36` `-1.7 pp` (`p=0.37`), `F28` `-3.8 pp` (`p=0.052`). Small 4B–8B (3 models): `F36` vs `M_PLUS` `+2.5 pp` (`p=0.54`). **No formal notation beat `M_PLUS` Markdown**, and neither pooled lift vs. `P_RAW` survives Holm adjustment across 5 arms (`0.1340` small, `0.0590` all-9). *\*Truncation footnote:* `Swift-Inkling-2-Mini` hit the `3,072`-token cap on `35/53` `F28` rows (all 35 failures) and `25/53` `F36` rows; excluding Swift-Inkling, pooled `F28` is **`67.2%`**, level with `M_PLUS`/`F26`/`E5` (`66.7%–67.2%`).

### Cross-Run Official Sampling (`T=1.0`) vs. Historical Unified `T=0.6` (`PY20`, Strictly Matched Keys)

*Protocol confound disclosure: This is a descriptive cross-run comparison, NOT a pure temperature ablation. Historical `T=0.6` runs used raw prompt prefill with a `2,048`-token cap (`Gemma4-E4B` hit cap on `127/300` rows); official `T=1.0` runs used `/v1/chat/completions` with a `3,072`-token cap (and `Muse-Glimmer` switched from `nothink` to `--reasoning-effort low`). Computed strictly over matched `(task_id, format, seed)` intersections (`300` or `360` rows/model).*

| Model | Official Flags | Matched N | `T=0.6` Prose / `F26` | Official Prose / `F26` | Matched Shift (`T=0.6` → Official) |
|---|---|---:|---:|---:|---:|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 300 | 25.0% / 13.3% (-11.7pp) | 18.3% / 20.0% (+1.7pp) | -0.67 pp (53→51/300) |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 300 | 38.3% / 36.7% (-1.6pp) | 43.3% / 45.0% (+1.7pp) | +1.33 pp (126→130/300) |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 360 | 60.0% / 65.0% (+5.0pp) | 61.7% / 71.7% (+10.0pp) | +4.45 pp (232→248/360) |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95, k=64 (low) | 300 | 93.3% / 98.3% (+5.0pp) | 91.7% / 98.3% (+6.6pp) | +1.33 pp (284→288/300) |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95, k=20 | 300 | 38.3% / 53.3% (+15.0pp) | 51.7% / 46.7% (-5.0pp) | +6.33 pp (132→151/300) |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 300 | 8.3% / 15.0% (+6.7pp) | 10.0% / 8.3% (-1.7pp) | -3.00 pp (35→26/300) |

*Replication note: `Ternary-Bonsai-2.5-27B` `F26` vs. Prose (`+15.0 pp` at `T=0.6`) **did not replicate** under official `T=1.0` (`-5.0 pp`, `46.7%` vs `51.7%`, `p=0.63`). Pooled across all 6 models on matched keys, `F26` vs. Prose is non-significant under both `T=0.6` (`+3.1 pp`) and `T=1.0` (`+2.2 pp`).*


---

## 6. Automated Objective Code Quality Audit (Passing Solutions Only, Zero LLM Judge)

| Model & Suite | Top Quality Spec | Primary Metric (Prose → Spec) | SLOC (Prose → Spec) | Bugfix Diff Churn (Lower=Better) |
|---|---|---|---|---|
| Poly8 (8 Langs): Neon-Medium (Frontier) | `F34 Prolog` | Hygiene: 100.0% → **100.0%** | 120.7 → 108.7 | 0.744 → **0.720** |
| Poly8 (8 Langs): Helium-Medium (Frontier) | `F36 Piecewise` | Hygiene: 98.9% → **100.0%** | 104.6 → 101.8 | 0.725 → **0.683** |
| Poly8 (8 Langs): Helium-Low (Frontier) | `F36 Piecewise` | Hygiene: 100.0% → **100.0%** | 102.5 → 100.1 | 0.714 → **0.682** |
| Poly8 (8 Langs): GPT-6.2-Sol-Medium (Frontier) | `F34 Prolog` | Hygiene: 100.0% → **100.0%** | 109.5 → 109.4 | 0.770 → **0.754** |
| Poly8 (8 Langs): GPT-6.1-Terra-Low (Frontier) | `F28 Native` | Hygiene: 100.0% → **100.0%** | 98.6 → 95.0 | 0.772 → **0.743** |
| Poly8 (8 Langs): Grok-4.7-Medium (Frontier) | `F36 Piecewise` | Hygiene: 95.5% → **98.8%** | 111.7 → 109.1 | 0.747 → **0.718** |
| Poly8 (8 Langs): Claude-Opus-5.6-Medium (Frontier) | `F28 Native` | Hygiene: 100.0% → **100.0%** | 99.3 → 97.2 | 0.754 → **0.727** |
| Poly8 (8 Langs): Claude-Sonnet-5.6-Medium (Frontier) | `F36 Piecewise` | Hygiene: 100.0% → **100.0%** | 91.5 → 91.2 | 0.745 → **0.703** |
| Poly8 (8 Langs): Claude-Opus-5.5-Medium (Frontier) | `F28 Native` | Hygiene: 98.9% → **100.0%** | 111.2 → 100.9 | 0.757 → **0.730** |
| Poly8 (8 Langs): Muse-Glimmer-30B-Dense | `F26 Router` | Hygiene: 97.3% → **97.3%** | 105.4 → 104.1 | 0.706 → **0.713** |
| Poly8 (8 Langs): Qwen4-35B-A3B | `F36 Piecewise` | Hygiene: 95.1% → **98.7%** | 100.4 → 97.8 | 0.682 → **0.687** |
| Poly8 (8 Langs): Ternary-Bonsai-2.5-27B | `F28 Native` | Hygiene: 100.0% → **98.1%** | 105.2 → 100.1 | 0.673 → **0.669** |
| Rust6: Neon-Medium (Frontier) | `F29 Diff-TRS` | 0-warn: 100.0% → **100.0%** | 33.2 → 33.2 | 0.495 → **0.422** |
| Rust6: Helium-Low (Frontier) | `F14 TRS` | 0-warn: 100.0% → **100.0%** | 34.2 → 34.2 | 0.470 → **0.438** |
| Rust6: GPT-6.2-Sol-Medium (Frontier) | `F26 Router` | 0-warn: 100.0% → **100.0%** | 28.5 → 28.4 | 0.587 → **0.578** |
| Rust6: Grok-4.7-Medium (Frontier) | `F28 Native` | 0-warn: 100.0% → **100.0%** | 36.6 → 36.1 | 0.572 → **0.528** |
| Rust6: Claude-Opus-5.6-Medium (Frontier) | `F29 Diff-TRS` | 0-warn: 100.0% → **100.0%** | 30.5 → 30.5 | 0.538 → **0.482** |
| Rust6: Ternary-Bonsai-2.5-27B (1.76b) | `F14 TRS` | 0-warn: 91.7% → **100.0%** | 39.5 → 40.2 | 0.486 → **0.696** |
| Held-Out Py12: Helium-Medium (Frontier) | `F26 Router` | AST clean: 100.0% → **100.0%** | 61.5 → 53.1 | 0.594 → **0.680** |
| CL-81 Py: Muse-Glimmer-30B (3-seed) | `F28 Native` | AST clean: 96.1% → **98.1%** | 37.6 → 37.8 | 0.206 → **0.196** |
| CL-19 Rust: Gemma4-26B-A4B (3-seed) | `F26 Router` | 0-warn: 100.0% → **100.0%** | 15.3 → 15.6 | 0.195 → **0.296** |

---

## 7. Architecture, Scaling, Quantization, Local 30B Reasoning & Optical Vision

### 7A. `4B → 35B` Capacity-Inversion Scaling Law (V1 External `CL-62` Python, 15 Formats, Unified `T=0.6`)

*Note: Removing the 9 signature-leaking tasks (53-clean-task subset) gives a 4B–8B pooled `F36` lift of **`+18.24 pp` (`55.97%` vs `37.74%`, `p = 0.0002`)** and `F26` **`+14.47 pp` (`p = 0.0024`)**. See Section 5 for the matched-system-prompt `CL-53` ablation where `M_PLUS` Markdown matches formal specs.*

| Model (Size) | N | Prose | Prose Rank | Best Struct | Delta vs Prose | Cluster `p` |
|---|---:|---:|---:|---|---:|---:|
| Qwen3-4B-Dense (4B) | 930 | 29.0% | `#15/15` | `F35 TruthTbl` (51.6%) | **+22.6 pp** | `0.0007` |
| Gemma4-E4B-Dense (4.5B) | 930 | 40.3% | `#15/15` | `F36 Piecewise` (64.5%) | **+24.2 pp** | `0.0004` |
| Qwen3-8B-Dense (8B) | 930 | 35.5% | `#15/15` | `F32 SSA-IR` (51.6%) | **+16.1 pp** | `0.0059` |
| Gemma4-12B-Dense (12B) | 930 | 74.2% | `#6/15` | `F26 Router` (82.3%) | **+8.1 pp** | `0.2566` |
| Qwen3-14B-Dense (14B) | 930 | 53.2% | `#9/15` | `F3 Hoare` (59.7%) | **+6.5 pp** | `0.4518` |
| Gemma4-26B-A4B (26B MoE) | 930 | 80.7% | `#2/15` | `F26 Router` (82.3%) | **+1.6 pp** | `1.0000` |
| Qwen3.8-27B-Base (27B) | 930 | 85.5% | `#1/15` | `F34 Prolog` (85.5%) | **+0.0 pp** | `1.0000` |
| Qwen3.8-27B-Coder (27B) | 930 | 77.4% | `#10/15` | `F26 Router` (85.5%) | **+8.1 pp** | `0.2350` |
| Inkling-2-Mini (30B MoE) | 930 | 82.3% | `#2/15` | `F5 MinJSON` (83.9%) | **+1.6 pp** | `1.0000` |
| Muse-Glimmer-1.5-30B (30B) | 2790 | 92.5% | `#1/15` | `F30 Compact` (91.4%) | **-1.1 pp** | `0.8117` |
| Qwen4-35B-A3B (35B MoE) | 1922 | 86.6% | `#2/15` | `F36 Piecewise` (87.1%) | **+0.5 pp** | `1.0000` |

### 7B. `1.76-Bit` Ternary Quantization, Coder Distillation & Hybrid Mamba-2 SSM (`T=0.6`)

*Note: Under official `T=1.0` sampling on `PY20`, `Ternary-Bonsai-2.5-27B` `F26` vs. Prose (`+15.0 pp` below) did not replicate (`-5.0 pp`, see Section 5).*

| Model & Suite | N | Prose | Best Struct | Delta vs Prose | Cluster `p` |
|---|---:|---:|---|---:|---:|
| Qwen3.8-27B-Base — Core Py20 | 360 | 68.3% | `F26 Router` (66.7%) | **-1.7 pp** | `1.0000` |
| Qwen3.8-27B-Coder — Core Py20 | 360 | 60.0% | `F29 Diff-TRS` (58.3%) | **-1.7 pp** | `1.0000` |
| Ternary-Bonsai-2.5-27B (1.76b) — Core Py20 | 360 | 38.3% | `F26 Router` (53.3%) | **+15.0 pp** | `0.0534` |
| GPT-OSS-20B-MoE — Core Py20 | 360 | 26.7% | `F29 Diff-TRS` (33.3%) | **+6.7 pp** | `0.3669` |
| Nemotron-Cascade-3-30B (Mamba-2) — Core Py20 | 360 | 8.3% | `F29 Diff-TRS` (16.7%) | **+8.3 pp** | `0.3860` |
| Qwen3.8-27B-Base — Rust6 | 108 | 72.2% | `F14 TRS` (83.3%) | **+11.1 pp** | `0.6253` |
| Qwen3.8-27B-Coder — Rust6 | 108 | 88.9% | `F29 Diff-TRS` (88.9%) | **+0.0 pp** | `1.0000` |
| Ternary-Bonsai-2.5-27B (1.76b) — Rust6 | 108 | 66.7% | `F26 Router` (83.3%) | **+16.7 pp** | `0.2440` |
| GPT-OSS-20B-MoE — Rust6 | 108 | 61.1% | `F26 Router` (66.7%) | **+5.6 pp** | `1.0000` |
| Nemotron-Cascade-3-30B (Mamba-2) — Rust6 | 108 | 61.1% | `F29 Diff-TRS` (50.0%) | **-11.1 pp** | `1.0000` |
| Ternary-Bonsai-2.5-27B (1.76b) — CL-81 | 648 | 74.1% | `F3 Hoare` (81.5%) | **+7.4 pp** | `0.1464` |
| GPT-OSS-20B-MoE — CL-81 | 648 | 69.1% | `F28 Native` (77.8%) | **+8.6 pp** | `0.1156` |
| Nemotron-Cascade-3-30B (Mamba-2) — CL-81 | 648 | 60.5% | `F26 Router` (65.4%) | **+4.9 pp** | `0.5564` |

### 7C. Local 30B Reasoning-Effort Curve (`Muse-Glimmer-1.5-30B`, `low` vs `medium`)

| Effort & Suite | Spec | Pass | Rate | Avg Reason Chars | Avg Comp Tok | Avg Sec |
|---|---|---:|---:|---:|---:|---:|
| `low_rust6` | `Prose` | 9/12 | 75.0% | 528 | 485 | 2.9s |
| `low_rust6` | `F14 TRS` | 10/12 | 83.3% | 560 | 507 | 3.1s |
| `low_rust6` | `F26 Router` | 10/12 | 83.3% | 461 | 448 | 2.7s |
| `low_rust6` | `F28 Native` | 10/12 | 83.3% | 446 | 451 | 2.7s |
| `low_rust6` | `F29 Diff-TRS` | 11/12 | 91.7% | 430 | 450 | 2.8s |
| `low_py20` | `Prose` | 40/40 | 100.0% | 1643 | 992 | 7.9s |
| `low_py20` | `F14 TRS` | 40/40 | 100.0% | 1333 | 909 | 7.8s |
| `low_py20` | `F26 Router` | 40/40 | 100.0% | 1213 | 884 | 10.4s |
| `low_py20` | `F28 Native` | 39/40 | 97.5% | 1363 | 926 | 7.8s |
| `low_py20` | `F29 Diff-TRS` | 40/40 | 100.0% | 1316 | 875 | 9.3s |
| `medium_rust6` | `Prose` | 11/12 | 91.7% | 2790 | 1071 | 6.9s |
| `medium_rust6` | `F14 TRS` | 11/12 | 91.7% | 2130 | 901 | 6.2s |
| `medium_rust6` | `F26 Router` | 11/12 | 91.7% | 2239 | 896 | 6.5s |
| `medium_rust6` | `F28 Native` | 10/12 | 83.3% | 2486 | 994 | 6.4s |
| `medium_rust6` | `F29 Diff-TRS` | 10/12 | 83.3% | 2207 | 943 | 5.5s |
| `medium_py20` | `Prose` | 40/40 | 100.0% | 6278 | 2074 | 16.6s |
| `medium_py20` | `F14 TRS` | 39/40 | 97.5% | 4576 | 1661 | 15.9s |
| `medium_py20` | `F26 Router` | 39/40 | 97.5% | 4412 | 1621 | 13.1s |
| `medium_py20` | `F28 Native` | 33/33 | 100.0% | 4833 | 1742 | 40.4s |
| `medium_py20` | `F29 Diff-TRS` | 20/20 | 100.0% | 4569 | 1637 | 11.9s |

### 7D. 4-Lab Optical Pixel-Prompting (`PNG` vs `BMP` — 100% Identical Pass/Fail Outcomes)

| Vision Model | Py20 PNG Prose | Py20 BMP Prose | Py20 PNG F14 | Py20 BMP F14 | Rust6 PNG Prose | Rust6 BMP Prose | Rust6 PNG F14 | Rust6 BMP F14 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse-Glimmer-1.5-30B-VL (low) | 15/20 (75%) | 15/20 (75%) | 17/20 (85%) | 17/20 (85%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) |
| Qwen4-35B-A3B-VL (nothink) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 4/6 (67%) | 4/6 (67%) | 1/6 (17%) | 1/6 (17%) |
| Gemma4-26B-A4B-VL (nothink) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) |
| Inkling-2-Mini-VL (jinja) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) |


### 7E. MoE vs. Dense & Live 48-Layer Router Probe (`probe/`)
- Descriptively at `20B–35B` parameters on `Core Py20 + Rust6`, Sparse MoEs showed larger V1 structured-over-prose gains than 4-bit Dense models (`+8.5 pp` vs `+5.6 pp`), though on `Poly8` pooled across all 17 local models complete prose slightly led overall (`34.1%` vs `31.4–32.6%`).
- The live C++ `llama.cpp` router tracer (`probe/`) recorded 48-layer × 3-loop expert routing on `Inkling-2-Mini` across 2 traced prompts; results were mixed (`F8`/`F9` did not consistently collapse per-token expert entropy `h8` on those 2 tasks), so router traces are included strictly as exploratory diagnostic instrumentation rather than a confirmed causal mechanism.

---

## 8. Complete `37 × 13` (`481/481` Cells) Exploratory Lookup Matrix

*Statistical discipline: each `Poly8`/`Tauri` cell has `6` tasks. Across 17 local models on `Poly8`, taking `max(5 structured) - Prose` per cell produces `+3.2 pp` under random label shuffling (vs `+2.3 pp` observed), and pooled local `Poly8` slightly favors complete acceptance-spec prose (`34.1%` vs `31.4–32.6%`). Treat individual cells below as exploratory observations; rely on Sections 1, 4, and 5 for statistically validated routing policies.*

*Cell format: `**SPEC** rate% (+Δpp)` = highest observed beat Prose · `**SPEC** rate% (-X%t)` = tied accuracy with lower thinking tokens · `PROSE rate%` = complete prose won · `SPEC=rate%` = exact tie.*

| Model | Python | Rust | Tauri v2 | C++20 | Go | TypeScript | React | Three.js | PostgreSQL | Java 21 | Bash 5 | JavaScript | SQLite SQL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Neon-Medium | **F29** 100% (-18%t) | **F29** 100% (-9%t) | F34=100% | **F34** 100% (-18%t) | **F26** 100% (-10%t) | PROSE 100% | **F34** 100% (-4%t) | F34=100% | **F36** 100% (-2%t) | **F34** 100% (-17%t) | **F34** 100% (-25%t) | **F29** 100% (-20%t) | **F14** 100% (-5%t) |
| Neon-Low | **F26** 100% (-8%t) | **F26** 100% (-15%t) | F14=100% | **F26** 100% (-5%t) | **F34** 100% (-18%t) | PROSE 92% | **F14** 100% (-10%t) | **F14** 100% (-12%t) | **F34** 100% (-2%t) | **F34** 100% (-17%t) | **F14** 100% (-22%t) | **F29** 100% (-29%t) | **F29** 100% (-3%t) |
| Helium-Medium | **F14** 100% (-11%t) | **F29** 100% (-19%t) | F28=100% | **F26** 100% (+8) | **F14** 100% (-4%t) | **F36** 75% (+17) | **F26** 100% (-10%t) | **F26** 100% (-17%t) | **F28** 100% (-5%t) | **F14** 100% (-18%t) | **F28** 100% (+8) | **F26** 100% (-23%t) | **F14** 100% (-4%t) |
| Helium-Low | **F26** 100% (-7%t) | **F28** 100% (-15%t) | **F26** 100% (-3%t) | **F26** 100% (-16%t) | **F34** 100% (-22%t) | **F28** 58% (+8) | **F26** 100% (-36%t) | **F36** 100% (-25%t) | **F34** 100% (-8%t) | **F34** 100% (-10%t) | **F28** 100% (+8) | **F29** 100% (-38%t) | **F26** 100% (-8%t) |
| GPT-6.2-Sol (Medium) | **F14** 100% (-52%t) | **F29** 100% (-57%t) | **F26** 100% (+17) | **F14** 100% (-63%t) | **F34** 100% (-58%t) | **F26** 67% (-42%t) | **F34** 100% (-48%t) | **F26** 100% (-74%t) | **F26** 100% (-84%t) | **F26** 100% (-59%t) | **F14** 100% (-22%t) | **F26** 100% (-18%t) | **F29** 100% (-12%t) |
| GPT-6.2-Sol (Low) | F29=100% | F26=100% | F28=100% | F28=100% | F26=100% | F28=50% | F26=100% | F36=100% | F14=100% | F28=100% | F14=100% | F5=100% | F14=100% |
| GPT-6.1-Terra (Medium) | **F26** 100% (-27%t) | **F29** 100% (-70%t) | **F36** 100% (+17) | **F26** 100% (-45%t) | **F26** 100% (-34%t) | **F36** 50% (-39%t) | **F28** 100% (-44%t) | **F34** 100% (-56%t) | **F36** 100% (+8) | **F36** 100% (-39%t) | **F14** 100% (-45%t) | **F26** 100% (-2%t) | **F28** 100% (-40%t) |
| GPT-6.1-Terra (Low) | PROSE 100% | F29=100% | **F26** 100% (+17) | **F28** 100% (-69%t) | **F34** 100% (-67%t) | **F26** 50% (-69%t) | **F26** 100% (-60%t) | F26=100% | F26=100% | **F14** 100% (-67%t) | **F34** 100% (+25) | **F26** 100% (-23%t) | **F28** 100% (-28%t) |
| Grok-4.7 (Medium) | **F29** 100% (-22%t) | **F29** 100% (-14%t) | F26=100% | **F14** 100% (-42%t) | **F34** 100% (-27%t) | **F26** 73% (+14) | **F34** 100% (-32%t) | **F34** 100% (-32%t) | **F26** 100% (+8) | **F14** 100% (-23%t) | **F36** 100% (+17) | **F5** 100% (-46%t) | F14=100% |
| Grok-4.7 (Low) | **F29** 100% (-28%t) | **F28** 100% (-6%t) | F26=83% | **F34** 100% (-14%t) | **F34** 100% (-34%t) | **F34** 58% (-39%t) | **F34** 100% (-25%t) | **F14** 100% (-14%t) | **F28** 92% (+8) | **F34** 100% (+8) | **F28** 100% (-38%t) | **F5** 100% (-45%t) | **F14** 100% (+17) |
| Grok-4.6 (Medium) | **F28** 100% (+2) | **F28** 100% (-18%t) | **F14** 92% (+17) | **F28** 100% (+8) | **F34** 100% (-18%t) | **F34** 67% (+25) | **F28** 100% (+8) | **F26** 100% (-47%t) | **F14** 100% (-42%t) | **F36** 100% (-10%t) | **F36** 100% (+8) | **F28** 100% (-25%t) | **F29** 100% (-16%t) |
| Grok-4.6 (Low) | **F28** 100% (+5) | **F29** 100% (+8) | F28=83% | F26=100% | **F26** 100% (-29%t) | **F26** 67% (+8) | **F28** 92% (+8) | F14=100% | PROSE 83% | **F26** 100% (+17) | **F36** 75% (+17) | **F14** 92% (+8) | **F29** 100% (-17%t) |
| Claude-Opus-5.6 (Medium) | **F14** 100% (-19%t) | F28=100% | F26=100% | **F34** 100% (-36%t) | **F26** 100% (-34%t) | **F28** 67% (-29%t) | **F26** 100% (-25%t) | **F14** 100% (-15%t) | F14=100% | **F14** 100% (-7%t) | **F26** 100% (-25%t) | **F26** 100% (-18%t) | **F26** 100% (-7%t) |
| Claude-Opus-5.6 (Low) | **F26** 100% (-21%t) | **F28** 100% (-24%t) | F26=100% | **F34** 100% (-32%t) | **F26** 100% (-47%t) | **F34** 67% (-30%t) | **F26** 100% (-28%t) | **F14** 100% (-18%t) | **F34** 100% (-10%t) | **F14** 100% (-24%t) | **F14** 100% (-22%t) | **F26** 100% (-22%t) | **F28** 100% (-8%t) |
| Claude-Sonnet-5.6 (Medium) | **F26** 100% (-21%t) | **F26** 100% (-3%t) | F26=100% | **F26** 100% (-28%t) | **F26** 100% (-14%t) | **F34** 83% (-13%t) | **F26** 100% (-5%t) | F26=100% | **F26** 100% (-20%t) | F14=100% | **F26** 100% (-16%t) | **F26** 100% (-37%t) | F26=100% |
| Claude-Sonnet-5.6 (Low) | **F26** 100% (-24%t) | **F26** 100% (-8%t) | F26=100% | **F26** 100% (-45%t) | **F26** 100% (-17%t) | **F26** 83% (+8) | **F26** 100% (-33%t) | **F26** 100% (-13%t) | F26=100% | **F14** 100% (-14%t) | **F14** 100% (-14%t) | **F26** 100% (-11%t) | **F26** 100% (-3%t) |
| Claude-Opus-5.5 (Medium) | **F28** 100% (+2) | **F28** 100% (-12%t) | F28=100% | **F34** 100% (-25%t) | F14=100% | **F34** 67% (-20%t) | **F28** 100% (-25%t) | **F34** 100% (-20%t) | **F34** 100% (-31%t) | **F34** 100% (-9%t) | **F34** 100% (-26%t) | **F14** 100% (-31%t) | **F26** 100% (-12%t) |
| Claude-Opus-5.5 (Low) | **F28** 100% (-16%t) | **F28** 100% (-42%t) | F34=100% | **F34** 100% (-87%t) | **F26** 100% (-87%t) | **F26** 67% (-78%t) | **F28** 100% (-38%t) | **F36** 100% (-48%t) | F26=100% | **F34** 100% (-28%t) | **F14** 100% (+8) | **F26** 100% (-46%t) | **F26** 100% (-23%t) |
| Claude-Sonnet-5.5 (Medium) | **F26** 100% (-15%t) | **F14** 100% (-41%t) | **F14** 100% (+8) | **F14** 100% (-37%t) | **F14** 100% (-27%t) | **F14** 67% (-20%t) | **F14** 100% (-26%t) | F36=100% | **F14** 100% (-48%t) | **F26** 100% (-15%t) | F36=100% | **F14** 100% (-9%t) | **F14** 100% (+8) |
| Claude-Sonnet-5.5 (Low) | **F29** 100% (-1%t) | **F14** 100% (-53%t) | F34=100% | **F14** 100% (-62%t) | **F26** 100% (-39%t) | **F36** 67% (-13%t) | **F14** 100% (-55%t) | F28=100% | F28=100% | **F28** 100% (-37%t) | F26=100% | **F14** 100% (-6%t) | **F28** 100% (+8) |
| Muse-Glimmer-1.5-30B | **F26** 98% (+5) | **F26** 89% (+6) | **F34** 83% (+17) | **F36** 100% (+6) | **F14** 100% (+6) | PROSE 56% | F28=100% | F14=94% | **F28** 72% (+6) | PROSE 78% | **F14** 61% (+22) | **F5** 89% (+17) | **F28** 44% (+11) |
| Gemma-4-26B-A4B | **F29** 72% (+12) | **F28** 100% (+11) | PROSE 50% | **F26** 89% (+28) | **F34** 78% (+17) | PROSE 22% | **F34** 72% (+6) | PROSE 83% | **F34** 56% (+11) | **F36** 67% (+11) | F34=22% | **F14** 50% (+28) | **F14** 44% (+28) |
| Qwen4-35B-A3B | F26=47% | **F29** 100% (+33) | F26=56% | F26=72% | PROSE 56% | **F36** 50% (+22) | PROSE 94% | **F26** 94% (+6) | **F36** 61% (+11) | **F14** 61% (+17) | **F36** 39% (+17) | PROSE 50% | **F14** 33% (+11) |
| Inkling-2-Mini (Stock) | **F14** 75% (+17) | **F30** 94% (+22) | **F14** 50% (+6) | F36=72% | **F28** 56% (+33) | **F34** 17% (+6) | **F34** 94% (+11) | **F26** 89% (+6) | **F14** 44% (+17) | PROSE 22% | F26=22% | **F5** 56% (+22) | **F14** 33% (+22) |
| Swift-Inkling-2-Mini | **F29** 77% (+10) | **F26** 83% (+17) | F34=56% | F28=61% | **F36** 67% (+33) | **F34** 44% (+33) | **F14** 94% (+6) | F14=89% | **F36** 44% (+11) | F34=39% | PROSE 33% | **F26** 50% (+6) | **F27** 33% (+16) |
| Zero-Cool-Mini | **F5** 62% (+13) | PROSE 89% | **F36** 33% (+6) | **F14** 67% (+11) | **F36** 50% (+17) | **F28** 22% (+6) | **F14** 100% (+50) | **F14** 83% (+11) | **F14** 61% (+17) | **F36** 22% (+11) | PROSE 22% | **F5** 44% (+11) | **F30** 11% (+6) |
| Qwen3.8-27B-Base | PROSE 68% | **F14** 83% (+11) | PROSE 61% | PROSE 72% | **F36** 61% (+17) | **F14** 28% (+6) | **F28** 83% (+6) | **F14** 89% (+6) | **F26** 61% (+6) | **F36** 56% (+17) | **F36** 50% (+22) | F28=56% | F3=22% |
| Qwen3.8-27B-Coder | **F26** 86% (+8) | F29=89% | PROSE 67% | **F36** 72% (+11) | **F34** 72% (+17) | F14=28% | PROSE 94% | PROSE 89% | **F28** 67% (+11) | **F14** 67% (+22) | **F26** 39% (+17) | **F14** 56% (+17) | F28=11% |
| Ternary-Bonsai-2.5-27B | **F26** 53% (+15) | **F26** 83% (+17) | PROSE 44% | **F34** 67% (+22) | F36=39% | PROSE 17% | **F34** 67% (+6) | PROSE 72% | **F28** 44% (+11) | **F28** 33% (+11) | **F34** 39% (+22) | **F28** 44% (+11) | **F3** 11% (+6) |
| GPT-OSS-20B-MoE | **F29** 33% (+7) | **F26** 67% (+6) | F14=22% | **F26** 56% (+17) | **F28** 28% (+11) | F26=17% | PROSE 44% | **F26** 44% (+6) | **F28** 33% (+6) | F14=22% | F14=6% | PROSE 33% | 0% |
| Nemotron-Cascade-3-30B | **F29** 17% (+8) | PROSE 61% | PROSE 11% | F14=33% | **F28** 28% (+22) | 0% | **F36** 22% (+6) | F36=56% | F28=22% | PROSE 6% | **F28** 6% (+6) | F29=22% | 0% |
| Gemma-4-12B-Dense | **F26** 82% (+8) | F28=67% | PROSE 17% | **F26** 56% (+17) | **F28** 39% (+17) | F36=11% | **F14** 44% (+28) | **F28** 50% (+22) | F26=56% | **F26** 50% (+11) | **F34** 11% (+11) | F5=28% | PROSE 17% |
| Qwen3-14B-Dense | **F3** 60% (+6) | **F14** 39% (+11) | PROSE 28% | **F34** 17% (+11) | **F26** 22% (+17) | **F28** 17% (+11) | **F36** 17% (+17) | PROSE 44% | **F14** 17% (+6) | F28=6% | 0% | F29=6% | 0% |
| Qwen2.5-Coder-14B | **F26** 2% (+2) | F28=61% | F26=17% | **F28** 39% (+22) | **F28** 11% (+11) | **F14** 11% (+6) | PROSE 28% | PROSE 33% | **F34** 17% (+6) | **F36** 6% (+6) | 0% | F29=6% | **F30** 6% (+6) |
| Qwen3-8B-Dense | **F32** 52% (+16) | **F29** 50% (+11) | 0% | **F14** 28% (+17) | **F34** 11% (+11) | 0% | **F14** 6% (+6) | F14=17% | **F14** 17% (+11) | **F36** 6% (+6) | 0% | 0% | 0% |
| Gemma-4-E4B-Dense | **F36** 64% (+24) | F14=44% | PROSE 33% | **F26** 28% (+11) | **F26** 28% (+6) | **F28** 17% (+17) | PROSE 11% | PROSE 33% | PROSE 33% | **F36** 28% (+11) | 0% | **F14** 22% (+17) | 0% |
| Qwen3-4B-Dense | **F35** 52% (+23) | F14=28% | 0% | 0% | 0% | 0% | 0% | PROSE 22% | 0% | 0% | 0% | 0% | 0% |

---

## 9. Complete Catalog of All 39 Prompt Specs Evaluated (`F0`–`F36` + Optical)

| Spec ID | Family | Verdict | Wire Syntax & Empirical Takeaway |
|---|---|---|---|
| `F0_EN_PROSE` | Baseline | **Baseline** | Standard natural-language English specification paragraph with function signature and examples (the control condition). |
| `F1_WIRE_OP` | Early Structured (F1–F7) | **Early Test** | Compact opcode-style wire table mapping symbolic operation tags (IN, OUT, OP, ERR) to terse clauses. |
| `F2_EXEC_STUB` | Early Structured (F1–F7) | **Early Test** | Executable skeleton stub with inline TODO comments summarizing the required behavior. |
| `F3_HOARE_FORMAL` | Early Structured (F1–F7) | **Strong / Niche** | Formal Hoare-logic triple contract specifying explicit Preconditions, Postconditions, and Loop/State Invariants; strong on 1.76-bit Bonsai CL-81 (+7.4 pp) and Qwen3-14B. |
| `F4_SEXPR_AST` | Early Structured (F1–F7) | **Early Test** | Lisp-like S-expression abstract syntax tree encoding of types, branches, and return constraints. |
| `F5_MINJSON_NATIVE` | Early Structured (F1–F7) | **Exploratory (JS)** | Flat, minified JSON object with fn, sig, rules, invariants, and cases keys — exploratory +2.6 pp (p = 0.41, n.s.) across all 15 local JS models (+20.4 pp on an earlier 3-model subset, cluster p = 0.375). |
| `F6_MATRIX_GATE` | Early Structured (F1–F7) | **Early Test** | Tabular truth-gate / condition-action matrix mapping input predicates to output states. |
| `F7_SIGIL_PACK` | Early Structured (F1–F7) | **Early Test** | Dense ASCII sigil-prefixed line format (&, !, ?, ->) compressing constraints into minimal tokens. |
| `F8_ALGEBRA_IR` | Exotic / Ultra-Compressed (F8–F15) | **Failed / Avoid** | Unicode mathematical-symbol algebra IR (∀, ∃, ⇒, ¬). Severely fragmented BPE tokenizers (1.72 ch/tok) and starved semantic experts (~50% collapse). |
| `F9_MICROCODE_IR` | Exotic / Ultra-Compressed (F8–F15) | **Failed / Avoid** | Alien ultra-compressed microcode shorthand (REG/OP/JMP style). Worst performer in the study (~37.5%) — proved over-compression destroys comprehension. |
| `F10_BITPACK_U64` | Exotic / Ultra-Compressed (F8–F15) | **Failed / Avoid** | Packed uint64 hex flag masks and bitfield constraint tables. Cute but degraded comprehension (~62.5%) vs lossless human-readable ASCII. |
| `F11_TENSOR_COO` | Exotic / Ultra-Compressed (F8–F15) | **Failed / Avoid** | Sparse coordinate (COO) tensor representation of rule indices and dependencies (~62.5%). |
| `F12_CODEX_WILD` | Exotic / Ultra-Compressed (F8–F15) | **Experimental** | Wild card hybrid mixing pseudo-assembly labels, pipe-delimited contracts, and terse state checks. |
| `F13_PROLOG_HORN` | Exotic / Ultra-Compressed (F8–F15) | **Early Test** | First-generation Prolog Horn-clause prototype (later refined into the breakout F34_PROLOG_HORN_CLAUSES). |
| `F14_TRS_REWRITE` | Exotic / Ultra-Compressed (F8–F15) | **Top Winner** | Pure-ASCII Term-Rewriting System: PATTERN => ACTION rules, invariants, and explicit _\|_ forbidden list. Dominates Inkling-2-Mini (+16.7 pp Py, 90% TDD), SQL (3x), C++20, and Optical Vision (+10 pp). |
| `F14_PLUS_XML_CLEAN` | Exotic / Ultra-Compressed (F8–F15) | **Strong / Niche** | F14 TRS wrapped in clean semantic XML section tags (<spec>, <rules>, <forbid>) without stripping inline code comments. |
| `F15_CLAUDE_WILD` | Exotic / Ultra-Compressed (F8–F15) | **Failed / Avoid** | Stack-based macro-Forth RPN specification language. Fun orthogonal test, but too out-of-distribution (~50%). |
| `F16_XML_MINJSON_EXEC` | XML & Router Iterations (F16–F26) | **Iteration** | Combined XML envelopes with embedded MinJSON contracts and executable assertion blocks. |
| `F17_MINJSON_SEMANTIC` | XML & Router Iterations (F16–F26) | **Iteration** | MinJSON augmented with a plain-English semantic summary field to keep prose experts engaged. |
| `F18_TRS_XML` | XML & Router Iterations (F16–F26) | **Iteration** | Early XML-tagged TRS variant used to ablate tag overhead vs bare ASCII brackets. |
| `F19_HOARE_ASCII` | XML & Router Iterations (F16–F26) | **Iteration** | Pure-ASCII Hoare contract replacing Unicode logic glyphs with ASCII equivalents (ALL, EXISTS, =>). |
| `F20_XML_MINJSON_V2` | XML & Router Iterations (F16–F26) | **Iteration** | Refined XML + MinJSON schema with explicit starter-code preservation boundaries. |
| `F21_TRS_STATEFUL` | XML & Router Iterations (F16–F26) | **Iteration** | State-machine TRS explicitly tracking STATE_IN -> STATE_OUT transitions for stateful/agent tasks. |
| `F22_HOARE_ASCII_CLEAN` | XML & Router Iterations (F16–F26) | **Iteration** | Cleaned ASCII Hoare contract removing comment-ban instructions that had hurt code readability. |
| `F23_ROUTER_OPT_TRS` | XML & Router Iterations (F16–F26) | **Iteration** | First MoE-router-informed TRS designed from static embedding projections before live 48-layer tracing. |
| `F24_TRS_ADAPTIVE` | XML & Router Iterations (F16–F26) | **Iteration** | Category-adaptive TRS switching headers dynamically across algo, bugfix, refactor, and agent tasks. |
| `F25_TRS_CLEAN_SYS` | XML & Router Iterations (F16–F26) | **Iteration** | Minimal system-prompt TRS ablation testing zero system boilerplate vs explicit role framing. |
| `F26_TRS_SEMANTIC_ROUTER` | XML & Router Iterations (F16–F26) | **Top Winner (Frontier)** | Pure-ASCII [SIG]/[GOAL]/[R#] ~> transition spec + [FORBID]. Cuts frontier Poly8 thinking tokens on 15/19 reasoning tiers (14 Holm) and output on 17/20 (15 Holm) at -0.38 pp (95% CI [-1.25, +0.44]); underperforms Prose on complex local Track 1 tasks. |
| `F27_TRS_POLYGLOT_V3` | Frontier & Experimental (F27–F36) | **Strong / Niche** | Polyglot TRS calibrated for tight thinking budgets — beat Prose by +20.0 pp at b=384 thinking tokens on Inkling-2-Mini. |
| `F28_LANG_NATIVE_SPEC` | Frontier & Experimental (F27–F36) | **Top Winner** | Embeds the full contract inside native doc-comments (///, JSDoc, GoDoc) + typed stub + examples. Tied #1 on V2 Track 1 pilot (98.1%, within 1 pass of Prose 96.3%) and level with M_PLUS Markdown on CL-53 (67.2% excl. Swift truncation). |
| `F29_DIFF_PATCH_TRS` | Frontier & Experimental (F27–F36) | **Top Winner** | Separates [STARTER] from [DEFECT_CONSTRAINTS: MUST / MUST_NOT / PRESERVE]. Useful for starter-code bugfixes/refactors (small pooled diff-churn reduction); avoid on pure-dense Qwen2.5-Coder-14B Rust. |
| `F30_ULTRA_COMPACT_DENSE` | Frontier & Experimental (F27–F36) | **Strong / Niche** | Lossless ultra-compact pure-ASCII density stress test. Hit 94.4% Inkling Rust & 91.4% Muse CL-62, but lagged slightly on verbose multi-invariant Python. |
| `F31_HYBRID_NATIVE_TRS` | Frontier & Experimental (F27–F36) | **Strong / Niche** | Hybrid pairing a native language signature/docblock with compact inline TRS rewrite rules; tied #1 on Bonsai Py20 (+15.0 pp). |
| `F32_CONTRACT_IR_SSA` | Frontier & Experimental (F27–F36) | **Strong / Niche** | Static Single Assignment (SSA) intermediate-representation contract with numbered immutable bindings; won Qwen3-8B CL-62 Python (+16.1 pp, p = 0.0059). |
| `F33_ADVERSARIAL_SPEC_TEST` | Frontier & Experimental (F27–F36) | **Strong / Niche** | Spec framed around explicit adversarial edge-case assertions and counter-examples that candidate code must survive. |
| `F34_PROLOG_HORN_CLAUSES` | Frontier & Experimental (F27–F36) | **Top Winner** | Refined declarative Prolog Horn clauses (head :- guard1, guard2.). Pooled +12.9 pp (p = 0.0051) on 4B–8B models, #1 on React (+5.6 pp local), and tied #1 on Muse Tauri v2 (77.8%). |
| `F35_TABLE_TRUTH_MATRIX` | Frontier & Experimental (F27–F36) | **Strong / Niche** | Markdown condition-outcome truth table enumerating every input partition and edge case; #1 on Qwen3-4B CL-62 (+22.6 pp, p = 0.0007). |
| `F36_MATHEMATICAL_PIECEWISE` | Frontier & Experimental (F27–F36) | **Niche (Short Py)** | Pure-ASCII mathematical piecewise spec + invariant footer. +10.7 pp vs P_RAW on 4B–8B CL-53 (p=0.027; +2.5 pp vs M_PLUS Markdown, n.s.); underperforms Prose on complex local Track 1 (-13.9 to -26.9 pp) and increases Claude-Sonnet thinking (+15-17%). |
| `OPTICAL_PNG_BMP` | Multimodal Optical Vision | **Experimental** | Prompt text rendered into PNG vs uncompressed BMP images across 4 local VLM variants. All 232 PNG/BMP pairs produced 100% identical binary pass/fail outcomes; Optical F14 beat Optical Prose +10.0 pp (85% vs 75%) on Muse-Glimmer-VL. |
