# V2 Controlled English-Spectrum, Realistic Delegation & Official Sampling Audit

*Exploratory note: V2 Track 1 (18 tasks) and Track 2 (12 tasks) reuse the pilot task sets across all cohorts; treat all V2 cross-cohort tables below as exploratory.*

## 1. V2 Track 1: 7-Arm English-to-Spec Spectrum (18 Complex Python Tasks — All 3 Cohorts)

| Cohort / Model | N/arm | P (Prose) | M (Markdown) | M+ (Expanded MD) | E5 (Contract) | F26 (Router) | F28 (Native) | F36 (Piecewise) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pilot: GPT-6.1-Terra-Low | 18 | 94.4% | 100.0% | 100.0% | 83.3% | 83.3% | 100.0% | 72.2% |
| Pilot: Helium-Low | 18 | 100.0% | 88.9% | 100.0% | 83.3% | 88.9% | 100.0% | 77.8% |
| Pilot: Muse-Glimmer-1.5-30B-Low | 18 | 94.4% | 94.4% | 94.4% | 88.9% | 83.3% | 94.4% | 61.1% |
| **Pilot Pooled (3 strong models)** | 54 | **96.3%** | **94.4%** | **98.1%** | **85.2%** | **85.2%** | **98.1%** | **70.4%** |
| **Local 6 Models (T=0.0)** | 108 | **20.4%** | **17.6%** | **20.4%** | **12.0%** | **10.2%** | **20.4%** | **6.5%** |
| **Local 6 Models (Official T=1.0)** | 108 | **47.2%** | **34.3%** | **38.9%** | **33.3%** | **30.6%** | **42.6%** | **20.4%** |

**Track 1 Local Cohorts vs. Prose (`P`, paired task-cluster permutation, `N=18` tasks):**
- **Local 6 Models (T=0.0):** `M+` +0.0 pp (`p=1.0000`) · `F28` -0.0 pp (`p=1.0000`) · `F26` -10.2 pp (`p=0.0083`) · `F36` -13.9 pp (`p=0.0123`)
- **Local 6 Models (Official T=1.0):** `M+` -8.3 pp (`p=0.0950`) · `F28` -4.6 pp (`p=0.5779`) · `F26` -16.7 pp (`p=0.0066`) · `F36` -26.9 pp (`p=0.0002`)

*Key takeaway: In the strong-model pilot, `P` Prose (`96.3%`, 52/54) is already near ceiling, tied within 1 pass of `M+`/`F28` (`98.1%`, 53/54, exact `p=1.0`). Across BOTH 6-model local cohorts, Prose achieves the highest or joint-highest pass rate while `F26` (`-10.2` to `-16.7 pp`, `p <= 0.009`) and `F36` (`-13.9` to `-26.9 pp`, `p <= 0.012`) significantly underperform Prose.*

## 2. V2 Track 2: Realistic Issue & Short-Chat Delegation (12 Python Mini-Repos, 1 Target File Each)

| Cohort / Local Sub-Agent | D0 Direct | D0 Retry | Schema E5 | D1 Lead->MD | D2 Lead->Contract | D3 Lead->ASCII Spec |
|---|---:|---:|---:|---:|---:|---:|
| T=0.0: Gemma4-12B-Dense | 8/12 (67%) | 8/12 (67%) | 12/12 (100%) | 10/12 (83%) | 11/12 (92%) | 11/12 (92%) |
| T=0.0: Gemma4-E4B-Dense | 8/12 (67%) | 9/12 (75%) | 9/12 (75%) | 11/12 (92%) | 11/12 (92%) | 11/12 (92%) |
| T=0.0: Qwen3-4B-Dense | 3/12 (25%) | 3/12 (25%) | 2/12 (17%) | 4/12 (33%) | 5/12 (42%) | 6/12 (50%) |
| T=0.0: Qwen3-8B-Dense | 4/12 (33%) | 2/12 (17%) | 4/12 (33%) | 6/12 (50%) | 8/12 (67%) | 8/12 (67%) |
| T=0.0: Swift-Inkling-2-Mini | 9/12 (75%) | 9/12 (75%) | 10/12 (83%) | 11/12 (92%) | 11/12 (92%) | 10/12 (83%) |
| T=0.0: Ternary-Bonsai-2.5-27B | 8/12 (67%) | 9/12 (75%) | 11/12 (92%) | 12/12 (100%) | 10/12 (83%) | 11/12 (92%) |
| **Pooled Local 6 Models (T=0.0, 72/arm)** | **55.6%** | **55.6%** | **66.7%** | **75.0%** | **77.8%** | **79.2%** |
| **Pooled Local 6 Models (Official T=1.0, 72/arm)** | **70.8%** | **72.2%** | **87.5%** | **91.7%** | **91.7%** | **88.9%** |

