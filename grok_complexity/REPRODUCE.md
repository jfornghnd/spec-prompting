# Reproduce the Grok complexity study

Run commands in this folder. The fixed design, task generator, CLI collector and checksums were committed in `4b4a775` before collection. The model was Grok 4.7 Medium via Grok CLI 1.0.116. The single-turn harness in `../grok_pilot/run.py` runs isolated CLI processes, each with a temporary directory, a shared system override and no tools or memory. Collection allowed 14 concurrent calls. Timing and cache reads can vary with concurrency.

## Offline analysis

Python 3.14, SciPy 1.18.1 and Matplotlib 3.11.2 were used. With uv, the first run can download dependencies. These commands do not invoke Grok.

```sh
sha256sum -c frozen.sha256
uv run --with scipy==1.18.1 python -B test_analysis.py
uv run --with scipy==1.18.1 python -B analyze.py > RESULTS.md
uv run --with scipy==1.18.1 python -B archive.py > ARCHIVE.md
(cd matched && uv run --with scipy==1.18.1 python -B report.py > RESULTS.md)
uv run --with matplotlib==3.11.2 python -B figure.py
```

The analysis reads `responses.jsonl.gz`, or falls back to the local `attempts.jsonl` if the bundle is absent. It writes `metrics.csv` for individual calls, `contrasts.csv` for the seven planned tests and `levels.csv` for the chart. Estimates and confidence limits in the last two CSVs are on the log scale. Transform a value x to a percentage with 100 × (exp(x) − 1). The historical analysis reads the V1 repository archive and earlier pilot metrics and emits `archive.csv`.

## Verify the solutions

On Linux with bubblewrap, a working user namespace, and Python at `/usr/bin/python`, run `python -B verify.py`. This executes generated code in an isolated process with read-only /usr, a temporary /tmp and no home or network access. The verifier regenerates the exact prompts, checks the assignment balance and reruns the original verdicts. For solutions that pass, it also checks twelve supplemental traces of 25 commands using different inputs and the same reference operations. These checks were added during collection and do not affect the planned analysis. They can reveal missed inputs but cannot detect errors shared by the test generator and the reference.

## New collection consumes quota

Use a separate checkout with neither the compressed bundle nor a previous ledger in this folder. Run `python -B tasks.py` for preflight, then `python -B collect.py` once. This schedules 864 calls with limited retries for service errors. The ledger is append-only. Stop the old collector before resuming to prevent duplicate calls. Review diagnostics for private data before sharing a new ledger.

## Interpretation

The 96 draws are randomized vocabularies derived from a small shared library of 24 operations per domain. Each set contains 12 distinct commands in random order. The shorter tasks use the first four or eight of the same 12. Every supported command is tested, with 31 traces per task including empty input. Dependency is assigned between sets in equal numbers within each domain. The command count changes the prompt length and amount of implementation work together. It does not isolate prompt length, nor does it cover the full range of software complexity. Format comparisons include each renderer’s native legend. A single generation per cell estimates average behavior over assigned tasks rather than within-prompt repeatability.

## Matched replication

The replication design and CLI entry point were committed in `2a29501` after the first panel finished and before collecting replication answers. Its prompt, reference and CLI implementations are the frozen ones from the first study. From this folder run

```sh
uv run --with scipy==1.18.1 python -B discovery.py
cd matched
sha256sum -c frozen.sha256
python -B run_matched.py
python -B check.py
uv run --with scipy==1.18.1 python -B report.py > RESULTS.md
```

The first command reconstructs exploratory comparisons on the first panel. The replication verifier checks that every corresponding prompt differs only in the sentence specifying where to read the current value. The command IDs, transformations and input traces are otherwise identical within a pair. The script `run_matched.py` without flags performs preflight only. Adding `--collect` consumes quota and schedules 864 calls. Preserve both original response archives when repeating the study elsewhere.

## Interpretation of command counts

A command is a supported operation in the prompt. The hidden tests make many calls to operations, including repeated ones. The reported 4, 8 and 12 levels refer to the number of supported operations, not the length of a runtime trace. In the first panel, the same sets grow across all levels. In the replication, level is assigned between sets and dependency changes within each set.
