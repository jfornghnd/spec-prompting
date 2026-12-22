# Automated Objective Code Quality Audit (Passing Solutions Only)

Zero LLM-judge bias — pure deterministic compiler (`rustc -D warnings`), Python AST complexity/lint, bugfix diff minimalism, and language hygiene checks.


## Rust6: Neon-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 18 | 100.0% | 33.2 | 0.18 | 0.00 | 0.00 | 0.495 |
| F14_TRS_REWRITE | 18 | 100.0% | 33.6 | 0.12 | 0.11 | 0.00 | 0.467 |
| F26_TRS_SEMANTIC_ROUTER | 18 | 100.0% | 33.8 | 0.12 | 0.11 | 0.00 | 0.485 |
| F28_LANG_NATIVE_SPEC | 18 | 100.0% | 32.4 | 0.11 | 0.11 | 0.00 | 0.472 |
| F29_DIFF_PATCH_TRS | 18 | 100.0% | 33.2 | 0.10 | 0.17 | 0.00 | 0.422 |

## Rust6: Helium-Low (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 18 | 100.0% | 34.2 | 0.17 | 0.06 | 0.00 | 0.470 |
| F14_TRS_REWRITE | 18 | 100.0% | 34.2 | 0.12 | 0.17 | 0.00 | 0.438 |
| F26_TRS_SEMANTIC_ROUTER | 18 | 100.0% | 33.8 | 0.12 | 0.06 | 0.00 | 0.457 |
| F28_LANG_NATIVE_SPEC | 18 | 100.0% | 33.9 | 0.10 | 0.11 | 0.00 | 0.456 |
| F29_DIFF_PATCH_TRS | 18 | 100.0% | 33.6 | 0.11 | 0.17 | 0.00 | 0.469 |

## Rust6: Helium-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 18 | 100.0% | 35.3 | 0.17 | 0.00 | 0.06 | 0.478 |
| F14_TRS_REWRITE | 18 | 100.0% | 34.3 | 0.13 | 0.06 | 0.00 | 0.439 |
| F26_TRS_SEMANTIC_ROUTER | 18 | 100.0% | 35.6 | 0.12 | 0.06 | 0.00 | 0.446 |
| F28_LANG_NATIVE_SPEC | 18 | 100.0% | 34.1 | 0.12 | 0.06 | 0.00 | 0.462 |
| F29_DIFF_PATCH_TRS | 18 | 100.0% | 32.8 | 0.10 | 0.17 | 0.00 | 0.470 |

## Rust6: GPT-6.2-Sol-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 28.5 | 0.11 | 0.00 | 0.00 | 0.587 |
| F14_TRS_REWRITE | 12 | 100.0% | 26.7 | 0.06 | 0.00 | 0.00 | 0.610 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 28.4 | 0.06 | 0.00 | 0.00 | 0.578 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 27.2 | 0.08 | 0.00 | 0.00 | 0.582 |
| F29_DIFF_PATCH_TRS | 12 | 100.0% | 27.4 | 0.07 | 0.17 | 0.00 | 0.583 |

## Rust6: GPT-6.1-Terra-Low (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 28.2 | 0.03 | 0.00 | 0.00 | 0.645 |
| F14_TRS_REWRITE | 12 | 100.0% | 25.9 | 0.01 | 0.00 | 0.00 | 0.724 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 26.7 | 0.01 | 0.00 | 0.00 | 0.739 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 26.0 | 0.01 | 0.00 | 0.00 | 0.731 |
| F29_DIFF_PATCH_TRS | 12 | 100.0% | 24.5 | 0.01 | 0.00 | 0.00 | 0.727 |

## Rust6: Grok-4.7-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 36.6 | 0.18 | 0.00 | 0.00 | 0.572 |
| F14_TRS_REWRITE | 12 | 100.0% | 34.9 | 0.13 | 0.00 | 0.00 | 0.574 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 35.6 | 0.11 | 0.00 | 0.00 | 0.556 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 36.1 | 0.16 | 0.00 | 0.00 | 0.528 |
| F29_DIFF_PATCH_TRS | 12 | 91.7% | 34.1 | 0.09 | 0.17 | 0.00 | 0.577 |

## Rust6: Claude-Opus-5.6-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 30.5 | 0.35 | 0.00 | 0.00 | 0.538 |
| F14_TRS_REWRITE | 12 | 100.0% | 35.4 | 0.24 | 0.00 | 0.00 | 0.540 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 33.8 | 0.22 | 0.00 | 0.00 | 0.512 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 29.1 | 0.30 | 0.00 | 0.00 | 0.493 |
| F29_DIFF_PATCH_TRS | 12 | 100.0% | 30.5 | 0.22 | 0.00 | 0.00 | 0.482 |

## Rust6: Claude-Sonnet-5.6-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 28.9 | 0.26 | 0.00 | 0.00 | 0.498 |
| F14_TRS_REWRITE | 12 | 100.0% | 30.2 | 0.19 | 0.00 | 0.00 | 0.475 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 27.8 | 0.20 | 0.00 | 0.00 | 0.458 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 26.8 | 0.31 | 0.00 | 0.00 | 0.478 |
| F29_DIFF_PATCH_TRS | 12 | 100.0% | 28.8 | 0.20 | 0.00 | 0.00 | 0.461 |

## Rust6: Claude-Opus-5.5-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 83.3% | 39.7 | 0.21 | 0.00 | 0.00 | 0.569 |
| F14_TRS_REWRITE | 12 | 83.3% | 39.1 | 0.15 | 0.00 | 0.00 | 0.525 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 83.3% | 36.6 | 0.15 | 0.00 | 0.00 | 0.491 |
| F28_LANG_NATIVE_SPEC | 12 | 83.3% | 36.8 | 0.18 | 0.00 | 0.00 | 0.484 |
| F29_DIFF_PATCH_TRS | 12 | 91.7% | 36.4 | 0.16 | 0.00 | 0.00 | 0.464 |

