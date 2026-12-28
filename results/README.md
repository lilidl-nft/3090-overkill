# The raw data

[FINDINGS.md](../FINDINGS.md) explains what these files show. The table in the [main README](../README.md) and the charts are made from them, with `python report.py` and `python charts.py`.

One folder per setup. The folders ending in `-300w` and the two of `glimmer-forge` were measured at 300 W, and the rest at 420 W. `tundra` has no `agent.jsonl` because its agent tasks were not run, and `magnitude` was tested up to 240K tokens, not 480K.

| File | What it has |
|---|---|
| `setup.json` | Versions, settings, everything changed from the defaults, and notes |
| `tools.jsonl` | Every tool-calling case |
| `context.jsonl` | Every request of the full-context test, with its answer and times |
| `agent.jsonl` | Every agent run: passed or not, why it failed, time, tokens and free video memory |
| `extra/` | Runs that don't count for the ranking |

What is in `extra/`:

| File | What it is |
|---|---|
| `glimmer-turbo-win-512k-win11/extra/agent-pi.jsonl` | The tasks with Pi instead of omp: the usual 22 runs, plus 5 more of `b_feature` and `f_hard` |
| `glimmer-turbo-win-512k-win11/extra/agent-omp-more-reps.jsonl` | 5 more runs of those two tasks with omp |
| `glimmer-turbo-win-512k-win11/extra/agent-high-t0-older-omp-settings.jsonl` | The first run, 21 of 22 (95%), with omp settings that later changed |
| `glimmer-turbo-win-512k-win11/extra/agent-high-t1.jsonl`, `agent-xhigh-t1.jsonl` | The two hard tasks at temperature 1, with those older settings |
| `*/extra/context-first-run.jsonl` | The full-context test before distinct facts were added |
| `ampere-xceed-dense-fitq-512k-win11/extra/diag-long-context.*` | The later check of why FITQ failed at 480K, and its script |
