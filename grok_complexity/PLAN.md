# Grok 4.7 Medium, rule count and dependencies

Frozen before requesting any new answers. This is a new randomized benchmark informed by the earlier pilot. The archive analysis is exploratory.

## Design and stopping

Generate 96 independent draws of a 12-command vocabulary, 32 for each of integer sequences, text and inventories. Randomly assign half within each domain to independent operations (read original input every time) and half to dependent operations (read the previous output). Nested prefixes expose 4, 8 and 12 commands. Match three prompts per prefix, using the repository F26 and F34 renderers with their legends, or complete continuous English derived from the same ordered facts. The treatment includes the legend and formatting. Use the same CLI system override, no tools, fresh temporary working directory, no memory, one turn, Medium effort. Randomize task and prompt order. One response per cell, 96 × 3 × 3 = 864 scheduled calls, no significance-based extensions or stopping. Only service failures without a model answer may be retried, at most twice. Keep timeouts (600 seconds) as failures. If service access stops, pause and retain the ledger.

The sampling unit is a randomly generated command set, conditional on three fixed domains and a shared operation library. These are not 96 unrelated programming domains. The comparison tests command count and dependency, not complexity in general. Check the manipulation by reporting prose token use by level. Reuse a command set across levels, use identical hidden input traces across arms within a cell, and test every supported command.

## Primary analysis

For each draw and level compute paired differences of log(1 + reported reasoning tokens). Positive means the first arm used more. Average over the three levels per draw. Test seven two-sided hypotheses as a single Holm family at 0.05.

1. Mean F26 minus prose.
2. Mean F34 minus prose.
3. Mean F34 minus F26.
4. F26 minus prose at 8 commands minus the average at 4 and 12.
5. Same curvature contrast for F34.
6. Dependent minus independent difference in the F26 curvature contrast.
7. Same interaction for F34.

Use one-sample t tests on draw summaries for 1–5, Welch tests between groups for 6–7. Report unadjusted 95% intervals, Holm p-values and transformed effects. A middle minimum needs a negative adjusted-significant curvature contrast and the middle point below both ends. No extrapolation outside the three levels. Test only complete nine-response draws for the primary family. Retain all returned answers regardless of correctness. Include failed generations in scheduled denominators. Report raw means and task counts, cost, cached input, output, pass rates, and joint-pass sensitivity. No accuracy equivalence claim. Descriptive subgroup results and archive reanalysis are separate from primary inference.

## Precision

At a conservative two-sided 0.05/7 threshold, 96 draws target roughly 80% power for a standardized paired effect around 0.37 or an interaction around 0.74 SD. The six-family pilot suggested SDs of 0.22 log units for mean F34 versus F26 and 0.43–0.54 for curvature. These uncertain planning inputs imply sensitivity to roughly 8% overall differences and 15–18% curvature effects, with weaker power for interactions. An inconclusive result is possible.
