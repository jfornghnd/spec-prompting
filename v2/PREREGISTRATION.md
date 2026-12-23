# V2 Calibration Pilot Preregistration (Frozen Before Scoring)

**Date Frozen:** 2026-12-21  
**Workspace:** Isolated `v2/` directory (zero edits to v1 `bench/`, `formats/`, `runner/`, or `results/`).  
**Status:** Disposable Calibration Pilot — all pilot task IDs (`p1_01..p1_18`, `p2_bug_01..06`, `p2_feat_01..06`) are **permanently excluded** from any future V2 confirmatory benchmark.

---

## 1. Scientific Objectives

This calibration pilot implements the joint recommendations of `V2_FEEDBACK_GROK.md` and `V2_FEEDBACK_CODEX.md`:

1. **Isolate 4 distinct mechanisms in Track 1** using a 5-arm ladder with strict obligation parity and a single mechanical formal twin (`F36` vs `E5`):
   - `M - P`: Markdown layout vs continuous narrative prose (identical explicit clauses)
   - `M+ - M`: Explicit expansion of logically entailed edge cases (identical Markdown format)
   - `E5 - M+`: Ordered contract slotting (`[RULES]` / `[INV]` / `[FORBID]`) in plain English
   - `F36 - E5`: **Primary notation contrast** — pure-ASCII piecewise syntax vs mechanically twinned plain-English contract rendered from the **exact same ordered fact table**
2. **Test realistic sub-agent delegation in Track 2** on multi-file mini-repos starting from genuine short chat prompts and GitHub issues, with:
   - Identical shared **gold file packet** for direct workers and lead compilers (no retrieval privilege confound)
   - Declared **admissible-outcome grading** (no hidden arbitrary preference guessing)
   - Separate strata for **bug-with-symptom** vs **underspecified feature**
   - Missing practical controls included: **`LEAD_DIRECT`** (*why delegate?*) and **`D0_RETRY`** (budget-matched visible-test retry — *why compile instead of retry?*), plus **`SCHEMA_E5`** (*isolates expansion vs lead-compiler fidelity*)
   - Strict **anti-solution-paste audit** on every compiled handoff
3. **Avoid the frontier-ceiling false negative:** Calibrate Wave 1 on **both** a local 30B worker (`Muse-Glimmer-1.5-30B` on `local-sglang`, `low` effort) **and** two independent frontier pairs (`Neon-Low` lead + `Helium-Low` worker; `GPT-6.2-Sol-Medium` lead + `GPT-6.1-Terra-Low` worker).

---

## 2. Models & Roles (Wave 1 Pilot)

| Role | Model Tag | Backend | Effort |
|---|---|---|---|
| **Local Worker** | `Muse-Glimmer-1.5-30B-Low` | SGLang (`local-sglang`) | `low` |
| **Frontier Pair A — Lead** | `Neon-Low` | `agy` CLI (`Gemini Neon (Low)`) | `low` |
| **Frontier Pair A — Worker** | `Helium-Low` | `agy` CLI (`Gemini Helium (Low)`) | `low` |
| **Frontier Pair B — Lead** | `GPT-6.2-Sol-Medium` | `codex` CLI (`gpt-6.2-sol`) | `medium` |
| **Frontier Pair B — Worker** | `GPT-6.1-Terra-Low` | `codex` CLI (`gpt-6.1-terra`) | `low` |

- **Track 1 Workers:** `Muse-Glimmer-1.5-30B-Low`, `Helium-Low`, `GPT-6.1-Terra-Low` (1 primary trial per arm × 18 tasks = 90 calls/worker).
- **Track 2 Delegation:**
  - Two independent frozen leads (`Neon-Low` and `GPT-6.2-Sol-Medium`) each compile each task's `D1`, `D2`, `D3` handoff **once** (frozen artifact, logged with `handoff_id` and full lead tokens/thinking).
  - Workers (`Muse-Glimmer-1.5-30B-Low`, `Helium-Low`, `GPT-6.1-Terra-Low`) execute `D0`, `D0_RETRY`, `SCHEMA_E5`, plus Pair A's and Pair B's frozen handoffs (`D1`, `D2`, `D3`), alongside `LEAD_DIRECT` for both leads.

