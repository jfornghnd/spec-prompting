# Master 13-Language Statistical Audit

## 1. Poly8 (8 Languages: C++20, Go, TS/Node, React, Three.js, PostgreSQL 16, Java 21, Bash 5)

| Model | N | Prose | F14 | F26 | F28 | F34 | F36 | Best Struct | Delta vs Prose | p-val (best) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| Neon-Medium (Frontier) | 576 | 100.0% | 97.9% | 97.9% | 97.9% | 97.9% | 97.9% | **F34_Prolog (97.9%)** | **-2.1 pp** | 1.0000 |
| Neon-Low (Frontier) | 576 | 99.0% | 96.9% | 97.9% | 96.9% | 95.8% | 96.9% | **F26_Router (97.9%)** | **-1.0 pp** | 1.0000 |
| Helium-Medium (Frontier) | 576 | 92.7% | 94.8% | 94.8% | 95.8% | 94.8% | 94.8% | **F28_Native (95.8%)** | **+3.1 pp** | 0.2450 |
| Helium-Low (Frontier) | 576 | 92.7% | 93.8% | 92.7% | 94.8% | 92.7% | 91.7% | **F28_Native (94.8%)** | **+2.1 pp** | 0.4950 |
| GPT-6.2-Sol-Medium (Frontier) | 576 | 95.8% | 94.8% | 95.8% | 94.8% | 95.8% | 95.8% | **F26_Router (95.8%)** | **+0.0 pp** | 1.0000 |
| GPT-6.2-Sol-Low (Frontier) | 576 | 93.8% | 93.8% | 93.8% | 92.7% | 93.8% | 93.8% | **F14_TRS (93.8%)** | **+0.0 pp** | 1.0000 |
| GPT-6.1-Terra-Medium (Frontier) | 576 | 92.7% | 93.8% | 89.6% | 91.7% | 92.7% | 93.8% | **F14_TRS (93.8%)** | **+1.0 pp** | 1.0000 |
| GPT-6.1-Terra-Low (Frontier) | 576 | 90.6% | 93.8% | 90.6% | 90.6% | 93.8% | 89.6% | **F34_Prolog (93.8%)** | **+3.1 pp** | 0.5068 |
| Grok-4.7-Medium (Frontier) | 574 | 91.7% | 91.6% | 94.7% | 90.6% | 93.8% | 89.6% | **F26_Router (94.7%)** | **+3.1 pp** | 0.5615 |
| Grok-4.7-Low (Frontier) | 576 | 91.7% | 89.6% | 92.7% | 92.7% | 91.7% | 86.5% | **F26_Router (92.7%)** | **+1.0 pp** | 1.0000 |
| Grok-4.6-Medium (Frontier) | 576 | 89.6% | 89.6% | 88.5% | 90.6% | 89.6% | 91.7% | **F36_Piecewise (91.7%)** | **+2.1 pp** | 0.7482 |
| Grok-4.6-Low (Frontier) | 576 | 83.3% | 81.2% | 82.3% | 82.3% | 85.4% | 85.4% | **F36_Piecewise (85.4%)** | **+2.1 pp** | 0.6905 |
| Claude-Opus-5.6-Medium (Frontier) | 576 | 95.8% | 95.8% | 95.8% | 95.8% | 95.8% | 95.8% | **F26_Router (95.8%)** | **+0.0 pp** | 1.0000 |
| Claude-Opus-5.6-Low (Frontier) | 576 | 95.8% | 95.8% | 94.8% | 95.8% | 95.8% | 95.8% | **F34_Prolog (95.8%)** | **+0.0 pp** | 1.0000 |
| Claude-Sonnet-5.6-Medium (Frontier) | 576 | 97.9% | 96.9% | 93.8% | 97.9% | 96.9% | 95.8% | **F28_Native (97.9%)** | **+0.0 pp** | 1.0000 |
| Claude-Sonnet-5.6-Low (Frontier) | 576 | 96.9% | 96.9% | 96.9% | 97.9% | 96.9% | 94.8% | **F28_Native (97.9%)** | **+1.0 pp** | 1.0000 |
| Claude-Opus-5.5-Medium (Frontier) | 576 | 95.8% | 94.8% | 95.8% | 95.8% | 95.8% | 95.8% | **F34_Prolog (95.8%)** | **+0.0 pp** | 1.0000 |
| Claude-Opus-5.5-Low (Frontier) | 576 | 94.8% | 95.8% | 95.8% | 93.8% | 94.8% | 93.8% | **F26_Router (95.8%)** | **+1.0 pp** | 1.0000 |
| Claude-Sonnet-5.5-Medium (Frontier) | 576 | 95.8% | 93.8% | 94.8% | 92.7% | 93.8% | 95.8% | **F36_Piecewise (95.8%)** | **+0.0 pp** | 1.0000 |
| Claude-Sonnet-5.5-Low (Frontier) | 576 | 95.8% | 92.7% | 95.8% | 94.8% | 92.7% | 92.7% | **F26_Router (95.8%)** | **+0.0 pp** | 1.0000 |
| Muse-Glimmer-1.5-30B-Dense | 864 | 77.8% | 79.2% | 76.4% | 81.2% | 72.2% | 75.7% | **F28_Native (81.2%)** | **+3.5 pp** | 0.2693 |
| Qwen3.8-27B-Base | 864 | 52.8% | 52.8% | 53.5% | 45.8% | 54.2% | 59.0% | **F36_Piecewise (59.0%)** | **+6.2 pp** | 0.1973 |
| Qwen3.8-27B-Coder | 864 | 56.2% | 56.2% | 48.6% | 47.2% | 49.3% | 50.0% | **F14_TRS (56.2%)** | **+0.0 pp** | 1.0000 |
| Qwen4-35B-A3B | 864 | 56.9% | 50.7% | 54.2% | 53.5% | 54.9% | 54.2% | **F34_Prolog (54.9%)** | **-2.1 pp** | 0.7522 |
| Gemma4-26B-A4B | 864 | 52.1% | 45.8% | 51.4% | 47.9% | 54.9% | 50.7% | **F34_Prolog (54.9%)** | **+2.8 pp** | 0.7148 |
| Swift-Inkling-2-Mini | 864 | 48.6% | 48.6% | 41.7% | 45.8% | 54.9% | 54.9% | **F34_Prolog (54.9%)** | **+6.2 pp** | 0.2178 |
| Inkling-2-Mini | 864 | 43.1% | 47.2% | 40.3% | 42.4% | 44.4% | 36.1% | **F14_TRS (47.2%)** | **+4.2 pp** | 0.3988 |
| Zero-Cool-Mini | 864 | 38.2% | 47.9% | 32.6% | 42.4% | 34.0% | 37.5% | **F14_TRS (47.9%)** | **+9.7 pp** | 0.0932 |
| Ternary-Bonsai-2.5-27B | 864 | 38.2% | 34.0% | 34.0% | 36.1% | 41.7% | 34.0% | **F34_Prolog (41.7%)** | **+3.5 pp** | 0.5540 |
| GPT-OSS-20B-MoE | 864 | 26.4% | 18.8% | 21.5% | 22.9% | 15.3% | 18.8% | **F28_Native (22.9%)** | **-3.5 pp** | 0.5900 |
| Gemma4-12B-Dense | 864 | 26.4% | 26.4% | 33.3% | 31.9% | 27.1% | 27.8% | **F26_Router (33.3%)** | **+6.9 pp** | 0.1331 |
| Qwen2.5-Coder-14B | 864 | 11.8% | 8.3% | 9.0% | 11.8% | 9.7% | 7.6% | **F28_Native (11.8%)** | **+0.0 pp** | 1.0000 |
| Qwen3-14B-Dense | 864 | 9.7% | 6.2% | 6.2% | 11.1% | 6.2% | 8.3% | **F28_Native (11.1%)** | **+1.4 pp** | 0.8591 |
| Qwen3-8B-Dense | 864 | 4.2% | 8.3% | 2.8% | 4.2% | 5.6% | 3.5% | **F14_TRS (8.3%)** | **+4.2 pp** | 0.1536 |
| Gemma4-E4B-Dense | 864 | 16.7% | 11.8% | 16.7% | 12.5% | 8.3% | 12.5% | **F26_Router (16.7%)** | **+0.0 pp** | 1.0000 |
| Qwen3-4B-Dense | 864 | 2.8% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | **F14_TRS (0.0%)** | **-2.8 pp** | 0.4942 |
| Nemotron-Cascade-3-30B-A3B | 864 | 17.4% | 11.1% | 11.1% | 13.2% | 11.1% | 16.7% | **F36_Piecewise (16.7%)** | **-0.7 pp** | 1.0000 |

