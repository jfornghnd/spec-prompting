# V2 Controlled English-Spectrum, Realistic Delegation & Official Sampling Audit

## 1. V2 Track 1: 7-Arm English-to-Spec Spectrum (18 Fresh Complex Python Tasks)

| Model | N | P (Prose) | M (Markdown) | M+ (Expanded MD) | E5 (Contract) | F26 (Router) | F28 (Native) | F36 (Piecewise) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GPT-6.1-Terra-Low | 126 | 94.4% | 100.0% | 100.0% | 83.3% | 83.3% | 100.0% | 72.2% |
| Helium-Low | 126 | 100.0% | 88.9% | 100.0% | 83.3% | 88.9% | 100.0% | 77.8% |
| Muse-Glimmer-1.5-30B-Low | 126 | 94.4% | 94.4% | 94.4% | 88.9% | 83.3% | 94.4% | 61.1% |
| **Pooled Pilot (3 models)** | 378 | **96.3%** | **94.4%** | **98.2%** | **85.2%** | **85.2%** | **98.2%** | **70.4%** |

## 2. V2 Track 2: Realistic GitHub-Issue & Short-Chat Delegation (12 Mini-Repos, 0-Leak Frozen Lead)

| Sub-Agent (Box D T=0.0) | D0 Direct | D0 Retry | Schema E5 | D1 Lead->MD | D2 Lead->Contract | D3 Lead->ASCII Spec |
|---|---:|---:|---:|---:|---:|---:|
| Gemma4-12B-Dense | 8/12 (67%) | 8/12 (67%) | 12/12 (100%) | 10/12 (83%) | 11/12 (92%) | 11/12 (92%) |
| Gemma4-E4B-Dense | 8/12 (67%) | 9/12 (75%) | 9/12 (75%) | 11/12 (92%) | 11/12 (92%) | 11/12 (92%) |
| Qwen3-4B-Dense | 3/12 (25%) | 3/12 (25%) | 2/12 (17%) | 4/12 (33%) | 5/12 (42%) | 6/12 (50%) |
| Qwen3-8B-Dense | 4/12 (33%) | 2/12 (17%) | 4/12 (33%) | 6/12 (50%) | 8/12 (67%) | 8/12 (67%) |
| Swift-Inkling-2-Mini | 9/12 (75%) | 9/12 (75%) | 10/12 (83%) | 11/12 (92%) | 11/12 (92%) | 10/12 (83%) |
| Ternary-Bonsai-2.5-27B | 8/12 (67%) | 9/12 (75%) | 11/12 (92%) | 12/12 (100%) | 10/12 (83%) | 11/12 (92%) |
| **Pooled 6 Local Models (4B-27B)** | **55.6%** | **55.6%** | **66.7%** | **75.0%** | **77.8%** | **79.2%** |

**Track 2 Pooled Task-Cluster Permutation Tests (`N=12` tasks × 6 models = 72 runs/arm):**
- `D0_RETRY_vs_D0`: **+0.0 pp** (`55.6%` vs `55.6%`, two-sided `p = 1.0000`)
- `SCHEMA_E5_vs_D0`: **+11.1 pp** (`66.7%` vs `55.6%`, two-sided `p = 0.0621`)
- `D1_vs_D0`: **+19.4 pp** (`75.0%` vs `55.6%`, two-sided `p = 0.0042`)
- `D2_vs_D0`: **+22.2 pp** (`77.8%` vs `55.6%`, two-sided `p = 0.0021`)
- `D3_vs_D0`: **+23.6 pp** (`79.2%` vs `55.6%`, two-sided `p = 0.0034`)
- `D3_vs_D1`: **+4.2 pp** (`79.2%` vs `75.0%`, two-sided `p = 0.5021`)

## 3. Clean Parity-Verified CL-53 Ablation (Zero Signature Leaks, Zero Doubled Negatives, Matched System Prompt)