**Track 2 Pooled Task-Cluster Permutation Tests (`N=12` tasks × 6 models = 72 runs/arm):**
- **T=0.0 Cohort:** `D1` **+19.4 pp** (`p=0.0042`), `D2` **+22.2 pp** (`p=0.0021`), `D3` **+23.6 pp** (`p=0.0034`); `D3` vs `D1` Markdown = `+4.2 pp` (`p=0.5021`).
- **Official T=1.0 Cohort (different 6-model lineup):** `D1` **+20.8 pp** (`p=0.0073`), `D2` **+20.8 pp** (`p=0.0071`), `D3` **+18.1 pp** (`p=0.0248`); `D3` vs `D1` Markdown = **`-2.8 pp`** (`p=0.7518`) — Markdown matched or beat ASCII spec!
- **Ceiling & Lead Economics Caveat:** In the strong-worker pilot (`Helium-Low`, `GPT-6.1-Terra-Low`, `Muse-Glimmer-30B-Low`), `D0` Direct already passed **35/36 (97.2%)** (handoffs: `72/72`). Furthermore, `GPT-6.2-Sol-Medium` solved **`12/12` directly** using ~`17,310` tokens, whereas writing a handoff alone averaged `17,364`–`17,512` lead tokens (`+~2,500–2,600` worker tokens). Delegation only saves compute when amortizing one lead spec across multiple subtasks/retries or offloading execution to cheaper/local workers.

## 3. Clean CL-53 Ablation (9-ID-Filtered, Matched System Prompt, H1 Zero Doubled Negatives)

*Note: `P_RAW` is the original external prose (which can omit explicit canonical details); the fair test of **notation** vs. **clarification** is each structured arm against `M_PLUS` (Expanded Markdown containing the exact same canonical facts). Pre-fix Box D `T=0.0` CL-53 rows (`1,908` rows, bug A1) are formally withdrawn.*

| Model | Sampling | N | P_RAW | M_PLUS | E5_CONTRACT | F26_ROUTER | F28_NATIVE | F36_PIECEWISE | Best vs P_RAW (p) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 318 | 56.6% | 60.4% | 56.6% | 60.4% | 56.6% | 64.2% | **F36_PIECEWISE (+7.5pp, p=0.4380)** |
| Qwen3-4B-Dense | T=0.7, p=0.80, k=20 | 318 | 34.0% | 39.6% | 47.2% | 41.5% | 45.3% | 43.4% | **E5_CONTRACT (+13.2pp, p=0.0910)** |
| Qwen3-8B-Dense | T=0.7, p=0.80, k=20 | 318 | 35.8% | 50.9% | 49.1% | 52.8% | 50.9% | 50.9% | **F26_ROUTER (+17.0pp, p=0.0140)** |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 318 | 67.9% | 73.6% | 69.8% | 69.8% | 67.9% | 75.5% | **F36_PIECEWISE (+7.5pp, p=0.4504)** |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 318 | 81.1% | 83.0% | 81.1% | 83.0% | 81.1% | 81.1% | **M_PLUS (+1.9pp, p=1.0000)** |
| Swift-Inkling-2-Mini | T=0.6, p=0.95 | 318 | 58.5% | 71.7% | 62.3% | 69.8% | 34.0%* | 52.8%* | **M_PLUS (+13.2pp, p=0.1161)** |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95, k=20 | 318 | 77.4% | 69.8% | 75.5% | 73.6% | 79.2% | 73.6% | **F28_NATIVE (+1.9pp, p=1.0000)** |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95, k=64 (low) | 318 | 88.7% | 90.6% | 90.6% | 86.8% | 92.5% | 84.9% | **F28_NATIVE (+3.8pp, p=0.4990)** |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 318 | 52.8% | 66.0% | 66.0% | 66.0% | 64.2% | 64.2% | **M_PLUS (+13.2pp, p=0.0395)** |
| **Pooled Small 4B-8B (3 models)** | Official | 954 | **42.1%** | **50.3%** | **50.9%** | **51.6%** | **50.9%** | **52.8%** | **F36_PIECEWISE (+10.7pp, p=0.0268, Holm=0.1340)** |
| **Pooled All 9 Models (2,862 runs)** | Official | 2862 | **61.4%** | **67.3%** | **66.5%** | **67.1%** | **63.5%** | **65.6%** | **M_PLUS (+5.9pp, p=0.0118, Holm=0.0590)** |
| **Pooled 8 Models excl. Swift-Inkling*** | Official | 2544 | **61.8%** | **66.7%** | **67.0%** | **66.7%** | **67.2%** | **67.2%** | **F28_NATIVE (+5.4pp, p=0.0334, Holm=0.1670)** |

