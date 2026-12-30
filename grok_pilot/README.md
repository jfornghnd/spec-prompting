# Grok 4.7 Medium follow-up

See [results](RESULTS.md), [design](DESIGN.md), [paired metrics](metrics.csv) and [the V1 cache and robustness checks](CACHE.md). The runs use Grok CLI 1.0.116 with one turn, tools disabled, memory disabled and a temporary working directory per call. The two queues used 8 and 6 workers respectively. The default-context arm omits the system prompt override. No standalone API calls were made.

## Reproduce offline

From this folder in the repository, on Linux with Python 3 and bubblewrap, run

```sh
python -B verify.py
python -B analyze.py > RESULTS.md
python -B cache_check.py > CACHE.md
```

The first command reruns generated code inside isolated bubblewrap processes with no network or home directory access. The other two only analyze data. The raw answers, prompts, timing, usage and verdicts are in [attempts.jsonl](attempts.jsonl) and [fresh.jsonl](fresh.jsonl). The two timeout diagnostics are summarized to remove temporary paths. [setup.jsonl](setup.jsonl) records the excluded setup attempt. To collect another panel in a separate checkout, use an empty output directory containing these scripts at the same relative path and run python -B run.py and python -B fresh.py. Both consume Grok quota. Existing task/arm entries are skipped, including failed attempts.

## Limits and audit notes

- One generation per cell. V2 uses existing calibration tasks. Continuous prose here is the full ordered English contract linearized with the starter preserved. It differs from the shorter V2 P arm and from Poly8 prose.
- The fresh panel consists of six related Python state-machine families. Each command count has 29 deterministic traces per task, including an empty trace. The prompt format comparison includes the native renderer instructions. No claim of a language-general effect or of equal accuracy follows from this pilot.
- The CLI override tests one component of the system context. The same user prompts appear in both arms. Cache state was uncontrolled and reported dollars are usage estimates, not invoice amounts.
- V2 p1_01 invariant I1 describes previously accepted non-critical requests. In test two, critical request x1 exceeds the bypass ceiling and is approved as a burst. The reference counts x1 toward usage and expects lockout for x2. All three answers instead return OK for x2, consistent with excluding critical requests. To align I1 with the reference, use “previously accepted requests that did not bypass quota evaluation.” Original grades remain unchanged.
