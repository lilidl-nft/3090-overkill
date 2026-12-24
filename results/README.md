# Notes on the results

## glimmer-turbo-win and Sneo, December 24, 2026

Same PC, model file, draft file, 524,288-token window and 8-bit stored context.

| | glimmer-turbo-win v0.6.0 | Sneo 56e399c |
|---|---:|---:|
| Tool-calling cases passed | 50 of 50 | 50 of 50 |
| Agent tasks passed | 18 of 22 | 19 of 22 |
| Time per task set | 7.3 min | 9.8 min |
| Reading 480K tokens from zero | 468 s | 801 s |
| Writing at 480K | 173 tok/s | 92 tok/s |
| Next turn starts, at 480K | 0.72 s | 0.48 s |
| First token after changing the last message, at 480K | 0.6 s | 23.5 s |
| Distinct facts found at 100K / 240K / 480K | 20 / 20 / 20 of 20 | 20 / 20 / 20 of 20 |
| Lookalike facts found at 100K / 240K / 480K | 20 / 15 / 8 of 20 | 20 / 15 / 8 of 20 |
| Least free video memory in these runs | 898 MiB | 1,689 MiB |

- **Tasks passed is a tie.** An earlier glimmer-turbo-win run, with other omp settings, passed 21 of 22, so one task means nothing.
- **glimmer-turbo-win is faster.** It was faster on average in all six tasks, and the gap grows as the context fills.
- **Sneo leaves more video memory free**, and starts the next turn sooner.
- **Both lose lookalike facts equally**, so that points to the model or the test, not to an engine.
- Each engine ran the full-context test twice. `extra/context-first-run.jsonl` is the first run, without the distinct facts. In it, glimmer-turbo-win went down to 619 MiB free, under the 700 MiB limit. The desktop shares the card, so this number moves with what is open.
- Sneo used its default settings except for the window, 8-bit context, vision off and the closed network port. With its default 16 bits it kept 503,808 tokens and left 599 MiB free. Its `copyReach` setting was not tuned here, and it can speed up code edits.
- glimmer-turbo-win used its own 512K preset, with vision available.