**Notation vs. Clarification Test (Structured Arms vs. `M_PLUS` Expanded Markdown with identical canonical facts):**
- **All 9 models:** `F26_ROUTER` -0.2 pp (`p=1.0000`) · `E5_CONTRACT` -0.8 pp (`p=0.6925`) · `F36_PIECEWISE` -1.7 pp (`p=0.3654`) · `F28_NATIVE` -3.8 pp (`p=0.0522`)
- **Small 4B–8B (3 models):** `F36_PIECEWISE` +2.5 pp (`p=0.5383`) · `F26_ROUTER` +1.3 pp (`p=0.8352`) · `E5_CONTRACT` +0.6 pp (`p=1.0000`) · `F28_NATIVE` +0.6 pp (`p=1.0000`)
- **\*Truncation footnote (`Swift-Inkling-2-Mini`):** Output was capped at `3,072` tokens. On Swift-Inkling, `35/53` `F28` rows (all 35 failures) and `25/53` `F36` rows hit the cap (`P_RAW`: `19`, `M_PLUS`: `12`). Excluding Swift-Inkling, pooled `F28` is **`67.2%`**, level with `M_PLUS`/`F26`/`E5` (`66.7%–67.2%`). Neither pooled winner vs `P_RAW` survives Holm adjustment across 5 arms (`0.1340` small, `0.0590` all-9), and **no notation beat `M_PLUS` Markdown**.

## 4. Cross-Run Official Sampling (T=1.0) vs. Historical Unified T=0.6 (PY20, Matched Format Keys Only)

*Protocol confound disclosure: This is a descriptive cross-run comparison, NOT a pure temperature ablation. Historical `T=0.6` runs used raw prompt prefill and a `2,048`-token cap (`Gemma4-E4B` hit cap on 127/300 rows); official `T=1.0` runs used `/v1/chat/completions` and a `3,072`-token cap (and `Muse-Glimmer` switched from `nothink` to `--reasoning-effort low`). Averages below are computed strictly over matched `(task_id, format, seed)` intersections (`300` rows = 5 shared formats, or `360` = 6 shared formats for `Gemma4-26B`).*

| Model | Official Flags | Matched N | T=0.6 Prose / F26 | Official Prose / F26 | Matched Shift (T=0.6 → Official) |
|---|---|---:|---:|---:|---:|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 300 | 25.0% / 13.3% (-11.7 pp) | 18.3% / 20.0% (+1.7 pp) | -0.67 pp (53→51/300) |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 300 | 38.3% / 36.7% (-1.6 pp) | 43.3% / 45.0% (+1.7 pp) | +1.33 pp (126→130/300) |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 360 | 60.0% / 65.0% (+5.0 pp) | 61.7% / 71.7% (+10.0 pp) | +4.45 pp (232→248/360) |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95, k=64 (low) | 300 | 93.3% / 98.3% (+5.0 pp) | 91.7% / 98.3% (+6.6 pp) | +1.33 pp (284→288/300) |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95, k=20 | 300 | 38.3% / 53.3% (+15.0 pp) | 51.7% / 46.7% (-5.0 pp) | +6.33 pp (132→151/300) |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 300 | 8.3% / 15.0% (+6.7 pp) | 10.0% / 8.3% (-1.7 pp) | -3.00 pp (35→26/300) |

*Replication note: `Ternary-Bonsai-2.5-27B` `F26` vs. Prose (`+15.0 pp` at `T=0.6`) **did not replicate** under official `T=1.0` (`-5.0 pp`, `46.7%` vs `51.7%`, `p=0.63`). Pooled across all 6 models on matched keys, `F26` vs. Prose is non-significant under both `T=0.6` (`+3.1 pp`) and `T=1.0` (`+2.2 pp`).*