---

## 3. Hard Harness & Calibration Gates (Pre-Committed)

### Gate A — Pre-Scoring Instrument Gate (Must Pass 100% Before Any Model Call)
1. `100%` of reference solutions pass their graders across **3 independent repeats** (`0%` flakiness).
2. `100%` of faulty starters / broken variants fail their intended checks.
3. Fact-parity & negative-control validator passes `100%` of tasks:
   - `100%` pure ASCII in `F36`
   - Zero signature scraping from reference code
   - Zero invented complexity strings (`O(n)`) absent from the obligation ledger
   - Zero literal overlap between public examples and hidden test inputs
   - Negative-control self-tests confirm validator rejects flipped inequalities, dropped negations, swapped rule order, and missing clauses.

### Gate B — Calibration Difficulty Band (Evaluated After Pilot)
- Target **control accuracy (`E5` on Track 1, `D0` on Track 2)** in the **`40%–85%` band** per worker tier, with at least **3–4 distinct discordant tasks** per 18 tasks.
- Tiers above `85%` are explicitly labeled **saturated for accuracy** (analyzed as efficiency studies only — **never** used to veto lower-capacity tiers!).
- Tiers below `25%` indicate floor calibration failure and trigger task difficulty recalibration before confirmation.
- Extraction / format compliance must be **`>= 90%`** on every arm; extraction failures are reported separately from functional failures.

### Gate C — Screening Thresholds for Confirmatory V2 Expansion (Per Tier & Track Independently)
Advance a prespecified comparison (`F36 vs E5` on Track 1; `D2 vs D0` and `D3 vs D2` on Track 2) to a fresh confirmatory set (`N = 60` Track 1, `N = 40` Track 2) if **either**:
1. **Accuracy route:** Net gain **`>= +2` tasks** (out of 18 Track 1 / 12 Track 2) within deployment cost cap; **OR**
2. **Non-inferior efficiency route:** Accuracy delta **`> -3.0 pp`** (strict non-inferiority floor) **AND** thinking tokens or total cost per verified success drop **`>= 15%`** with median end-to-end latency no worse than `+10%`.

---

## 4. Immutable Billing-Ledger & Anti-Leak Rules

1. **Append-only per-attempt ledger (`v2/results/ledger.jsonl`):** Every single API invocation (lead compile, worker execution, `D0_RETRY` turn 2, timeout, or infra retry) is logged as its own immutable row (`attempt_id`, `parent_attempt_id`, `role`, `handoff_id`, `prompt_tokens`, `cached_input_tokens`, `output_tokens`, `reasoning_tokens`, `wall_s`, `api_s`, `passed`, `failure_class`, `leak_flags`).
2. **Candidate timeouts are failures, never retried/erased.** Only verified API/network/429 outages retry under a fixed 4-attempt backoff, and failed attempt usage stays in the ledger.
3. **End-to-end Track 2 cost:** `total_cost(K) = lead_cost / K + worker_cost` (including **lead reasoning tokens** + output tokens + retries), reported for both **`K = 1`** (primary) and **`K = 4`** (reuse sensitivity).
4. **Anti-solution-paste audit (Track 2):** Any compiled handoff (`D1`/`D2`/`D3`) containing a fenced code block longer than `signature + 3 lines`, or containing a contiguous code span that passes the hidden tests on its own, is flagged `solution_leak=true` and excluded from pure spec-win tallies (reported separately).
5. **Code quality reporting:** Always report both **overall `"passes AND passes static hygiene"`** across all assigned tasks AND **paired quality on joint passes** (eliminating selection bias from conditioning on pass-only subsets).
