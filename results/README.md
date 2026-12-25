# Notes on the results

## glimmer-turbo-win and Sneo, December 24, 2026

Same PC, model file, draft file, 524,288-token window and 8-bit stored context.

| | glimmer-turbo-win v0.6.0 | Sneo 56e399c |
|---|---:|---:|
| Tool-calling cases passed | 50 of 50 (100%) | 50 of 50 (100%) |
| Agent tasks passed | 18 of 22 (82%) | 19 of 22 (86%) |
| Time per task set | 7.3 min | 9.8 min |
| Reading 480K tokens from zero | 468 s | 801 s |
| Writing at 480K | 173 tok/s | 92 tok/s |
| Next turn starts, at 480K | 0.72 s | 0.48 s |
| First token after changing the last message, at 480K | 0.6 s | 23.5 s |
| Distinct facts found at 100K / 240K / 480K | 20 / 20 / 20 of 20 | 20 / 20 / 20 of 20 |
| Lookalike facts found at 100K / 240K / 480K | 20 / 15 / 8 of 20 | 20 / 15 / 8 of 20 |
| Least free video memory in these runs | 898 MiB | 1,689 MiB |

- **Tasks passed is a tie.** An earlier glimmer-turbo-win run, with other omp settings, passed 21 of 22 (95%), so one task means nothing.
- **glimmer-turbo-win is faster.** It was faster on average in all six tasks, and the gap grows as the context fills.
- **Sneo leaves more video memory free**, and starts the next turn sooner.
- **Both lose lookalike facts equally**, so that points to the model or the test, not to an engine.
- Each engine ran the full-context test twice. `extra/context-first-run.jsonl` is the first run, without the distinct facts. In it, glimmer-turbo-win went down to 619 MiB free, under the 700 MiB limit. The desktop shares the card, so this number moves with what is open.
- Sneo used its default settings except for the window, 8-bit context, vision off and the closed network port. With its default 16 bits it kept 503,808 tokens and left 599 MiB free. Its `copyReach` setting was not tuned here, and it can speed up code edits.
- glimmer-turbo-win used its own 512K preset, with vision available.

## FITQ weights on AmpereXceed-Dense, December 25, 2026

[AmpereXceed-Dense](../engines/ampere-xceed-dense/README.md) v0.8.2 runs the same model in another format, FITQ 1.0 at 4.5 bits per weight. **The weights and the draft are not the files used above**, so a difference can come from the engine, the weights or the draft.

| | FITQ on AmpereXceed-Dense | glimmer-turbo-win | Sneo |
|---|---:|---:|---:|
| Tool-calling cases passed | 50 of 50 (100%) | 50 of 50 (100%) | 50 of 50 (100%) |
| Agent tasks passed | 21 of 22 (95%) | 18 of 22 (82%) | 19 of 22 (86%) |
| Time per task set | 12.1 min | 7.3 min | 9.8 min |
| Reading 480K tokens from zero | 472 s | 468 s | 801 s |
| Writing at 240K | 87 tok/s | 242 tok/s | 148 tok/s |
| Writing at 480K | failed, 0 of 16 answered | 173 tok/s | 92 tok/s |
| Distinct facts found at 480K | 20 of 20 (100%) | 20 of 20 (100%) | 20 of 20 (100%) |
| Lookalike facts found at 480K | 0 of 20 (0%) | 8 of 20 (40%) | 8 of 20 (40%) |
| Least free video memory in the agent tasks | 753 MiB | 898 MiB | 1,689 MiB |

- **It failed to write in the long conversation.** At 480K, all 16 writing requests got the same line: "The model doesn't seem to be able to complete the task." The other two engines answered all 16.
- **It can answer at that size in a new conversation.** In a later check, with one new 480K conversation per request, it answered all 7 requests that fit in the time limit, out of 23 planned. Four answers were complete and right. Three were cut by the 700-token limit, and two of those first drifted from the request. The cause was not isolated.
- **The most tasks passed, but not by a clear margin.** 21 of 22 is also what an earlier glimmer-turbo-win run got.
- **Video memory is tight.** It went down to 688 MiB for a few seconds in that later check, under the 700 MiB limit. The table in the main README uses the main runs only.
- `context.py` stopped at the end of this run because there was no 480K writing speed to average, so the file has no `gpu` row. An external log gives 768 MiB as the least free in that test. The script is fixed now.

## Why agent tasks failed, December 25, 2026

All 7 failed runs of glimmer-turbo-win and Sneo were in `b_feature` and `f_hard`. In all of them the agent finished normally, had no tool errors, and reported that its own tests passed. The hidden tests then found a bug in the code.

| Task | Failed runs | What went wrong |
|---|---|---|
| `b_feature` | glimmer-turbo-win 2, Sneo 1 | The same bug each time: the rewritten tokenizer has no branch for unknown characters, so the error position is wrong when there is a space before one |
| `f_hard` | glimmer-turbo-win 1, Sneo 2 | A hunk with more lines than its header says is accepted, and the spec says to reject it |
| `f_hard` | glimmer-turbo-win 1 | A valid patch is rejected because of how a missing final newline is handled |

Both engines gave wrong code of the same kind, so nothing here points to an engine.

### Same engine and model, another harness

[Pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent) 1.5.2 ran the same tasks on the same glimmer-turbo-win server settings, with thinking high and temperature 0. It ran with no extensions, skills, context files or MCP servers. `b_feature` and `f_hard` then got 5 more repetitions with each harness, alternating them.

| | omp 19.8.11 | Pi 1.5.2 |
|---|---:|---:|
| The usual 22 runs | 18 of 22 (82%) | 20 of 22 (91%) |
| `b_feature`, 10 runs | 6 of 10 (60%) | 10 of 10 (100%) |
| `f_hard`, 10 runs | 8 of 10 (80%) | 6 of 10 (60%) |
| Both hard tasks, 20 runs | 14 of 20 (70%) | 16 of 20 (80%) |
| Mean time, `b_feature` / `f_hard` | 52 s / 129 s | 54 s / 139 s |

- **No harness is clearly better.** Pi did better in one hard task and omp in the other, and 10 runs are too few to separate them. In `b_feature`, a gap this large would still appear by chance about 9% of the time (Fisher's exact test, two-sided).
- **`f_hard` fails the same way with both.** Three of Pi's four failures accept the extra lines (one of them also has a second bug), and the fourth is about the missing final newline. That points to the model.
- **The `b_feature` bug never appeared with Pi**, but it did with omp on both engines. The harness may matter there. Older omp runs with other settings failed it less, so it needs more runs.
- **One Pi run timed out at 21 minutes.** The model wrote a test over huge numbers that never ends, and Pi waited for the command until the runner stopped it.

The data is in `glimmer-turbo-win-512k-win11/extra/agent-pi.jsonl` and `agent-omp-more-reps.jsonl`. These runs don't change the table in the main README, which uses omp only.
