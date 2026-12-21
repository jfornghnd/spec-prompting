# Reviewer-Proof Cluster-Aware Significance Audit (Task-Level Sign-Flip Permutation + Bootstrap CIs)

Every p-value below collapses multi-seed samples within each task BEFORE sign-flipping, eliminating seed-correlation inflation.

## 1. Pooled by Language Suite (`temp=0.6`, Direct Code)

| Suite | Format | Models | Pairs | Δ pp | 95% Cluster CI | `(Model,Task)` W/L | `p` (Model×Task cluster) | `p` (Strict Task-only cluster) |
|---|---|---:|---:|---:|---|---:|---:|---:|
| js | F14_TRS_REWRITE | 5 | 90 | +1.1 | [-11.1, +14.4] | 5/6 | **1.0000** | 1.0000 |
| js | F26_TRS_SEMANTIC_ROUTER | 3 | 54 | +0.0 | [-11.1, +13.0] | 3/4 | **1.0000** | 1.0000 |
| js | F27_TRS_POLYGLOT_V3 | 3 | 54 | -1.9 | [-20.4, +18.5] | 3/5 | **1.0000** | 1.0000 |
| js | F28_LANG_NATIVE_SPEC | 3 | 54 | +7.4 | [-11.1, +27.8] | 4/4 | **0.6016** | 0.7500 |
| js | F29_DIFF_PATCH_TRS | 2 | 36 | -2.8 | [-27.8, +25.0] | 3/4 | **1.0000** | 1.0000 |
| js | F30_ULTRA_COMPACT_DENSE | 2 | 36 | -13.9 | [-38.9, +13.9] | 1/6 | **0.4375** | 0.5000 |
| js | F3_HOARE_FORMAL | 1 | 18 | +16.7 | [-11.1, +44.4] | 2/1 | **0.5000** | 0.5000 |
| js | F5_MINJSON_NATIVE | 3 | 54 | +20.4 | [+5.6, +37.0] | 7/1 | **0.0469** ** | 0.3750 |
| python_core | F14_PLUS_XML_CLEAN | 1 | 60 | +5.0 | [-8.3, +16.7] | 6/3 | **0.6172** | 0.6172 |
| python_core | F14_TRS_REWRITE | 7 | 420 | +4.8 | [-0.2, +9.5] | 38/17 | **0.0659** | 0.0905 |
| python_core | F26_TRS_SEMANTIC_ROUTER | 7 | 420 | +1.2 | [-3.3, +5.5] | 32/26 | **0.6817** | 0.7020 |
| python_core | F27_TRS_POLYGLOT_V3 | 4 | 240 | +2.9 | [-4.2, +10.0] | 21/14 | **0.4868** | 0.5160 |
| python_core | F28_LANG_NATIVE_SPEC | 4 | 240 | -1.7 | [-8.3, +5.0] | 18/19 | **0.7207** | 0.7373 |
| python_core | F29_DIFF_PATCH_TRS | 4 | 240 | +3.3 | [-3.3, +10.4] | 27/18 | **0.4125** | 0.3273 |
| python_core | F30_ULTRA_COMPACT_DENSE | 4 | 240 | -5.4 | [-12.9, +2.1] | 15/23 | **0.2031** | 0.3340 |
| python_core | F3_HOARE_FORMAL | 7 | 420 | +1.2 | [-3.8, +6.2] | 28/20 | **0.7143** | 0.7212 |
| python_core | F5_MINJSON_NATIVE | 7 | 420 | +2.4 | [-1.9, +6.7] | 30/19 | **0.3286** | 0.4129 |
| python_heldout | F14_TRS_REWRITE | 5 | 180 | -9.4 | [-16.7, -2.8] | 4/15 | **0.0133** ** | 0.1562 |
| python_heldout | F26_TRS_SEMANTIC_ROUTER | 3 | 108 | -7.4 | [-16.7, +0.0] | 3/8 | **0.1377** | 0.1406 |
| python_heldout | F27_TRS_POLYGLOT_V3 | 2 | 72 | -13.9 | [-26.4, -4.2] | 0/6 | **0.0312** ** | 0.1250 |
| python_heldout | F28_LANG_NATIVE_SPEC | 2 | 72 | -8.3 | [-18.1, +0.0] | 1/5 | **0.1562** | 0.1875 |
| python_heldout | F5_MINJSON_NATIVE | 1 | 36 | -2.8 | [-16.7, +13.9] | 1/3 | **1.0000** | 1.0000 |
| rust | F14_TRS_REWRITE | 7 | 126 | +4.8 | [-5.6, +15.1] | 12/8 | **0.4479** | 0.4375 |
| rust | F26_TRS_SEMANTIC_ROUTER | 4 | 72 | +16.7 | [+9.7, +25.0] | 11/0 | **0.0010** ** | 0.1250 |
| rust | F27_TRS_POLYGLOT_V3 | 3 | 54 | +9.3 | [-1.9, +24.1] | 4/1 | **0.3125** | 0.2500 |
| rust | F28_LANG_NATIVE_SPEC | 5 | 90 | +13.3 | [+4.4, +23.3] | 10/1 | **0.0098** ** | 0.1250 |
| rust | F29_DIFF_PATCH_TRS | 4 | 72 | +2.8 | [-15.3, +20.8] | 8/5 | **0.8838** | 0.8750 |
| rust | F30_ULTRA_COMPACT_DENSE | 2 | 36 | +19.4 | [+0.0, +38.9] | 5/1 | **0.1562** | 0.5000 |
| rust | F3_HOARE_FORMAL | 1 | 18 | +16.7 | [+0.0, +38.9] | 2/0 | **0.5000** | 0.5000 |
| rust | F5_MINJSON_NATIVE | 2 | 36 | -8.3 | [-25.0, +8.3] | 1/4 | **0.5625** | 0.5000 |
| sql | F14_TRS_REWRITE | 4 | 66 | +13.2 | [+1.4, +26.4] | 8/2 | **0.0605** | 0.1250 |
| sql | F26_TRS_SEMANTIC_ROUTER | 3 | 48 | +8.3 | [-4.6, +23.1] | 5/2 | **0.3438** | 0.5000 |
| sql | F27_TRS_POLYGLOT_V3 | 4 | 66 | +9.0 | [-2.8, +22.9] | 5/3 | **0.2656** | 0.7500 |
| sql | F28_LANG_NATIVE_SPEC | 4 | 66 | +5.6 | [-6.9, +20.8] | 4/4 | **0.5078** | 0.7500 |
| sql | F29_DIFF_PATCH_TRS | 1 | 18 | +5.6 | [+0.0, +16.7] | 1/0 | **1.0000** | 1.0000 |
| sql | F30_ULTRA_COMPACT_DENSE | 1 | 18 | +22.2 | [+0.0, +44.4] | 2/0 | **0.5000** | 0.5000 |
| sql | F3_HOARE_FORMAL | 4 | 66 | +9.0 | [+0.0, +20.8] | 5/1 | **0.1562** | 0.5000 |
| sql | F5_MINJSON_NATIVE | 1 | 18 | +11.1 | [+0.0, +33.3] | 1/0 | **1.0000** | 1.0000 |