## Rust6: Claude-Sonnet-5.5-Medium (Frontier)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 35.9 | 0.11 | 0.00 | 0.00 | 0.555 |
| F14_TRS_REWRITE | 12 | 100.0% | 34.6 | 0.14 | 0.00 | 0.00 | 0.481 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 35.3 | 0.11 | 0.00 | 0.00 | 0.498 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 34.8 | 0.12 | 0.00 | 0.00 | 0.451 |
| F29_DIFF_PATCH_TRS | 12 | 100.0% | 32.6 | 0.10 | 0.00 | 0.00 | 0.466 |

## Rust6: Muse-Glimmer-30B-Dense

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 15 | 93.3% | 38.4 | 0.11 | 0.07 | 0.00 | 0.507 |
| F14_TRS_REWRITE | 14 | 100.0% | 35.6 | 0.15 | 0.21 | 0.00 | 0.487 |
| F26_TRS_SEMANTIC_ROUTER | 16 | 87.5% | 37.6 | 0.15 | 0.19 | 0.00 | 0.536 |
| F28_LANG_NATIVE_SPEC | 14 | 85.7% | 36.8 | 0.09 | 0.21 | 0.00 | 0.549 |
| F29_DIFF_PATCH_TRS | 15 | 86.7% | 31.7 | 0.14 | 0.20 | 0.00 | 0.531 |

## Rust6: Qwen4-35B-A3B

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F28_LANG_NATIVE_SPEC | 17 | 100.0% | 46.1 | 0.19 | 0.18 | 0.00 | 0.522 |
| F29_DIFF_PATCH_TRS | 18 | 94.4% | 36.2 | 0.14 | 0.22 | 0.00 | 0.531 |

## Rust6: Ternary-Bonsai-2.5-27B (1.76b)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 91.7% | 39.5 | 0.29 | 0.25 | 0.00 | 0.486 |
| F14_TRS_REWRITE | 12 | 100.0% | 40.2 | 0.35 | 0.17 | 0.00 | 0.696 |
| F26_TRS_SEMANTIC_ROUTER | 15 | 93.3% | 38.6 | 0.36 | 0.20 | 0.00 | 0.566 |
| F28_LANG_NATIVE_SPEC | 14 | 85.7% | 47.1 | 0.22 | 0.21 | 0.00 | 0.569 |
| F29_DIFF_PATCH_TRS | 12 | 75.0% | 39.8 | 0.33 | 0.17 | 0.00 | 0.605 |

## Core Py20: Neon-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 60 | 100.0% | 22.0 | 4.8 | 63.5 | 0.01 | 0.674 |
| F14_TRS_REWRITE | 60 | 100.0% | 21.4 | 4.8 | 59.0 | 0.01 | 0.672 |
| F26_TRS_SEMANTIC_ROUTER | 60 | 100.0% | 21.3 | 4.8 | 59.4 | 0.01 | 0.685 |
| F28_LANG_NATIVE_SPEC | 60 | 100.0% | 21.9 | 4.8 | 64.0 | 0.01 | 0.586 |
| F29_DIFF_PATCH_TRS | 60 | 100.0% | 21.3 | 4.8 | 58.6 | 0.01 | 0.678 |

## Core Py20: Helium-Low (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 60 | 100.0% | 20.9 | 4.5 | 62.1 | 0.01 | 0.574 |
| F14_TRS_REWRITE | 60 | 100.0% | 21.3 | 4.8 | 58.0 | 0.01 | 0.678 |
| F26_TRS_SEMANTIC_ROUTER | 60 | 100.0% | 20.6 | 4.6 | 58.0 | 0.01 | 0.650 |
| F28_LANG_NATIVE_SPEC | 60 | 100.0% | 21.6 | 4.8 | 62.0 | 0.01 | 0.553 |
| F29_DIFF_PATCH_TRS | 60 | 100.0% | 20.7 | 4.6 | 56.1 | 0.01 | 0.671 |

## Core Py20: GPT-6.2-Sol-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 40 | 100.0% | 17.9 | 4.7 | 49.3 | 0.01 | 0.743 |
| F14_TRS_REWRITE | 40 | 100.0% | 18.0 | 4.7 | 46.5 | 0.00 | 0.725 |
| F26_TRS_SEMANTIC_ROUTER | 40 | 100.0% | 17.9 | 4.7 | 47.3 | 0.01 | 0.704 |
| F28_LANG_NATIVE_SPEC | 40 | 100.0% | 18.5 | 4.9 | 52.1 | 0.01 | 0.630 |
| F29_DIFF_PATCH_TRS | 40 | 100.0% | 18.0 | 4.7 | 47.9 | 0.00 | 0.685 |

## Core Py20: GPT-6.1-Terra-Low (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 40 | 100.0% | 20.9 | 4.9 | 52.3 | 0.01 | 0.833 |
| F14_TRS_REWRITE | 39 | 100.0% | 20.3 | 4.8 | 52.4 | 0.00 | 0.793 |
| F26_TRS_SEMANTIC_ROUTER | 39 | 100.0% | 20.3 | 5.0 | 50.5 | 0.00 | 0.809 |
| F28_LANG_NATIVE_SPEC | 37 | 100.0% | 20.2 | 5.0 | 54.7 | 0.01 | 0.632 |
| F29_DIFF_PATCH_TRS | 39 | 100.0% | 19.9 | 4.7 | 50.5 | 0.00 | 0.733 |

