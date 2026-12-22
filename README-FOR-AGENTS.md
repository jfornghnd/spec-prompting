# README-FOR-AGENTS.md — Sub-Agent Prompt Spec Routing Protocol

> **Audience:** Orchestrator agents, coding agents, and automated delegation pipelines.
> **Evidence Base:** `74,464` real-compiler/runtime verified runs · `37` model tiers (4 frontier labs + 17 local models) · `13` languages/frameworks · `39` prompt specs · V2 realistic multi-file delegation & parity-verified `CL-53`.

---

## 1. Evidence-Based Routing Policy (`IF target_subagent, task_type => EMIT spec`)

```yaml
routing_policy:
  # 1. Frontier Cloud Reasoning Sub-Agents (Within-Effort Efficiency Wins — All 4 Labs)
  frontier_polyglot_default:
    google_neon_and_helium: F26_TRS_SEMANTIC_ROUTER  # or F28_LANG_NATIVE_SPEC (-8% to -14% think, -5% to -10% output, matched acc)
    openai_gpt62_sol_med:   F26_TRS_SEMANTIC_ROUTER  # -35.6% think (p=0.0001), -14.7% output, -13.1% latency at 95.8% tie
    openai_gpt61_terra:     F14_TRS_REWRITE          # or F26 (-33% to -68% think, p<=0.0003; 100% Tauri v2 vs 83.3% Prose)
    xai_grok_47_and_46:     F26_TRS_SEMANTIC_ROUTER  # -24% to -29% think (p<=0.0008), -22% output, -8% to -16% billed USD cost
    anthropic_opus_56:      F26_TRS_SEMANTIC_ROUTER  # -20% to -24% think (p=0.0001), -8% to -9% output, -8% to -10% latency at exact 95.8% tie
    anthropic_sonnet_56:    F26_TRS_SEMANTIC_ROUTER  # -13% to -16% think (p<=0.0044), -7% to -8% output; AVOID F36 (+15-17% think!)
    bugfix_minimal_churn:   F29_DIFF_PATCH_TRS       # lowest diff churn on starter-code repairs
    tauri_v2_caveat:        F0_EN_PROSE              # or F26/F28 (structured specs increase thinking tokens on dense Tauri IPC contracts)

  # 2. Lead-to-Local Delegation From Messy Real-World Issues / Short Chats (V2 Track 2)
  messy_issue_to_local_subagent:
    default: FRONTIER_LEAD_SPEC  # +19.4 pp (D1 Markdown) to +23.6 pp (D3 ASCII Spec), p <= 0.0042 vs D0 Direct (55.6%)
    anti_leak_rule: "Lead must emit behavior/interface contract only — NEVER paste solution code."

  # 3. Complex Multi-Part Single-File Specs (V2 Track 1)
  complex_multipart_python:
    default: F28_LANG_NATIVE_SPEC  # or M+ Expanded Markdown (tied 98.1% vs flat F26/E5 85.2% and F36 70.4%)

  # 4. Small / Quantized Local Models on Complete Single-Function Specs
  small_dense_4b_to_8b_python:
    default: F36_MATHEMATICAL_PIECEWISE  # or F26 (+14.5 to +18.2 pp on v1 53-clean-task subset; see clean CL-53 table)
  ternary_1_76bit_bonsai_27b:
    default: F26_TRS_SEMANTIC_ROUTER     # exploratory +15.0 pp Py20, +16.7 pp Rust6 vs Prose
  pure_dense_12b_to_30b_polyglot:
    default: F28_LANG_NATIVE_SPEC        # or complete prose; avoid F29 on Qwen2.5-Coder-14B Rust; use F26 on Muse/Gemma-4 pure Rust
  local_threejs_or_nothink_ssm:
    default: F0_EN_PROSE                 # keep complete English prose (-11.7 pp drop on local Three.js under symbolic compression)
```

---

## 2. Five Causally Proven Spec-Authoring Laws (DO NOT VIOLATE)

