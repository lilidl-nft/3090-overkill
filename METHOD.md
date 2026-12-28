# Method, version 0.2

Every result says which version it used. A change that makes old and new results not comparable raises the version.

## At a glance

```mermaid
flowchart LR
  A[Start the engine<br>with a 512K window] --> B[tools.py<br>5 cases, 50 calls]
  A --> C[context.py<br>100K, 240K, 480K]
  A --> D[agent/run.py<br>6 tasks, 22 runs]
  B --> E{All gates<br>passed?}
  C --> E
  D --> E
  E -- no --> F[Listed as out,<br>with the reason]
  E -- yes --> G[Ranked by runs passed.<br>Up to 3 apart is a tie:<br>the faster one wins]
```

## Gates

A setup has to pass all of these before it is ranked.

| Gate | Rule |
|---|---|
| Window | The engine really holds 524,288 tokens. Some engines shrink the window without an error, so check the engine's log. `context.py` also verifies the server reports at least 460,000 actual `prompt_tokens` at the 480K step. |
| Headroom | At least 700 MiB of video memory stay free at the worst moment, with the desktop on the same card. 1,000 MiB or more is the goal. Below that, Windows can move memory to system RAM and speed collapses. |
| Tools | `tools.py`: each case passes at least 4 of 5 times, streaming and not streaming. Cases: a simple call, nested arguments, exact file content, no call when none is needed, and a chain of two calls. |
| Full context | `context.py`: at 100K, 240K and 480K, at least 16 of 20 distinct facts spread through the text are found with zero failed sizes. The test is one growing conversation, as an agent does it. |
| Writing at 480K | `context.py`: with 480K loaded, at least 13 of the 16 writing requests get an answer long enough to measure its speed. A one-line refusal doesn't count. |
| Agent run | All six tasks were run at least 3 times each. |

## Ranking

1. Agent runs passed, always shown with the percentage. The standard set is 22 runs: 5 each of `b_feature` and `f_hard`, and 3 of each other task. Extra repetitions go in `extra/`.
2. **Up to 3 runs of 22 apart is a tie**, and the faster setup goes first. Time is the time to do each task once, on average.

To order the list, take the setup with the most runs passed and every setup within 3 of 22 of it, and sort them by time. Then do the same with the rest. The margin is 3 because the same engine passed 18 and 21 of 22 in two runs with different omp settings. It passed 21 again at 300 W, with the same settings as the 18.

`context.py` also asks for 20 lookalike facts (the same sentence with other numbers). They are reported, and they don't decide anything.

Reading and writing speed at 480K are reported next to it and don't change the order. `context.py` also reports how long the next turn takes to start, and how long it takes after the last message is changed (`branch`). Some engines have to read part of the context again, or all of it.

## What changed in 0.2, and when

Version 0.2 was written on December 25, 2026, **after seeing the results of the first three setups, and the changes favor the setup that the author of this repo uses**, glimmer-turbo-win. Judge them with that in mind.

| | 0.1 | 0.2 |
|---|---|---|
| Facts that count for the full-context gate | 20 lookalike facts | 20 distinct facts, closer to looking something up in a real project |
| Writing at 480K | Reported only | A gate |
| Close results in the agent tasks | More passed always goes first | Up to 3 of 22 apart is a tie, and time decides |

With the 0.1 rules, none of the three setups qualified, because all of them found fewer than 16 of 20 lookalike facts at 240K and 480K. Without that gate, 0.1 would have ordered them by runs passed: FITQ on AmpereXceed-Dense (21 of 22), Sneo (19) and glimmer-turbo-win (18). With 0.2, Sneo and glimmer-turbo-win qualify, glimmer-turbo-win goes first on time, and AmpereXceed-Dense is out because it didn't write at 480K. The raw data is the same.

The 300 W cap was added on December 26, 2026. It isn't about the ranking: the author wants the card to run cooler. The three setups above were measured at 420 W. Two of them were measured again at 300 W, and the results table keeps the two limits apart.

## Why hidden repo tests + KV precision instead of prose PPL

Most local quantization reviews report prose perplexity (`PPL`) on a small window. That misses two failure modes that break real coding agents:

1. **Code and tool regressions hide behind flat prose PPL.** Hidden unit tests and mutation suites catch contract violations, subtle off-by-one bugs, and broken tool schemas directly.
2. **Aggressive KV cache quantization (`q4_0` vs `q8_0`) can silently degrade long-context recall and code fidelity**, especially on sparse MoEs. Every setup must declare its exact KV precision in `setup.json`; holding `q8_0` KV is the preferred baseline when VRAM allows.

## The agent tasks