### Poly8 Per-Language Pooled Breakdown (All Local Models)

| Language | N | Prose | F14 | F26 | F28 | F34 | F36 | Best vs Prose |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| bash | 1836 | 13.7% | 13.7% | 13.1% | 12.8% | 16.3% | 13.7% | **F34_Prolog (+2.6 pp)** |
| cpp | 1836 | 44.4% | 47.4% | 47.4% | 46.1% | 42.8% | 44.8% | **F14_TRS (+3.0 pp)** |
| go | 1836 | 30.1% | 32.7% | 33.3% | 36.0% | 34.6% | 34.0% | **F28_Native (+5.9 pp)** |
| java | 1836 | 26.1% | 24.8% | 22.2% | 21.9% | 21.9% | 24.5% | **F14_TRS (-1.3 pp)** |
| postgres | 1836 | 34.0% | 30.7% | 28.1% | 32.4% | 28.1% | 31.1% | **F28_Native (-1.6 pp)** |
| react | 1836 | 49.0% | 47.7% | 44.1% | 47.1% | 50.6% | 46.4% | **F34_Prolog (+1.6 pp)** |
| threejs | 1836 | 60.5% | 48.7% | 49.7% | 48.7% | 46.4% | 49.0% | **F26_Router (-10.8 pp)** |
| typescript | 1836 | 14.7% | 14.7% | 13.1% | 14.1% | 15.0% | 14.1% | **F34_Prolog (+0.3 pp)** |

## 2. Tauri v2 (Poly9: Headless Rust <-> TypeScript IPC)