## 2. Highlighted Single-Model Experiments (`|Δ| >= 6 pp` or `p < 0.15`)

| Model | Suite | Format | Tasks | Pairs | Δ pp | 95% Task CI | Task W/L | Exact Task Perm `p` |
|---|---|---|---:|---:|---:|---|---:|---:|
| Gemma4-26B-A4B | js | F14_TRS_REWRITE | 6 | 18 | +27.8 | [+5.6, +61.1] | 3/0 | **0.2500** |
| Gemma4-26B-A4B | js | F27_TRS_POLYGLOT_V3 | 6 | 18 | +11.1 | [+0.0, +33.3] | 1/0 | **1.0000** |
| Gemma4-26B-A4B | js | F28_LANG_NATIVE_SPEC | 6 | 18 | +27.8 | [+0.0, +61.1] | 2/0 | **0.5000** |
| Gemma4-26B-A4B | js | F5_MINJSON_NATIVE | 6 | 18 | +27.8 | [+0.0, +61.1] | 2/0 | **0.5000** |
| Gemma4-26B-A4B | python_core | F29_DIFF_PATCH_TRS | 20 | 60 | +11.7 | [+0.0, +25.0] | 6/2 | **0.1484** |
| Gemma4-26B-A4B | python_heldout | F14_TRS_REWRITE | 12 | 36 | -13.9 | [-33.3, +0.0] | 0/2 | **0.5000** |
| Gemma4-26B-A4B | python_heldout | F27_TRS_POLYGLOT_V3 | 12 | 36 | -13.9 | [-33.3, +0.0] | 0/2 | **0.5000** |
| Gemma4-26B-A4B | rust | F26_TRS_SEMANTIC_ROUTER | 6 | 18 | +11.1 | [+0.0, +22.2] | 2/0 | **0.5000** |
| Gemma4-26B-A4B | rust | F28_LANG_NATIVE_SPEC | 6 | 18 | +11.1 | [+0.0, +22.2] | 2/0 | **0.5000** |
| Gemma4-26B-A4B | sql | F14_TRS_REWRITE | 6 | 18 | +27.8 | [+5.6, +61.1] | 3/0 | **0.2500** |
| Gemma4-26B-A4B | sql | F28_LANG_NATIVE_SPEC | 6 | 18 | +16.7 | [-11.1, +55.6] | 2/1 | **0.7500** |
| Gemma4-26B-A4B | sql | F3_HOARE_FORMAL | 6 | 18 | +27.8 | [+5.6, +61.1] | 3/0 | **0.2500** |
| Inkling-2-Mini | js | F28_LANG_NATIVE_SPEC | 6 | 18 | +11.1 | [-16.7, +50.0] | 1/1 | **1.0000** |
| Inkling-2-Mini | js | F29_DIFF_PATCH_TRS | 6 | 18 | +16.7 | [-11.1, +55.6] | 2/1 | **0.7500** |
| Inkling-2-Mini | js | F3_HOARE_FORMAL | 6 | 18 | +16.7 | [-11.1, +44.4] | 2/1 | **0.5000** |
| Inkling-2-Mini | js | F5_MINJSON_NATIVE | 6 | 18 | +22.2 | [-5.6, +55.6] | 3/1 | **0.5000** |
| Inkling-2-Mini | python_core | F14_TRS_REWRITE | 20 | 60 | +16.7 | [+3.3, +30.0] | 9/1 | **0.0508** |
| Inkling-2-Mini | python_core | F28_LANG_NATIVE_SPEC | 20 | 60 | +6.7 | [-5.0, +20.0] | 6/4 | **0.4648** |
| Inkling-2-Mini | python_core | F3_HOARE_FORMAL | 20 | 60 | +8.3 | [-5.0, +23.3] | 5/3 | **0.3906** |
| Inkling-2-Mini | python_core | F5_MINJSON_NATIVE | 20 | 60 | +6.7 | [-3.3, +18.3] | 6/3 | **0.3984** |
| Inkling-2-Mini | python_heldout | F27_TRS_POLYGLOT_V3 | 12 | 36 | -13.9 | [-27.8, -2.8] | 0/4 | **0.1250** |
| Inkling-2-Mini | python_heldout | F28_LANG_NATIVE_SPEC | 12 | 36 | -13.9 | [-30.6, +0.0] | 0/3 | **0.2500** |
| Inkling-2-Mini | rust | F14_TRS_REWRITE | 6 | 18 | +11.1 | [-11.1, +38.9] | 2/1 | **0.7500** |
| Inkling-2-Mini | rust | F26_TRS_SEMANTIC_ROUTER | 6 | 18 | +11.1 | [+0.0, +22.2] | 2/0 | **0.5000** |
| Inkling-2-Mini | rust | F28_LANG_NATIVE_SPEC | 6 | 18 | +22.2 | [+5.6, +44.4] | 3/0 | **0.2500** |
| Inkling-2-Mini | rust | F29_DIFF_PATCH_TRS | 6 | 18 | +16.7 | [+0.0, +38.9] | 2/0 | **0.5000** |
| Inkling-2-Mini | rust | F30_ULTRA_COMPACT_DENSE | 6 | 18 | +22.2 | [+5.6, +44.4] | 3/0 | **0.2500** |
| Inkling-2-Mini | rust | F3_HOARE_FORMAL | 6 | 18 | +16.7 | [+0.0, +38.9] | 2/0 | **0.5000** |
| Inkling-2-Mini | sql | F14_TRS_REWRITE | 6 | 18 | +22.2 | [+5.6, +44.4] | 3/0 | **0.2500** |
| Inkling-2-Mini | sql | F26_TRS_SEMANTIC_ROUTER | 6 | 18 | +16.7 | [+5.6, +27.8] | 3/0 | **0.2500** |
| Inkling-2-Mini | sql | F27_TRS_POLYGLOT_V3 | 6 | 18 | +11.1 | [-16.7, +50.0] | 1/1 | **1.0000** |
| Inkling-2-Mini | sql | F28_LANG_NATIVE_SPEC | 6 | 18 | +16.7 | [+0.0, +50.0] | 1/0 | **1.0000** |
| Inkling-2-Mini | sql | F30_ULTRA_COMPACT_DENSE | 6 | 18 | +22.2 | [+0.0, +44.4] | 2/0 | **0.5000** |
| Inkling-2-Mini | sql | F5_MINJSON_NATIVE | 6 | 18 | +11.1 | [+0.0, +33.3] | 1/0 | **1.0000** |
| Qwen2.5-Coder-14B-Dense | rust | F14_TRS_REWRITE | 6 | 18 | -22.2 | [-55.6, +0.0] | 0/2 | **0.5000** |
| Qwen2.5-Coder-14B-Dense | rust | F29_DIFF_PATCH_TRS | 6 | 18 | -33.3 | [-66.7, -5.6] | 0/3 | **0.2500** |
| Qwen3-30B-A3B | python_core | F14_TRS_REWRITE | 20 | 60 | +8.3 | [-1.7, +20.0] | 5/2 | **0.2812** |
| Qwen3.5-9B-Dense | rust | F14_TRS_REWRITE | 6 | 18 | +16.7 | [+5.6, +27.8] | 3/0 | **0.2500** |
| Qwen4-35B-A3B | js | F14_TRS_REWRITE | 6 | 18 | -16.7 | [-38.9, +0.0] | 0/2 | **0.5000** |
| Qwen4-35B-A3B | js | F26_TRS_SEMANTIC_ROUTER | 6 | 18 | -11.1 | [-22.2, +0.0] | 0/2 | **0.5000** |
| Qwen4-35B-A3B | js | F27_TRS_POLYGLOT_V3 | 6 | 18 | -16.7 | [-55.6, +11.1] | 1/2 | **0.7500** |
| Qwen4-35B-A3B | js | F28_LANG_NATIVE_SPEC | 6 | 18 | -16.7 | [-38.9, +11.1] | 1/3 | **0.5000** |
| Qwen4-35B-A3B | js | F29_DIFF_PATCH_TRS | 6 | 18 | -22.2 | [-55.6, +5.6] | 1/3 | **0.5000** |
| Qwen4-35B-A3B | js | F30_ULTRA_COMPACT_DENSE | 6 | 18 | -33.3 | [-61.1, -11.1] | 0/4 | **0.1250** |
| Qwen4-35B-A3B | python_core | F14_TRS_REWRITE | 20 | 60 | -10.0 | [-28.3, +6.7] | 5/6 | **0.3594** |
| Qwen4-35B-A3B | python_core | F28_LANG_NATIVE_SPEC | 20 | 60 | -8.3 | [-25.0, +5.0] | 3/4 | **0.4375** |
| Qwen4-35B-A3B | python_core | F29_DIFF_PATCH_TRS | 20 | 60 | -8.3 | [-25.0, +8.3] | 6/7 | **0.4321** |
| Qwen4-35B-A3B | python_core | F30_ULTRA_COMPACT_DENSE | 20 | 60 | -8.3 | [-23.3, +5.0] | 4/6 | **0.4082** |
| Qwen4-35B-A3B | python_core | F3_HOARE_FORMAL | 20 | 60 | -10.0 | [-26.7, +5.0] | 4/5 | **0.3438** |
| Qwen4-35B-A3B | python_heldout | F14_TRS_REWRITE | 12 | 36 | -8.3 | [-27.8, +11.1] | 2/4 | **0.6250** |
| Qwen4-35B-A3B | python_heldout | F26_TRS_SEMANTIC_ROUTER | 12 | 36 | -13.9 | [-36.1, +2.8] | 1/3 | **0.3750** |
| Qwen4-35B-A3B | rust | F14_TRS_REWRITE | 6 | 18 | +22.2 | [-5.6, +55.6] | 3/1 | **0.5000** |
| Qwen4-35B-A3B | rust | F26_TRS_SEMANTIC_ROUTER | 6 | 18 | +27.8 | [+11.1, +44.4] | 4/0 | **0.1250** |
| Qwen4-35B-A3B | rust | F27_TRS_POLYGLOT_V3 | 6 | 18 | +27.8 | [+5.6, +61.1] | 3/0 | **0.2500** |
| Qwen4-35B-A3B | rust | F28_LANG_NATIVE_SPEC | 6 | 18 | +27.8 | [+5.6, +61.1] | 3/0 | **0.2500** |
| Qwen4-35B-A3B | rust | F29_DIFF_PATCH_TRS | 6 | 18 | +33.3 | [+11.1, +61.1] | 4/0 | **0.1250** |
| Qwen4-35B-A3B | rust | F30_ULTRA_COMPACT_DENSE | 6 | 18 | +16.7 | [-11.1, +55.6] | 2/1 | **0.7500** |
| Qwen4-35B-A3B | sql | F14_TRS_REWRITE | 6 | 18 | +11.1 | [-11.1, +38.9] | 2/1 | **0.7500** |
| Qwen4-35B-A3B | sql | F28_LANG_NATIVE_SPEC | 6 | 18 | -11.1 | [-22.2, +0.0] | 0/2 | **0.5000** |
| Swift-Inkling-2-Mini | js | F14_TRS_REWRITE | 6 | 18 | -16.7 | [-38.9, +0.0] | 0/2 | **0.5000** |
| Swift-Inkling-2-Mini | python_core | F27_TRS_POLYGLOT_V3 | 20 | 60 | +6.7 | [-3.3, +16.7] | 5/2 | **0.3594** |
| Swift-Inkling-2-Mini | python_core | F28_LANG_NATIVE_SPEC | 20 | 60 | -6.7 | [-20.0, +6.7] | 5/7 | **0.4888** |
| Swift-Inkling-2-Mini | python_core | F29_DIFF_PATCH_TRS | 20 | 60 | +10.0 | [+0.0, +20.0] | 9/3 | **0.1460** |
| Swift-Inkling-2-Mini | python_core | F30_ULTRA_COMPACT_DENSE | 20 | 60 | -13.3 | [-26.7, -1.7] | 2/7 | **0.0977** |
| Swift-Inkling-2-Mini | python_heldout | F14_TRS_REWRITE | 12 | 36 | -16.7 | [-30.6, -2.8] | 0/4 | **0.1250** |
| Swift-Inkling-2-Mini | rust | F14_TRS_REWRITE | 6 | 18 | +16.7 | [-5.6, +44.4] | 3/1 | **0.5000** |
| Swift-Inkling-2-Mini | rust | F26_TRS_SEMANTIC_ROUTER | 6 | 18 | +16.7 | [+5.6, +27.8] | 3/0 | **0.2500** |
| Swift-Inkling-2-Mini | sql | F14_TRS_REWRITE | 6 | 12 | -8.3 | [-25.0, +0.0] | 0/1 | **1.0000** |
| Swift-Inkling-2-Mini | sql | F26_TRS_SEMANTIC_ROUTER | 6 | 12 | +8.3 | [-25.0, +50.0] | 1/1 | **1.0000** |
| Swift-Inkling-2-Mini | sql | F27_TRS_POLYGLOT_V3 | 6 | 12 | +25.0 | [+0.0, +58.3] | 2/0 | **0.5000** |
| Swift-Inkling-2-Mini | sql | F3_HOARE_FORMAL | 6 | 12 | +8.3 | [+0.0, +25.0] | 1/0 | **1.0000** |
| Zero-Cool-Mini | js | F14_TRS_REWRITE | 6 | 18 | +11.1 | [-16.7, +50.0] | 1/1 | **1.0000** |
| Zero-Cool-Mini | js | F5_MINJSON_NATIVE | 6 | 18 | +11.1 | [+0.0, +22.2] | 2/0 | **0.5000** |
| Zero-Cool-Mini | python_core | F14_TRS_REWRITE | 20 | 60 | +13.3 | [+0.0, +26.7] | 9/4 | **0.1360** |
| Zero-Cool-Mini | python_core | F3_HOARE_FORMAL | 20 | 60 | +10.0 | [-5.0, +25.0] | 7/3 | **0.3242** |
| Zero-Cool-Mini | python_core | F5_MINJSON_NATIVE | 20 | 60 | +13.3 | [+3.3, +23.3] | 8/1 | **0.0352** |
| Zero-Cool-Mini | rust | F14_TRS_REWRITE | 6 | 18 | -16.7 | [-27.8, -5.6] | 0/3 | **0.2500** |
| Zero-Cool-Mini | rust | F5_MINJSON_NATIVE | 6 | 18 | -22.2 | [-44.4, -5.6] | 0/3 | **0.2500** |