## Core Py20: Grok-4.7-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 40 | 100.0% | 22.2 | 4.4 | 65.3 | 0.01 | 0.690 |
| F14_TRS_REWRITE | 40 | 100.0% | 22.4 | 4.4 | 62.4 | 0.00 | 0.673 |
| F26_TRS_SEMANTIC_ROUTER | 40 | 100.0% | 21.7 | 4.8 | 63.1 | 0.01 | 0.682 |
| F28_LANG_NATIVE_SPEC | 40 | 100.0% | 21.7 | 4.5 | 63.8 | 0.00 | 0.656 |
| F29_DIFF_PATCH_TRS | 40 | 100.0% | 21.2 | 4.3 | 60.8 | 0.00 | 0.685 |

## Core Py20: Claude-Opus-5.6-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 40 | 100.0% | 18.8 | 4.4 | 52.4 | 0.04 | 0.714 |
| F14_TRS_REWRITE | 40 | 100.0% | 19.1 | 4.3 | 56.0 | 0.04 | 0.624 |
| F26_TRS_SEMANTIC_ROUTER | 40 | 100.0% | 18.6 | 4.3 | 55.2 | 0.03 | 0.584 |
| F28_LANG_NATIVE_SPEC | 40 | 100.0% | 19.1 | 4.2 | 57.0 | 0.04 | 0.597 |
| F29_DIFF_PATCH_TRS | 40 | 100.0% | 18.7 | 4.2 | 50.8 | 0.04 | 0.710 |

## Core Py20: Claude-Sonnet-5.6-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 40 | 100.0% | 18.0 | 4.6 | 49.8 | 0.03 | 0.658 |
| F14_TRS_REWRITE | 40 | 100.0% | 17.7 | 4.5 | 47.6 | 0.02 | 0.695 |
| F26_TRS_SEMANTIC_ROUTER | 40 | 100.0% | 17.9 | 4.3 | 48.1 | 0.01 | 0.674 |
| F28_LANG_NATIVE_SPEC | 40 | 100.0% | 17.4 | 4.5 | 50.9 | 0.02 | 0.569 |
| F29_DIFF_PATCH_TRS | 40 | 100.0% | 17.6 | 4.5 | 46.2 | 0.02 | 0.716 |

## Core Py20: Claude-Opus-5.5-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 39 | 100.0% | 23.0 | 4.4 | 63.8 | 0.02 | 0.667 |
| F14_TRS_REWRITE | 40 | 97.5% | 22.3 | 4.3 | 61.9 | 0.01 | 0.644 |
| F26_TRS_SEMANTIC_ROUTER | 40 | 97.5% | 22.4 | 4.4 | 61.5 | 0.01 | 0.621 |
| F28_LANG_NATIVE_SPEC | 40 | 100.0% | 22.6 | 4.5 | 62.8 | 0.01 | 0.589 |
| F29_DIFF_PATCH_TRS | 40 | 97.5% | 21.7 | 4.3 | 61.1 | 0.01 | 0.656 |

## Core Py20: Claude-Sonnet-5.5-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 40 | 100.0% | 21.9 | 4.6 | 56.3 | 0.01 | 0.686 |
| F14_TRS_REWRITE | 38 | 100.0% | 20.4 | 4.6 | 54.5 | 0.01 | 0.653 |
| F26_TRS_SEMANTIC_ROUTER | 40 | 97.5% | 21.1 | 4.7 | 56.9 | 0.01 | 0.625 |
| F28_LANG_NATIVE_SPEC | 40 | 97.5% | 21.1 | 4.5 | 56.2 | 0.01 | 0.593 |
| F29_DIFF_PATCH_TRS | 40 | 100.0% | 20.9 | 4.5 | 54.2 | 0.01 | 0.678 |

## Core Py20: Muse-Glimmer-30B-Dense

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 56 | 96.4% | 24.5 | 4.7 | 66.4 | 0.15 | 0.669 |
| F14_TRS_REWRITE | 56 | 94.6% | 25.1 | 4.7 | 68.9 | 0.15 | 0.663 |
| F26_TRS_SEMANTIC_ROUTER | 59 | 96.6% | 24.5 | 4.6 | 68.4 | 0.17 | 0.670 |
| F28_LANG_NATIVE_SPEC | 57 | 98.2% | 24.0 | 4.6 | 66.8 | 0.15 | 0.594 |
| F29_DIFF_PATCH_TRS | 56 | 98.2% | 23.1 | 4.8 | 61.9 | 0.17 | 0.668 |

## Held-Out Py12: Helium-Low (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 22 | 100.0% | 21.1 | 4.1 | 58.6 | 0.01 | 0.535 |
| F14_TRS_REWRITE | 22 | 100.0% | 19.4 | 4.0 | 49.3 | 0.01 | 0.715 |
| F26_TRS_SEMANTIC_ROUTER | 22 | 100.0% | 20.7 | 4.3 | 55.4 | 0.00 | 0.617 |
| F28_LANG_NATIVE_SPEC | 22 | 95.5% | 21.5 | 4.0 | 59.5 | 0.01 | 0.515 |
| F29_DIFF_PATCH_TRS | 22 | 100.0% | 19.9 | 4.1 | 51.5 | 0.01 | 0.752 |

## Held-Out Py12: Helium-Medium (Frontier)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 22 | 100.0% | 20.6 | 4.7 | 61.5 | 0.01 | 0.594 |
| F14_TRS_REWRITE | 22 | 100.0% | 21.2 | 4.5 | 54.7 | 0.01 | 0.715 |
| F26_TRS_SEMANTIC_ROUTER | 22 | 100.0% | 19.7 | 4.3 | 53.1 | 0.01 | 0.680 |
| F28_LANG_NATIVE_SPEC | 22 | 100.0% | 20.6 | 4.4 | 60.6 | 0.01 | 0.527 |
| F29_DIFF_PATCH_TRS | 22 | 100.0% | 20.5 | 4.6 | 54.1 | 0.01 | 0.714 |

## CL-81 Py: Muse-Glimmer-30B (3-seed)