*Note: Pre-fix Box D T=0.0 CL-53 rows (affected by bug A1) are formally withdrawn and excluded here.*

| Model | Sampling | N | P_RAW | M_PLUS | E5_CONTRACT | F26_ROUTER | F28_NATIVE | F36_PIECEWISE | Best vs P_RAW (p) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 318 | 56.6% | 60.4% | 56.6% | 60.4% | 56.6% | 64.2% | **F36_PIECEWISE (+7.5pp, p=0.4380)** |
| Qwen3-4B-Dense | T=0.7, p=0.80, k=20 | 318 | 34.0% | 39.6% | 47.2% | 41.5% | 45.3% | 43.4% | **E5_CONTRACT (+13.2pp, p=0.0910)** |
| Qwen3-8B-Dense | T=0.7, p=0.80, k=20 | 318 | 35.9% | 50.9% | 49.1% | 52.8% | 50.9% | 50.9% | **F26_ROUTER (+17.0pp, p=0.0140)** |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 318 | 67.9% | 73.6% | 69.8% | 69.8% | 67.9% | 75.5% | **F36_PIECEWISE (+7.5pp, p=0.4504)** |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 318 | 81.1% | 83.0% | 81.1% | 83.0% | 81.1% | 81.1% | **M_PLUS (+1.9pp, p=1.0000)** |
| Swift-Inkling-2-Mini | T=0.6, p=0.95 | 318 | 58.5% | 71.7% | 62.3% | 69.8% | 34.0% | 52.8% | **M_PLUS (+13.2pp, p=0.1161)** |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95 | 318 | 77.4% | 69.8% | 75.5% | 73.6% | 79.2% | 73.6% | **F28_NATIVE (+1.9pp, p=1.0000)** |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95 | 318 | 88.7% | 90.6% | 90.6% | 86.8% | 92.5% | 84.9% | **F28_NATIVE (+3.8pp, p=0.4990)** |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 318 | 52.8% | 66.0% | 66.0% | 66.0% | 64.2% | 64.2% | **M_PLUS (+13.2pp, p=0.0395)** |
| **Pooled Small 4B-8B (3 models)** | Official | 954 | **42.1%** | **50.3%** | **50.9%** | **51.6%** | **50.9%** | **52.8%** | **F36_PIECEWISE (+10.7pp, p=0.0268)** |
| **Pooled All Clean CL-53 Models** | Official | 2862 | **61.4%** | **67.3%** | **66.5%** | **67.1%** | **63.5%** | **65.6%** | **M_PLUS (+5.9pp, p=0.0118)** |

## 4. Official Model-Card Sampling (T=1.0) vs Unified T=0.6 Comparison Lines (Core PY20)

| Model | Official Sampling | T=0.6 Prose | T=0.6 Best Struct | Official Prose | Official Best Struct | Official vs T=0.6 Shift |
|---|---|---:|---|---:|---|---:|
| Gemma4-E4B-Dense | T=1.0, p=0.95, k=64 | 25.0% | F14 (20.0%) | 18.3% | F14 (20.0%) | -1.8 pp |
| Gemma4-12B-Dense | T=1.0, p=0.95, k=64 | 38.3% | F14 (50.0%) | 43.3% | F3_ (51.7%) | +2.7 pp |
| Gemma4-26B-A4B | T=1.0, p=0.95, k=64 | 60.0% | F29 (71.7%) | 61.7% | F14 (71.7%) | +4.4 pp |
| Muse-Glimmer-1.5-30B | T=1.0, p=0.95 | 93.3% | F26 (98.3%) | 91.7% | F14 (98.3%) | +1.2 pp |
| Ternary-Bonsai-2.5-27B | T=1.0, p=0.95 | 38.3% | F26 (53.3%) | 51.7% | F28 (53.3%) | +6.0 pp |
| Nemotron-Cascade-3-30B-A3B | T=1.0, p=0.95 | 8.3% | F29 (16.7%) | 10.0% | F29 (10.0%) | -3.3 pp |
