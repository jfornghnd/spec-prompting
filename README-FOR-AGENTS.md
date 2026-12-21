# README-FOR-AGENTS.md — Sub-Agent Prompt Spec Routing Protocol

> **Audience:** Orchestrator agents, coding agents, and automated delegation pipelines.
> **Evidence Base:** `62,131` real-compiler/runtime verified runs · `25` models (6 labs) · `13` languages/frameworks · `39` prompt specs · `16/16` paired thinking-token/latency permutation tests `p <= 0.0275`.

---

## 1. Deterministic Routing Policy (`IF target_subagent, language => EMIT spec`)

```yaml
routing_policy:
  # Frontier Cloud Reasoning Sub-Agents
  google_helium_low_or_med:
    default: F28_LANG_NATIVE_SPEC          # Poly8 +2.1..+3.1pp, -9..-14% think; Helium-Low+F28 beats Helium-Med+Prose (2.83x fewer think tok)
    tauri_v2: F28_LANG_NATIVE_SPEC         # 100%, fastest (11.4s), shortest SLOC; alt F26 (24/24 across Low+Med, lowest think)
    bugfix_or_heldout: F29_DIFF_PATCH_TRS  # -20.5% think (p=0.0190), -17.4% output
    tip: "Prefer Helium-Low + F28 over Helium-Medium + Prose whenever accuracy target <= 95%."

  google_neon_low_or_med:
    default_efficiency: F26_TRS_SEMANTIC_ROUTER  # -8..-12% think, -10..-11% latency at 98-100%
    bugfix_rust: F29_DIFF_PATCH_TRS              # -16.0% think, -14.7% diff churn, 100% 0-warn rustc
    max_poly8_ceiling: F0_EN_PROSE               # 99-100% Poly8 accuracy ceiling (+1..2pp over structured)

  openai_gpt61_terra_low_or_med:
    default: F14_TRS_REWRITE               # Poly8 +3.2pp (Low) / +1.1pp (Med), -33..-50% think (p<=0.0018)
    tauri_v2: F14_TRS_REWRITE              # +16.7pp rescue (100% vs 83.3% Prose on BOTH Low & Med); alt F36/F28
    tip: "Prefer Terra-Low + F14/F34 over Terra-Medium + Prose (beats Med Prose by +1.1pp Poly8 & +16.7pp Tauri at 3.4x fewer think tok)."

  openai_gpt62_sol_low_or_med:
    default_medium: F26_TRS_SEMANTIC_ROUTER # Matches 95.8% Poly8 Prose while cutting think -35.6% (p=0.0001) & latency -13.1% (p=0.0003)
    default_low: F29_DIFF_PATCH_TRS         # 100% Core4 & Tauri, -13.6% output tokens; F14/F26 tie 93.8% Poly8

  # Local 26B-35B Sub-Agents
  muse_glimmer_15_30b_dense:
    poly8_and_tauri: F28_LANG_NATIVE_SPEC   # 81.2% Poly8 (+3.5pp), 77.8% Tauri (+11.1pp)
    pure_rust: F26_TRS_SEMANTIC_ROUTER      # 93.3% pooled vs 84.0% F28 (avoids F28 doc-comment mirroring)
    reasoning_low_or_med: F29_DIFF_PATCH_TRS # Low+F29 Rust 91.7% (+16.7pp) ties Med+Prose at 6.5x fewer reasoning chars; F26 cuts Py20 reasoning -26..-30% (p<=0.0006)
    optical_vlm: F14_TRS_REWRITE            # 85.0% vs 75.0% optical Prose (+10.0pp); PNG == BMP 100%

  gemma4_26b_a4b_moe:
    python: F29_DIFF_PATCH_TRS              # +11.7pp
    rust: F26_TRS_SEMANTIC_ROUTER           # 100% Rust6, 100% 0-warn CL-19 (avoids F28 doc-mirroring)
    js: F5_MINJSON_NATIVE                   # +27.8pp
    sql: F14_TRS_REWRITE                    # 2.67x Prose
    poly8: F34_PROLOG_HORN_CLAUSES          # +2.8pp

  inkling_2_mini_and_variants:
    default_zero_think_and_tdd: F14_TRS_REWRITE # +16.7pp Py, 90% 3-turn TDD, 3x SQL, +4.2..+9.7pp Poly8, +11.1pp Tauri
    swift_python: F29_DIFF_PATCH_TRS        # 76.7% (95% pass@3)
    tight_think_384: F27_TRS_POLYGLOT_V3    # +20.0pp at b=384
    deep_think_2048_or_rust: F28_LANG_NATIVE_SPEC # 85.0% at b=2048; 94.4% Rust

  qwen4_35b_a3b_moe:
    rust: F29_DIFF_PATCH_TRS                # 100% (+33.3pp)
    sql: F14_TRS_REWRITE                    # +11.1pp
    poly8: F0_EN_PROSE                      # Prose leads zero-think Poly8 (+2.1pp); F26/F36 win clean hygiene

  # Quantized, Pure Dense, Small Edge & Hybrid SSM
  ternary_1_76bit_bonsai_27b:
    default: F26_TRS_SEMANTIC_ROUTER        # +15.0pp Py20, +16.7pp Rust6 (matches full 4-bit 27B); alt F3_HOARE (+7.4pp CL-81)

  pure_dense_12b_to_27b:
    default_safe: F28_LANG_NATIVE_SPEC      # Architecture-safe across Dense & MoE
    alt_workhorse: F26_TRS_SEMANTIC_ROUTER  # +6.9pp Gemma-4-12B Poly8, +8.1pp CL-62
    forbid_on_pure_dense_rust: F29_DIFF_PATCH_TRS # -33.3pp on Qwen2.5-Coder-14B Rust (44.4pp MoE-vs-Dense swing!)

  edge_dense_4b_to_8b:
    default: F36_MATHEMATICAL_PIECEWISE     # +17.20pp pooled CL-62 (p=0.0002), +24.2pp Gemma-4-E4B; Prose ranked 15/15 on all 3 models!
    alt: F34_PROLOG_HORN_CLAUSES            # +12.90pp pooled (p=0.0051)

  hybrid_mamba2_ssm_zero_think:
    compact_single_fn: F26_TRS_SEMANTIC_ROUTER # +4.9pp CL-81
    long_multi_constraint: F0_EN_PROSE      # Keep Prose if <think> is disabled (recurrent state compression boundary)
```