| Format | N Pass | Clean Lint | Cyclomatic | Max Depth | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 229 | 96.1% | 16.3 | 2.9 | 37.6 | 0.05 | 0.206 |
| F14_TRS_REWRITE | 216 | 97.2% | 16.1 | 2.7 | 35.7 | 0.04 | 0.191 |
| F26_TRS_SEMANTIC_ROUTER | 221 | 97.3% | 15.8 | 2.6 | 35.6 | 0.04 | 0.213 |
| F28_LANG_NATIVE_SPEC | 214 | 98.1% | 15.6 | 2.6 | 37.8 | 0.05 | 0.196 |
| F29_DIFF_PATCH_TRS | 221 | 96.4% | 16.6 | 2.8 | 37.6 | 0.06 | 0.181 |
| F34_PROLOG_HORN_CLAUSES | 223 | 97.3% | 16.3 | 2.7 | 36.7 | 0.07 | 0.208 |
| F36_MATHEMATICAL_PIECEWISE | 222 | 97.3% | 15.7 | 2.6 | 34.8 | 0.05 | 0.199 |

## CL-19 Rust: Gemma4-26B-A4B (3-seed)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 52 | 100.0% | 15.3 | 0.06 | 0.44 | 0.02 | 0.195 |
| F14_TRS_REWRITE | 54 | 94.4% | 16.4 | 0.10 | 0.50 | 0.02 | 0.231 |
| F26_TRS_SEMANTIC_ROUTER | 56 | 100.0% | 15.6 | 0.34 | 0.43 | 0.02 | 0.296 |
| F28_LANG_NATIVE_SPEC | 54 | 100.0% | 25.1 | 0.71 | 0.52 | 0.02 | 0.581 |
| F29_DIFF_PATCH_TRS | 55 | 96.4% | 15.9 | 0.40 | 0.46 | 0.04 | 0.277 |
| F34_PROLOG_HORN_CLAUSES | 56 | 94.6% | 16.7 | 0.73 | 0.46 | 0.00 | 0.392 |
| F36_MATHEMATICAL_PIECEWISE | 56 | 94.6% | 16.6 | 0.48 | 0.50 | 0.04 | 0.365 |

## CL-19 Rust: Inkling-2-Mini (3-seed)

| Format | N Pass | 0-Warn (`rustc -D`) | SLOC | Cmt/Code | `.unwrap()` | `.clone()` | Diff Churn |
|---|---:|---:|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 54 | 98.1% | 15.0 | 0.01 | 0.44 | 0.00 | 0.173 |
| F14_TRS_REWRITE | 53 | 100.0% | 15.0 | 0.01 | 0.38 | 0.00 | 0.173 |
| F26_TRS_SEMANTIC_ROUTER | 53 | 100.0% | 14.8 | 0.01 | 0.40 | 0.02 | 0.179 |
| F28_LANG_NATIVE_SPEC | 55 | 98.2% | 20.7 | 0.04 | 0.42 | 0.00 | 0.318 |
| F29_DIFF_PATCH_TRS | 54 | 100.0% | 14.6 | 0.01 | 0.37 | 0.00 | 0.179 |
| F34_PROLOG_HORN_CLAUSES | 53 | 96.2% | 14.8 | 0.01 | 0.40 | 0.00 | 0.171 |
| F36_MATHEMATICAL_PIECEWISE | 54 | 100.0% | 14.8 | 0.01 | 0.37 | 0.00 | 0.173 |

## Tauri v2: Neon-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 204.5 | 0.00 | 0.524 |
| F14_TRS_REWRITE | 12 | 100.0% | 196.2 | 0.00 | 0.510 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 196.9 | 0.00 | 0.512 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 194.0 | 0.00 | 0.507 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 198.7 | 0.00 | 0.509 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 198.2 | 0.00 | 0.511 |

## Tauri v2: Helium-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 195.8 | 0.00 | 0.498 |
| F14_TRS_REWRITE | 12 | 100.0% | 188.1 | 0.00 | 0.463 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 188.1 | 0.00 | 0.487 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 183.3 | 0.00 | 0.469 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 187.0 | 0.00 | 0.494 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 187.9 | 0.00 | 0.462 |

## Tauri v2: Helium-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 189.2 | 0.00 | 0.504 |
| F14_TRS_REWRITE | 12 | 100.0% | 193.0 | 0.00 | 0.481 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 190.4 | 0.00 | 0.497 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 192.1 | 0.00 | 0.488 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 194.2 | 0.00 | 0.509 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 187.5 | 0.00 | 0.490 |

## Tauri v2: GPT-6.2-Sol-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 10 | 100.0% | 183.0 | 0.01 | 0.504 |
| F14_TRS_REWRITE | 12 | 100.0% | 194.1 | 0.00 | 0.511 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 196.1 | 0.00 | 0.519 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 191.9 | 0.00 | 0.503 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 192.1 | 0.01 | 0.515 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 194.6 | 0.00 | 0.497 |

## Tauri v2: GPT-6.1-Terra-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 10 | 100.0% | 168.1 | 0.00 | 0.503 |
| F14_TRS_REWRITE | 12 | 100.0% | 177.8 | 0.00 | 0.489 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 175.7 | 0.00 | 0.476 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 173.3 | 0.00 | 0.481 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 176.1 | 0.00 | 0.468 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 177.6 | 0.00 | 0.505 |

## Tauri v2: Grok-4.7-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 188.2 | 0.00 | 0.468 |
| F14_TRS_REWRITE | 11 | 100.0% | 194.5 | 0.00 | 0.487 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 192.6 | 0.00 | 0.504 |
| F28_LANG_NATIVE_SPEC | 9 | 100.0% | 178.4 | 0.01 | 0.409 |
| F34_PROLOG_HORN_CLAUSES | 10 | 100.0% | 184.0 | 0.00 | 0.485 |
| F36_MATHEMATICAL_PIECEWISE | 11 | 100.0% | 193.3 | 0.00 | 0.480 |

