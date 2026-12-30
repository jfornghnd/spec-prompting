# Matched dependency replication

864 attempts on 864 assignments, 144 complete six-response vocabularies, USD 41.9231 reported for calls with cost data. These are separate, newly drawn command sets. Each vocabulary is evaluated in both modes at one level.

## Planned replication tests

| Test | Shift | 95% interval | p | Decision p |
|---|---:|---:|---:|---:|
| Dependency shift, F26 vs English | +2.9% | -7.0% to +13.9% | 0.579 | 0.579 |
| Dependency shift, F34 vs English | +1.9% | -7.5% to +12.3% | 0.7014 | 1 |
| Dependency shift, F34 vs F26 | -1.0% | -9.8% to +8.7% | 0.8361 | 1 |
| 12 vs 4 commands, F34 vs English | +7.8% | -5.2% to +22.7% | 0.2499 | 0.9998 |
| 12 vs 4 commands, F34 vs F26 | +7.1% | -5.1% to +20.9% | 0.261 | 0.9998 |

The first row is the single primary test. The last column applies Holm correction to the four secondary tests only. All intervals are pointwise. A positive shift means a greater relative reasoning cost in dependent mode or at 12 commands. The dependency comparison uses within-vocabulary log ratios. The 12 vs 4 comparison uses distinct vocabularies and averages across modes.

## Descriptive reasoning comparisons

| Mode | Commands | Sets | English mean | F26 mean | F34 mean | F26 vs prose | F34 vs prose | F34 vs F26 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Independent | 4 | 48 | 1,643 | 1,526 | 1,248 | -5.9% | -21.9% | -16.9% |
| Independent | 8 | 48 | 1,992 | 2,066 | 1,793 | -1.7% | -12.1% | -10.5% |
| Independent | 12 | 48 | 2,570 | 2,070 | 2,090 | -18.7% | -20.0% | -1.6% |
| Independent | All | 144 | 2,068 | 1,887 | 1,710 | -9.1% | -18.1% | -9.9% |
| Dependent | 4 | 48 | 2,068 | 1,854 | 1,659 | -8.8% | -18.8% | -11.0% |
| Dependent | 8 | 48 | 2,674 | 2,146 | 1,995 | -16.0% | -22.2% | -7.4% |
| Dependent | 12 | 48 | 2,586 | 2,760 | 2,405 | +6.9% | -7.8% | -13.8% |
| Dependent | All | 144 | 2,443 | 2,254 | 2,019 | -6.4% | -16.5% | -10.8% |
| Both | 4 | 48 | 1,855 | 1,690 | 1,453 | -7.4% | -20.3% | -14.0% |
| Both | 8 | 48 | 2,333 | 2,106 | 1,894 | -9.2% | -17.3% | -9.0% |
| Both | 12 | 48 | 2,578 | 2,415 | 2,247 | -6.8% | -14.1% | -7.9% |
| Both | All | 144 | 2,255 | 2,070 | 1,865 | -7.8% | -17.3% | -10.3% |

Means are arithmetic. Changes use geometric means of reasoning tokens plus one. For all assigned prompts, including any failure, passes are P 287/288, F26 288/288, F34 288/288.

See the [frozen replication plan](PLAN.md), [metrics](metrics.csv), and [unrounded estimates](contrasts.csv).