---

## 2. Five Causally Proven Spec-Authoring Laws (DO NOT VIOLATE)

Violating any of these five rules causes `-10` to `-70 pp` accuracy cliffs:

1. **100% Pure ASCII Only:** Never emit Unicode logic/math glyphs (`∀`, `∃`, `⇒`, `¬`, `≤`, `≠`). Use `ALL`, `EXISTS`, `=>`, `NOT`, `<=`, `!=`. Unicode fragments BPE tokenizers (`1.72 ch/tok`) and collapsed accuracy to `~50%` (`F8`).
2. **100% Lossless Construction (No Small-Model Paraphrasing):** Never ask a small model to rewrite prose into a spec (`D5` dropped `-12.5` to `-27.5 pp` by dropping edge cases). Emit specs deterministically from schemas/AST/tests or from a frontier lead agent.
3. **Closed-World Forbidden-List Law (Causally Proven, `0/5 -> 5/5`, `p = 0.0156`):** Whenever a spec includes a `[FORBID]`, `_|_`, or `MUST_NOT` slot, models treat it as *exhaustive*. Mirror **every** negative constraint/ban into that slot even if already implied in a rule body.
4. **Sequential Rule-Order Literalism (Causally Proven, `3/5 -> 5/5`):** Models compile numbered rules `R1..Rn` top-to-bottom as literal control flow. Always hoist empty-input, null, and boundary base-case guards to `R1` at the top.
5. **Never Ban Inline Comments:** Instructions like "no comments" hurt reasoning/quality without improving pass rates.

