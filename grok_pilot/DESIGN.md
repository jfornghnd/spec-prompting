# Grok 4.7 Medium pilot

One tool-free generation per cell. Primary outcome is the change in mean reported reasoning tokens relative to the comparator across matched tasks. Report cost, latency, passes, task direction and paired uncertainty. Retain failures. This is exploratory, with no non-inferiority claim.

1. Compare V2 F26 plus the shared evaluation legend with a continuous version of the full E5 contract on all 18 existing Python pilot tasks. Preserve the E5 signature and starter. The continuous version retains inline section labels.
2. Compare repository F34 and F26 on newly authored Python tasks, with their native decoding instructions included in the user message.
3. Compare V2 F26 with E5 and compare E5 with continuous E5 using the same calls as experiment 1.
4. Compare continuous English and F26 across nested rule counts in fresh task families. Test the high versus low change within families.
5. Replicate the fresh-task comparison with default CLI context versus a fixed system prompt. If available, separately measure direct API calls. The CLI override alone cannot establish direct API behavior.

One E5 smoke call before the shuffled V2 batch is retained if valid. Each grading process has an isolated filesystem and network namespace. No user workspace or hidden tests are supplied to Grok.

Fresh panel fixed before collection. Six independent state-machine families, each with 4, 8 and 12 supported commands, share a deterministic hidden trace generator. Each level receives F26, F34 and continuous prose under the fixed CLI context. At 8 commands, repeat F26 and F34 under default CLI context. Group repeated levels by family for uncertainty. The design varies the number of obligations together with task complexity, so an interaction is descriptive. Only CLI access is available.

The initial smoke returned a planning sentence and CLI error with no code. Excluded as a separate setup attempt (setup.jsonl, truncated CLI diagnostic with session and request IDs removed, reported cost 0.110316 USD). Before running the full panel, added an identical explicit single-turn, no-tools instruction and the shared Python output requirement to every user prompt, including default-context runs. The full E5 case runs anew. Retain one-turn CLI errors with responses in the panel.
