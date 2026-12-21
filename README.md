# spec-prompting

**Better sub-agent coding that reduces token use — pure-ASCII prompt specs backed by 62,131+ real-compiler tests across 25 LLMs and 13 languages.**

[![Interactive Playbook](https://img.shields.io/badge/Interactive_Playbook-25_Models_%C3%97_13_Languages-2563eb?style=for-the-badge)](https://jfornghnd.github.io/spec-prompting/)
[![For Coding Agents](https://img.shields.io/badge/For_Agents-README--FOR--AGENTS.md-10b981?style=for-the-badge)](README-FOR-AGENTS.md)
[![License: Unlicense](https://img.shields.io/badge/License-Unlicense-64748b?style=for-the-badge)](LICENSE)

> **You don't hand-write formal specs.** Humans prompt their lead agent in plain English; the lead agent compiles the task into the winning pure-ASCII spec below before delegating to a coding sub-agent:
>
> ```text
> Human (Plain English) ──► Lead Agent ──► Pure-ASCII Spec (F28 / F26 / F14 / F29 / F36) ──► Coding Sub-Agent
> ```

---

## Open the Interactive Playbook

- **Live Web Playbook (GitHub Pages):** **[jfornghnd.github.io/spec-prompting](https://jfornghnd.github.io/spec-prompting/)**
- **Offline Single-File HTML:** [`PROMPT_FORMAT_PLAYBOOK.html`](PROMPT_FORMAT_PLAYBOOK.html) *(zero external dependencies — download and open in any browser)*
- **Machine-Dense Reference for Orchestrator & Coding Agents:** **[`README-FOR-AGENTS.md`](README-FOR-AGENTS.md)** *(verbatim wire templates, routing table, and 5 causally proven authoring laws)*

---

## Headline Empirical Findings (62,131 Clean Verified Runs)

Every single evaluation was compiled and executed against real toolchains (`rustc`, `g++ -fsanitize=undefined`, `go test -race`, `tsc --strict`, `React + jsdom`, `Three.js`, live `PostgreSQL 16`, `OpenJDK 21`, `Bash 5`, headless `Tauri v2`, `Node.js ES2022`, `SQLite3`, and `Python 3`) across **25 models from 6 labs** (Google DeepMind, OpenAI, Meta, Alibaba Qwen, Thinking Machines, NVIDIA, PrismML) and **39 prompt formats (`F0`–`F36` + Optical Vision)**.

1. **Free Reasoning-Tier Upgrade Across 3 Independent Labs (`16 / 16` paired permutation tests significant, `p = 0.0001`–`0.0275`):**
   - **Google `Helium` (8-language `Poly8`):** `Helium-Low + F28` (**`94.8%`**, `846` think tok, `9.8s`) **beat `Helium-Medium + Prose` (`92.7%`, `2,394` think tok, `15.7s`) by `+2.1 pp` at `2.83×` fewer thinking tokens (`-64.7%`) and `37.6%` lower latency.** On `Helium-Medium`, all 5/5 structured specs beat Prose on accuracy, thinking tokens, latency, clean hygiene, and diff churn simultaneously (`F28` **`95.8%`, `+3.1 pp`**, latency `p = 0.0001`).
   - **OpenAI `GPT-6.1-Terra` & `GPT-6.2-Sol`:** `GPT-6.1-Terra-Low + F14/F34` (**`93.8%`** `Poly8`, **`100.0%`** `Tauri v2`) **beat `GPT-6.1-Terra-Medium + Prose` (`92.7%` `Poly8`, `83.3%` `Tauri v2`) at `3.4×` fewer thinking tokens (`-49.8%`, `p = 0.0018`)** — rescuing `Tauri v2` by **`+16.7 pp`**! On `GPT-6.2-Sol-Medium`, `F26` matched Prose at `95.8%` while cutting **thinking tokens `-35.6%` (`p = 0.0001`)** and **latency `-13.1%` (`p = 0.0003`)**.
   - **Local 30B Reasoning (`Muse-Glimmer-1.5-30B`):** `effort=low + F29` on Rust6 (**`91.7%`, `+16.7 pp`** over `low` Prose) matched `effort=medium` Prose (`91.7%`) at **`6.5×` fewer reasoning characters** and **`2.5×` lower latency**; `F26` cut Python reasoning characters **`-26.2%` (`p = 0.0006`)** on `low` and **`-29.7%` (`p = 0.0001`)** on `medium`.

2. **Capacity-Inversion Scaling Law (4B Edge Models Gain Up to `+24.2` Points / `1.8×` Higher Pass Rate):**
   - On external 62-task Python (`cartridge-looper`), **English Prose finished dead last (`15th / 15`) on all three 4B–8B dense models** (`Qwen3-4B`, `Gemma-4-E4B`, `Qwen3-8B`).
   - Pooled across 4B–8B, **`F36_MATHEMATICAL_PIECEWISE` gained `+17.20 pp` (`95% CI [+9.14, +25.81]`, `p = 0.0002`)** — reaching **`+24.2 pp`** on `Gemma-4-E4B` (`40.3% → 64.5%`, `p = 0.0004`) and **`+22.6 pp`** on `Qwen3-4B` (`29.0% → 51.6%`, `1.78×`, `p = 0.0007`).

3. **Extreme 1.76-Bit Quantization Recovery (`50–100%` of Lost Accuracy Recovered):**
   - On 1.76-bit `Ternary-Bonsai-2.5-27B` (`Q2_0`), structured specs beat Prose across Core Python (`F26` **`+15.0 pp`**), Rust (`F26` **`+16.7 pp`**, matching full 4-bit `Qwen3.8-27B`!), and external `CL-81` (`F3` **`+7.4 pp`**).

4. **MoE vs. Dense & Live 48-Layer Router Mechanism:**
   - At matched 20B–35B total parameters, **Sparse MoEs receive ~1.5× larger accuracy lifts** (`+8.5 pp` avg vs `+5.6 pp` for 4-bit Dense) because structured pure-ASCII specs **broaden 8-expert coalitions (`r = +0.815`) and damp late-loop routing churn (`TV12`)**, whereas ultra-compressed/Unicode specs (`F8`, `F9`) starve semantic experts and collapse (`37.5%–50%`).

5. **Cleaner Code, Not Just More Passes (Zero-LLM-Judge Objective Audit):**
   - On passing solutions only, structured specs cut frontier Rust comment bloat `-29%` to `-44%`, cut bugfix diff churn (`-14.7%` on `Neon-Medium` `F29`), achieve `100%` zero-warning `rustc -D warnings`, and beat Prose on Python AST clean-lint & 8-language `Poly8` static hygiene.

---

## Quick Spec Picker

| Target Sub-Agent Tier | Default Winning Spec | Expected Impact vs. English Prose |
|---|---|---|
| **Google `Helium-Low` / `Helium-Medium`** | **`F28_LANG_NATIVE_SPEC`** (or `F26`) | `+2.1` to `+3.1 pp` `Poly8`, `-10%` to `-20%` thinking tokens (`Low+F28 > Med+Prose`) |
| **Google `Neon-Low` / `Neon-Medium`** | **`F26_TRS_SEMANTIC_ROUTER`** / **`F29`** *(or Prose at 100%)* | `-8%` to `-16%` thinking tokens & `-15%` Rust diff churn at `98–100%` ceiling |
| **OpenAI `GPT-6.1-Terra` / `GPT-6.2-Sol`** | **`F14_TRS_REWRITE`** (`Terra`) / **`F26`** (`Sol-Med`) | `+16.7 pp` `Tauri v2` (`Terra`), `-33%` to `-50%` thinking tokens (`p ≤ 0.0018`) |
| **26B–35B Local Flagship (`Muse-Glimmer`, `Gemma-4`, `Qwen4`, `Inkling`)** | **`F28`** (Polyglot/Tauri) · **`F26`** (Pure Rust) · **`F14`** (SQL/Inkling) · **`F29`** (Bugfixes) | `+3` to `+20 pp` accuracy (`+11.1 pp` Tauri on Muse & Inkling; `3×` SQL on Inkling) |
| **1.76-Bit Quantized (`Ternary-Bonsai-27B`)** | **`F26_TRS_SEMANTIC_ROUTER`** / **`F3_HOARE_FORMAL`** | `+7` to `+17 pp` (recovers `50–100%` of extreme quantization loss) |
| **4B–14B Small / Mid Dense (`Gemma-4-E4B/12B`, `Qwen3-4B/8B/14B`)** | **`F36_MATHEMATICAL_PIECEWISE`** / **`F34_PROLOG_HORN_CLAUSES`** / **`F26`** | **`+16` to `+24 pp`** on Python (`p = 0.0002`); `+6.9 pp` on `Gemma-4-12B` `Poly8` |
| **JavaScript ES2022 Sub-Agents** | **`F5_MINJSON_NATIVE`** | `+20.4 pp` pooled (`p = 0.0074`) |

---

## Honest Guardrails — When *Not* to Use Structured Specs

1. **3D Spatial Geometry (`Three.js`) on zero-think local models:** Dropped **`-11.7 pp`** when 3D coordinate/camera prose was compressed into symbolic rules (frontier models hit `100%` across all formats). Keep natural English for local 3D geometry.
2. **Hybrid Mamba-2 SSM without `<think>` (`Nemotron-Cascade-3-30B`):** Structured specs still boost compact single-function specs (`CL-81` `F26 +4.9 pp`), but break down on long multi-constraint specs when `<think>` scratchpads are disabled.
3. **`F28` doc-comment mirroring on pure Rust (`Muse-Glimmer` & `Gemma-4`):** Use **`F26`** instead of `F28` on pure Rust for those two models; `F28` stays #1 on `Poly8` and `Tauri v2`.
4. **Never ask a small model to paraphrase prose into a spec:** Zero-shot small-model self-compilation dropped `-12.5` to `-27.5 pp` by dropping edge cases. Always emit specs deterministically or from a frontier lead agent.

---

## Repository Structure

```text
spec-prompting/
├── README.md                          # Human-facing overview & headline findings
├── README-FOR-AGENTS.md               # Ultra-dense routing table, wire templates & laws for AI agents
├── PROMPT_FORMAT_PLAYBOOK.html        # Standalone offline interactive 25x13 lookup playbook
├── docs/index.html                    # GitHub Pages entry point (identical to playbook)
├── formats/                           # All 39 prompt spec renderers (F0..F36)
├── bench/                             # Verified 13-language benchmark suites & real-toolchain verifiers
├── analysis/                          # Statistical permutation tests, objective code-quality & HTML builder
├── probe/                             # Live 48-layer 3-loop MoE router C++ tracer & analysis scripts
├── specs/RUST_WINNING_PROMPT_SPECS.md # Deep-dive Rust prompt specification guide
└── reports/                           # Full master 13-language statistical & code-quality audit ledgers
```

## License

Released into the public domain under [The Unlicense](LICENSE).