## 3. D1 Thinking-Budget Paired Task-Cluster Tests vs `F0_EN_PROSE`

| Model | Budget | Format | Pairs | Δ pp | 95% Task CI | Task W/L | Exact Task Perm `p` |
|---|---:|---|---:|---:|---|---:|---:|
| Gemma4-26B-A4B | 384 | F14_TRS_REWRITE | 40 | -2.5 | [-22.5, +15.0] | 3/3 | **1.0000** |
| Gemma4-26B-A4B | 384 | F27_TRS_POLYGLOT_V3 | 40 | -15.0 | [-30.0, -2.5] | 0/4 | **0.1250** |
| Gemma4-26B-A4B | 384 | F28_LANG_NATIVE_SPEC | 40 | +0.0 | [-12.5, +10.0] | 2/1 | **1.0000** |
| Gemma4-26B-A4B | 1024 | F14_TRS_REWRITE | 40 | +0.0 | [-12.5, +12.5] | 3/3 | **1.0000** |
| Gemma4-26B-A4B | 1024 | F27_TRS_POLYGLOT_V3 | 40 | +0.0 | [-10.0, +10.0] | 2/2 | **1.0000** |
| Gemma4-26B-A4B | 1024 | F28_LANG_NATIVE_SPEC | 40 | -12.5 | [-25.0, +0.0] | 1/6 | **0.1250** |
| Inkling-2-Mini | 384 | F14_TRS_REWRITE | 40 | +7.5 | [-10.0, +25.0] | 6/4 | **0.5898** |
| Inkling-2-Mini | 384 | F27_TRS_POLYGLOT_V3 | 40 | +20.0 | [+2.5, +37.5] | 8/2 | **0.0762** |
| Inkling-2-Mini | 384 | F28_LANG_NATIVE_SPEC | 40 | +10.0 | [-7.5, +27.5] | 8/3 | **0.4316** |
| Inkling-2-Mini | 1024 | F14_TRS_REWRITE | 40 | +5.0 | [-10.0, +20.0] | 6/4 | **0.7539** |
| Inkling-2-Mini | 1024 | F27_TRS_POLYGLOT_V3 | 40 | +10.0 | [-5.0, +25.0] | 7/3 | **0.3438** |
| Inkling-2-Mini | 1024 | F28_LANG_NATIVE_SPEC | 40 | +10.0 | [-7.5, +25.0] | 7/2 | **0.3984** |
| Inkling-2-Mini | 2048 | F14_TRS_REWRITE | 40 | -5.0 | [-17.5, +10.0] | 3/5 | **0.7266** |
| Inkling-2-Mini | 2048 | F27_TRS_POLYGLOT_V3 | 40 | +2.5 | [-7.5, +12.5] | 3/2 | **1.0000** |
| Inkling-2-Mini | 2048 | F28_LANG_NATIVE_SPEC | 40 | +5.0 | [-7.5, +17.5] | 4/2 | **0.6875** |
| Qwen3-8B | 384 | F14_TRS_REWRITE | 40 | +2.5 | [+0.0, +7.5] | 1/0 | **1.0000** |
| Qwen3-8B | 384 | F26_TRS_SEMANTIC_ROUTER | 40 | +0.0 | [+0.0, +0.0] | 0/0 | **1.0000** |
| Qwen3-8B | 1024 | F14_TRS_REWRITE | 40 | -5.0 | [-12.5, +0.0] | 0/2 | **0.5000** |
| Qwen3-8B | 1024 | F26_TRS_SEMANTIC_ROUTER | 40 | -5.0 | [-12.5, +0.0] | 0/2 | **0.5000** |
| Qwen4-35B-A3B | 384 | F14_TRS_REWRITE | 40 | +12.5 | [-5.0, +30.0] | 7/3 | **0.2734** |
| Qwen4-35B-A3B | 384 | F26_TRS_SEMANTIC_ROUTER | 40 | +12.5 | [-5.0, +30.0] | 5/2 | **0.2812** |
| Qwen4-35B-A3B | 1024 | F14_TRS_REWRITE | 40 | +0.0 | [-12.5, +15.0] | 4/4 | **1.0000** |
| Qwen4-35B-A3B | 1024 | F26_TRS_SEMANTIC_ROUTER | 40 | -7.5 | [-22.5, +7.5] | 3/5 | **0.5625** |
| Swift-Inkling-2-Mini | 384 | F14_TRS_REWRITE | 40 | -5.0 | [-17.5, +7.5] | 2/4 | **0.6875** |
| Swift-Inkling-2-Mini | 384 | F26_TRS_SEMANTIC_ROUTER | 40 | -7.5 | [-22.5, +7.5] | 3/5 | **0.5625** |
| Swift-Inkling-2-Mini | 1024 | F14_TRS_REWRITE | 40 | -10.0 | [-25.0, +5.0] | 2/5 | **0.3594** |
| Swift-Inkling-2-Mini | 1024 | F26_TRS_SEMANTIC_ROUTER | 40 | -2.5 | [-10.0, +5.0] | 1/2 | **1.0000** |

