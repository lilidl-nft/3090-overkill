# Method, version 0.1

Every result says which version it used. A change that makes old and new results not comparable raises the version.

## Gates

A setup has to pass all of these before it is ranked.

| Gate | Rule |
|---|---|
| Window | The engine really holds 524,288 tokens. Some engines shrink the window without an error, so check the engine's log. `context.py` also verifies the server reports at least 460,000 actual `prompt_tokens` at the 480K step. |
| Headroom | At least 700 MiB of video memory stay free at the worst moment, with the desktop on the same card. 1,000 MiB or more is the goal. Below that, Windows can move memory to system RAM and speed collapses. |
| Tools | `tools.py`: each case passes at least 4 of 5 times, streaming and not streaming. Cases: a simple call, nested arguments, exact file content, no call when none is needed, and a chain of two calls. |
| Full context | `context.py`: at 100K, 240K and 480K, at least 16 of 20 facts spread through the text are found with zero failed sizes. The test is one growing conversation, as an agent does it. |
| Agent run | All six tasks were run at least 3 times each. |

## Ranking

1. Agent tasks passed. Each task has the same weight (average pass rate across the six tasks, so extra repetitions on one task do not skew the rank).
2. Time to do each task once, on average.

Reading and writing speed at 480K are reported next to it and don't change the order. `context.py` also reports how long the next turn takes to start, and how long it takes after the last message is changed (`branch`). Some engines have to read part of the context again, or all of it.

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

## Rules for a fair comparison

- One engine at a time, and nothing else using the card.
- To compare engines, use the same model file, draft file and window. To compare models, keep the engine if you can.
- Use the engine's recommended settings, and write down every change. If a setting favors one kind of text, report the default too.
- State the precision of the stored context (`kv` in `setup.json`). Less precision saves memory and can hurt recall.
- Publish the raw data, including failures. Don't rerun a task because it failed.
- Never publish private repositories, real credentials, personal emails, or local paths in results. Run `python privacy.py` and `python report.py --check` before committing (see [SECURITY.md](SECURITY.md)).

## Known limits, open to improvement

- The longest agent task uses about 115K tokens. No task yet makes the agent work beyond 400K.
- Three repetitions show large differences, not small ones, and `T=0` runs can repeat identically.
- The filler text in `context.py` is regular, so the recall test is easier than a real project.
- The tasks are public, so future models may have seen them.
- The thresholds (700 MiB, 4 of 5 tool calls, 16 of 20 facts) are judgement calls.
