# Do reasoning savings depend on task complexity?

Grok 4.7 Medium used less reasoning on average for the F34 Horn clause format and F26 transition rules than for continuous English in a controlled Python study. **Eight commands did not produce a clear optimum.** The study varies how many operations a program must support and whether operations read the original input or the last result.

## First study · 96 command sets

Each set provided nested 4-, 8- and 12-command implementations. Half of the sets used independent operations, half used dependent operations. Each of the 288 resulting tasks received all three formats. All 864 requests returned usage.

| Comparison | Reasoning change | Pointwise 95% interval | Holm p |
|---|---:|---:|---:|
| F26 vs English | −6.4% | −10.4% to −2.2% | 0.0206 |
| F34 vs English | −12.7% | −16.8% to −8.4% | 0.00000126 |
| F34 vs F26 | −6.7% | −11.0% to −2.3% | 0.0206 |

These are paired geometric changes in reported reasoning tokens plus one. The seven [planned tests](PLAN.md) include four more contrasts for an eight-command minimum and its interaction with dependency. None of those four survived correction. In particular, the F26 ratio to English was 1.3% higher at eight commands than the geometric mean at the endpoints (95% interval −9.7% to +13.5%). F34 was 6.6% higher (−3.6% to +18.0%).

![Paired reasoning changes and average tokens by command count and dependency](complexity.png)

English reasoning averaged 2,048, 2,289 and 2,648 tokens as the command count grew. F34’s largest observed saving came at four commands. Average reported cost was $0.04980 for English, $0.04985 for F26 and $0.04836 for F34. The added input matters. Reasoning savings alone overstate the reduction in total usage.

English passed 288/288 tasks and each structured format passed 287/288. Both failures occurred on `bag16_12`. When an inventory key already existed, both structured answers used the current key count instead of the count plus one. All 862 originally passing answers also passed the supplemental traces. This near-ceiling benchmark has little power to detect differences in correctness.

[Full first study](RESULTS.md) · [Metrics](metrics.csv) · [Reproduction](REPRODUCE.md)

## Why run a matched replication?

The exploratory [between-set comparison](exploratory.csv) found that F26 saved 12.4% for independent commands but essentially zero for dependent commands. F34 saved 13.6% and 11.8%, respectively. The nominal p-value for the F26 shift was 0.0024. This was a different question from the planned interaction with curvature and was identified after inspecting the results.

The [second design](matched/PLAN.md) assigns the same vocabulary to both modes. For example, after sorting and then reversing a list, the independent program reverses the original list. The dependent program reverses the sorted result. Only that instruction changes in each matched pair. The new study uses 144 fresh vocabularies, three formats and two modes.

## Matched study · 144 fresh command sets

**The F26 dependency gap did not replicate.** Moving from independent to dependent commands changed the F26-to-English reasoning ratio by +2.9% (95% interval −7.0% to +13.9%, p = 0.579). The corresponding F34 shift was +1.9% (−7.5% to +12.3%). Smaller differences remain plausible.

| Commands | F26 vs English | F34 vs English | F34 vs F26 |
|---|---:|---:|---:|
| 4 | −7.4% | −20.3% | −14.0% |
| 8 | −9.2% | −17.3% | −9.0% |
| 12 | −6.8% | −14.1% | −7.9% |
| All | −7.8% | −17.3% | −10.3% |

These are descriptive paired changes. F34’s largest percentage saving came at four commands in both studies. The matched study’s planned 12-versus-4 comparison gave a +7.8% shift in the F34-to-English ratio (95% interval −5.2% to +22.7%, Holm p = 0.9998). The larger observed saving on short specifications remains uncertain.

![Matched study reasoning by dependency and command count](matched/complexity.png)

English passed 287/288 tasks in this panel, F26 and F34 each passed 288/288. All 863 passing answers also passed the longer traces. Across the two studies, each format passed 575 of 576 assignments. Identical counts do not establish accuracy equivalence. The CLI reported $84.55 in total usage across 1,728 responses.

**Practical interpretation.** F34 is the strongest candidate here for reducing reasoning. It used fewer tokens on average than F26 at each rule count in both panels. The observed reduction in average CLI cost versus English was about 2.9% in each panel. The evidence does not support switching formats at a fixed command count or based on dependency alone.

[Replication results](matched/RESULTS.md) · [Matched metrics](matched/metrics.csv) · [Reproduce both studies](REPRODUCE.md)

## What the earlier archive can tell us

The [historical analysis](ARCHIVE.md) found different F26 effects between Poly8 and the V2 Python pilot (exploratory Welch p = 0.001). Several things changed together, including languages, renderers, baseline wording and context. Poly8 contains 39 tasks with five or six rules and just two with eight or nine, both TypeScript. The smallest nominal p-value across twelve exploratory curvature regressions was 0.015 for F34 Medium with rule count. It did not survive correction.

The new studies use integer sequences, text and inventories drawn from three fixed libraries. The unit of inference is a sampled vocabulary. The results apply to one-turn Python implementations under this generator and CLI configuration. They cannot identify the cause of the earlier cross-suite gap or establish a universal command-count threshold.
