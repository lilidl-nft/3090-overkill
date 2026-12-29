# What we tested and what we found

December 24 to 29, 2026. One RTX 3090, six engines, two models, two harnesses. [METHOD.md](METHOD.md) has the rules, and [results/](results/README.md) has the raw data behind every number.

There were two rounds. The first ran at 420 W. Then the method capped the card at [300 W](METHOD.md#why-300-w), and the second round ran at that limit. [Two more tests](#two-more-tests-at-300-w), Tundra and Magnitude, came after it, and then [a newer glimmer-turbo-win and a 1M window](#a-newer-glimmer-turbo-win-and-a-1m-window), all at 300 W. Compare times only between runs at the same limit.

## In short

- **glimmer-turbo-win v0.6.0 is the pick for this PC.** At 300 W it passed 21 of 22 tasks (95%) in 7.5 minutes per task set. Sneo took 10.4 minutes and Glimmer Forge 12.7.
- **Updating to v0.8.1 made it worse here.** It passed 16 of 22 (73%) at the same speed. In 15 runs of the hardest task, it passed 4 (27%) and v0.6.0 passed 13 (87%).
- **A 1M window works, at a price.** With 960K tokens loaded, v0.6.0 found 20 of 20 distinct facts (100%), but reading them took 36.5 minutes.
- **Glimmer Forge v0.2.3 reads the fastest.** It reads 480K tokens from zero in 5.2 minutes, against 8.3 for glimmer-turbo-win. It writes more slowly, and that weighs more in the agent tasks.
- **The Unsloth UD-Q4_K_XL weights didn't help here.** On Forge they passed 17 of 22 (77%), against 18 of 22 (82%) with Meta's INT4 file. That is no real difference.
- **Sneo (commit 56e399c) leaves the most video memory free**, about 2.9 GB at the worst moment.
- **FITQ on AmpereXceed-Dense v0.8.2 passed 21 of 22 (95%) in the first round and still doesn't qualify.** It answered none of the 16 writing requests in the 480K conversation.
- **Tundra v0.1.0 runs the same model at 512K, but slower.** With 480K loaded it reads at 684 tok/s against 957, and writes at 82 against 164. We didn't run the agent tasks on it.
- **Qwen 3.8 Flash Next on Magnitude 0.3.55 is far behind.** It passed 13 of 22 tasks (59%) in 66.4 minutes per task set, and its window stops at 256K.
- **Most failed tasks look like the model's mistakes, not the engine's.** With Muse Glimmer, the same bugs show up on different engines.

**Read this with care.** The author uses glimmer-turbo-win, and two ranking rules were set after seeing the first results ([what changed](METHOD.md#what-changed-in-02-and-when)). Differences of one to three tasks are inside the noise.

## Versions we ran

These engines change quickly, so every number here is only about these versions.

| | Version | Model file | Draft file | Power limit | Date (2026) |
|---|---|---|---|---:|---|
| glimmer-turbo-win | v0.6.0 | Muse Glimmer 1.5 30B, INT4 Q4_K | DFlash, INT4 Q4_K | 420 W and 300 W | December 24, 26 and 29 |
| glimmer-turbo-win | v0.8.1 | The same file | The same file | 300 W | December 29 |
| Sneo | commit 56e399c | The same file | The same file | 420 W and 300 W | December 24 and 26 |
| AmpereXceed-Dense | v0.8.2, commit 1edf2c3 | Muse Glimmer 1.5 30B, FITQ 1.0, 4.5 bits per weight | DFlash, made for that engine | 420 W | December 25 |
| Glimmer Forge | v0.2.3 | INT4 Q4_K, and Unsloth UD-Q4_K_XL | DFlash, INT4 Q4_K | 300 W | December 26 |
| Tundra | v0.1.0 | Muse Glimmer 1.5 30B, INT4 Q4_K | DFlash, INT4 Q4_K | 300 W | December 27 |
| Magnitude | 0.3.55 | Qwen 3.8 Flash Next, GSQ-RCO Q2_0, commit ed59f92 | MTP, Q8_0, commit 084c631 | 300 W | December 28 |

The harnesses were omp 19.8.11 and Pi 1.5.2. The driver was 621.47, on Windows 11. When a table says only "glimmer-turbo-win", it is v0.6.0.

## The 300 W round

| | glimmer-turbo-win | Sneo | Glimmer Forge | Glimmer Forge, Unsloth weights |
|---|---|---|---|---|
| Version | v0.6.0 | commit 56e399c | v0.2.3 | v0.2.3 |
| Weights | INT4 Q4_K | The same file | The same file | UD-Q4_K_XL |
| Precision of the stored context | 8 bits | 8 bits | 4 bits, and 8 in the sliding window | 4 bits, and 8 in the sliding window |

All four use the same draft file and a window of 524,288 tokens. Forge ran with Profile 1 from its README. The PC, the harness and the tests are the ones [described below](#how-it-was-tested).

### Agent tasks at 300 W

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/agent-tasks-dark.svg"><img src="charts/agent-tasks-light.svg" alt="At 300 W, glimmer-turbo-win passed 21 of 22 runs (95%) in 7.5 minutes per task set, Sneo 17 of 22 (77%) in 10.4, Forge 18 of 22 (82%) in 12.7, and Forge with UD-Q4_K_XL 17 of 22 (77%) in 11.0."></picture>

| Task | glimmer-turbo-win | Sneo | Forge | Forge, UD-Q4_K_XL |
|---|---:|---:|---:|---:|
| `a_bugfix` | 3 of 3 (100%), 23 s | 3 of 3 (100%), 29 s | 3 of 3 (100%), 37 s | 3 of 3 (100%), 37 s |
| `b_feature` | 4 of 5 (80%), 51 s | 3 of 5 (60%), 63 s | 4 of 5 (80%), 86 s | 4 of 5 (80%), 95 s |
| `c_tests` | 3 of 3 (100%), 81 s | 3 of 3 (100%), 144 s | 3 of 3 (100%), 241 s | 3 of 3 (100%), 137 s |
| `d_refactor` | 3 of 3 (100%), 43 s | 3 of 3 (100%), 54 s | 3 of 3 (100%), 72 s | 3 of 3 (100%), 67 s |
| `e_longctx` | 3 of 3 (100%), 116 s | 3 of 3 (100%), 158 s | 3 of 3 (100%), 113 s | 3 of 3 (100%), 123 s |
| `f_hard` | 5 of 5 (100%), 137 s | 2 of 5 (40%), 177 s | 2 of 5 (40%), 215 s | 1 of 5 (20%), 200 s |
| **All** | **21 of 22 (95%)** | **17 of 22 (77%)** | **18 of 22 (82%)** | **17 of 22 (77%)** |

- **glimmer-turbo-win is 3 tasks ahead of Forge, which is a tie here, and it is faster.** Its lead over the other two is 4 tasks, one more than the tie margin.
- **The gap comes from `f_hard`.** glimmer-turbo-win passed 5 of 5 this time and 3 of 5 in the first round, so part of it can be luck. [Ten more runs](#v081-against-v060) on December 29 passed 8 (80%). Over both rounds it passed 39 of 44 (89%), and Sneo 36 of 44 (82%).
- **Part of Forge's time in `c_tests` is the model writing more**, 55,000 tokens on average against 21,000 on glimmer-turbo-win. Without that task, glimmer-turbo-win still takes 29% less time.
- **Tool calls work on all of them.** The first three passed 50 of 50 (100%). Forge with UD-Q4_K_XL passed 48 of 50 (96%): with one seed, streaming and not, it put two nested options one level too high.

Every failed run finished normally and reported that its own tests passed. The five `b_feature` failures are the unknown-character bug [seen in the first round](#why-agent-tasks-failed). In `f_hard`, eight of the ten failures accept a malformed patch, one on Forge rejects a valid patch, and one on Sneo crashes on a patch it should reject.

### Speed at 300 W

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/writing-speed-dark.svg"><img src="charts/writing-speed-light.svg" alt="Writing speed at 100K, 240K and 480K tokens, at 300 W: glimmer-turbo-win 232, 217 and 164 tokens per second; Sneo 186, 138 and 92; Forge 203, 156 and 100."></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/cold-read-dark.svg"><img src="charts/cold-read-light.svg" alt="Minutes to read the context from zero, at 300 W. At 480K: glimmer-turbo-win 8.3, Sneo 14.2, Forge 5.2 with either file."></picture>

| At 480K tokens | glimmer-turbo-win | Sneo | Forge | Forge, UD-Q4_K_XL |
|---|---:|---:|---:|---:|
| Reading from zero | 957 tok/s | 563 tok/s | 1,523 tok/s | 1,523 tok/s |
| Writing | 164 tok/s | 92 tok/s | 100 tok/s | 106 tok/s |
| Next turn starts in | 0.66 s | 0.18 s | 0.10 s | 0.10 s |
| First token after changing the last message | 0.6 s | 25.9 s | 0.1 s | 0.1 s |
| Least free memory in any test | 1,653 MiB | 2,941 MiB | 1,498 MiB | 1,813 MiB |

The card never went above 71 °C in the full-context test.

**The cap costs little.** Against its own run at 420 W, glimmer-turbo-win took 3% longer in the tasks, read 7% slower at 480K and wrote 6% slower. Sneo took 7% longer in the tasks, read 6% slower and wrote at the same speed.

### Facts at 300 W

All four found 20 of 20 (100%) distinct facts at the three sizes.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/lookalike-facts-dark.svg"><img src="charts/lookalike-facts-light.svg" alt="Lookalike facts found, of 20, at 100K, 240K and 480K: glimmer-turbo-win 20, 15 and 7; Sneo 20, 12 and 8; Forge 19, 12 and 0; Forge with UD-Q4_K_XL 19, 10 and 7."></picture>

Forge with the INT4 file found none of the lookalike facts at 480K. Its 4-bit context could be the reason, but Forge with UD-Q4_K_XL uses the same 4 bits and found 7, as many as glimmer-turbo-win. So we don't know why.

## Two more tests at 300 W

On December 27 and 28 we tried another engine with the same model, and then another model. Both ran at 300 W on the same PC, and each is compared with the glimmer-turbo-win run above.

### Tundra: the same model on another engine

[Tundra](https://github.com/alesha-pro/Tundra) v0.1.0 loaded the same weights and draft as glimmer-turbo-win, with the same 524,288-token window and the same 8-bit context. **It works, and it is slower at every size.** We stopped there and didn't run the 22 agent tasks, so it has no task score and isn't ranked.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/tundra-writing-speed-dark.svg"><img src="charts/tundra-writing-speed-light.svg" alt="Writing speed at 100K, 240K and 480K tokens, at 300 W: glimmer-turbo-win 232, 217 and 164 tokens per second; Tundra 157, 111 and 82."></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/tundra-cold-read-dark.svg"><img src="charts/tundra-cold-read-light.svg" alt="Minutes to read the context from zero, at 300 W. At 100K: glimmer-turbo-win 0.9 and Tundra 1.4. At 240K: 2.9 and 4.5. At 480K: 8.3 and 11.7."></picture>

| At 480K tokens | glimmer-turbo-win v0.6.0 | Tundra v0.1.0 |
|---|---:|---:|
| Reading from zero | 957 tok/s | 684 tok/s |
| Writing | 164 tok/s | 82 tok/s |
| Next turn starts in | 0.66 s | 1.69 s |
| Distinct facts found | 20 of 20 (100%) | 20 of 20 (100%) |
| Lookalike facts found | 7 of 20 (35%) | 19 of 20 (95%) |
| Tool calls, any size of context | 50 of 50 (100%) | 50 of 50 (100%) |
| Least free memory | 1,653 MiB | 1,872 MiB |

- **Tundra found almost every lookalike fact.** It got 20, 20 and 19 of 20 at the three sizes, the best result so far. It also thinks before every answer, and the other engines answered without thinking. That could be the reason, and we didn't test it apart.
- **The writing comparison isn't exact**, for the same reason. Thinking can't be turned off in Tundra, so each answer got 1,024 more tokens of room, and the speed includes the thinking.
- **A cold read of 480K takes 11.7 minutes** with the card at full load. The desktop froze at times while it ran. The load is the likely cause, but we didn't isolate it.

### Magnitude: another model

[Magnitude](https://github.com/magnitudedev/magnitude) 0.3.55 ran Qwen 3.8 Flash Next, a much larger mixture-of-experts model, with 2-bit weights. It doesn't fit in the card, so part of it stays in system RAM. **This compares two complete setups, not two engines.** The model stops at 262,144 tokens, so it can't meet the 512K window of this method and is out before any score. We ran the tasks anyway, to see if it was worth having as a second model.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/magnitude-vs-turbo-dark.svg"><img src="charts/magnitude-vs-turbo-light.svg" alt="At 300 W, glimmer-turbo-win passed 21 of 22 runs (95%) in 7.5 minutes per task set and Magnitude 13 of 22 (59%) in 66.4. With 240K tokens in the context they wrote 217 and 49 tokens per second."></picture>

| Task | glimmer-turbo-win v0.6.0, Muse Glimmer | Magnitude 0.3.55, Qwen 3.8 Flash Next |
|---|---:|---:|
| `a_bugfix` | 3 of 3 (100%), 23 s | 3 of 3 (100%), 115 s |
| `b_feature` | 4 of 5 (80%), 51 s | 1 of 5 (20%), 498 s |
| `c_tests` | 3 of 3 (100%), 81 s | 3 of 3 (100%), 711 s |
| `d_refactor` | 3 of 3 (100%), 43 s | 3 of 3 (100%), 262 s |
| `e_longctx` | 3 of 3 (100%), 116 s | 3 of 3 (100%), 1,201 s |
| `f_hard` | 5 of 5 (100%), 137 s | 0 of 5 (0%), 1,198 s |
| **All** | **21 of 22 (95%)** | **13 of 22 (59%)** |

| With 240K tokens in the context | glimmer-turbo-win v0.6.0, Muse Glimmer | Magnitude 0.3.55, Qwen 3.8 Flash Next |
|---|---:|---:|
| Reading from zero | 1,372 tok/s | 781 tok/s |
| Writing | 217 tok/s | 49 tok/s |
| Distinct facts found | 20 of 20 (100%) | 20 of 20 (100%) |
| Lookalike facts found | 15 of 20 (75%) | 12 of 20 (60%) |
| Tool calls, any size of context | 50 of 50 (100%) | 50 of 50 (100%) |
| Least free memory | 1,653 MiB | 1,100 MiB |

- **The 20-minute limit matters.** Seven of the 22 runs hit it. Three were `e_longctx`, which passed anyway because the code was already right. The other four were `f_hard`, so more time might have saved some of them. It also means that 66.4 minutes is less than the full time.
- **Two `f_hard` runs never wrote a solution.** Each one spent 32,000 tokens on a single answer that hit the length limit, and then the time ran out.
- **Three of the four `b_feature` failures are one bug**: a call to an unknown function gives an error even in the branch of a conditional that never runs. It isn't the unknown-character bug that Muse Glimmer makes. The fourth fails on `max` with a single argument.
- **It thought as hard as it can.** omp asked for `high`, and this model turns that into `xhigh`. Less thinking would be faster, and we didn't try it.

## A newer glimmer-turbo-win, and a 1M window

On the night of December 29 we tested glimmer-turbo-win v0.8.1, to see if it was worth updating, and then the engine's 1M preset. All of it ran at 300 W, on the same PC, with the same model and draft files.

### v0.8.1 against v0.6.0

**We stay on v0.6.0.** With the same options, v0.8.1 passed 16 of 22 tasks (73%) against 21 of 22 (95%), and it isn't faster.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/turbo-versions-dark.svg"><img src="charts/turbo-versions-light.svg" alt="At 300 W, glimmer-turbo-win v0.6.0 passed 21 of 22 runs (95%) and v0.8.1 16 of 22 (73%). In 15 runs of f_hard they passed 13 (87%) and 4 (27%). Both take about 7.5 minutes per task set."></picture>

| Task | v0.6.0 | v0.8.1 |
|---|---:|---:|
| `a_bugfix` | 3 of 3 (100%), 23 s | 3 of 3 (100%), 22 s |
| `b_feature` | 4 of 5 (80%), 51 s | 4 of 5 (80%), 52 s |
| `c_tests` | 3 of 3 (100%), 81 s | 3 of 3 (100%), 90 s |
| `d_refactor` | 3 of 3 (100%), 43 s | 3 of 3 (100%), 45 s |
| `e_longctx` | 3 of 3 (100%), 116 s | 3 of 3 (100%), 105 s |
| `f_hard` | 5 of 5 (100%), 137 s | 0 of 5 (0%), 128 s |
| **All** | **21 of 22 (95%)** | **16 of 22 (73%)** |

The whole gap is in `f_hard`, and five runs can mislead. So that same night we ran it 10 more times on each version, taking turns: five on one, five on the other, and again.

| `f_hard` | v0.6.0 | v0.8.1 |
|---|---:|---:|
| The usual 5 runs | 5 of 5 (100%) | 0 of 5 (0%) |
| 10 more, taking turns | 8 of 10 (80%) | 4 of 10 (40%) |
| **Together** | **13 of 15 (87%)** | **4 of 15 (27%)** |

- **A gap like the total appears by chance about 0.3% of the time** (Fisher's exact test, two-sided). That number flatters the case, because we ran the extra 10 only after seeing a bad result. The extra runs alone would appear by chance 17% of the time, so they point the same way without proving it.
- **The failures are wrong code, not engine errors.** Every run finished normally. Of the 11 failed `f_hard` runs on v0.8.1, eight accept a malformed patch and three reject a valid insertion.
- **We don't know which change in the engine causes it**, and we didn't look for it.

| At 480K tokens | v0.6.0 | v0.8.1 |
|---|---:|---:|
| Reading from zero | 957 tok/s | 949 tok/s |
| Writing | 164 tok/s | 160 tok/s |
| Next turn starts in | 0.66 s | 0.67 s |
| Distinct facts found | 20 of 20 (100%) | 20 of 20 (100%) |
| Lookalike facts found | 7 of 20 (35%) | 7 of 20 (35%) |
| Tool calls, any size of context | 50 of 50 (100%) | 50 of 50 (100%) |

v0.8.1 went down to 1,074 MiB of free memory in its first two minutes, with a browser and other programs open. After they were closed, it was at least 1,691 MiB.

### A window of 1M

**It works, and it is slower.** Both versions loaded 960K tokens, found 20 of 20 distinct facts (100%) and answered the 16 writing requests. It makes sense only when the context doesn't fit in 512K.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/window-1m-dark.svg"><img src="charts/window-1m-light.svg" alt="With glimmer-turbo-win v0.6.0 at 300 W, reading 480K tokens takes 8.3 minutes with the 512K window and 13.5 with the 1M window, and reading 960K takes 36.5. Writing goes at 164 and 150 tokens per second with 480K, and at 109 with 960K."></picture>

| | v0.6.0, 480K | v0.6.0, 960K | v0.8.1, 480K | v0.8.1, 768K | v0.8.1, 960K |
|---|---:|---:|---:|---:|---:|
| Reading from zero | 593 tok/s | 438 tok/s | 597 tok/s | 500 tok/s | 434 tok/s |
| Time to read it all | 13.5 min | 36.5 min | 13.4 min | 25.6 min | 36.8 min |
| Writing | 150 tok/s | 109 tok/s | 146 tok/s | 118 tok/s | 110 tok/s |
| Next turn starts in | 0.7 s | 1.2 s | 0.7 s | 1.1 s | 1.3 s |
| Distinct facts found | 20 of 20 (100%) | 20 of 20 (100%) | 20 of 20 (100%) | 20 of 20 (100%) | 20 of 20 (100%) |
| Lookalike facts found | 8 of 20 (40%) | 4 of 20 (20%) | 8 of 20 (40%) | 12 of 20 (60%) | 5 of 20 (25%) |
| Least free memory while testing | 1,215 MiB | 1,217 MiB | 1,215 MiB | 1,225 MiB | 1,087 MiB |

- **The bigger window costs speed even when it isn't full.** With the same 480K tokens, it reads 38% slower than the 512K window, 593 against 957 tok/s.
- **It stores the context in 4 bits**, and in 8 bits only for the sliding window. The 512K preset uses 8 bits for everything. So this compares the engine's two presets, not only the size of the window.
- **Memory was enough, with few programs open.** One reading showed 564 MiB on v0.8.1, below the 700 MiB limit, while the model was loading. In use it never went under 1,087.
- **Tool calls passed 50 of 50 (100%)** on both versions, but with an almost empty context.
- **We didn't run the 22 agent tasks with this window**, so it isn't in the results table.

## The first round, at 420 W

Three engines, and a second harness. **Everything from here to the end of this section was measured at 420 W.**

- glimmer-turbo-win and Sneo were a tie in tasks passed, 18 and 19 of 22, and glimmer-turbo-win took 25% less time.
- FITQ passed the most, 21 of 22, and is out.
- omp and Pi came out about even as harnesses.

### What was tested

| | glimmer-turbo-win | Sneo | AmpereXceed-Dense |
|---|---|---|---|
| Version | v0.6.0 | commit 56e399c | v0.8.2, commit 1edf2c3 |
| Weights | Muse Glimmer 1.5 30B, INT4 Q4_K | The same file | The same model as FITQ 1.0, 4.5 bits per weight |
| Draft for speculative decoding | DFlash, INT4 Q4_K | The same file | Another DFlash file, made for that engine |
| Window | 524,288 | 524,288 | 524,288 |
| Precision of the stored context | 8 bits | 8 bits | 8 bits |
| Changed from its defaults | Its own 512K preset | Window, 8-bit context, vision off, network port closed | Window, one slot, lossless speculation, draft |

glimmer-turbo-win against Sneo compares engines, because the files are the same. AmpereXceed-Dense changes the weights and the draft too, so its differences can't be pinned on one part.

The PC: RTX 3090 at 420 W, Ryzen 9 9950X, 128 GB of RAM, Windows 11, with the desktop on the same card. omp 19.8.11 runs in WSL2. These are the versions we tested, and the engines change quickly: glimmer-turbo-win had already released v0.7.3 by December 25.

### How it was tested

| Test | What it does | Settings |
|---|---|---|
| Tools | 5 cases, 5 times each, with and without streaming. It checks the parsed call, not the text | Temperature 1, thinking low |
| Full context | One conversation that grows, at 100K, 240K and 480K tokens: read it from zero, find 20 lookalike facts and 20 distinct facts, answer 16 writing requests, then change the last message | Temperature 0 for facts and 1 for writing, no thinking |
| Agent tasks | 6 coding tasks, 22 runs, each from a clean copy and graded by tests the agent never sees | omp, thinking high, temperature 0, 20 minutes at most |

Only one engine was loaded at a time.

### Agent tasks

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/agent-tasks-420w-dark.svg"><img src="charts/agent-tasks-420w-light.svg" alt="glimmer-turbo-win passed 18 of 22 runs (82%) in 7.3 minutes per task set, Sneo 19 of 22 (86%) in 9.8, and FITQ on AmpereXceed 21 of 22 (95%) in 12.1."></picture>

| Task | glimmer-turbo-win | Sneo | FITQ on AmpereXceed |
|---|---:|---:|---:|
| `a_bugfix` | 3 of 3 (100%), 22 s | 3 of 3 (100%), 30 s | 3 of 3 (100%), 31 s |
| `b_feature` | 3 of 5 (60%), 54 s | 4 of 5 (80%), 70 s | 5 of 5 (100%), 92 s |
| `c_tests` | 3 of 3 (100%), 88 s | 3 of 3 (100%), 98 s | 2 of 3 (67%), 144 s |
| `d_refactor` | 3 of 3 (100%), 45 s | 3 of 3 (100%), 61 s | 3 of 3 (100%), 74 s |
| `e_longctx` | 3 of 3 (100%), 99 s | 3 of 3 (100%), 147 s | 3 of 3 (100%), 206 s |
| `f_hard` | 3 of 5 (60%), 133 s | 3 of 5 (60%), 179 s | 5 of 5 (100%), 179 s |
| **All** | **18 of 22 (82%)** | **19 of 22 (86%)** | **21 of 22 (95%)** |

- **Passed runs don't separate them.** glimmer-turbo-win got 21 of 22 (95%) in an earlier run with other omp settings, and 18 of 22 in this one. That spread is as large as the gap to FITQ.
- **Time does.** glimmer-turbo-win had the shortest average time in all six tasks.
- **Tool calls work on all three.** Each passed 50 of 50 (100%) in the tools test.

### Speed with the context full

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/writing-speed-420w-dark.svg"><img src="charts/writing-speed-420w-light.svg" alt="Writing speed at 100K, 240K and 480K tokens: glimmer-turbo-win 250, 242 and 173 tokens per second; Sneo 198, 148 and 92; FITQ on AmpereXceed 123 and 87, then it failed."></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/cold-read-420w-dark.svg"><img src="charts/cold-read-420w-light.svg" alt="Minutes to read the context from zero. At 480K: glimmer-turbo-win 7.8, Sneo 13.4, FITQ on AmpereXceed 7.9."></picture>

| At 480K tokens | glimmer-turbo-win | Sneo | FITQ on AmpereXceed |
|---|---:|---:|---:|
| Reading from zero | 1,025 tok/s | 598 tok/s | 1,016 tok/s |
| Writing | 173 tok/s | 92 tok/s | failed |
| Next turn starts in | 0.72 s | 0.48 s | 1.04 s |
| First token after changing the last message | 0.6 s | 23.5 s | 0.3 s |

- **A cold read is the expensive part.** At 480K it takes between 8 and 13 minutes. In a normal conversation the engine keeps what it read, and the next turn starts in about a second or less.
- **Sneo has to read part of the context again when the last message changes**, for example after a retry. The other two don't.

#### Why one tokens-per-second number says little

These engines guess several tokens ahead with a small draft model. Text that is easy to guess goes much faster. This is the same engine, with the same 240K context, writing different things:

| Writing at 240K, tok/s | glimmer-turbo-win | Sneo | FITQ on AmpereXceed |
|---|---:|---:|---:|
| Editing code it was given | 494 | 258 | 197 |
| New code | 267 | 200 | 96 |
| JSON | 236 | 148 | 102 |
| Explaining | 207 | 102 | 66 |
| Prose | 95 | 70 | 32 |

A post can show the first row or the last one, and both are true. Each row is the average of two requests.

### Finding things in the context

All three engines found **20 of 20 (100%) distinct facts** at 100K, 240K and 480K. A distinct fact is something like the door code of the storage room in one city.

The lookalike facts are harder. The whole text repeats one sentence with other numbers, and the question asks for one of them.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/lookalike-facts-420w-dark.svg"><img src="charts/lookalike-facts-420w-light.svg" alt="Lookalike facts found, of 20, at 100K, 240K and 480K: glimmer-turbo-win 20, 15 and 8; Sneo 20, 15 and 8; FITQ on AmpereXceed 17, 12 and 0."></picture>

glimmer-turbo-win and Sneo lose the same number, so this points to the model or to the test, not to one of the engines. It is why the gate uses distinct facts since version 0.2.

### Video memory

| Least free, MiB | glimmer-turbo-win | Sneo | FITQ on AmpereXceed |
|---|---:|---:|---:|
| Agent tasks | 898 | 1,689 | 753 |
| Full-context test | 1,348 | 2,664 | 768 |
| Another full-context run | **619** | 1,906 | **688** |

The limit is 700 MiB. **glimmer-turbo-win and FITQ both went under it in runs that don't count for the table**: an earlier full-context run and a later diagnosis. The desktop uses the same card, so this number moves with what is open. On a busy desktop, Sneo is the safest of the three.

Sneo needs its 8-bit setting for this. With its default 16 bits it kept 503,808 tokens and left 599 MiB free.

### Why FITQ is out

In the 480K conversation, all 16 writing requests got the same line: "The model doesn't seem to be able to complete the task." At 100K and 240K it answered them all.

A later check used one new 480K conversation per request. It answered the 7 requests that fit in the time limit, out of 23 planned. Four answers were complete and right. Three were cut by the length limit, and two of those first drifted from the request. **We don't know the cause**, and it could be the engine, the weights or the draft.

### Why agent tasks failed

glimmer-turbo-win and Sneo failed 7 runs between them, all in `b_feature` and `f_hard`. In all 7 the agent finished normally, had no tool errors, and reported that its own tests passed. The hidden tests then found a bug.

| Task | Failed runs | What went wrong |
|---|---|---|
| `b_feature` | glimmer-turbo-win 2, Sneo 1 | The same bug each time: the rewritten tokenizer has no branch for unknown characters, so the error position is wrong when there is a space before one |
| `f_hard` | glimmer-turbo-win 1, Sneo 2 | A patch section with more lines than its header says is accepted, and the spec says to reject it |
| `f_hard` | glimmer-turbo-win 1 | A valid patch is rejected because of how a missing final newline is handled |

FITQ's only failure was different: in one `c_tests` run it reached the output limit without writing the file.

### Is it the harness?

[Pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent) 1.5.2 ran the same tasks on glimmer-turbo-win, without extensions, skills or MCP servers. Then `b_feature` and `f_hard` got 5 more runs with each harness.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/omp-vs-pi-dark.svg"><img src="charts/omp-vs-pi-light.svg" alt="omp passed 18 of the usual 22 runs (82%) and Pi 20 (91%). In 10 runs of b_feature, omp passed 6 and Pi 10. In 10 runs of f_hard, omp passed 8 and Pi 6."></picture>

- **Neither is clearly better.** In both hard tasks together, omp passed 14 of 20 (70%) and Pi 16 of 20 (80%).
- **`f_hard` fails the same way with both**, which points to the model. Three of Pi's four failures accept the extra lines, and the fourth is about the missing final newline.
- **`b_feature` leaves a doubt about omp.** Its bug never appeared with Pi. A gap this large would still appear by chance about 9% of the time (Fisher's exact test, two-sided).
- **One Pi run timed out at 21 minutes.** The model wrote a test that never ends, and Pi kept waiting for it.

### What we got wrong on the way

- **The first plan compared different windows**, 512K for glimmer-turbo-win and 32K for Sneo. That isn't the same test, so everything was redone at 512K.
- **The first full-context test changed one huge message each time.** That made Sneo read far more again than it does in a real conversation. The test is now a conversation that grows.
- **The prompts weren't the same length** on both engines, because each one adds its own chat template. The test now measures that first and corrects it.
- **The first agent run of glimmer-turbo-win used older omp settings** than Sneo's. It was run again with the same ones, and it went from 21 to 18 of 22. The older run is in `extra/`.
- **The first fact test was too odd.** It only had lookalike sentences. We added distinct facts, and then changed the rule.

## What we still don't know

- How any of this changes on Linux, on another 3090, or with other models. We tried only one besides Muse Glimmer.
- Why FITQ stops answering in the long conversation.
- How an agent does beyond about 160K tokens. That is the longest prompt any agent run reached, so past that point there is only the full-context test.
- Whether omp really is worse in `b_feature`.
- Why v0.8.1 of glimmer-turbo-win does worse in `f_hard`, and how newer versions of the other engines do.
- How the agent tasks go with a 1M window.
- Whether the lead of glimmer-turbo-win in `f_hard` over Sneo and Forge holds. It has 15 runs at 300 W, and they have 5.
- Why Forge with the INT4 file lost every lookalike fact at 480K.
- How FITQ does at 300 W.
- How Tundra does in the agent tasks, and whether thinking is why it finds more lookalike facts.
- How Qwen 3.8 Flash Next does with less thinking or more time.

If you can answer one of these, [CONTRIBUTING.md](CONTRIBUTING.md) says how to send it.
