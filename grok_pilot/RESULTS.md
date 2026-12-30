# Grok 4.7 Medium results

F26 did not reproduce the earlier Poly8 reasoning reduction on the V2 Python panel. Fresh F34 used fewer reasoning tokens than F26 on 14 of 18 tasks (five of six families), with an inconclusive exact family-level test. All 66 fresh calls passed. The density series showed no consistent trend.

The CLI system override removed an average of 1,042 input tokens across 12 identical prompts, leaving 22,609. It did not isolate the model from CLI context. Cache reads differed by arm. See [cache accounting](CACHE.md) and [methods](README.md).

Failed calls with no usage are included as failures for accuracy, excluded from means and omitted pairwise for efficiency. Affected cells include p1_09 E5, p1_09 Pfull.

## Per-call means

| Panel | Arm | Passed | Thinking | Output | Full input | Cached | Total | USD | Seconds | Missing usage |
|---|---|---|---|---|---|---|---|---|---|---|
| V2 | Pfull | 16/18 | 18,362 | 19,610 | 23,297 | 5,067 | 42,907 | 0.15665 | 216.2 | 1 |
| V2 | E5 | 15/18 | 19,013 | 20,281 | 23,396 | 4,284 | 43,677 | 0.16205 | 215.2 | 1 |
| V2 | F26 | 14/18 | 20,433 | 21,836 | 23,365 | 3,371 | 45,201 | 0.17269 | 238.9 | 0 |
| Fresh | P | 18/18 | 1,431 | 1,682 | 22,368 | 4,786 | 24,051 | 0.04765 | 18.4 | 0 |
| Fresh | F26 | 18/18 | 1,492 | 1,742 | 22,590 | 4,786 | 24,332 | 0.04846 | 17.8 | 0 |
| Fresh | F34 | 18/18 | 1,237 | 1,486 | 22,630 | 5,959 | 24,116 | 0.04524 | 15.6 | 0 |
| 8 commands | F26_default | 6/6 | 1,303 | 1,542 | 23,631 | 8,853 | 25,174 | 0.04324 | 17.2 | 0 |
| 8 commands | F26 | 6/6 | 1,237 | 1,482 | 22,588 | 4,480 | 24,070 | 0.04735 | 15.7 | 0 |
| 8 commands | F34_default | 6/6 | 1,218 | 1,457 | 23,671 | 7,573 | 25,128 | 0.04473 | 15.5 | 0 |
| 8 commands | F34 | 6/6 | 1,209 | 1,452 | 22,630 | 5,589 | 24,082 | 0.04559 | 14.7 | 0 |

## Paired reasoning comparisons

| First versus second | Pairs | First lower | Change | Mean token difference [95% CI] | Exact p |
|---|---|---|---|---|---|
| 1. V2 F26 vs continuous | 17 | 6 | +2.1% | +378 [-2259, +2853] | 0.7861 |
| 2. Fresh F34 vs F26 | 18 | 14 | -17.1% | -255 [-417, -60] | 0.0938 |
| 3. V2 F26 vs E5 | 17 | 6 | -1.4% | -273 [-2304, +1709] | 0.8013 |
| 3. V2 E5 vs continuous | 17 | 10 | +3.5% | +650 [-2777, +4055] | 0.7230 |
| 4. All levels F26 vs prose | 18 | 9 | +4.3% | +61 [-215, +434] | 0.8438 |
| 4. 4 commands F26 vs prose | 6 | 1 | +54.0% | +307 [+66, +580] | 0.0625 |
| 4. 8 commands F26 vs prose | 6 | 4 | -20.9% | -326 [-764, +38] | 0.2188 |
| 4. 12 commands F26 vs prose | 6 | 4 | +9.4% | +204 [-566, +1281] | 0.8750 |
| 5. Default F34 vs F26 | 6 | 5 | -6.5% | -84 [-318, +234] | 0.5938 |
| 5. Override F34 vs F26 | 6 | 4 | -2.3% | -28 [-276, +233] | 0.8750 |
| 5. Override vs default | 12 | 7 | -3.0% | -38 [-235, +177] | 0.7188 |

## Post hoc sensitivity checks

Exclude the disputed p1_01 case and require all three calls to return usage. Pass counts on these 16 tasks are Pfull 16, E5 15, F26 14.

| First versus second | Pairs | First lower | Change | Mean token difference [95% CI] | Exact p |
|---|---|---|---|---|---|
| F26 vs Pfull | 16 | 5 | +4.6% | +825 [-1834, +3355] | 0.5597 |
| F26 vs E5 | 16 | 5 | +1.3% | +247 [-1582, +2071] | 0.8027 |
| E5 vs Pfull | 16 | 10 | +3.2% | +578 [-2918, +4227] | 0.7664 |

## Differences in paired effects

| Contrast | Mean token difference [95% CI] | Exact p |
|---|---|---|
| F26 minus prose at 12 commands minus at 4 | -104 [-1059, +1162] | 0.8438 |
| F34 minus F26 under override minus default | +56 [-472, +523] | 0.9062 |

All intervals use percentile bootstrap resampling of available paired V2 tasks or six fresh families (10,000 draws). With only six families, the bootstrap interval can be unstable and disagree with the exact test. Use the exact test for inference. Two-sided exact paired sign flips use the same units. Exploratory, unadjusted for multiple comparisons. Percentages compare means. Output includes thinking. Full input includes cache reads. Times include concurrent CLI overhead.

CLI-reported cost for calls with usage was $11.5983, excluding missing usage and the $0.110316 setup attempt.