## 4. Rust Architecture Split: Sparse MoE vs. Pure Dense (3-Seed Paired Task Clusters)

| Arch | Format | Models | Pairs | Δ pp | 95% Cluster CI | `(Model,Task)` W/L | `p` (Model×Task cluster) |
|---|---|---:|---:|---:|---|---:|---:|
| MoE | F14_TRS_REWRITE | 5 | 90 | +7.8 | [-3.3, +18.9] | 9/6 | **0.2748** |
| MoE | F26_TRS_SEMANTIC_ROUTER | 4 | 72 | +16.7 | [+9.7, +25.0] | 11/0 | **0.0010** ** |
| MoE | F28_LANG_NATIVE_SPEC | 3 | 54 | +20.4 | [+9.3, +35.2] | 8/0 | **0.0078** ** |
| MoE | F29_DIFF_PATCH_TRS | 2 | 36 | +25.0 | [+8.3, +44.4] | 6/0 | **0.0312** ** |
| Dense | F14_TRS_REWRITE | 2 | 36 | -2.8 | [-25.0, +13.9] | 3/2 | **1.0000** |
| Dense | F28_LANG_NATIVE_SPEC | 2 | 36 | +2.8 | [-5.6, +11.1] | 2/1 | **1.0000** |
| Dense | F29_DIFF_PATCH_TRS | 2 | 36 | -19.4 | [-44.4, +5.6] | 2/5 | **0.2656** |