## Tauri v2: Claude-Opus-5.6-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 197.7 | 0.02 | 0.547 |
| F14_TRS_REWRITE | 12 | 100.0% | 199.8 | 0.02 | 0.555 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 198.8 | 0.02 | 0.558 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 194.2 | 0.03 | 0.514 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 196.5 | 0.01 | 0.550 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 197.2 | 0.02 | 0.550 |

## Tauri v2: Claude-Sonnet-5.6-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 187.4 | 0.01 | 0.547 |
| F14_TRS_REWRITE | 12 | 100.0% | 178.8 | 0.01 | 0.522 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 179.8 | 0.01 | 0.513 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 176.5 | 0.01 | 0.507 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 179.8 | 0.01 | 0.506 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 180.2 | 0.02 | 0.523 |

## Tauri v2: Claude-Opus-5.5-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 202.8 | 0.00 | 0.533 |
| F14_TRS_REWRITE | 12 | 100.0% | 194.5 | 0.01 | 0.529 |
| F26_TRS_SEMANTIC_ROUTER | 12 | 100.0% | 194.6 | 0.01 | 0.517 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 191.7 | 0.01 | 0.496 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 196.3 | 0.01 | 0.499 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 197.3 | 0.01 | 0.530 |

## Tauri v2: Claude-Sonnet-5.5-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 11 | 100.0% | 166.0 | 0.00 | 0.460 |
| F14_TRS_REWRITE | 12 | 100.0% | 177.4 | 0.01 | 0.470 |
| F26_TRS_SEMANTIC_ROUTER | 11 | 100.0% | 170.8 | 0.01 | 0.462 |
| F28_LANG_NATIVE_SPEC | 12 | 100.0% | 170.0 | 0.00 | 0.476 |
| F34_PROLOG_HORN_CLAUSES | 12 | 100.0% | 176.8 | 0.00 | 0.486 |
| F36_MATHEMATICAL_PIECEWISE | 12 | 100.0% | 182.8 | 0.01 | 0.505 |

## Tauri v2: Muse-Glimmer-30B-Dense

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 12 | 100.0% | 162.5 | 0.00 | 0.458 |
| F14_TRS_REWRITE | 14 | 100.0% | 167.3 | 0.01 | 0.469 |
| F26_TRS_SEMANTIC_ROUTER | 14 | 100.0% | 162.9 | 0.01 | 0.446 |
| F28_LANG_NATIVE_SPEC | 14 | 100.0% | 160.9 | 0.01 | 0.441 |
| F34_PROLOG_HORN_CLAUSES | 15 | 100.0% | 171.2 | 0.02 | 0.429 |
| F36_MATHEMATICAL_PIECEWISE | 13 | 100.0% | 154.9 | 0.02 | 0.446 |

## Poly8 (8 Langs): Neon-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 96 | 100.0% | 120.7 | 0.01 | 0.744 |
| F14_TRS_REWRITE | 94 | 100.0% | 111.4 | 0.00 | 0.726 |
| F26_TRS_SEMANTIC_ROUTER | 94 | 100.0% | 107.8 | 0.00 | 0.729 |
| F28_LANG_NATIVE_SPEC | 94 | 98.9% | 107.1 | 0.01 | 0.723 |
| F34_PROLOG_HORN_CLAUSES | 94 | 100.0% | 108.7 | 0.01 | 0.720 |
| F36_MATHEMATICAL_PIECEWISE | 94 | 98.9% | 107.2 | 0.00 | 0.725 |

## Poly8 (8 Langs): Neon-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 95 | 97.9% | 108.8 | 0.01 | 0.727 |
| F14_TRS_REWRITE | 93 | 100.0% | 103.8 | 0.00 | 0.715 |
| F26_TRS_SEMANTIC_ROUTER | 94 | 100.0% | 102.7 | 0.00 | 0.721 |
| F28_LANG_NATIVE_SPEC | 93 | 100.0% | 102.9 | 0.00 | 0.705 |
| F34_PROLOG_HORN_CLAUSES | 92 | 100.0% | 103.1 | 0.00 | 0.698 |
| F36_MATHEMATICAL_PIECEWISE | 93 | 100.0% | 103.2 | 0.00 | 0.712 |

## Poly8 (8 Langs): Helium-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 89 | 98.9% | 104.6 | 0.01 | 0.725 |
| F14_TRS_REWRITE | 91 | 100.0% | 102.0 | 0.01 | 0.708 |
| F26_TRS_SEMANTIC_ROUTER | 91 | 100.0% | 101.8 | 0.00 | 0.708 |
| F28_LANG_NATIVE_SPEC | 92 | 100.0% | 104.8 | 0.01 | 0.694 |
| F34_PROLOG_HORN_CLAUSES | 91 | 100.0% | 106.0 | 0.00 | 0.697 |
| F36_MATHEMATICAL_PIECEWISE | 91 | 100.0% | 101.8 | 0.01 | 0.683 |

## Poly8 (8 Langs): Helium-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 89 | 100.0% | 102.5 | 0.01 | 0.714 |
| F14_TRS_REWRITE | 90 | 97.8% | 100.7 | 0.01 | 0.702 |
| F26_TRS_SEMANTIC_ROUTER | 89 | 100.0% | 98.1 | 0.01 | 0.689 |
| F28_LANG_NATIVE_SPEC | 91 | 100.0% | 101.0 | 0.01 | 0.687 |
| F34_PROLOG_HORN_CLAUSES | 89 | 100.0% | 100.5 | 0.01 | 0.696 |
| F36_MATHEMATICAL_PIECEWISE | 88 | 100.0% | 100.1 | 0.01 | 0.682 |