### Hard Anti-Patterns (When to Keep English Prose)
- **Local Zero-Think `Three.js` / 3D Spatial Geometry:** Keep English prose (`-11.7 pp` local drop under symbolic compression; frontier cloud hits `100%` either way).
- **Pure Dense Rust Coders (`Qwen2.5-Coder-14B`) + `F29`:** Never emit synthetic `F29` tags (`-33.3 pp`); emit `F28` (native `///` doc comments) instead.
- **Zero-Think Hybrid Mamba-2 SSM (`Nemotron-Cascade-3`) on long specs:** Keep English prose unless `<think>` is enabled.
- **Over-Compressed / Alien Formats (`F8`, `F9`, `F10`, `F11`, `F15`):** Avoid microcode, uint64 bitmasks, COO tensors, and Forth RPN (`37.5%–62.5%`).

---

## 3. Verbatim Wire Templates (Emit Ready-to-Use)

### `F28_LANG_NATIVE_SPEC` (Universal Frontier & Polyglot Default)
```rust
/// <1-line crisp intent>
///
/// # Contract
/// - <Guard 1: empty/null/boundary base case>
/// - <Rule 2: exact deterministic behavior>
/// - <Invariant & forbidden behavior: no panic, no overflow, exact types>
///
/// # Examples
/// - fn_name(input_1) == expected_1
/// - fn_name(edge_input) == expected_edge
pub fn fn_name(args...) -> ReturnType {
    todo!()
}
```
*(Adapt comment syntax natively per language: `"""..."""` Python, `/** ... */` TS/JS/React/Java, `//` Go/C++, `--` SQL/PostgreSQL, `#` Bash.)*

### `F26_TRS_SEMANTIC_ROUTER` (Safest 12B–30B Local, Pure Rust & `GPT-6.2-Sol-Medium`)
```text
[INTENT] <1-line plain-English goal + target language/edition>
[SIG] <exact function/command/query signature>
[RULES]
  R1: <empty/null/boundary guard> => <exact return/action>
  R2: <condition> => <exact transition>
  R3: <condition> => <exact transition>
[INVARIANTS] <ordering | tie-breaking | complexity | purity>
[FORBID] <ALL negative constraints mirrored here, pipe-delimited>
[EXAMPLES] <2-3 compact input => output assertions>
```

### `F14_TRS_REWRITE` (`GPT-6.1-Terra`, `Inkling-2-Mini`, SQL, C++20, TDD, Optical)
```text
SPEC <fn_name> :: <exact signature>
RULES:
  R1: <base_case_pattern> => <result>
  R2: <pattern> => <action>
  R3: <pattern> => <action>
INV: <invariants>
_|_: <exhaustive forbidden behaviors>
EX: <input> => <output>
```

### `F29_DIFF_PATCH_TRS` (Bugfixes, Refactors, Minimal Churn, Low-Effort Reasoning)
```text
[TARGET] <exact signature>
[STARTER]
<starter code verbatim>
[DEFECT_CONSTRAINTS]
  MUST:     <exact missing/fixed behaviors>
  MUST_NOT: <exhaustive forbidden regressions/panics>
  PRESERVE: <existing API/invariants not to break>
[TRANSITIONS]
  R1: <guard> => <output>
  R2: <case> => <output>
```

### `F36_MATHEMATICAL_PIECEWISE` (4B–8B Edge Sub-Agents: `+17` to `+24 pp`)
```text
SPEC <fn_name>(<typed_args>) -> <return_type>
PIECEWISE:
  CASE <base_guard>       => <exact_value>
  CASE <predicate_1>      => <exact_formula_or_action>
  CASE <predicate_2>      => <exact_formula_or_action>
  OTHERWISE               => <default_action>
INVARIANT: <exhaustive constraints & forbidden behaviors>
```