| Task | What it asks |
|---|---|
| `a_bugfix` | Fix a cache that breaks its written contract |
| `b_feature` | Add features to a calculator from a spec |
| `c_tests` | Write tests that catch injected bugs |
| `d_refactor` | Refactor a small package across files |
| `e_longctx` | Find four bugs in a library, with a prompt of more than 100K tokens |
| `f_hard` | Implement a patch tool from a strict spec |

Each run starts from a clean copy. Hidden tests grade a copy of the result, and the agent never sees them. Settings: thinking `high`, temperature `0`, 20 minutes at most, no extensions or skills.

**Note on `temperature: 0` repetitions:** Running at `temperature: 0` measures baseline correctness and engine stability, but repeated identical trajectories at `T=0` are not statistically independent samples. When measuring variance across samples, also run `agent/overlay-meta-t1.yml` (`temperature: 1.0`) and store it under `results/<setup>/extra/`.

## Optional track: Stateless diff auditor A/B (`audit/`)

When evaluating a local model as a single-shot stateless code auditor (for example, auditing changes written by a faster dev model), raw `git diff` alone frequently causes false positives (missing guards earlier in the file or in callers) and misses cross-file contract breaks. At 1,500+ tok/s prefill, passing the touched files and callers in one stateless shot costs a fraction of a second.

`audit/run_ab.py` runs a reproducible **`bare` vs `full` A/B** on four minimal synthetic cases (`audit/cases.json`) using strict fail-closed JSON verdict parsing (`finish_reason == "stop"`, never parsing `reasoning_content`). Because the fixtures are synthetic, contributors can publish reproducible auditor numbers without exposing private projects.

## Why 300 W

This card leaves the factory with a 420 W limit. Other RTX 3090 models have their own, often 350 W. We tested lower limits to find the sweet spot:

| Power limit | Speed | Against 420 W |
|---:|---:|---:|
| 420 W | 46.30 tok/s | 100% |
| **300 W** | **43.53 tok/s** | **94%** |
| 280 W | 42.65 tok/s | 92% |
| 250 W | 40.12 tok/s | 87% |

At 300 W the card really drew 106 W less and ran 10.8 °C cooler. **The author chose 300 W**: it gives up 6% of the speed for a card that runs much cooler during hours of agent work. Going lower keeps costing speed. This is a preference, not a law, so choose your own limit if you like, but write it down.

The test is from August 31, 2026, before this repo, with another engine and model:

| | |
|---|---|
| Engine | SYV patched vLLM 0.27.1 |
| Model | Qwen3.8-27B-Uncensored-W4A16-AutoRound |
| Stored context | FP8 |
| Speculative decoding | MTP, 3 tokens |
| Prefix caching | On |
| Largest context | 147,000 tokens |
| GPU memory utilization | 93% |
| Thinking | Off |

```bash
vllm bench serve \
  --port 18021 \
  --dataset-name random \
  --random-input-len 109993 \
  --random-output-len 256 \
  --num-prompts 1 \
  --max-concurrency 1 \
  --ignore-eos \
  --temperature 0 \
  --seed 1234
```

So this is one request of about 110K random tokens with 256 tokens of answer. It isn't one of the setups in the results table, and its raw output isn't in this repo. Other engines and other work may lose more or less.

Set it from an administrator terminal, and again after a restart: `nvidia-smi -pl 300`.

## Rules for a fair comparison

- Measure at 300 W, and record the limit in `setup.json`. Times at different limits aren't comparable. Tasks passed are.
- One engine at a time, and nothing else using the card.
- To compare engines, use the same model file, draft file and window. To compare models, keep the engine if you can.
- Use the engine's recommended settings, and write down every change. If a setting favors one kind of text, report the default too.
- State the precision of the stored context (`kv` in `setup.json`). Less precision saves memory and can hurt recall.
- Publish the raw data, including failures. Don't rerun a task because it failed.
- Never publish private repositories, real credentials, personal emails, or local paths in results. Run `python privacy.py` and `python report.py --check` before committing (see [SECURITY.md](SECURITY.md)).

## Known limits, open to improvement

- The longest agent task uses about 115K tokens with Muse Glimmer, and up to 158K with Qwen 3.8 Flash Next. No task yet makes the agent work beyond 400K.
- Three repetitions show large differences, not small ones, and `T=0` runs can repeat identically.
- All results so far come from one PC, and all but one from one model, tested by one person who uses one of the engines.
- Free video memory moves with what the desktop has open, and the gate looks only at the counted runs. glimmer-turbo-win once went down to 619 MiB in an earlier run ([details](FINDINGS.md#video-memory)).
- The filler text in `context.py` is regular, so the recall test is easier than a real project.
- The tasks are public, so future models may have seen them.
- The thresholds (700 MiB, 4 of 5 tool calls, 16 of 20 facts, 13 of 16 writing requests, 3 of 22 for a tie) are judgement calls.