## Poly8 (8 Langs): GPT-6.2-Sol-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 92 | 100.0% | 109.5 | 0.02 | 0.770 |
| F14_TRS_REWRITE | 91 | 100.0% | 103.7 | 0.01 | 0.766 |
| F26_TRS_SEMANTIC_ROUTER | 92 | 100.0% | 107.2 | 0.01 | 0.760 |
| F28_LANG_NATIVE_SPEC | 91 | 98.9% | 106.0 | 0.01 | 0.751 |
| F34_PROLOG_HORN_CLAUSES | 92 | 100.0% | 109.4 | 0.01 | 0.754 |
| F36_MATHEMATICAL_PIECEWISE | 92 | 100.0% | 108.4 | 0.01 | 0.766 |

## Poly8 (8 Langs): GPT-6.1-Terra-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 87 | 100.0% | 98.6 | 0.00 | 0.772 |
| F14_TRS_REWRITE | 90 | 100.0% | 96.8 | 0.00 | 0.770 |
| F26_TRS_SEMANTIC_ROUTER | 87 | 100.0% | 94.8 | 0.00 | 0.768 |
| F28_LANG_NATIVE_SPEC | 87 | 100.0% | 95.0 | 0.00 | 0.743 |
| F34_PROLOG_HORN_CLAUSES | 90 | 100.0% | 95.0 | 0.01 | 0.761 |
| F36_MATHEMATICAL_PIECEWISE | 86 | 100.0% | 97.8 | 0.00 | 0.756 |

## Poly8 (8 Langs): Grok-4.7-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 88 | 95.5% | 111.7 | 0.01 | 0.747 |
| F14_TRS_REWRITE | 87 | 96.6% | 111.3 | 0.01 | 0.734 |
| F26_TRS_SEMANTIC_ROUTER | 90 | 97.8% | 108.7 | 0.01 | 0.741 |
| F28_LANG_NATIVE_SPEC | 87 | 97.7% | 103.1 | 0.01 | 0.719 |
| F34_PROLOG_HORN_CLAUSES | 90 | 96.7% | 107.9 | 0.01 | 0.746 |
| F36_MATHEMATICAL_PIECEWISE | 86 | 98.8% | 109.1 | 0.01 | 0.718 |

## Poly8 (8 Langs): Grok-4.7-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 88 | 96.6% | 106.9 | 0.01 | 0.727 |
| F14_TRS_REWRITE | 86 | 97.7% | 108.7 | 0.01 | 0.722 |
| F26_TRS_SEMANTIC_ROUTER | 89 | 96.6% | 106.2 | 0.01 | 0.717 |
| F28_LANG_NATIVE_SPEC | 89 | 97.8% | 104.8 | 0.01 | 0.717 |
| F34_PROLOG_HORN_CLAUSES | 88 | 96.6% | 108.7 | 0.02 | 0.712 |
| F36_MATHEMATICAL_PIECEWISE | 83 | 96.4% | 106.3 | 0.01 | 0.717 |

## Poly8 (8 Langs): Grok-4.6-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 86 | 96.5% | 98.0 | 0.01 | 0.720 |
| F14_TRS_REWRITE | 86 | 97.7% | 103.7 | 0.00 | 0.709 |
| F26_TRS_SEMANTIC_ROUTER | 85 | 97.6% | 105.0 | 0.00 | 0.711 |
| F28_LANG_NATIVE_SPEC | 87 | 97.7% | 102.9 | 0.00 | 0.710 |
| F34_PROLOG_HORN_CLAUSES | 86 | 97.7% | 105.2 | 0.00 | 0.707 |
| F36_MATHEMATICAL_PIECEWISE | 88 | 96.6% | 102.5 | 0.00 | 0.692 |

## Poly8 (8 Langs): Grok-4.6-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 80 | 98.8% | 107.5 | 0.00 | 0.702 |
| F14_TRS_REWRITE | 78 | 96.2% | 105.9 | 0.00 | 0.683 |
| F26_TRS_SEMANTIC_ROUTER | 79 | 96.2% | 109.4 | 0.00 | 0.683 |
| F28_LANG_NATIVE_SPEC | 79 | 96.2% | 108.5 | 0.00 | 0.681 |
| F34_PROLOG_HORN_CLAUSES | 82 | 96.3% | 108.0 | 0.00 | 0.689 |
| F36_MATHEMATICAL_PIECEWISE | 82 | 97.6% | 107.0 | 0.00 | 0.696 |

## Poly8 (8 Langs): Claude-Opus-5.6-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 92 | 100.0% | 99.3 | 0.06 | 0.754 |
| F14_TRS_REWRITE | 92 | 100.0% | 100.0 | 0.05 | 0.745 |
| F26_TRS_SEMANTIC_ROUTER | 92 | 100.0% | 99.3 | 0.04 | 0.734 |
| F28_LANG_NATIVE_SPEC | 92 | 100.0% | 97.2 | 0.05 | 0.727 |
| F34_PROLOG_HORN_CLAUSES | 92 | 100.0% | 99.2 | 0.05 | 0.730 |
| F36_MATHEMATICAL_PIECEWISE | 92 | 100.0% | 99.5 | 0.05 | 0.736 |

## Poly8 (8 Langs): Claude-Opus-5.6-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 92 | 98.9% | 98.9 | 0.06 | 0.762 |
| F14_TRS_REWRITE | 92 | 100.0% | 100.8 | 0.05 | 0.741 |
| F26_TRS_SEMANTIC_ROUTER | 91 | 100.0% | 98.7 | 0.04 | 0.729 |
| F28_LANG_NATIVE_SPEC | 92 | 100.0% | 97.5 | 0.05 | 0.730 |
| F34_PROLOG_HORN_CLAUSES | 92 | 100.0% | 97.7 | 0.05 | 0.730 |
| F36_MATHEMATICAL_PIECEWISE | 92 | 100.0% | 99.7 | 0.05 | 0.735 |