1. **100% Pure ASCII Only:** Never emit Unicode logic/math glyphs (`∀`, `∃`, `⇒`, `¬`, `≤`, `≠`). Use `ALL`, `EXISTS`, `~>`, `NOT`, `<=`, `!=`. Unicode fragments BPE tokenizers and collapsed accuracy to `~50%` (`F8`).
2. **100% Lossless Construction (No Small-Model Paraphrasing):** Never ask a small model to rewrite prose into a spec (`D5` dropped `-12.5` to `-27.5 pp` by dropping edge cases). Emit specs deterministically or from a frontier lead agent.
3. **Closed-World Forbidden-List Law (Causally Proven, `0/5 -> 5/5`, `p = 0.0156`):** Whenever a spec includes `[FORBID]`, `_|_`, `MUST_NOT`, or `NOT_EXISTS`, models treat it as exhaustive. Mirror **every** negative constraint/ban into that slot (without doubled negatives like `Do not: do not ...`).
4. **Sequential Rule-Order Literalism (Causally Proven, `3/5 -> 5/5`):** Models compile numbered rules `R1..Rn` top-to-bottom as literal control flow. Always hoist empty-input, null, and boundary guards to `R1`.
5. **Never Ban Inline Comments:** Instructions like "no comments" hurt reasoning/quality without improving pass rates.

---

## 3. Verbatim Wire Templates & System Legends (Auto-Generated From `formats/renderers.py`)

*Every template and system legend below is auto-generated directly from `formats/renderers.py` (`FORMAT_REGISTRY`) on an identical sample task so wire syntax never drifts from the evaluated code. For non-Python languages, replace `Python3` in the system legend with the target language/edition (see `adapt_sys_for_lang` in `formats/`).*

### `F26_TRS_SEMANTIC_ROUTER` — Cross-Lab Frontier Efficiency Workhorse & Safe 12B–30B Local Default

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
[R1] raw_pct <= 0 or math.isnan(raw_pct) ~> return 0.0
[R2] vip is True ~> add 0.05 to raw_pct / 100.0 before clamping
[R3] otherwise ~> clamp to [0.0, 0.50] and round to 4 decimals
///
[INV] Always returns a finite float in [0.0, 0.50]
[CRIT] raw_pct = 50.0, vip = True -> 0.5
[FORBID] Raise on negative inputs
[FORBID] Return values > 0.50
[STEPS] O(1)
[REDUCE_EX] normalize_discount(10.0, True) ~>* 0.15
/// [REDUCE] normalize_discount
```

### `F28_LANG_NATIVE_SPEC` — Language-Native Docstring Spec (Tied #1 on V2 Complex Python Track 1; Universal Polyglot)

**System prompt legend (exact):**
```text
The spec is written natively in Python3: its comments and doc comments are the contract. GOAL = purpose, ARG/param = input, RETURNS = return value, RULE Rn: when cond -> act = mandatory, INV = invariant, EDGE = edge case that must hold exactly, FORBID = never do, COST = complexity bound. The example asserts must pass.
KIND algo: write fn from scratch | bugfix: repair BASE until it meets the spec | refactor: evolve BASE (v1) into the spec; spec overrides v1 | agent: write fn using the API class in BASE; that class is predefined, never alter it.
Emit ONLY complete runnable Python3 code with the exact signature.
```

**User prompt payload (exact):**
```text
# TARGET: Python3 | KIND: algo | Write fn from scratch.
# RULE R1: when raw_pct <= 0 or math.isnan(raw_pct) -> return 0.0
# RULE R2: when vip is True -> add 0.05 to raw_pct / 100.0 before clamping
# RULE R3: when otherwise -> clamp to [0.0, 0.50] and round to 4 decimals
# INV: Always returns a finite float in [0.0, 0.50]
# EDGE: raw_pct = 50.0, vip = True -> 0.5
# FORBID: Raise on negative inputs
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
[R1] raw_pct <= 0 or math.isnan(raw_pct) ~> return 0.0
[R2] vip is True ~> add 0.05 to raw_pct / 100.0 before clamping
[R3] otherwise ~> clamp to [0.0, 0.50] and round to 4 decimals
NF! Always returns a finite float in [0.0, 0.50]
CRIT raw_pct = 50.0, vip = True -> 0.5
_|_ Raise on negative inputs
_|_ Return values > 0.50
STEPS O(1)
normalize_discount(10.0, True) ~>* 0.15
REDUCE normalize_discount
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
MUST [R1] when raw_pct <= 0 or math.isnan(raw_pct) : return 0.0
MUST [R2] when vip is True : add 0.05 to raw_pct / 100.0 before clamping
MUST [R3] when otherwise : clamp to [0.0, 0.50] and round to 4 decimals
MUST_NOT Raise on negative inputs
MUST_NOT Return values > 0.50
PRESERVE the signature and every STARTER behaviour not contradicted by a MUST line
///
[INVARIANTS]
INV Always returns a finite float in [0.0, 0.50]
///
[VERIFY]
EDGE raw_pct = 50.0, vip = True -> 0.5
COST O(1)
normalize_discount(10.0, True) => 0.15
/// [EMIT] normalize_discount
```

### `F34_PROLOG_HORN_CLAUSES` — Declarative Prolog Horn-Clause Spec (Small Dense & Frontier Thinking Cuts)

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

rule(r1, 'raw_pct <= 0 or math.isnan(raw_pct)') :- action('return 0.0').
rule(r2, 'vip is True') :- action('add 0.05 to raw_pct / 100.0 before clamping').
rule(r3, 'otherwise') :- action('clamp to [0.0, 0.50] and round to 4 decimals').

invariant('Always returns a finite float in [0.0, 0.50]').
edge_case('raw_pct = 50.0, vip = True -> 0.5').
:- forbid('Raise on negative inputs').
:- forbid('Return values > 0.50').
verify('normalize_discount(10.0, True)', '0.15').

?- compile_to_python('normalize_discount').
```