---

## 4. Complete `25 × 13` Empirical Lookup Matrix (`325 / 325` Cells)

*Cell format: `**SPEC** rate% (+Δpp)` for accuracy wins · `**SPEC** rate% (-X%t)` for Pareto thinking-token wins at tied accuracy · `PROSE rate%` when English Prose won · `SPEC=rate%` for exact ties.*

| Model (Tier) | Python | Rust | Tauri v2 | C++20 | Go | TypeScript | React | Three.js | PostgreSQL | Java 21 | Bash 5 | JavaScript | SQLite SQL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Neon-Medium | **F29** 100% (-18%t) | **F29** 100% (-9%t) | F26=100% | **F34** 100% (-18%t) | **F26** 100% (-10%t) | PROSE 100% | **F34** 100% (-4%t) | F34=100% | **F36** 100% (-2%t) | **F34** 100% (-17%t) | **F34** 100% (-25%t) | **F29** 100% (-20%t) | **F14** 100% (-5%t) |
| Neon-Low | **F26** 100% (-8%t) | **F26** 100% (-15%t) | F14=100% | **F26** 100% (-5%t) | **F34** 100% (-18%t) | PROSE 92% | **F14** 100% (-10%t) | **F14** 100% (-12%t) | **F34** 100% (-2%t) | **F34** 100% (-17%t) | **F14** 100% (-22%t) | **F29** 100% (-29%t) | **F29** 100% (-3%t) |
| Helium-Medium | **F14** 100% (-11%t) | **F29** 100% (-19%t) | F36=100% | **F26** 100% (+8) | **F14** 100% (-4%t) | **F36** 75% (+17) | **F26** 100% (-10%t) | **F26** 100% (-17%t) | **F28** 100% (-5%t) | **F14** 100% (-18%t) | **F28** 100% (+8) | **F26** 100% (-23%t) | **F14** 100% (-4%t) |
| Helium-Low | **F26** 100% (-7%t) | **F28** 100% (-15%t) | **F26** 100% (-3%t) | **F26** 100% (-16%t) | **F34** 100% (-22%t) | **F28** 58% (+8) | **F26** 100% (-36%t) | **F36** 100% (-25%t) | **F34** 100% (-8%t) | **F34** 100% (-10%t) | **F28** 100% (+8) | **F29** 100% (-38%t) | **F26** 100% (-8%t) |
| GPT-6.2-Sol (Medium) | **F14** 100% (-52%t) | **F29** 100% (-57%t) | **F26** 100% (+17) | **F14** 100% (-63%t) | **F34** 100% (-58%t) | **F26** 67% (-42%t) | **F34** 100% (-48%t) | **F26** 100% (-74%t) | **F26** 100% (-84%t) | **F26** 100% (-59%t) | **F14** 100% (-22%t) | **F26** 100% (-18%t) | **F29** 100% (-12%t) |
| GPT-6.2-Sol (Low) | F29=100% | F26=100% | F28=100% | F28=100% | F26=100% | F28=50% | F26=100% | F36=100% | F14=100% | F28=100% | F14=100% | F5=100% | F14=100% |
| GPT-6.1-Terra (Medium) | **F26** 100% (-27%t) | **F29** 100% (-70%t) | **F36** 100% (+17) | **F26** 100% (-45%t) | **F26** 100% (-34%t) | **F36** 50% (-39%t) | **F28** 100% (-44%t) | **F34** 100% (-56%t) | **F36** 100% (+8) | **F36** 100% (-39%t) | **F14** 100% (-45%t) | **F26** 100% (-2%t) | **F28** 100% (-40%t) |
| GPT-6.1-Terra (Low) | PROSE 100% | F29=100% | **F28** 100% (+17) | **F28** 100% (-69%t) | **F34** 100% (-67%t) | **F26** 50% (-69%t) | **F26** 100% (-60%t) | F26=100% | F26=100% | **F14** 100% (-67%t) | **F34** 100% (+25) | **F26** 100% (-23%t) | **F28** 100% (-28%t) |
| Muse-Glimmer-1.5-30B | **F26** 98% (+5) | **F26** 89% (+6) | **F28** 78% (+11) | **F36** 100% (+6) | **F14** 100% (+6) | PROSE 56% | F28=100% | F14=94% | **F28** 72% (+6) | PROSE 78% | **F14** 61% (+22) | **F5** 89% (+17) | **F28** 44% (+11) |
| Gemma-4-26B-A4B | **F29** 72% (+12) | **F28** 100% (+11) | PROSE 50% | **F26** 89% (+28) | **F34** 78% (+17) | PROSE 22% | **F34** 72% (+6) | PROSE 83% | **F34** 56% (+11) | **F36** 67% (+11) | F34=22% | **F14** 50% (+28) | **F14** 44% (+28) |
| Qwen4-35B-A3B | F26=47% | **F29** 100% (+33) | F26=39% | F26=72% | PROSE 56% | **F36** 50% (+22) | PROSE 94% | **F26** 94% (+6) | **F36** 61% (+11) | **F14** 61% (+17) | **F36** 39% (+17) | PROSE 50% | **F14** 33% (+11) |
| Inkling-2-Mini (Stock) | **F14** 75% (+17) | **F30** 94% (+22) | **F14** 44% (+11) | F36=72% | **F28** 56% (+33) | **F34** 17% (+6) | **F34** 94% (+11) | **F26** 89% (+6) | **F14** 44% (+17) | PROSE 22% | F26=22% | **F5** 56% (+22) | **F14** 33% (+22) |
| Swift-Inkling-2-Mini | **F29** 77% (+10) | **F26** 83% (+17) | F34=39% | F28=61% | **F36** 67% (+33) | **F34** 44% (+33) | **F14** 94% (+6) | F14=89% | **F36** 44% (+11) | F34=39% | PROSE 33% | **F26** 50% (+6) | **F27** 33% (+16) |
| Zero-Cool-Mini | **F5** 62% (+13) | PROSE 89% | F26=28% | **F14** 67% (+11) | **F36** 50% (+17) | **F28** 22% (+6) | **F14** 100% (+50) | **F14** 83% (+11) | **F14** 61% (+17) | **F36** 22% (+11) | PROSE 22% | **F5** 44% (+11) | **F30** 11% (+6) |
| Qwen3.8-27B-Base | PROSE 68% | **F14** 83% (+11) | PROSE 61% | PROSE 72% | **F36** 61% (+17) | **F14** 28% (+6) | **F28** 83% (+6) | **F14** 89% (+6) | **F26** 61% (+6) | **F36** 56% (+17) | **F36** 50% (+22) | F28=56% | F3=22% |
| Qwen3.8-27B-Coder | **F26** 86% (+8) | F29=89% | PROSE 61% | **F36** 72% (+11) | **F34** 72% (+17) | F14=28% | PROSE 94% | PROSE 89% | **F28** 67% (+11) | **F14** 67% (+22) | **F26** 39% (+17) | **F14** 56% (+17) | F28=11% |
| Ternary-Bonsai-2.5-27B | **F26** 53% (+15) | **F26** 83% (+17) | PROSE 39% | **F34** 67% (+22) | F36=39% | PROSE 17% | **F34** 67% (+6) | PROSE 72% | **F28** 44% (+11) | **F28** 33% (+11) | **F34** 39% (+22) | **F28** 44% (+11) | **F3** 11% (+6) |
| GPT-OSS-20B-MoE | **F29** 33% (+7) | **F26** 67% (+6) | F14=22% | **F26** 56% (+17) | **F28** 28% (+11) | F26=17% | PROSE 44% | **F26** 44% (+6) | **F28** 33% (+6) | F14=22% | F14=6% | PROSE 33% | 0% |
| Nemotron-Cascade-3-30B | **F29** 17% (+8) | PROSE 61% | F14=6% | F14=33% | **F28** 28% (+22) | 0% | **F36** 22% (+6) | F36=56% | F28=22% | PROSE 6% | **F28** 6% (+6) | F29=22% | 0% |
| Gemma-4-12B-Dense | **F26** 82% (+8) | F28=67% | PROSE 17% | **F26** 56% (+17) | **F28** 39% (+17) | F36=11% | **F14** 44% (+28) | **F28** 50% (+22) | F26=56% | **F26** 50% (+11) | **F34** 11% (+11) | F5=28% | PROSE 17% |
| Qwen3-14B-Dense | **F3** 60% (+6) | **F14** 39% (+11) | PROSE 28% | **F34** 17% (+11) | **F26** 22% (+17) | **F28** 17% (+11) | **F36** 17% (+17) | PROSE 44% | **F14** 17% (+6) | F28=6% | 0% | F29=6% | 0% |
| Qwen2.5-Coder-14B | **F26** 2% (+2) | F28=61% | F26=17% | **F28** 39% (+22) | **F28** 11% (+11) | **F14** 11% (+6) | PROSE 28% | PROSE 33% | **F34** 17% (+6) | **F36** 6% (+6) | 0% | F29=6% | **F30** 6% (+6) |
| Qwen3-8B-Dense | **F32** 52% (+16) | **F29** 50% (+11) | 0% | **F14** 28% (+17) | **F34** 11% (+11) | 0% | **F14** 6% (+6) | F14=17% | **F14** 17% (+11) | **F36** 6% (+6) | 0% | 0% | 0% |
| Gemma-4-E4B-Dense | **F36** 64% (+24) | F14=44% | PROSE 33% | **F26** 28% (+11) | **F26** 28% (+6) | **F28** 17% (+17) | PROSE 11% | PROSE 33% | PROSE 33% | **F36** 28% (+11) | 0% | **F14** 22% (+17) | 0% |
| Qwen3-4B-Dense | **F35** 52% (+23) | F14=28% | 0% | 0% | 0% | 0% | 0% | PROSE 22% | 0% | 0% | 0% | 0% | 0% |

