# Historical Grok 4.7 checks

These comparisons reuse the V1 archive and earlier Python pilot. They are exploratory, with nominal two-sided p-values. The same tasks recur across efforts. Average observed trials within each task first. The raw change is a ratio of arithmetic means. The geometric change uses paired log(1 + reasoning tokens), as in the new study. Tests use those paired log differences.

| Panel | Comparison | Raw | Geometric | First lower | p |
|---|---|---:|---:|---:|---:|
| Poly8 medium | F26 vs F0 | -23.9% | -24.1% | 40/48 | 1.84e-07 |
| Poly8 medium | F34 vs F0 | -29.1% | -29.8% | 41/48 | 4.48e-09 |
| Poly8 medium | F34 vs F26 | -6.9% | -7.5% | 28/48 | 0.094 |
| Tauri medium | F26 vs F0 | +19.3% | +37.5% | 1/6 | 0.0848 |
| Tauri medium | F34 vs F0 | +7.1% | +27.2% | 2/6 | 0.211 |
| Tauri medium | F34 vs F26 | -10.2% | -7.5% | 5/6 | 0.196 |
| Poly8 low | F26 vs F0 | -26.1% | -14.8% | 38/48 | 0.0886 |
| Poly8 low | F34 vs F0 | -32.6% | -25.0% | 42/48 | 1.9e-06 |
| Poly8 low | F34 vs F26 | -8.7% | -12.0% | 31/48 | 0.116 |
| Tauri low | F26 vs F0 | +20.8% | +88.4% | 3/6 | 0.329 |
| Tauri low | F34 vs F0 | +28.9% | +84.4% | 1/6 | 0.369 |
| Tauri low | F34 vs F26 | +6.6% | -2.1% | 1/6 | 0.844 |
| V2 Medium | F26 vs Pfull | +2.1% | +2.1% | 6/17 | 0.766 |

Poly8 versus V2 Medium has a ratio of F26 effects of 0.744 (95% CI 0.630 to 0.878, Welch p = 0.0010). This is a cross-study comparison. Languages, task sources, English baselines, renderers, CLI context and repeats differ. V2 has no F34 arm.

## Can Poly8 separate rule count from task type?

Count rules directly. Count obligations as rules plus invariants, edge cases and prohibitions. Characters include the serialized canonical contract and starter. Each quadratic regression uses one standardized proxy, its square and language intercepts. A positive squared term is consistent with convexity but does not establish an interior minimum. Uncertainty uses HC3 robust standard errors.

| Effort | Predictor | F26 squared term | F34 squared term |
|---|---|---|---|
| medium | rules | +0.002 (p = 0.954) | +0.080 (p = 0.015) |
| medium | obligations | -0.011 (p = 0.809) | +0.026 (p = 0.749) |
| medium | characters | +0.060 (p = 0.274) | +0.014 (p = 0.758) |
| low | rules | +0.078 (p = 0.295) | +0.082 (p = 0.208) |
| low | obligations | +0.029 (p = 0.669) | +0.018 (p = 0.786) |
| low | characters | -0.095 (p = 0.120) | -0.049 (p = 0.176) |

The smallest nominal p-value among these 12 regressions is 0.015 (F34 Medium, rules), which does not survive Holm correction. Omitting TypeScript, the only language with 8 or 9 rules, gives +0.089 (p = 0.044) for that squared term.


## Support by rule count

| Rules | Poly8 tasks | Languages | F26 vs prose, Medium | F34 vs prose, Medium |
|---:|---:|---:|---:|---:|
| 4 | 5 | 3 | -18.4% | -16.9% |
| 5 | 19 | 7 | -28.4% | -34.9% |
| 6 | 20 | 7 | -22.2% | -31.3% |
| 7 | 2 | 2 | -18.8% | -37.4% |
| 8 | 1 | 1 | -21.7% | +12.5% |
| 9 | 1 | 1 | -15.8% | +57.0% |

Only one Poly8 task has eight rules and one has nine. Both are TypeScript. There are no 12-rule tasks. The archive alone cannot test the new 4/8/12 contrast.