| Model | N | Prose | F14 | F26 | F28 | F34 | F36 | Best Struct | Delta vs Prose |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| Neon-Medium (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F34_Prolog (100.0%)** | **+0.0 pp** |
| Neon-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F14_TRS (100.0%)** | **+0.0 pp** |
| Helium-Medium (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F28_Native (100.0%)** | **+0.0 pp** |
| Helium-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F26_Router (100.0%)** | **+0.0 pp** |
| GPT-6.2-Sol-Medium (Frontier) | 72 | 83.3% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F26_Router (100.0%)** | **+16.7 pp** |
| GPT-6.2-Sol-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F28_Native (100.0%)** | **+0.0 pp** |
| GPT-6.1-Terra-Medium (Frontier) | 72 | 83.3% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F36_Piecewise (100.0%)** | **+16.7 pp** |
| GPT-6.1-Terra-Low (Frontier) | 72 | 83.3% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F26_Router (100.0%)** | **+16.7 pp** |
| Grok-4.7-Medium (Frontier) | 72 | 100.0% | 91.7% | 100.0% | 75.0% | 83.3% | 91.7% | **F26_Router (100.0%)** | **+0.0 pp** |
| Grok-4.7-Low (Frontier) | 72 | 83.3% | 75.0% | 83.3% | 83.3% | 83.3% | 75.0% | **F26_Router (83.3%)** | **+0.0 pp** |
| Grok-4.6-Medium (Frontier) | 72 | 75.0% | 91.7% | 83.3% | 91.7% | 91.7% | 83.3% | **F14_TRS (91.7%)** | **+16.7 pp** |
| Grok-4.6-Low (Frontier) | 72 | 83.3% | 83.3% | 83.3% | 83.3% | 83.3% | 83.3% | **F26_Router (83.3%)** | **+0.0 pp** |
| Claude-Opus-5.6-Medium (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F26_Router (100.0%)** | **+0.0 pp** |
| Claude-Opus-5.6-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F26_Router (100.0%)** | **+0.0 pp** |
| Claude-Sonnet-5.6-Medium (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F26_Router (100.0%)** | **+0.0 pp** |
| Claude-Sonnet-5.6-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 91.7% | 100.0% | **F26_Router (100.0%)** | **+0.0 pp** |
| Claude-Opus-5.5-Medium (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F28_Native (100.0%)** | **+0.0 pp** |
| Claude-Opus-5.5-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F34_Prolog (100.0%)** | **+0.0 pp** |
| Claude-Sonnet-5.5-Medium (Frontier) | 72 | 91.7% | 100.0% | 91.7% | 100.0% | 100.0% | 100.0% | **F14_TRS (100.0%)** | **+8.3 pp** |
| Claude-Sonnet-5.5-Low (Frontier) | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **F34_Prolog (100.0%)** | **+0.0 pp** |
| Muse-Glimmer-1.5-30B-Dense | 108 | 66.7% | 77.8% | 77.8% | 77.8% | 83.3% | 72.2% | **F34_Prolog (83.3%)** | **+16.7 pp** |
| Qwen3.8-27B-Base | 108 | 61.1% | 55.6% | 50.0% | 55.6% | 50.0% | 44.4% | **F14_TRS (55.6%)** | **-5.5 pp** |
| Qwen3.8-27B-Coder | 108 | 66.7% | 38.9% | 55.6% | 44.4% | 61.1% | 38.9% | **F34_Prolog (61.1%)** | **-5.6 pp** |
| Qwen4-35B-A3B | 108 | 55.6% | 44.4% | 55.6% | 33.3% | 50.0% | 33.3% | **F26_Router (55.6%)** | **+0.0 pp** |
| Gemma4-26B-A4B | 108 | 50.0% | 33.3% | 33.3% | 38.9% | 27.8% | 27.8% | **F28_Native (38.9%)** | **-11.1 pp** |
| Swift-Inkling-2-Mini | 108 | 55.6% | 33.3% | 22.2% | 44.4% | 55.6% | 44.4% | **F34_Prolog (55.6%)** | **+0.0 pp** |
| Inkling-2-Mini | 108 | 44.4% | 50.0% | 27.8% | 38.9% | 33.3% | 22.2% | **F14_TRS (50.0%)** | **+5.6 pp** |
| Zero-Cool-Mini | 108 | 27.8% | 33.3% | 33.3% | 11.1% | 22.2% | 33.3% | **F36_Piecewise (33.3%)** | **+5.5 pp** |
| Ternary-Bonsai-2.5-27B | 108 | 44.4% | 11.1% | 0.0% | 27.8% | 11.1% | 16.7% | **F28_Native (27.8%)** | **-16.7 pp** |
| GPT-OSS-20B-MoE | 108 | 22.2% | 22.2% | 11.1% | 22.2% | 11.1% | 0.0% | **F14_TRS (22.2%)** | **+0.0 pp** |
| Gemma4-12B-Dense | 108 | 16.7% | 5.6% | 11.1% | 5.6% | 11.1% | 11.1% | **F36_Piecewise (11.1%)** | **-5.6 pp** |
| Qwen2.5-Coder-14B | 108 | 16.7% | 11.1% | 16.7% | 16.7% | 11.1% | 11.1% | **F26_Router (16.7%)** | **+0.0 pp** |
| Qwen3-14B-Dense | 108 | 27.8% | 16.7% | 16.7% | 16.7% | 16.7% | 11.1% | **F26_Router (16.7%)** | **-11.1 pp** |
| Qwen3-8B-Dense | 108 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | **F28_Native (0.0%)** | **+0.0 pp** |
| Gemma4-E4B-Dense | 108 | 33.3% | 5.6% | 0.0% | 11.1% | 0.0% | 5.6% | **F28_Native (11.1%)** | **-22.2 pp** |
| Qwen3-4B-Dense | 108 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | **F14_TRS (0.0%)** | **+0.0 pp** |
| Nemotron-Cascade-3-30B-A3B | 108 | 11.1% | 5.6% | 5.6% | 5.6% | 5.6% | 0.0% | **F14_TRS (5.6%)** | **-5.5 pp** |

## 3. Frontier Cloud Reasoning-Token & Latency Pareto Scaling (Helium & Neon)

| Model & Suite | N | Prose Acc | Best Struct Acc | Prose Think | Best Struct Think | Think Delta | Prose Lat(s) | Best Lat(s) |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Helium-Low | 4-Suite Core (Py20+Rust6+SQL6+JS6) | 588 | 100.0% | **F5_MINJSON_NATIVE 100.0%** (+0.0 pp) | 1036 | 851 | **-17.9%** | 11.7 | 10.7 |
| Helium-Medium | 4-Suite Core (Py20+Rust6+SQL6+JS6) | 588 | 100.0% | **F14_TRS 100.0%** (+0.0 pp) | 2377 | 2117 | **-10.9%** | 15.1 | 13.9 |
| Helium-Low | Held-Out Py12 | 120 | 91.7% | **F29_Diff 91.7%** (+0.0 pp) | 833 | 662 | **-20.5%** | 9.0 | 7.9 |
| Helium-Medium | Held-Out Py12 | 120 | 91.7% | **F28_Native 91.7%** (+0.0 pp) | 1877 | 1704 | **-9.2%** | 12.3 | 11.7 |
| Helium-Low | Poly8 (8 Languages) | 576 | 92.7% | **F28_Native 94.8%** (+2.1 pp) | 982 | 846 | **-13.8%** | 10.7 | 9.8 |
| Helium-Medium | Poly8 (8 Languages) | 576 | 92.7% | **F28_Native 95.8%** (+3.1 pp) | 2394 | 2171 | **-9.3%** | 15.7 | 13.8 |
| Helium-Low | Tauri v2 | 72 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 936 | 909 | **-2.9%** | 11.7 | 11.8 |
| Helium-Medium | Tauri v2 | 72 | 100.0% | **F28_Native 100.0%** (+0.0 pp) | 1627 | 1767 | **+8.6%** | 13.6 | 14.3 |
| Neon-Low | 4-Suite Core | 588 | 100.0% | **F14_TRS 100.0%** (+0.0 pp) | 1991 | 1785 | **-10.4%** | 22.3 | 20.0 |
| Neon-Medium | 4-Suite Core | 588 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 5087 | 4274 | **-16.0%** | 41.1 | 35.4 |
| Neon-Low | Poly8 (8 Languages) | 576 | 99.0% | **F26_Router 97.9%** (-1.0 pp) | 1900 | 1754 | **-7.7%** | 24.4 | 21.7 |
| Neon-Medium | Poly8 (8 Languages) | 576 | 100.0% | **F34_Prolog 97.9%** (-2.1 pp) | 4735 | 4154 | **-12.3%** | 41.1 | 37.0 |
| Neon-Low | Tauri v2 | 72 | 100.0% | **F14_TRS 100.0%** (+0.0 pp) | 1398 | 1486 | **+6.3%** | 22.6 | 23.2 |
| Neon-Medium | Tauri v2 | 72 | 100.0% | **F34_Prolog 100.0%** (+0.0 pp) | 3308 | 3554 | **+7.4%** | 33.8 | 35.0 |
| GPT-6.1-Terra-Low | 4-Suite Core | 380 | 100.0% | **F5_MINJSON_NATIVE 100.0%** (+0.0 pp) | 32 | 66 | **+109.2%** | 11.4 | 17.2 |
| GPT-6.1-Terra-Medium | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 70 | 46 | **-35.2%** | 12.1 | 10.2 |
| GPT-6.1-Terra-Low | Poly8 (8 Languages) | 576 | 90.6% | **F34_Prolog 93.8%** (+3.1 pp) | 59 | 29 | **-49.9%** | 18.4 | 17.3 |
| GPT-6.1-Terra-Medium | Poly8 (8 Languages) | 576 | 92.7% | **F14_TRS 93.8%** (+1.0 pp) | 107 | 71 | **-33.3%** | 19.5 | 18.1 |
| GPT-6.1-Terra-Low | Tauri v2 | 72 | 83.3% | **F26_Router 100.0%** (+16.7 pp) | 16 | 5 | **-66.0%** | 26.4 | 25.9 |
| GPT-6.1-Terra-Medium | Tauri v2 | 72 | 83.3% | **F36_Piecewise 100.0%** (+16.7 pp) | 26 | 31 | **+16.3%** | 27.7 | 26.4 |
| GPT-6.2-Sol-Low | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 0 | 0 | **+0.0%** | 17.6 | 16.9 |
| GPT-6.2-Sol-Medium | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 226 | 65 | **-71.4%** | 18.6 | 13.6 |
| GPT-6.2-Sol-Low | Poly8 (8 Languages) | 576 | 93.8% | **F14_TRS 93.8%** (+0.0 pp) | 0 | 0 | **+0.0%** | 19.2 | 18.9 |
| GPT-6.2-Sol-Medium | Poly8 (8 Languages) | 576 | 95.8% | **F26_Router 95.8%** (+0.0 pp) | 485 | 312 | **-35.7%** | 29.4 | 25.5 |
| GPT-6.2-Sol-Low | Tauri v2 | 72 | 100.0% | **F28_Native 100.0%** (+0.0 pp) | 0 | 0 | **+0.0%** | 30.3 | 30.0 |
| GPT-6.2-Sol-Medium | Tauri v2 | 72 | 83.3% | **F26_Router 100.0%** (+16.7 pp) | 70 | 88 | **+26.2%** | 32.0 | 32.0 |
| Grok-4.7-Low | 4-Suite Core | 380 | 97.4% | **F5_MINJSON_NATIVE 100.0%** (+2.6 pp) | 4647 | 4464 | **-3.9%** | 56.9 | 54.5 |
| Grok-4.7-Medium | 4-Suite Core | 379 | 100.0% | **F14_TRS 100.0%** (+0.0 pp) | 9836 | 8292 | **-15.7%** | 120.2 | 100.6 |
| Grok-4.7-Low | Poly8 (8 Languages) | 576 | 91.7% | **F26_Router 92.7%** (+1.0 pp) | 4527 | 3344 | **-26.1%** | 58.9 | 45.8 |
| Grok-4.7-Medium | Poly8 (8 Languages) | 574 | 91.7% | **F26_Router 94.7%** (+3.1 pp) | 13614 | 10198 | **-25.1%** | 165.8 | 121.9 |
| Grok-4.7-Low | Tauri v2 | 72 | 83.3% | **F26_Router 83.3%** (+0.0 pp) | 1926 | 2327 | **+20.8%** | 26.9 | 31.6 |
| Grok-4.7-Medium | Tauri v2 | 72 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 6260 | 7470 | **+19.3%** | 85.9 | 93.2 |
| Grok-4.6-Low | 4-Suite Core | 380 | 93.4% | **F29_Diff 95.3%** (+1.9 pp) | 897 | 697 | **-22.3%** | 16.8 | 13.1 |
| Grok-4.6-Medium | 4-Suite Core | 380 | 98.7% | **F29_Diff 100.0%** (+1.3 pp) | 4197 | 3244 | **-22.7%** | 39.3 | 37.8 |
| Grok-4.6-Low | Poly8 (8 Languages) | 576 | 83.3% | **F36_Piecewise 85.4%** (+2.1 pp) | 91 | 64 | **-29.5%** | 10.0 | 9.0 |
| Grok-4.6-Medium | Poly8 (8 Languages) | 576 | 89.6% | **F36_Piecewise 91.7%** (+2.1 pp) | 3195 | 2867 | **-10.3%** | 39.7 | 37.8 |
| Grok-4.6-Low | Tauri v2 | 72 | 83.3% | **F26_Router 83.3%** (+0.0 pp) | 20 | 24 | **+18.6%** | 8.5 | 8.3 |
| Grok-4.6-Medium | Tauri v2 | 72 | 75.0% | **F14_TRS 91.7%** (+16.7 pp) | 1589 | 2101 | **+32.2%** | 29.0 | 41.2 |
| Claude-Opus-5.6-Low | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 411 | 226 | **-45.0%** | 9.7 | 7.0 |
| Claude-Opus-5.6-Medium | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 457 | 243 | **-46.9%** | 10.2 | 7.2 |
| Claude-Opus-5.6-Low | Poly8 (8 Languages) | 576 | 95.8% | **F34_Prolog 95.8%** (+0.0 pp) | 640 | 501 | **-21.7%** | 16.2 | 14.7 |
| Claude-Opus-5.6-Medium | Poly8 (8 Languages) | 576 | 95.8% | **F26_Router 95.8%** (+0.0 pp) | 716 | 574 | **-19.9%** | 16.9 | 15.5 |
| Claude-Opus-5.6-Low | Tauri v2 | 72 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 348 | 412 | **+18.5%** | 20.6 | 21.4 |
| Claude-Opus-5.6-Medium | Tauri v2 | 72 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 358 | 493 | **+37.9%** | 20.6 | 22.1 |
| Claude-Sonnet-5.6-Low | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 363 | 256 | **-29.5%** | 7.0 | 5.9 |
| Claude-Sonnet-5.6-Medium | 4-Suite Core | 380 | 100.0% | **F29_Diff 100.0%** (+0.0 pp) | 577 | 366 | **-36.7%** | 8.5 | 6.6 |
| Claude-Sonnet-5.6-Low | Poly8 (8 Languages) | 576 | 96.9% | **F28_Native 97.9%** (+1.0 pp) | 569 | 590 | **+3.7%** | 11.5 | 11.4 |
| Claude-Sonnet-5.6-Medium | Poly8 (8 Languages) | 576 | 97.9% | **F28_Native 97.9%** (+0.0 pp) | 803 | 842 | **+4.9%** | 13.2 | 13.2 |
| Claude-Sonnet-5.6-Low | Tauri v2 | 72 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 450 | 489 | **+8.6%** | 15.4 | 15.4 |
| Claude-Sonnet-5.6-Medium | Tauri v2 | 72 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 650 | 664 | **+2.2%** | 17.1 | 16.9 |
| Claude-Opus-5.5-Low | 4-Suite Core | 380 | 100.0% | **F26_Router 100.0%** (+0.0 pp) | 192 | 148 | **-23.3%** | 7.8 | 7.2 |
| Claude-Opus-5.5-Medium | 4-Suite Core | 380 | 98.7% | **F26_Router 100.0%** (+1.3 pp) | 484 | 377 | **-22.1%** | 10.9 | 9.6 |
| Claude-Opus-5.5-Low | Poly8 (8 Languages) | 576 | 94.8% | **F26_Router 95.8%** (+1.0 pp) | 109 | 75 | **-31.5%** | 11.1 | 10.4 |
| Claude-Opus-5.5-Medium | Poly8 (8 Languages) | 576 | 95.8% | **F34_Prolog 95.8%** (+0.0 pp) | 434 | 351 | **-19.1%** | 15.4 | 14.0 |
| Claude-Opus-5.5-Low | Tauri v2 | 72 | 100.0% | **F34_Prolog 100.0%** (+0.0 pp) | 0 | 75 | **+7530.0%** | 16.1 | 17.2 |
| Claude-Opus-5.5-Medium | Tauri v2 | 72 | 100.0% | **F28_Native 100.0%** (+0.0 pp) | 186 | 350 | **+88.2%** | 19.3 | 20.1 |
| Claude-Sonnet-5.5-Low | 4-Suite Core | 380 | 98.7% | **F29_Diff 100.0%** (+1.3 pp) | 380 | 363 | **-4.4%** | 7.3 | 6.7 |
| Claude-Sonnet-5.5-Medium | 4-Suite Core | 380 | 98.7% | **F26_Router 100.0%** (+1.3 pp) | 503 | 488 | **-2.9%** | 8.4 | 8.2 |
| Claude-Sonnet-5.5-Low | Poly8 (8 Languages) | 576 | 95.8% | **F26_Router 95.8%** (+0.0 pp) | 235 | 242 | **+3.1%** | 8.7 | 8.9 |
| Claude-Sonnet-5.5-Medium | Poly8 (8 Languages) | 576 | 95.8% | **F36_Piecewise 95.8%** (+0.0 pp) | 350 | 411 | **+17.3%** | 9.9 | 10.4 |
| Claude-Sonnet-5.5-Low | Tauri v2 | 72 | 100.0% | **F34_Prolog 100.0%** (+0.0 pp) | 95 | 188 | **+98.1%** | 11.2 | 12.0 |
| Claude-Sonnet-5.5-Medium | Tauri v2 | 72 | 91.7% | **F14_TRS 100.0%** (+8.3 pp) | 192 | 358 | **+86.3%** | 12.5 | 13.7 |

## 4. Local 30B Reasoning-Effort Curve (Muse-Glimmer-1.5-30B on 24GB 5090 Laptop)

| Effort | Suite | Format | Pass | Rate | Avg Reason Chars | Avg Comp Tok | Avg Sec |
|---|---|---|---:|---:|---:|---:|---:|
| low | rust6 | F0_Prose | 9/12 | 75.0% | 528 | 485 | 2.9 |
| low | rust6 | F14_TRS | 10/12 | 83.3% | 560 | 507 | 3.1 |
| low | rust6 | F26_Router | 10/12 | 83.3% | 461 | 448 | 2.7 |
| low | rust6 | F28_Native | 10/12 | 83.3% | 446 | 451 | 2.7 |
| low | rust6 | F29_Diff | 11/12 | 91.7% | 430 | 450 | 2.8 |
| low | py20 | F0_Prose | 40/40 | 100.0% | 1643 | 992 | 7.9 |
| low | py20 | F14_TRS | 40/40 | 100.0% | 1333 | 909 | 7.8 |
| low | py20 | F26_Router | 40/40 | 100.0% | 1213 | 884 | 10.4 |
| low | py20 | F28_Native | 39/40 | 97.5% | 1363 | 926 | 7.8 |
| low | py20 | F29_Diff | 40/40 | 100.0% | 1316 | 875 | 9.3 |
| medium | rust6 | F0_Prose | 11/12 | 91.7% | 2790 | 1071 | 6.9 |
| medium | rust6 | F14_TRS | 11/12 | 91.7% | 2130 | 901 | 6.2 |
| medium | rust6 | F26_Router | 11/12 | 91.7% | 2239 | 896 | 6.5 |
| medium | rust6 | F28_Native | 10/12 | 83.3% | 2486 | 994 | 6.4 |
| medium | rust6 | F29_Diff | 10/12 | 83.3% | 2207 | 943 | 5.5 |
| medium | py20 | F0_Prose | 40/40 | 100.0% | 6278 | 2074 | 16.6 |
| medium | py20 | F14_TRS | 39/40 | 97.5% | 4576 | 1661 | 15.9 |
| medium | py20 | F26_Router | 39/40 | 97.5% | 4412 | 1621 | 13.1 |
| medium | py20 | F28_Native | 33/33 | 100.0% | 4833 | 1742 | 40.4 |
| medium | py20 | F29_Diff | 20/20 | 100.0% | 4569 | 1637 | 11.9 |

## 5. 4B -> 35B Capacity-Inversion Scaling Law (External CL-62 Python, 15 Formats)

| Model | N | Prose | Prose Rank / 15 | Best Struct | Delta vs Prose | p-val |
|---|---:|---:|---:|---|---:|---:|
| Qwen3-4B-Dense (4B) | 930 | 29.0% | 15/15 | **F35_TABLE_TRUTH_MATRIX (51.6%)** | **+22.6 pp** | 0.0007 |
| Gemma4-E4B-Dense (4.5B) | 930 | 40.3% | 15/15 | **F36_Piecewise (64.5%)** | **+24.2 pp** | 0.0004 |
| Qwen3-8B-Dense (8B) | 930 | 35.5% | 15/15 | **F32_CONTRACT_IR_SSA (51.6%)** | **+16.1 pp** | 0.0059 |
| Gemma4-12B-Dense (12B) | 930 | 74.2% | 6/15 | **F26_Router (82.3%)** | **+8.1 pp** | 0.2566 |
| Qwen3-14B-Dense (14B) | 930 | 53.2% | 9/15 | **F3_Hoare (59.7%)** | **+6.5 pp** | 0.4518 |
| Gemma4-26B-A4B (26B MoE) | 930 | 80.7% | 2/15 | **F26_Router (82.3%)** | **+1.6 pp** | 1.0000 |
| Qwen3.8-27B-Base (27B) | 930 | 85.5% | 1/15 | **F34_Prolog (85.5%)** | **+0.0 pp** | 1.0000 |
| Qwen3.8-27B-Coder (27B) | 930 | 77.4% | 10/15 | **F26_Router (85.5%)** | **+8.1 pp** | 0.2350 |
| Inkling-2-Mini (30B MoE) | 930 | 82.3% | 2/15 | **F5_MINJSON_NATIVE (83.9%)** | **+1.6 pp** | 1.0000 |
| Muse-Glimmer-1.5-30B (30B) | 2790 | 92.5% | 1/15 | **F30_ULTRA_COMPACT_DENSE (91.4%)** | **-1.1 pp** | 0.8117 |
| Qwen4-35B-A3B (35B MoE) | 1922 | 86.6% | 2/15 | **F36_Piecewise (87.1%)** | **+0.5 pp** | 1.0000 |

## 6. Architecture, Coder-Distillation & 1.76-Bit Ternary Quantization Ablations

| Model & Suite | N | Prose | Best Struct | Delta vs Prose | p-val |
|---|---:|---:|---|---:|---:|
| Qwen3.8-27B-Base | Core Py20 | 360 | 68.3% | **F26_Router (66.7%)** | **-1.7 pp** | 1.0000 |
| Qwen3.8-27B-Coder | Core Py20 | 360 | 60.0% | **F29_Diff (58.3%)** | **-1.7 pp** | 1.0000 |
| Ternary-Bonsai-2.5-27B (1.76b) | Core Py20 | 360 | 38.3% | **F26_Router (53.3%)** | **+15.0 pp** | 0.0534 |
| GPT-OSS-20B-MoE | Core Py20 | 360 | 26.7% | **F29_Diff (33.3%)** | **+6.7 pp** | 0.3669 |
| Nemotron-Cascade-3-30B (Mamba-2) | Core Py20 | 360 | 8.3% | **F29_Diff (16.7%)** | **+8.3 pp** | 0.3860 |
| Qwen3.8-27B-Base | Rust6 | 108 | 72.2% | **F14_TRS (83.3%)** | **+11.1 pp** | 0.6253 |
| Qwen3.8-27B-Coder | Rust6 | 108 | 88.9% | **F29_Diff (88.9%)** | **+0.0 pp** | 1.0000 |
| Ternary-Bonsai-2.5-27B (1.76b) | Rust6 | 108 | 66.7% | **F26_Router (83.3%)** | **+16.7 pp** | 0.2440 |
| GPT-OSS-20B-MoE | Rust6 | 108 | 61.1% | **F26_Router (66.7%)** | **+5.6 pp** | 1.0000 |
| Nemotron-Cascade-3-30B (Mamba-2) | Rust6 | 108 | 61.1% | **F29_Diff (50.0%)** | **-11.1 pp** | 1.0000 |
| Ternary-Bonsai-2.5-27B (1.76b) | CL-81 | 648 | 74.1% | **F3_Hoare (81.5%)** | **+7.4 pp** | 0.1464 |
| GPT-OSS-20B-MoE | CL-81 | 648 | 69.1% | **F28_Native (77.8%)** | **+8.6 pp** | 0.1156 |
| Nemotron-Cascade-3-30B (Mamba-2) | CL-81 | 648 | 60.5% | **F26_Router (65.4%)** | **+4.9 pp** | 0.5564 |

## 7. 4-Lab Optical Pixel-Prompting (PNG vs BMP)

| Vision Model | Py20 PNG Prose | Py20 BMP Prose | Py20 PNG F14 | Py20 BMP F14 | Rust6 PNG Prose | Rust6 BMP Prose | Rust6 PNG F14 | Rust6 BMP F14 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse-Glimmer-1.5-30B-VL (low) | 15/20 (75%) | 15/20 (75%) | 17/20 (85%) | 17/20 (85%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) |
| Qwen4-35B-A3B-VL (nothink) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 4/6 (67%) | 4/6 (67%) | 1/6 (17%) | 1/6 (17%) |
| Gemma4-26B-A4B-VL (nothink) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) |
| Inkling-2-Mini-VL (jinja) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) | 0/6 (0%) |

## 8. Pooled Task-Cluster Permutation Tests (Headline Claims)

| Pool | Comparison | N Tasks | Delta (pp) | 95% Bootstrap CI | Two-Sided p |
|---|---|---:|---:|---|---:|
| Helium-Medium Poly8 (8 Langs) | F28_Native vs Prose | 48 | **+3.12 pp** | [+0.00, +7.29] | **0.2450** |
| Helium-Low Poly8 (8 Langs) | F28_Native vs Prose | 48 | **+2.08 pp** | [+0.00, +5.21] | **0.4950** |
| Helium-Low+Med Poly8 Pooled | F28_Native vs Prose | 48 | **+2.60 pp** | [+0.00, +6.25] | **0.2450** |
| All Frontier Models Poly8 Pooled | F28_Native vs Prose | 48 | **-0.31 pp** | [-1.25, +0.68] | **0.6030** |
| All Local Models Poly8 Pooled | F28_Native vs Prose | 48 | **-1.72 pp** | [-4.33, +0.82] | **0.2192** |
| All Local Models Poly8 Pooled | F34_Prolog vs Prose | 48 | **-2.08 pp** | [-4.62, +0.12] | **0.1070** |
| All Local Models Poly8 Pooled | F14_TRS vs Prose | 48 | **-1.51 pp** | [-4.00, +0.74] | **0.2450** |
| Small Dense CL-62 Py (4B-8B) | F36_Piecewise vs Prose | 62 | **+17.20 pp** | [+9.14, +25.81] | **0.0002** |
| Small Dense CL-62 Py (4B-8B) | F34_Prolog vs Prose | 62 | **+12.90 pp** | [+4.84, +22.04] | **0.0051** |
| Ternary-Bonsai 1.76b (Py20+Rust6+CL81) | F26_Router vs Prose | 107 | **+4.67 pp** | [-2.49, +11.84] | **0.2371** |

## 9. Paired Thinking-Token & Latency Reduction Tests (Task-Cluster Permutation)

| Model & Suite | Format vs Prose | Metric | N Tasks | Struct Mean | Prose Mean | Change | Two-Sided p |
|---|---|---|---:|---:|---:|---:|---:|
| Helium-Low Poly8 (8 Langs) | F28_Native | `thinking_tokens` | 48 | 846.3 | 981.5 | **-13.8%** | **0.0014** |
| Helium-Low Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 847.5 | 981.5 | **-13.6%** | **0.0014** |
| Helium-Low Poly8 (8 Langs) | F26_Router | `elapsed_s` | 48 | 9.6 | 10.7 | **-9.7%** | **0.0054** |
| Helium-Medium Poly8 (8 Langs) | F28_Native | `thinking_tokens` | 48 | 2171.0 | 2394.5 | **-9.3%** | **0.0057** |
| Helium-Medium Poly8 (8 Langs) | F28_Native | `elapsed_s` | 48 | 13.8 | 15.7 | **-12.2%** | **0.0001** |
| Helium-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 2105.6 | 2394.5 | **-12.1%** | **0.0001** |
| Helium-Low Held-Out Py12 | F29_Diff | `thinking_tokens` | 12 | 662.2 | 833.0 | **-20.5%** | **0.0190** |
| Helium-Low Held-Out Py12 | F28_Native | `thinking_tokens` | 12 | 688.7 | 833.0 | **-17.3%** | **0.0275** |
| Helium-Low 4-Suite Core | F26_Router | `thinking_tokens` | 38 | 917.1 | 1036.5 | **-11.5%** | **0.0027** |
| Helium-Medium 4-Suite Core | F14_TRS | `thinking_tokens` | 38 | 2116.6 | 2376.7 | **-10.9%** | **0.0057** |
| Muse-Glimmer Laptop (low Py20) | F26_Router | `reasoning_chars` | 20 | 1212.8 | 1642.8 | **-26.2%** | **0.0006** |
| Muse-Glimmer Laptop (med Py20) | F26_Router | `reasoning_chars` | 20 | 4411.9 | 6278.1 | **-29.7%** | **0.0001** |
| GPT-6.2-Sol-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 311.9 | 484.7 | **-35.6%** | **0.0001** |
| GPT-6.2-Sol-Medium Poly8 (8 Langs) | F26_Router | `elapsed_s` | 48 | 25.5 | 29.4 | **-13.1%** | **0.0003** |
| GPT-6.1-Terra-Medium Poly8 (8 Langs) | F14_TRS | `thinking_tokens` | 48 | 71.1 | 106.6 | **-33.3%** | **0.0002** |
| GPT-6.1-Terra-Low Poly8 (8 Langs) | F34_Prolog | `thinking_tokens` | 48 | 29.4 | 58.7 | **-49.8%** | **0.0018** |
| Grok-4.7-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 10364.5 | 13613.6 | **-23.9%** | **0.0001** |
| Grok-4.7-Medium Poly8 (8 Langs) | F26_Router | `elapsed_s` | 48 | 123.8 | 165.8 | **-25.3%** | **0.0002** |
| Grok-4.7-Low Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 3344.2 | 4527.2 | **-26.1%** | **0.0001** |
| Grok-4.6-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 2277.3 | 3195.0 | **-28.7%** | **0.0008** |
| Claude-Opus-5.6-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 573.8 | 716.0 | **-19.9%** | **0.0001** |
| Claude-Opus-5.6-Medium Poly8 (8 Langs) | F26_Router | `elapsed_s` | 48 | 15.5 | 16.9 | **-8.4%** | **0.0006** |
| Claude-Opus-5.6-Low Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 489.6 | 639.7 | **-23.5%** | **0.0001** |
| Claude-Sonnet-5.6-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 696.8 | 802.8 | **-13.2%** | **0.0010** |
| Claude-Sonnet-5.6-Low Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 478.0 | 569.0 | **-16.0%** | **0.0044** |
| Claude-Opus-5.5-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 409.0 | 434.1 | **-5.8%** | **0.5554** |
| Claude-Opus-5.5-Low Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 74.8 | 109.2 | **-31.5%** | **0.0025** |
| Claude-Sonnet-5.5-Medium Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 363.0 | 350.2 | **+3.7%** | **0.6741** |
| Claude-Sonnet-5.5-Low Poly8 (8 Langs) | F26_Router | `thinking_tokens` | 48 | 242.4 | 235.2 | **+3.1%** | **0.7703** |

## 10. All-4-Lab Frontier Poly8 Within-Effort Efficiency Matrix (F26 vs Complete Prose)

| Frontier Tier | N | F26 Acc | Prose Acc | Think Δ (p) | Input Δ | Output Δ (p) | Total (In+Out) Δ (p) | Latency Δ (p) | Cost Δ (p) | Sig Think Down / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Neon-Medium (Frontier) | 576 | 97.9% | 100.0% | -7.7% (0.0205) | +0.4% | -7.2% (0.0041) | -5.0% (0.2094) | -5.3% (0.1464) | — | 2/5 (up 0) |
| Neon-Low (Frontier) | 576 | 97.9% | 99.0% | -7.7% (0.0024) | -5.9% | -4.7% (0.0079) | -5.3% (0.4492) | -11.0% (0.0012) | — | 3/5 (up 0) |
| Helium-Medium (Frontier) | 576 | 94.8% | 92.7% | -12.1% (<0.001) | +3.1% | -9.7% (<0.001) | +1.3% (0.8178) | -7.2% (0.3110) | — | 4/5 (up 0) |
| Helium-Low (Frontier) | 576 | 92.7% | 92.7% | -13.6% (0.0014) | -12.2% | -7.9% (<0.001) | -11.8% (0.0148) | -9.7% (0.0054) | — | 4/5 (up 0) |
| GPT-6.2-Sol-Medium (Frontier) | 576 | 95.8% | 95.8% | -35.6% (<0.001) | +1.5% | -14.7% (<0.001) | +0.3% (0.3687) | -13.1% (<0.001) | — | 5/5 (up 0) |
| GPT-6.2-Sol-Low (Frontier) | 576 | 93.8% | 93.8% | n.a. | +1.5% | +0.7% (0.7231) | +1.5% (<0.001) | -1.6% (0.3036) | — | 0/5 (up 0) |
| GPT-6.1-Terra-Medium (Frontier) | 576 | 89.6% | 92.7% | -33.5% (<0.001) | +1.6% | -9.1% (<0.001) | +1.0% (<0.001) | -8.0% (<0.001) | — | 5/5 (up 0) |
| GPT-6.1-Terra-Low (Frontier) | 576 | 90.6% | 90.6% | -68.1% (<0.001) | +1.5% | -8.6% (<0.001) | +1.0% (<0.001) | -5.8% (0.0039) | — | 5/5 (up 0) |
| Grok-4.7-Medium (Frontier) | 574 | 94.7% | 91.7% | -23.9% (<0.001) | -2.0% | -22.5% (<0.001) | -11.2% (<0.001) | -25.3% (<0.001) | -15.9% (<0.001) | 5/5 (up 0) |
| Grok-4.7-Low (Frontier) | 576 | 92.7% | 91.7% | -26.1% (<0.001) | -4.0% | -21.9% (<0.001) | -8.6% (<0.001) | -22.3% (<0.001) | -11.7% (<0.001) | 5/5 (up 0) |
| Grok-4.6-Medium (Frontier) | 576 | 88.5% | 89.6% | -28.7% (<0.001) | +2.5% | -22.0% (<0.001) | -2.7% (0.1570) | -13.5% (0.1805) | -8.0% (0.0013) | 4/5 (up 0) |
| Grok-4.6-Low (Frontier) | 576 | 82.3% | 83.3% | -62.7% (0.2126) | +1.2% | -8.3% (0.0425) | +0.6% (0.6743) | +7.2% (0.7079) | -0.3% (0.7885) | 0/5 (up 0) |
| Claude-Opus-5.6-Medium (Frontier) | 576 | 95.8% | 95.8% | -19.9% (<0.001) | +19.4% | -7.7% (<0.001) | +6.1% (<0.001) | -8.4% (<0.001) | -2.9% (0.1754) | 4/5 (up 0) |
| Claude-Opus-5.6-Low (Frontier) | 576 | 94.8% | 95.8% | -23.5% (<0.001) | +19.4% | -8.9% (<0.001) | +5.7% (<0.001) | -9.7% (<0.001) | -3.8% (0.0642) | 4/5 (up 0) |
| Claude-Sonnet-5.6-Medium (Frontier) | 576 | 93.8% | 97.9% | -13.2% (0.0010) | +19.4% | -7.4% (<0.001) | +6.4% (<0.001) | -6.4% (0.0027) | -2.6% (0.1625) | 1/5 (up 1) |
| Claude-Sonnet-5.6-Low (Frontier) | 576 | 96.9% | 96.9% | -16.0% (0.0044) | +19.4% | -8.2% (<0.001) | +6.9% (<0.001) | -7.2% (0.0026) | -1.5% (0.5086) | 1/5 (up 1) |
| Claude-Opus-5.5-Medium (Frontier) | 576 | 95.8% | 95.8% | -5.8% (0.5554) | +19.4% | -6.0% (0.0159) | +7.6% (<0.001) | -6.1% (0.0314) | -5.6% (0.0226) | 1/5 (up 0) |
| Claude-Opus-5.5-Low (Frontier) | 576 | 95.8% | 94.8% | -31.5% (0.0025) | +19.4% | -6.5% (<0.001) | +9.3% (<0.001) | -6.1% (<0.001) | -0.2% (0.8550) | 2/5 (up 0) |
| Claude-Sonnet-5.5-Medium (Frontier) | 576 | 94.8% | 95.8% | +3.7% (0.6741) | +19.4% | -1.3% (0.5204) | +10.6% (<0.001) | -0.7% (0.7835) | -1.1% (0.5480) | 0/5 (up 1) |
| Claude-Sonnet-5.5-Low (Frontier) | 576 | 95.8% | 95.8% | +3.1% (0.7703) | +19.4% | +2.1% (0.3646) | +12.5% (<0.001) | +2.0% (0.4483) | +6.6% (<0.001) | 0/5 (up 0) |
