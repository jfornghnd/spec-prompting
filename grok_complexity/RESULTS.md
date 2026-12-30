# Grok 4.7 Medium results

864 assigned prompts, 864 attempts, 864 responses with usage and 96 complete command sets. The primary tests include 48 dependent and 48 independent sets. The CLI reported USD 42.6254 across final calls with cost data.

## Seven planned comparisons

| Contrast | Effect | 95% interval | p | Holm p |
|---|---:|---:|---:|---:|
| F26 vs English | -6.4% | -10.4% to -2.2% | 0.003427 | 0.02056 |
| F34 vs English | -12.7% | -16.8% to -8.4% | 1.8e-07 | 1.26e-06 |
| F34 vs F26 | -6.7% | -11.0% to -2.3% | 0.003967 | 0.02056 |
| F26 middle vs ends | +1.3% | -9.7% to +13.5% | 0.8251 | 1 |
| F34 middle vs ends | +6.6% | -3.6% to +18.0% | 0.2098 | 0.8392 |
| F26 dependency × curvature | +6.2% | -15.6% to +33.6% | 0.6046 | 1 |
| F34 dependency × curvature | +1.2% | -17.4% to +24.0% | 0.909 | 1 |

Effects compare geometric means of reasoning tokens plus one. A negative effect means fewer tokens for the first format. The middle contrast compares the format-to-English ratio at eight commands with the geometric mean of its ratios at four and twelve. The interaction divides that contrast for dependent operations by the independent contrast. Intervals are pointwise. Use the Holm column for the seven planned decisions.

## Reasoning by rule count

| Subset | Sets | Commands | English mean | F26 mean | F34 mean | F26 vs English | F34 vs English | F34 vs F26 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 96 | 4 | 2,048 | 1,894 | 1,610 | -7.0% | -20.2% | -14.2% |
| All | 96 | 8 | 2,289 | 2,196 | 2,081 | -5.6% | -8.9% | -3.5% |
| All | 96 | 12 | 2,648 | 2,443 | 2,351 | -6.6% | -8.5% | -2.0% |
| Independent | 48 | 4 | 1,993 | 1,778 | 1,537 | -12.0% | -22.9% | -12.4% |
| Independent | 48 | 8 | 2,147 | 1,905 | 1,917 | -13.4% | -10.2% | +3.7% |
| Independent | 48 | 12 | 2,597 | 2,276 | 2,303 | -11.8% | -6.9% | +5.6% |
| Dependent | 48 | 4 | 2,102 | 2,010 | 1,682 | -1.7% | -17.3% | -15.8% |
| Dependent | 48 | 8 | 2,432 | 2,487 | 2,245 | +2.9% | -7.6% | -10.1% |
| Dependent | 48 | 12 | 2,699 | 2,609 | 2,398 | -1.2% | -10.2% | -9.1% |
| Integer sequences | 32 | 4 | 1,864 | 1,709 | 1,704 | -7.6% | -10.4% | -3.0% |
| Integer sequences | 32 | 8 | 2,119 | 2,096 | 2,044 | -10.2% | -6.7% | +3.9% |
| Integer sequences | 32 | 12 | 2,220 | 2,246 | 1,994 | -0.1% | -11.4% | -11.3% |
| Text | 32 | 4 | 1,540 | 1,410 | 1,284 | -6.3% | -15.4% | -9.7% |
| Text | 32 | 8 | 1,457 | 1,561 | 1,437 | +3.6% | -6.0% | -9.3% |
| Text | 32 | 12 | 1,844 | 1,820 | 1,997 | -4.7% | +5.6% | +10.8% |
| Inventories | 32 | 4 | 2,738 | 2,564 | 1,840 | -7.1% | -32.9% | -27.8% |
| Inventories | 32 | 8 | 3,293 | 2,932 | 2,762 | -9.6% | -13.8% | -4.6% |
| Inventories | 32 | 12 | 3,880 | 3,262 | 3,062 | -14.5% | -18.3% | -4.4% |

Token means are arithmetic. Relative changes use paired log ratios. Subgroup and level comparisons are descriptive.

## Operational measures

| Format | Rules | Passes | Reasoning | Output | Full input | Cache read | Total | Seconds | USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P | 4 | 96/96 | 2,048 | 2,236 | 22,346 | 7,091 | 24,582 | 26.6 | 0.04747 |
| P | 8 | 96/96 | 2,289 | 2,631 | 22,415 | 7,669 | 25,046 | 28.1 | 0.04911 |
| P | 12 | 96/96 | 2,648 | 3,137 | 22,476 | 7,311 | 25,613 | 32.7 | 0.05281 |
| P | All | 288/288 | 2,328 | 2,668 | 22,412 | 7,357 | 25,080 | 29.1 | 0.04980 |
| F26 | 4 | 96/96 | 1,894 | 2,088 | 22,555 | 7,033 | 24,643 | 23.9 | 0.04709 |
| F26 | 8 | 96/96 | 2,196 | 2,536 | 22,636 | 7,033 | 25,171 | 27.6 | 0.04994 |
| F26 | 12 | 95/96 | 2,443 | 2,931 | 22,699 | 6,976 | 25,630 | 34.7 | 0.05252 |
| F26 | All | 287/288 | 2,178 | 2,518 | 22,630 | 7,014 | 25,148 | 28.8 | 0.04985 |
| F34 | 4 | 96/96 | 1,610 | 1,799 | 22,570 | 7,669 | 24,370 | 20.9 | 0.04443 |
| F34 | 8 | 96/96 | 2,081 | 2,421 | 22,679 | 7,380 | 25,099 | 26.3 | 0.04881 |
| F34 | 12 | 95/96 | 2,351 | 2,842 | 22,766 | 7,172 | 25,609 | 33.0 | 0.05183 |
| F34 | All | 287/288 | 2,014 | 2,354 | 22,672 | 7,407 | 25,026 | 26.7 | 0.04836 |

Output includes reasoning. Full input includes cache reads. Concurrent requests and uncontrolled caching affect elapsed time and reported cost.

## Sensitivity to averaging and passing tests

| Comparison | First lower | Arithmetic change | Joint passes | Geometric change on joint passes |
|---|---:|---:|---:|---:|
| F26 vs P | 162/288 | -6.5% | 287/288 | -6.5% |
| F34 vs P | 184/288 | -13.5% | 287/288 | -12.8% |
| F34 vs F26 | 175/288 | -7.5% | 287/288 | -6.8% |

Joint-pass comparisons condition on a model outcome. They are diagnostics only. See the [frozen plan](PLAN.md), [individual calls](metrics.csv), [unrounded tests](contrasts.csv) and [historical analysis](ARCHIVE.md).