## Poly8 (8 Langs): Claude-Sonnet-5.6-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 94 | 100.0% | 91.5 | 0.03 | 0.745 |
| F14_TRS_REWRITE | 93 | 100.0% | 89.4 | 0.03 | 0.729 |
| F26_TRS_SEMANTIC_ROUTER | 90 | 100.0% | 89.6 | 0.02 | 0.725 |
| F28_LANG_NATIVE_SPEC | 94 | 100.0% | 90.0 | 0.03 | 0.710 |
| F34_PROLOG_HORN_CLAUSES | 93 | 100.0% | 90.2 | 0.02 | 0.718 |
| F36_MATHEMATICAL_PIECEWISE | 92 | 100.0% | 91.2 | 0.02 | 0.703 |

## Poly8 (8 Langs): Claude-Sonnet-5.6-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 93 | 100.0% | 91.1 | 0.03 | 0.747 |
| F14_TRS_REWRITE | 93 | 100.0% | 89.2 | 0.02 | 0.726 |
| F26_TRS_SEMANTIC_ROUTER | 93 | 100.0% | 89.0 | 0.02 | 0.724 |
| F28_LANG_NATIVE_SPEC | 94 | 100.0% | 88.4 | 0.03 | 0.698 |
| F34_PROLOG_HORN_CLAUSES | 93 | 100.0% | 89.9 | 0.02 | 0.712 |
| F36_MATHEMATICAL_PIECEWISE | 91 | 98.9% | 90.0 | 0.02 | 0.709 |

## Poly8 (8 Langs): Claude-Opus-5.5-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 92 | 98.9% | 111.2 | 0.02 | 0.757 |
| F14_TRS_REWRITE | 91 | 97.8% | 103.4 | 0.01 | 0.744 |
| F26_TRS_SEMANTIC_ROUTER | 92 | 98.9% | 105.2 | 0.01 | 0.746 |
| F28_LANG_NATIVE_SPEC | 92 | 100.0% | 100.9 | 0.01 | 0.730 |
| F34_PROLOG_HORN_CLAUSES | 92 | 97.8% | 103.5 | 0.01 | 0.737 |
| F36_MATHEMATICAL_PIECEWISE | 92 | 98.9% | 106.3 | 0.02 | 0.738 |

## Poly8 (8 Langs): Claude-Opus-5.5-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 91 | 100.0% | 94.7 | 0.01 | 0.739 |
| F14_TRS_REWRITE | 92 | 100.0% | 90.1 | 0.01 | 0.715 |
| F26_TRS_SEMANTIC_ROUTER | 92 | 100.0% | 89.6 | 0.01 | 0.717 |
| F28_LANG_NATIVE_SPEC | 90 | 100.0% | 85.9 | 0.01 | 0.698 |
| F34_PROLOG_HORN_CLAUSES | 91 | 98.9% | 90.8 | 0.01 | 0.712 |
| F36_MATHEMATICAL_PIECEWISE | 90 | 100.0% | 92.8 | 0.01 | 0.712 |

## Poly8 (8 Langs): Claude-Sonnet-5.5-Medium (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 92 | 100.0% | 96.3 | 0.01 | 0.722 |
| F14_TRS_REWRITE | 90 | 100.0% | 93.4 | 0.01 | 0.723 |
| F26_TRS_SEMANTIC_ROUTER | 91 | 100.0% | 94.1 | 0.01 | 0.722 |
| F28_LANG_NATIVE_SPEC | 89 | 100.0% | 90.9 | 0.01 | 0.696 |
| F34_PROLOG_HORN_CLAUSES | 90 | 98.9% | 92.4 | 0.01 | 0.709 |
| F36_MATHEMATICAL_PIECEWISE | 92 | 98.9% | 95.1 | 0.01 | 0.710 |

## Poly8 (8 Langs): Claude-Sonnet-5.5-Low (Frontier)

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 92 | 100.0% | 89.2 | 0.01 | 0.711 |
| F14_TRS_REWRITE | 89 | 100.0% | 87.6 | 0.00 | 0.717 |
| F26_TRS_SEMANTIC_ROUTER | 92 | 100.0% | 90.7 | 0.01 | 0.711 |
| F28_LANG_NATIVE_SPEC | 91 | 100.0% | 88.2 | 0.01 | 0.688 |
| F34_PROLOG_HORN_CLAUSES | 89 | 100.0% | 87.6 | 0.00 | 0.707 |
| F36_MATHEMATICAL_PIECEWISE | 89 | 98.9% | 92.4 | 0.01 | 0.714 |

## Poly8 (8 Langs): Muse-Glimmer-30B-Dense

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 112 | 97.3% | 105.4 | 0.03 | 0.706 |
| F14_TRS_REWRITE | 114 | 96.5% | 104.0 | 0.05 | 0.703 |
| F26_TRS_SEMANTIC_ROUTER | 110 | 97.3% | 104.1 | 0.04 | 0.713 |
| F28_LANG_NATIVE_SPEC | 117 | 96.6% | 102.7 | 0.06 | 0.694 |
| F34_PROLOG_HORN_CLAUSES | 104 | 97.1% | 103.7 | 0.07 | 0.700 |
| F36_MATHEMATICAL_PIECEWISE | 109 | 97.2% | 104.6 | 0.06 | 0.693 |

## Poly8 (8 Langs): Qwen3.8-27B-Base

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 76 | 97.4% | 106.2 | 0.09 | 0.698 |
| F14_TRS_REWRITE | 76 | 97.4% | 102.4 | 0.07 | 0.681 |
| F26_TRS_SEMANTIC_ROUTER | 77 | 96.1% | 102.2 | 0.08 | 0.698 |
| F28_LANG_NATIVE_SPEC | 66 | 97.0% | 105.6 | 0.10 | 0.706 |
| F34_PROLOG_HORN_CLAUSES | 78 | 94.9% | 105.3 | 0.09 | 0.676 |
| F36_MATHEMATICAL_PIECEWISE | 85 | 97.6% | 104.9 | 0.10 | 0.700 |