---

## 5. Delegation Economics Quick Reference

| Substitution Pattern | Accuracy Delta | Token / Latency Savings | Significance |
|---|---:|---:|---:|
| **`Helium-Low + F28`** vs `Helium-Medium + Prose` (`Poly8`) | **`+2.1 pp`** (`94.8%` vs `92.7%`) | **`-64.7%` think (`2.83×`), `-37.6%` lat** | `p = 0.0014` |
| **`GPT-6.1-Terra-Low + F14/F34`** vs `Terra-Medium + Prose` (`Poly8` / `Tauri`) | **`+1.1 pp`** / **`+16.7 pp`** | **`-72%` think (`3.4×`), `-11.3%` lat** | `p = 0.0018` |
| **`GPT-6.2-Sol-Medium + F26`** vs `Sol-Medium + Prose` (`Poly8`) | **`0.0 pp`** (`95.8%` tie) | **`-35.6%` think, `-13.1%` lat** | `p = 0.0001` |
| **`Muse-Glimmer-30B low + F29`** vs `medium + Prose` (`Rust6`) | **`0.0 pp`** (`91.7%` tie) | **`-84.6%` reason chars (`6.5×`), `-59%` lat** | `p = 0.0001` (Py20 `F26`) |
| **`Gemma-4-E4B + F36`** vs `E4B + Prose` (`CL-62 Py`) | **`+24.2 pp`** (`64.5%` vs `40.3%`) | `1.60×` pass rate (4.5B edge) | `p = 0.0004` |
| **`Ternary-Bonsai-27B (1.76b) + F26`** vs `4-bit Qwen3.8-27B + Prose` (`Rust6`) | **`+11.1 pp`** (`83.3%` vs `72.2%`) | `~1.7×` smaller VRAM footprint | `p = 0.0534` (Py20) |
