# spec-prompting

### Structured Prompt Specs That Cut Frontier Reasoning & Output Tokens

Across **4 frontier labs (20 tiers, 48 polyglot tasks)**, compiling coding prompts into pure-ASCII specs (`F26`) cuts within-effort thinking tokens **-8% to -68%**, output tokens **-5% to -22%**, and latency **-6% to -25%** with a pooled pass-rate difference of (`-0.38 pp`, `p = 0.42`) — though longer spec headers can raise total `input + output` tokens on some models. For weaker local sub-agents on messy issues, having a lead clarify the task into clean Markdown or a contract boosts pass rates **+18 to +24 pp** (while formal notation itself does not beat clean expanded Markdown for local accuracy). Backed by **74,464 retained V1 compiler-verified runs** (`53,374` in the `37 × 13` matrix) + V2 controlled suites across **37 model tiers and 13 languages**.

**[Choosing a Grok configuration](#choosing-a-grok-configuration)** · For self-contained coding tasks, start with **4.7 Low + F34** when balancing token use and pass rate.

**Grok 4.7 Medium · 1,728 new calls.** On Python command tasks, F34 used 12.7% less reasoning than English and 6.7% less than F26 in the first study. The matched replication also favored F34 on average. Neither study established a rule count for switching formats. [Results, charts and data](#grok-47-medium-follow-up)

[![Interactive Playbook](https://img.shields.io/badge/Interactive_Playbook-37_Models_%C3%97_13_Languages-2563eb?style=for-the-badge)](https://jfornghnd.github.io/spec-prompting/)
[![For Coding Agents](https://img.shields.io/badge/For_Agents-README--FOR--AGENTS.md-10b981?style=for-the-badge)](README-FOR-AGENTS.md)
[![License: Unlicense](https://img.shields.io/badge/License-Unlicense-64748b?style=for-the-badge)](LICENSE)

> **You don't hand-write formal specs.** Humans prompt their lead agent in plain English; the lead agent compiles the task into a structured spec before delegating to a coding sub-agent:
>
> ```text
> Human (Plain English) ──► Lead Agent ──► Structured Spec (F26 / F28 / F14 / F29 / M+) ──► Coding Sub-Agent
> ```

---

## Open the Interactive Playbook

- **Live Web Playbook (GitHub Pages):** **[jfornghnd.github.io/spec-prompting](https://jfornghnd.github.io/spec-prompting/)**
- **Offline Single-File HTML:** [`PROMPT_FORMAT_PLAYBOOK.html`](PROMPT_FORMAT_PLAYBOOK.html) *(zero external dependencies — download and open in any browser)*
- **Machine-Dense Reference for Orchestrator & Coding Agents:** **[`README-FOR-AGENTS.md`](README-FOR-AGENTS.md)** *(verbatim wire templates auto-rendered directly from `formats/renderers.py`, full empirical matrices, and authoring guidelines)*

---

## Headline Findings (74,464 Retained V1 Runs + V2 Controlled Suites)

Every evaluation was compiled and executed against real toolchains (`rustc`, `g++ -fsanitize=undefined`, `go test -race`, `tsc --strict`, `React + jsdom`, `Three.js`, live `PostgreSQL 16`, `OpenJDK 21`, `Bash 5`, headless `Tauri v2`, `Node.js ES2022`, `SQLite3`, and `Python 3`) across **37 model tiers from 4 frontier labs** (Google DeepMind `Neon`/`Helium`, OpenAI `GPT-6.2/6.1`, xAI `Grok-4.7/4.6`, Anthropic `Claude Opus/Sonnet 5.6/5.5`) + **17 local models (`4B–35B`)**.

### 1. Cross-Lab Frontier Thinking & Output Token Reduction (`15/19` Reasoning Tiers Significant; `14` Survive Holm)
On `Poly8` (`48` tasks across 8 languages, paired task-cluster permutation test strictly **within the exact same effort tier**), `F26_TRS_SEMANTIC_ROUTER` vs. complete acceptance-spec English prose (`F0_EN_PROSE`) significantly reduces:
- **Thinking tokens:** `15/19` reasoning tiers (`14` Holm-adjusted, `-7.7%` to `-68.1%`); across all `95` measurable frontier `model × spec` pairs, `55` fell nominally (`52` BH, `27` Holm) vs. `3` rising.
- **Total output tokens:** `17/20` tiers (`15` Holm-adjusted, `-4.7%` to `-22.5%`).
- **Wall-clock latency:** `13/20` tiers (`12` Holm-adjusted, `-5.8%` to `-25.3%`).
- **Accuracy:** Pooled across all 20 frontier tiers, `F26` vs. Prose is **`-0.38 pp`** (`95% CI [-1.25, +0.44]`, `p = 0.42`), with no individual tier statistically significant (individual point dips include `Claude-Sonnet-5.6-Medium` `93.8%` vs `97.9%` and `GPT-6.1-Terra-Medium` `89.6%` vs `92.7%`).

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

- **Important total-token & billing caveats:** Because `F26` includes a structured prompt header (`+19.4%` input tokens on Claude), **total `input + output` tokens rose significantly on `11/20` tiers** (all 8 Claude tiers `+5.7%` to `+12.5%`, plus `Sol-Low`, `Terra-Low/Med`) and fell significantly on **`3/20` tiers** (`Grok-4.7-Med/Low`, `Helium-Low`). On `Grok`, net billed USD cost dropped `-8.0%` to `-15.9%` (`p <= 0.001`). On `Claude`, billed USD changes were small (`-5.6%` to `-0.2%`) except **`Claude-Sonnet-5.5-Low` (`+6.6%`, `p < 0.001`)**. Avoid `F36` on `Claude-Sonnet-5.6` (`+15–17%` thinking), and note that dense `Tauri v2` contracts saw thinking-token *increases* under structured specs across all 4 labs.

### Choosing a Grok configuration

**For the fewest total tokens on Poly8**, Grok 4.6 Low with prose averaged 24,756 tokens and passed 83.3%. **For the fewest on Grok 4.7**, Low with F34 averaged 28,056 tokens and passed 91.7%. For a higher observed pass rate on the same tasks, 4.7 Medium with F26 reached 94.8% with equal task weights.

#### Selected Grok configurations on Poly8

| Grok effort | Format | Thinking | Output | Est. total | Pass rate | USD per call |
|---|---|---:|---:|---:|---:|---:|
| 4.6 Low | Prose | 91 | 1,064 | 24,756 | 83.3% | 0.04082 |
| 4.6 Medium | F26 | 2,277 | 3,249 | 27,199 | 88.5% | 0.05519 |
| 4.7 Low | F34 | 3,053 | 4,039 | 28,056 | 91.7% | 0.06126 |
| 4.7 Low | F26 | 3,344 | 4,302 | 28,254 | 92.7% | 0.06129 |
| 4.7 Low | Prose | 4,527 | 5,510 | 29,201 | 91.7% | 0.06939 |
| 4.7 Medium | F34 | 9,652 | 10,647 | 35,067 | 93.8% | 0.10282 |
| 4.7 Medium | F26 | 10,365 | 11,360 | 35,722 | 94.8% | 0.10651 |
| 4.7 Medium | Prose | 13,614 | 14,660 | 38,761 | 91.7% | 0.12670 |

Means give each of the 48 tasks equal weight. Output already includes thinking. [Estimated totals](grok_pilot/CACHE.md) include cache reads. Pass rates elsewhere in the V1 tables weight individual runs, which explains the 94.7% versus 94.8% difference for Medium F26.

**How much comes from changing format?** At fixed 4.7 Low effort, switching from prose to F34 saved 3.9% of estimated total tokens. Switching from **4.7 Medium prose to Low F34** saved 77.6% of thinking, 72.4% of output, **27.6% of estimated total tokens** and 51.65% of reported cost. Both configurations passed 91.7%. This second comparison changes effort and format together.

#### Measured totals on Python command tasks

| Grok 4.7 Medium | Thinking | Output | Full total | Passed |
|---|---:|---:|---:|---:|
| Prose | 2,292 | 2,631 | 25,042 | 575/576 |
| F26 | 2,124 | 2,464 | 25,094 | 575/576 |
| F34 | 1,939 | 2,281 | 24,954 | 575/576 |

Across the two studies below, full input averaged 22,673 tokens for F34, about 91% of the total. That left **0.35% total savings** versus prose. These are arithmetic means across both panels. Only Medium effort was tested here.

For self-contained business rules and data transformations, try F34 with its decoding legend. Keep prose for dense Tauri contracts and complete complex Python requirements where F34 remains untested. [Agent routing and single-turn CLI example](README-FOR-AGENTS.md#grok-delegation).

### Grok 4.7 Medium follow-up

Two [controlled studies](grok_complexity/README.md) tested whether reasoning savings depend on the number of commands a Python function supports or on whether each command reads the previous result. The 1,728 calls are separate from V1 and the earlier 120-attempt pilot.

| Reasoning tokens | First study, 96 command sets | Holm-adjusted p | Matched study, 144 new sets |
|---|---:|---:|---:|
| F26 transition rules vs English | −6.4% | 0.0206 | −7.8% |
| F34 Horn clauses vs English | **−12.7%** | **0.00000126** | **−17.3%** |
| F34 vs F26 | −6.7% | 0.0206 | −10.3% |

Changes are paired geometric comparisons of reasoning tokens plus one. The p-values apply to the [first study’s seven planned tests](grok_complexity/RESULTS.md). The last column is descriptive.

**No clear optimum at eight commands.** F34’s largest percentage saving came at four commands in both studies. The difference between four and twelve remained uncertain. The first study also suggested that F26 saved less when commands depended on earlier results. With the same commands tested in both modes, the estimated shift fell from 14.1% to **2.9%** (95% CI −7.0% to +13.9%, p = 0.579).

Each format passed **575/576** assignments across the two studies. Near-perfect scores limit conclusions about accuracy. F34’s average CLI-reported cost was about **2.9% lower** than English in each study. The larger reasoning savings did not translate directly into dollar savings.

[First study chart](grok_complexity/complexity.png) · [Matched results](grok_complexity/matched/RESULTS.md) · [Matched chart](grok_complexity/matched/complexity.png) · [Reproduce both studies](grok_complexity/REPRODUCE.md)

#### Earlier exploratory pilot

The [pilot](grok_pilot/README.md) tested how well the Poly8 finding transfers to Python. It adds **120 attempts** separately from the V1 totals. Each prompt received one generation at Medium effort. Several comparisons reuse the same responses.

| Experiment | Change in mean reasoning tokens | Interpretation |
|---|---:|---|
| 1. V2 F26 vs full continuous English | +2.1% (p = 0.786) | F26 used fewer tokens on 6 of 17 pairs. |
| 2. Fresh F34 vs F26 | −17.1% (p = 0.094) | F34 used fewer tokens on 14/18 tasks across five of six families. The family-level result remains inconclusive. |
| 3. V2 notation and layout | F26 vs ordered English −1.4% (p = 0.801) | Ordered English used 3.5% more than continuous English (p = 0.723). |
| 4. F26 vs prose as commands increase | +54.0%, −20.9%, +9.4% | At 4, 8 and 12 commands the direction changed twice. No clear threshold emerged. |
| 5. CLI system override vs default | −3.0% (p = 0.719) | Across 12 matched prompts, the override removed 1,042 input tokens on average and left 22,609. Both arms used the CLI. |

On V2, continuous English passed **16/18**, ordered English **15/18** and F26 **14/18**. Two calls timed out on `p1_09`. They count as failures and have no usage data. All three formats failed a disputed test on `p1_01`. Excluding both tasks leaves F26 at **+4.6%** reasoning versus continuous English. All 66 fresh calls passed.

The exact paired tests use V2 tasks or six fresh task families as independent units. These exploratory p-values are unadjusted. [Full results and sensitivity checks](grok_pilot/RESULTS.md) · [Attempt metrics](grok_pilot/metrics.csv) · [Design](grok_pilot/DESIGN.md)

### 2. Realistic Delegation (`V2 Track 2`), English Spectrum (`Track 1`) & Parity-Verified `CL-53`
Our V1 baseline `F0_EN_PROSE` is a **complete acceptance specification** (every edge case spelled out), not a messy chat prompt or GitHub issue. In **V2**, we tested realistic multi-file delegation, the 7-arm English-to-spec spectrum, a parity-verified `CL-53` ablation, and official model-card sampling comparisons:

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


### 3. V1 `4B–8B` Single-Function Python & Practical Spec-Authoring Guidelines
- **V1 `CL-62` (53 non-signature-leaking tasks, unified `T=0.6`):** Pooled across `Qwen3-4B`, `Gemma-4-E4B`, and `Qwen3-8B`, `F36` jumped `37.7% → 56.0%` (**`+18.24 pp`, `p = 0.0002`**) and `F26` jumped to `52.2%` (**`+14.47 pp`, `p = 0.0024`**). In the clean matched-system-prompt `CL-53` ablation above, clarification (`M_PLUS` Markdown) drove the lift over `P_RAW`, and no formal notation beat `M_PLUS`.
- **Practical Spec-Authoring Guidelines:** (1) **Pure ASCII only** (Unicode logic glyphs `F8` collapsed to `~50%`), (2) **Mirror implied bans into `[FORBID]`** and strip leading `"do not"`/`"never"` so you never emit doubled negatives (`0/5 → 5/5` on a targeted `Inkling-2-Mini` check), (3) **Hoist base-case guards to `R1`** (`3/5 → 5/5` on a targeted check), (4) **Never lossily paraphrase with a small model** (`D5` dropped `-12.5` to `-27.5 pp`).

---

## Honest Guardrails — What Did *Not* Hold Up & When to Keep Prose

1. **No general accuracy boost on local `Poly8`, `Tauri v2`, or `V2 Track 1` vs. complete acceptance-spec prose:** Pooled across all 17 local models on `Poly8` (`48` tasks), complete prose (`34.1%`) slightly edges out every structured format (`31.4%–32.6%`; `F26` is `-2.7 pp, p = 0.018`). Taking `max(5 specs) - Prose` per 6-task cell produces `+3.2 pp` under random label shuffling alone, so the per-cell lookup table is strictly **exploratory**. On `V2 Track 1` (18 complex Python tasks), Prose beat `F26`/`F36` significantly on BOTH local 6-model cohorts (`-10.2` to `-26.9 pp`).
2. **Total tokens (`in+out`) and `Claude-Sonnet-5.5-Low` cost:** Structured specs cut **thinking and output tokens**, not necessarily total `input + output` tokens (`+5.7%` to `+12.5%` on Claude; `Sonnet-5.5-Low` billed USD `+6.6%`, `p < 0.001`).
3. **3D Spatial Geometry (`Three.js`) on local zero-think models:** Dropped **`-12.0 pp` on average** (`-10.8` to `-14.1 pp`) across all 5 structured formats vs. Prose (`60.5%`). Keep natural English for local 3D geometry.
4. **Hybrid Mamba-2 SSM without `<think>` (`Nemotron-Cascade-3-30B`):** Keep prose on long multi-constraint specs unless `<think>` is enabled.
5. **Effort tier vs. format attribution:** When comparing `Low + Spec` against `Medium + Prose`, lowering reasoning effort `Medium → Low` accounts for a wide model-dependent share of the cut (`Helium` `91.3%`, `Neon` `95.1%`, `Terra` `54.6%`, `Opus 5.6` `33.7%`, `Sonnet 5.5` `106.8%`); the format's independent within-effort contribution is the **`7.7%–68.1%`** thinking-token reduction shown in Table 1.
6. **Regrade & withdrawal transparency:** Tauri v2 (`tauri_algo_02` missing test imports & `tauri_agent_01` rejecting `export async function`) and 9 Postgres-timeout-affected `Poly8` files were fixed and fully regraded (`+135` Tauri false negatives & `+2` Postgres false negatives recovered, `0` regressions). An earlier pre-fix `CL-53` remote RTX 5090 sweep (`1,908` rows) with a field-rendering bug was formally withdrawn and replaced with the parity-verified `CL-53` suite above.

---

## Reproducing All Audits & Playbook From a Clean Checkout

This repository includes the full scrubbed, compressed JSONL datasets (`data/v1_results*.tar.xz` and `data/v2_results.tar.xz`) with SHA-256 checksums (`data/MANIFEST.sha256`):

```bash
# 1. Verify checksums and unpack raw JSONL logs into results/ and v2/results/
sha256sum -c data/MANIFEST.sha256
for f in data/v1_results*.tar.xz data/v2_results.tar.xz; do tar -xJf "$f"; done

# 2. Verify benchmark tasks & harnesses (requires python3, node, sqlite3)
python3 bench/verify_js.py && python3 bench/verify_sql.py

# 3. Regenerate every statistical audit, Markdown ledger, and PROMPT_FORMAT_PLAYBOOK.html
python3 analysis/master_13lang_audit.py
python3 analysis/v2_master_audit.py
# 4. Recompute the separate Grok pilot offline, then rebuild both Playbook copies
python3 grok_pilot/analyze.py > grok_pilot/RESULTS.md
python3 grok_pilot/cache_check.py > grok_pilot/CACHE.md
python3 analysis/build_html_report.py
```

The Playbook embeds the committed [Grok complexity reports and charts](grok_complexity/). To regenerate those inputs from the response archives, follow the [offline instructions](grok_complexity/REPRODUCE.md) before building the Playbook.

---

## Repository Structure

```text
spec-prompting/
├── README.md                          # Overview, headline tables, caveats & reproduction commands
├── README-FOR-AGENTS.md               # Dense agent reference + auto-rendered verbatim wire templates
├── PROMPT_FORMAT_PLAYBOOK.html        # Standalone offline interactive 37x13 lookup playbook
├── docs/index.html                    # GitHub Pages entry point (identical to playbook)
├── data/                              # Scrubbed compressed V1 & V2 JSONL replication archives + SHA-256 manifest
├── formats/                           # All 39 prompt spec renderers (F0..F36)
├── bench/                             # Verified 13-language benchmark suites & real-toolchain verifiers
├── runner/                            # Evaluation runners & harnesses (scrubbed local/API defaults)
├── v2/                                # V2 controlled-suite tasks, runners, fact renderer & preregistration
├── grok_complexity/                  # Two controlled Grok studies, including matched replication
├── grok_pilot/                       # Grok follow-up prompts, responses, tests, metrics and cache check
├── analysis/                          # Statistical permutation tests, V2 audit, code-quality & HTML builder
├── probe/                             # Live 48-layer 3-loop MoE router C++ tracer & analysis scripts
├── specs/RUST_WINNING_PROMPT_SPECS.md # Deep-dive Rust prompt specification guide
└── reports/                           # Full master 13-language, V2 & objective code-quality audit ledgers
```

## License

Public Domain (The Unlicense) — see [`LICENSE`](LICENSE).