### `F36_MATHEMATICAL_PIECEWISE` — Pure-ASCII Mathematical Piecewise Spec (4B–8B Small Dense Python; Avoid on Sonnet-5.6)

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
  | [R1] return 0.0   IF  raw_pct <= 0 or math.isnan(raw_pct)
  | [R2] add 0.05 to raw_pct / 100.0 before clamping   IF  vip is True
  | [R3] clamp to [0.0, 0.50] and round to 4 decimals   IF  otherwise
}

FORALL reachable_state : Always returns a finite float in [0.0, 0.50]
BOUNDARY               : raw_pct = 50.0, vip = True -> 0.5
NOT_EXISTS execution   : Raise on negative inputs
NOT_EXISTS execution   : Return values > 0.50
EVAL normalize_discount(10.0, True)  ===  0.15
```


---

## 4. All-4-Lab Frontier Poly8 Within-Effort Efficiency Matrix (`F26` vs. Complete Prose)

| Frontier Tier (Poly8, 48 Tasks) | `F26` vs Prose Acc | Thinking Δ (p) | Total Output Δ (p) | Latency Δ (p) | Billed Cost Δ (p) | Sig Think Down / 5 |
|---|---:|---:|---:|---:|---:|---:|
| Neon-Medium (Frontier) | 97.9% vs 100.0% | **-7.7%** (`p=0.0205`) | **-7.2%** (`p=0.004`) | -5.3% (`p=0.146`) | — | `2/5` |
| Neon-Low (Frontier) | 97.9% vs 99.0% | **-7.7%** (`p=0.0024`) | **-4.7%** (`p=0.008`) | -11.0% (`p=0.001`) | — | `3/5` |
| Helium-Medium (Frontier) | 94.8% vs 92.7% | **-12.1%** (`p=0.0001`) | **-9.7%** (`p=0.000`) | -7.2% (`p=0.311`) | — | `4/5` |
| Helium-Low (Frontier) | 92.7% vs 92.7% | **-13.6%** (`p=0.0014`) | **-7.9%** (`p=0.000`) | -9.7% (`p=0.005`) | — | `4/5` |
| GPT-6.2-Sol-Medium (Frontier) | 95.8% vs 95.8% | **-35.6%** (`p=0.0001`) | **-14.7%** (`p=0.000`) | -13.1% (`p=0.000`) | — | `5/5` |
| GPT-6.2-Sol-Low (Frontier) | 93.8% vs 93.8% | **+0.0%** (`p=1.0000`) | **+0.7%** (`p=0.723`) | -1.6% (`p=0.304`) | — | `0/5` |
| GPT-6.1-Terra-Medium (Frontier) | 89.6% vs 92.7% | **-33.5%** (`p=0.0003`) | **-9.1%** (`p=0.000`) | -8.0% (`p=0.000`) | — | `5/5` |
| GPT-6.1-Terra-Low (Frontier) | 90.6% vs 90.6% | **-68.1%** (`p=0.0001`) | **-8.6%** (`p=0.000`) | -5.8% (`p=0.004`) | — | `5/5` |
| Grok-4.7-Medium (Frontier) | 94.7% vs 91.7% | **-23.9%** (`p=0.0001`) | **-22.5%** (`p=0.000`) | -25.3% (`p=0.000`) | -15.9% (p=0.000) | `5/5` |
| Grok-4.7-Low (Frontier) | 92.7% vs 91.7% | **-26.1%** (`p=0.0001`) | **-21.9%** (`p=0.000`) | -22.3% (`p=0.000`) | -11.7% (p=0.000) | `5/5` |
| Grok-4.6-Medium (Frontier) | 88.5% vs 89.6% | **-28.7%** (`p=0.0008`) | **-22.0%** (`p=0.000`) | -13.5% (`p=0.180`) | -8.0% (p=0.001) | `4/5` |
| Grok-4.6-Low (Frontier) | 82.3% vs 83.3% | **-62.7%** (`p=0.2126`) | **-8.3%** (`p=0.043`) | +7.2% (`p=0.708`) | -0.3% (p=0.788) | `0/5` |
| Claude-Opus-5.6-Medium (Frontier) | 95.8% vs 95.8% | **-19.9%** (`p=0.0001`) | **-7.7%** (`p=0.001`) | -8.4% (`p=0.001`) | -2.9% (p=0.175) | `4/5` |
| Claude-Opus-5.6-Low (Frontier) | 94.8% vs 95.8% | **-23.5%** (`p=0.0001`) | **-8.9%** (`p=0.001`) | -9.7% (`p=0.000`) | -3.8% (p=0.064) | `4/5` |
| Claude-Sonnet-5.6-Medium (Frontier) | 93.8% vs 97.9% | **-13.2%** (`p=0.0010`) | **-7.4%** (`p=0.000`) | -6.4% (`p=0.003`) | -2.6% (p=0.163) | `1/5` (up 1) |
| Claude-Sonnet-5.6-Low (Frontier) | 96.9% vs 96.9% | **-16.0%** (`p=0.0044`) | **-8.2%** (`p=0.000`) | -7.2% (`p=0.003`) | -1.5% (p=0.509) | `1/5` (up 1) |
| Claude-Opus-5.5-Medium (Frontier) | 95.8% vs 95.8% | **-5.8%** (`p=0.5554`) | **-6.0%** (`p=0.016`) | -6.1% (`p=0.031`) | -5.6% (p=0.023) | `1/5` |
| Claude-Opus-5.5-Low (Frontier) | 95.8% vs 94.8% | **-31.5%** (`p=0.0025`) | **-6.5%** (`p=0.000`) | -6.1% (`p=0.000`) | -0.2% (p=0.855) | `2/5` |
| Claude-Sonnet-5.5-Medium (Frontier) | 94.8% vs 95.8% | **+3.7%** (`p=0.6741`) | **-1.3%** (`p=0.520`) | -0.7% (`p=0.783`) | -1.1% (p=0.548) | `0/5` (up 1) |
| Claude-Sonnet-5.5-Low (Frontier) | 95.8% vs 95.8% | **+3.1%** (`p=0.7703`) | **+2.1%** (`p=0.365`) | +2.0% (`p=0.448`) | +6.6% (p=0.000) | `0/5` |

---

## 5. Complete `37 × 13` Highest-Observed Spec Matrix (Exploratory Reference)

*Important statistical note: each Poly8/Tauri cell has only `6` tasks. Across 17 local models on Poly8, picking `max(5 structured) - Prose` per cell produces `+3.2 pp` under random label shuffling (compared to `+2.3 pp` observed), and pooled local Poly8 slightly favors complete acceptance-spec prose (`34.1%` vs `31.4–32.6%`). Treat individual cells below as exploratory observations and rely on Section 1 & Section 4 for statistically validated routing decisions.*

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