## Poly8 (8 Langs): Qwen3.8-27B-Coder

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 81 | 96.3% | 107.4 | 0.06 | 0.708 |
| F14_TRS_REWRITE | 81 | 96.3% | 105.5 | 0.06 | 0.676 |
| F26_TRS_SEMANTIC_ROUTER | 70 | 95.7% | 101.5 | 0.07 | 0.683 |
| F28_LANG_NATIVE_SPEC | 68 | 98.5% | 96.1 | 0.04 | 0.666 |
| F34_PROLOG_HORN_CLAUSES | 71 | 97.2% | 98.8 | 0.05 | 0.645 |
| F36_MATHEMATICAL_PIECEWISE | 72 | 97.2% | 103.3 | 0.06 | 0.670 |

## Poly8 (8 Langs): Ternary-Bonsai-2.5-27B

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 55 | 100.0% | 105.2 | 0.11 | 0.673 |
| F14_TRS_REWRITE | 49 | 98.0% | 104.9 | 0.09 | 0.653 |
| F26_TRS_SEMANTIC_ROUTER | 49 | 98.0% | 97.4 | 0.11 | 0.668 |
| F28_LANG_NATIVE_SPEC | 52 | 98.1% | 100.1 | 0.14 | 0.669 |
| F34_PROLOG_HORN_CLAUSES | 60 | 96.7% | 102.5 | 0.11 | 0.648 |
| F36_MATHEMATICAL_PIECEWISE | 49 | 98.0% | 91.5 | 0.10 | 0.637 |

## Poly8 (8 Langs): Gemma4-26B-A4B

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 75 | 96.0% | 99.3 | 0.14 | 0.732 |
| F14_TRS_REWRITE | 66 | 92.4% | 100.6 | 0.15 | 0.695 |
| F26_TRS_SEMANTIC_ROUTER | 74 | 94.6% | 98.5 | 0.14 | 0.745 |
| F28_LANG_NATIVE_SPEC | 69 | 94.2% | 101.1 | 0.26 | 0.759 |
| F34_PROLOG_HORN_CLAUSES | 79 | 92.4% | 101.9 | 0.18 | 0.753 |
| F36_MATHEMATICAL_PIECEWISE | 73 | 94.5% | 97.1 | 0.18 | 0.750 |

## Poly8 (8 Langs): Swift-Inkling-2-Mini

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 70 | 98.6% | 84.3 | 0.01 | 0.658 |
| F14_TRS_REWRITE | 70 | 98.6% | 80.4 | 0.00 | 0.640 |
| F26_TRS_SEMANTIC_ROUTER | 60 | 98.3% | 85.2 | 0.00 | 0.620 |
| F28_LANG_NATIVE_SPEC | 66 | 95.5% | 84.7 | 0.01 | 0.615 |
| F34_PROLOG_HORN_CLAUSES | 79 | 96.2% | 83.8 | 0.01 | 0.642 |
| F36_MATHEMATICAL_PIECEWISE | 79 | 96.2% | 81.2 | 0.00 | 0.656 |

## Poly8 (8 Langs): Inkling-2-Mini

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 62 | 98.4% | 94.6 | 0.02 | 0.684 |
| F14_TRS_REWRITE | 68 | 95.6% | 94.4 | 0.02 | 0.666 |
| F26_TRS_SEMANTIC_ROUTER | 58 | 94.8% | 98.0 | 0.03 | 0.653 |
| F28_LANG_NATIVE_SPEC | 61 | 96.7% | 93.2 | 0.03 | 0.635 |
| F34_PROLOG_HORN_CLAUSES | 64 | 96.9% | 96.7 | 0.02 | 0.638 |
| F36_MATHEMATICAL_PIECEWISE | 52 | 96.2% | 89.8 | 0.01 | 0.590 |

## Poly8 (8 Langs): Zero-Cool-Mini

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 55 | 98.2% | 83.3 | 0.01 | 0.693 |
| F14_TRS_REWRITE | 69 | 100.0% | 85.4 | 0.01 | 0.677 |
| F26_TRS_SEMANTIC_ROUTER | 47 | 97.9% | 90.4 | 0.01 | 0.634 |
| F28_LANG_NATIVE_SPEC | 61 | 96.7% | 86.3 | 0.01 | 0.664 |
| F34_PROLOG_HORN_CLAUSES | 49 | 100.0% | 92.5 | 0.01 | 0.639 |
| F36_MATHEMATICAL_PIECEWISE | 54 | 94.4% | 88.7 | 0.01 | 0.603 |

## Poly8 (8 Langs): Qwen4-35B-A3B

| Format | N Pass | Clean Hygiene | SLOC | Cmt/Code | Diff Churn |
|---|---:|---:|---:|---:|---:|
| F0_EN_PROSE | 82 | 95.1% | 100.4 | 0.06 | 0.682 |
| F14_TRS_REWRITE | 73 | 98.6% | 94.9 | 0.09 | 0.689 |
| F26_TRS_SEMANTIC_ROUTER | 78 | 98.7% | 99.0 | 0.08 | 0.710 |
| F28_LANG_NATIVE_SPEC | 77 | 96.1% | 100.3 | 0.11 | 0.687 |
| F34_PROLOG_HORN_CLAUSES | 79 | 97.5% | 104.4 | 0.10 | 0.716 |
| F36_MATHEMATICAL_PIECEWISE | 78 | 98.7% | 97.8 | 0.10 | 0.687 |
