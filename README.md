# spec-prompting

**Better sub-agent coding that reduces token use — pure-ASCII prompt specs backed by 74,464+ real-compiler tests across 37 model tiers (4 frontier labs + 17 local models) and 13 languages.**

[![Interactive Playbook](https://img.shields.io/badge/Interactive_Playbook-37_Models_%C3%97_13_Languages-2563eb?style=for-the-badge)](https://jfornghnd.github.io/spec-prompting/)
[![For Coding Agents](https://img.shields.io/badge/For_Agents-README--FOR--AGENTS.md-10b981?style=for-the-badge)](README-FOR-AGENTS.md)
[![License: Unlicense](https://img.shields.io/badge/License-Unlicense-64748b?style=for-the-badge)](LICENSE)

> **You don't hand-write formal specs.** Humans prompt their lead agent in plain English; the lead agent compiles the task into a pure-ASCII spec before delegating to a coding sub-agent:
>
> ```text
> Human (Plain English) ──► Lead Agent ──► Pure-ASCII Spec (F26 / F28 / F14 / F29 / F36) ──► Coding Sub-Agent
> ```

---

## Open the Interactive Playbook

- **Live Web Playbook (GitHub Pages):** **[jfornghnd.github.io/spec-prompting](https://jfornghnd.github.io/spec-prompting/)**
- **Offline Single-File HTML:** [`PROMPT_FORMAT_PLAYBOOK.html`](PROMPT_FORMAT_PLAYBOOK.html) *(zero external dependencies — download and open in any browser)*
- **Machine-Dense Reference for Orchestrator & Coding Agents:** **[`README-FOR-AGENTS.md`](README-FOR-AGENTS.md)** *(verbatim wire templates auto-rendered directly from `formats/renderers.py`, empirical matrix, and causal authoring laws)*

---

## Headline Findings (74,464 Clean Verified Runs)

Every evaluation was compiled and executed against real toolchains (`rustc`, `g++ -fsanitize=undefined`, `go test -race`, `tsc --strict`, `React + jsdom`, `Three.js`, live `PostgreSQL 16`, `OpenJDK 21`, `Bash 5`, headless `Tauri v2`, `Node.js ES2022`, `SQLite3`, and `Python 3`) across **37 model tiers from 4 frontier labs** (Google DeepMind `Neon`/`Helium`, OpenAI `GPT-6.2/6.1`, xAI `Grok-4.7/4.6`, Anthropic `Claude Opus/Sonnet 5.6/5.5`) + **17 local models (`4B–35B`)**.

### 1. Cross-Lab Frontier Efficiency Win (`15/19` Reasoning Tiers Cut Thinking Tokens Within-Effort)
On `Poly8` (`48` tasks across 8 languages, paired task-cluster permutation test strictly **within the exact same effort tier**), `F26_TRS_SEMANTIC_ROUTER` vs. complete acceptance-spec English prose (`F0_EN_PROSE`) cuts thinking tokens (`-8%` to `-68%`), total output tokens (`-5%` to `-22%`), and wall-clock latency (`-6%` to `-25%`) with **zero statistically significant accuracy loss** (`55/100` frontier model×format pairs significantly reduced thinking tokens vs. only `3/100` increasing):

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

- *Honest cost & task caveats:* On `Grok`, net billed USD cost drops `-8%` to `-16%` (`p ≤ 0.001`). On `Claude`, billed USD savings are smaller (`-1.5%` to `-3.8%`) because `F26`'s structured input prompt is slightly longer than prose. Avoid `F36` Piecewise on `Claude-Sonnet-5.6` (it *increased* thinking `+15–17%`), and note that dense Rust↔TS `Tauri v2` contracts saw thinking-token increases on structured specs.

### 2. Realistic Multi-File Delegation (`V2 Track 2`) & Controlled Ablations
Our v1 baseline `F0_EN_PROSE` is a **complete acceptance specification** (every edge case spelled out), not a messy chat prompt or GitHub issue. In **V2 Track 2**, we tested 12 realistic GitHub-issue and short-chat multi-file mini-repos across 6 local sub-agents (`4B–27B`):

### V2 Realistic GitHub-Issue & Short-Chat Delegation (12 Multi-File Mini-Repos, 6 Local Models 4B–27B)
| Arm | Pooled Pass Rate (`N=72`/arm) | Delta vs `D0` | Cluster `p` |
|---|---:|---:|---:|
| `D0` Direct (raw issue/chat) | **55.6%** (40/72) | baseline | — |
| `D0_RETRY` (visible-only turn 2) | **55.6%** (40/72) | **+0.0 pp** | **`1.0000`** |
| `SCHEMA_E5` (static schema header) | **66.7%** (48/72) | **+11.1 pp** | **`0.0621`** |
| `D1` (0-leak Frontier Lead → Markdown) | **75.0%** (54/72) | **+19.4 pp** | **`0.0042`** |
| `D2` (0-leak Frontier Lead → English Contract) | **77.8%** (56/72) | **+22.2 pp** | **`0.0021`** |
| `D3` (0-leak Frontier Lead → Pure-ASCII Spec) | **79.2%** (57/72) | **+23.6 pp** | **`0.0034`** |

*Nuance: Frontier lead clarification drives the bulk of the gain (`+19.4 pp` for `D1`); `D3` vs `D1` Markdown (`+4.2 pp`, `p = 0.5021`) is positive but not statistically significant on 12 tasks.*

### Clean Parity-Verified `CL-53` Ablation (Zero Signature Leaks, Zero Doubled Negatives, Matched System Prompt)
| Model | Sampling | `P_RAW` | `M_PLUS` | `E5` | `F26` | `F28` | `F36` | Best vs `P_RAW` (`p`) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 56.6% | 60.4% | 56.6% | 60.4% | 56.6% | 64.2% | `F36_PIECEWISE` (+7.5pp, `p=0.4380`) |
| Qwen3-4B-Dense | T=0.7, p=0.80, k=20 | 34.0% | 39.6% | 47.2% | 41.5% | 45.3% | 43.4% | `E5_CONTRACT` (+13.2pp, `p=0.0910`) |
| Qwen3-8B-Dense | T=0.7, p=0.80, k=20 | 35.9% | 50.9% | 49.1% | 52.8% | 50.9% | 50.9% | `F26_ROUTER` (+17.0pp, `p=0.0140`) |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 67.9% | 73.6% | 69.8% | 69.8% | 67.9% | 75.5% | `F36_PIECEWISE` (+7.5pp, `p=0.4504`) |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 81.1% | 83.0% | 81.1% | 83.0% | 81.1% | 81.1% | `M_PLUS` (+1.9pp, `p=1.0000`) |
| Swift-Inkling-2-Mini | T=0.6, p=0.95 | 58.5% | 71.7% | 62.3% | 69.8% | 34.0% | 52.8% | `M_PLUS` (+13.2pp, `p=0.1161`) |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95 | 77.4% | 69.8% | 75.5% | 73.6% | 79.2% | 73.6% | `F28_NATIVE` (+1.9pp, `p=1.0000`) |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95 | 88.7% | 90.6% | 90.6% | 86.8% | 92.5% | 84.9% | `F28_NATIVE` (+3.8pp, `p=0.4990`) |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 52.8% | 66.0% | 66.0% | 66.0% | 64.2% | 64.2% | `M_PLUS` (+13.2pp, `p=0.0395`) |
| **Pooled Small 4B-8B (3 models)** | Official | **42.1%** | **50.3%** | **50.9%** | **51.6%** | **50.9%** | **52.8%** | **`F36_PIECEWISE` (+10.7pp, `p=0.0268`)** |
| **Pooled All Clean CL-53 Models** | Official | **61.4%** | **67.3%** | **66.5%** | **67.1%** | **63.5%** | **65.6%** | **`M_PLUS` (+5.9pp, `p=0.0118`)** |

### Official Model-Card Sampling (`T=1.0`) vs. Unified `T=0.6` Comparison Lines (Core `PY20`)
| Model | Official Sampling | `T=0.6` Prose | `T=0.6` Best Struct | Official Prose | Official Best Struct | Avg Shift |
|---|---|---:|---|---:|---|---:|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 25.0% | `F14 TRS` (20.0%) | 18.3% | `F14 TRS` (20.0%) | -1.8 pp |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 38.3% | `F14 TRS` (50.0%) | 43.3% | `F3 Hoare` (51.7%) | +2.7 pp |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 60.0% | `F29 Diff-TRS` (71.7%) | 61.7% | `F14 TRS` (71.7%) | +4.4 pp |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95 | 93.3% | `F26 Router` (98.3%) | 91.7% | `F14 TRS` (98.3%) | +1.2 pp |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95 | 38.3% | `F26 Router` (53.3%) | 51.7% | `F28 Native` (53.3%) | +6.0 pp |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 8.3% | `F29 Diff-TRS` (16.7%) | 10.0% | `F29 Diff-TRS` (10.0%) | -3.3 pp |


### 3. Small Dense `4B–8B` Single-Function Python & Causal Spec-Authoring Laws
- **V1 `CL-62` (restricted to the 53 non-signature-leaking tasks, unified `T=0.6`):** Pooled across `Qwen3-4B`, `Gemma-4-E4B`, and `Qwen3-8B`, `F36` jumped `37.7% → 56.0%` (**`+18.24 pp`, `p = 0.0002`**) and `F26` jumped to `52.2%` (**`+14.47 pp`, `p = 0.0024`**). See the clean matched-system-prompt `CL-53` table above for isolated format-only deltas.
- **V2 Track 1 (18 fresh complex Python tasks, 30B + Frontier):** Hierarchical specs (`F28` Native Docstrings & `M+` Expanded Markdown, tied **`98.1%`**) beat flat first-match rule tables (`F26`/`E5` `85.2%`) and lossy piecewise (`F36` `70.4%`).
- **Four Causal Laws:** (1) **Pure ASCII only** (Unicode logic glyphs `F8` collapsed to `~50%`), (2) **Closed-World Forbidden-List Law** (`0/5 → 5/5`, `p = 0.0156` when mirroring implied bans into `[FORBID]`), (3) **Sequential Rule-Order Literalism** (hoist base guards to `R1`), (4) **Never lossily paraphrase with a small model** (`D5` drops `-12.5` to `-27.5 pp`).

---

## Honest Guardrails — What Did *Not* Hold Up & When to Keep Prose

1. **No general accuracy boost on local `Poly8` or `Tauri v2` vs. complete acceptance-spec prose:** Pooled across all 17 local models on `Poly8` (`48` tasks), complete prose (`34.1%`) slightly edges out every structured format (`31.4%–32.6%`; `F26` is `-2.7 pp, p = 0.018`). Taking `max(5 specs) - Prose` per 6-task cell produces `+3.2 pp` by random label shuffling alone, so the per-cell lookup table is strictly **exploratory**.
2. **3D Spatial Geometry (`Three.js`) on zero-think local models:** Dropped **`-11.7 pp`** under symbolic compression (frontier models hit `100%` either way). Keep natural English for local 3D geometry.
3. **Hybrid Mamba-2 SSM without `<think>` (`Nemotron-Cascade-3-30B`):** Keep prose on long multi-constraint specs unless `<think>` is enabled.
4. **Effort tier vs. format attribution:** When comparing `Low + Spec` against `Medium + Prose`, most of the `2–3×` token cut comes from lowering reasoning effort `Medium → Low`; the format's own within-effort contribution is the **`8–36%`** thinking-token reduction shown in the table above.
5. **Regrade & withdrawal transparency:** Tauri v2 (`tauri_algo_02` missing test imports & `tauri_agent_01` rejecting `export async function`) and 9 Postgres-timeout-affected `Poly8` files were fixed and fully regraded (`+135` Tauri false negatives & `+2` Postgres false negatives recovered, `0` regressions). An earlier pre-fix `CL-53` Box D sweep with a field-rendering bug was formally withdrawn and replaced with the parity-verified `CL-53` suite above.

---

## Repository Structure

```text
spec-prompting/
├── README.md                          # Overview & headline empirical findings
├── README-FOR-AGENTS.md               # Ultra-dense agent protocol + auto-rendered verbatim wire templates
├── PROMPT_FORMAT_PLAYBOOK.html        # Standalone offline interactive 37x13 lookup playbook
├── docs/index.html                    # GitHub Pages entry point (identical to playbook)
├── formats/                           # All 39 prompt spec renderers (F0..F36)
├── bench/                             # Verified 13-language benchmark suites & real-toolchain verifiers
├── analysis/                          # Statistical permutation tests, V2 audit, code-quality & HTML builder
├── probe/                             # Live 48-layer 3-loop MoE router C++ tracer & analysis scripts
├── specs/RUST_WINNING_PROMPT_SPECS.md # Deep-dive Rust prompt specification guide
└── reports/                           # Full master 13-language, V2 & objective code-quality audit ledgers
```

## License

Public Domain (The Unlicense) — see [`LICENSE`](LICENSE).
