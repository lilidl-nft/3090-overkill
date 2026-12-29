# 3090-overkill

*512K context on a 2020 GPU. Overkill? That's the point.*

An opinionated way to choose the best **engine + model** for real agent work on one RTX 3090.

Most speed posts use a small window, an empty context, prose perplexity (`PPL`), and a short prompt. That makes the number big, and it says little about a coding agent that reads files, calls tools, and keeps going for an hour. This repo measures that instead.

**The pick so far:** with Muse Glimmer 1.5 30B, it is [glimmer-turbo-win](https://github.com/ApatheticMioz/glimmer-turbo-win) v0.6.0. At 300 W it passed 21 of 22 agent tasks (95%), and it took 28% less time than [Sneo](https://github.com/oscarsantanaarias/Sneo) (commit 56e399c) and 41% less than [Glimmer Forge](https://github.com/ApatheticMioz/glimmer-forge) v0.2.3. The latest tests, [glimmer-turbo-win v0.8.1](FINDINGS.md#v081-against-v060), [Tundra v0.1.0](FINDINGS.md#tundra-the-same-model-on-another-engine) and [Qwen 3.8 Flash Next on Magnitude 0.3.55](FINDINGS.md#magnitude-another-model), didn't change it. [FINDINGS.md](FINDINGS.md) has the whole story, with its doubts, and [every version we ran](FINDINGS.md#versions-we-ran).

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/agent-tasks-dark.svg"><img src="charts/agent-tasks-light.svg" alt="At 300 W, glimmer-turbo-win passed 21 of 22 runs (95%) in 7.5 minutes per task set, Sneo 17 of 22 (77%) in 10.4, Forge 18 of 22 (82%) in 12.7, and Forge with UD-Q4_K_XL 17 of 22 (77%) in 11.0."></picture>

## The opinions

1. **The PC is for gaming and AI, so the baseline is Windows.** The card also draws the desktop. Linux should do better, and results from Linux are very welcome.
2. **The biggest window that is comfortable wins.** More window means less compaction, and compaction is where agents lose the thread. The target is **512K**. 1M fits too, with about 1,200 MiB of video memory free and few programs open, but it reads 38% slower with the same 480K tokens loaded, so 512K stays the recommended window. [The numbers](FINDINGS.md#a-window-of-1m).
3. **The card is capped at 300 W.** We tested four power limits, and 300 W is the author's sweet spot: 94% of the speed of 420 W, with a much cooler card. [The numbers](METHOD.md#why-300-w).
4. **Hidden repo tests and declared KV precision beat prose PPL.** Every setup states its exact KV precision (`q8_0` preferred when VRAM allows) and is judged on hidden tests and full-context recall.
5. **An engine that can't call tools doesn't qualify**, however fast it is.
6. **Speed counts with the context full**, not only reserved.
7. **Finished tasks come first.** Setups are ranked by agent tasks passed. Up to 3 of 22 apart is a tie, and the faster one goes first. Tokens per second explain the result, they don't decide it.
8. **The harness is fixed**, [omp](https://github.com/can1357/oh-my-pi), so that only the engine and the model change.
9. **Synthetic repros only — keep private projects private.** Every test and A/B script runs on minimal fictional fixtures, backed by an automated privacy check (`privacy.py`).

[METHOD.md](METHOD.md) turns these into exact rules. The current ones were settled after seeing the first results, and they favor the author's own setup: [what changed, and why](METHOD.md#what-changed-in-02-and-when).

## Results

<!-- results -->
**At 300 W, the limit in the method:**

| Setup | OS | Window | Least free VRAM | Agent tasks passed | Time per task set | Reading, context full | Writing, context full | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| [glimmer-turbo-win v0.6.0](results/glimmer-turbo-win-512k-win11-300w)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2) | 512K | 1653 MiB | 21 of 22 (95%) | 7.5 min | 957 tok/s at 480K | 164 tok/s at 480K | qualifies |
| [Glimmer Forge v0.2.3](results/glimmer-forge-512k-win11)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2) | 512K | 1498 MiB | 18 of 22 (82%) | 12.7 min | 1,523 tok/s at 480K | 100 tok/s at 480K | qualifies |
| [glimmer-turbo-win v0.8.1](results/glimmer-turbo-win-v0.8.1-512k-win11-300w)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2) | 512K | 1074 MiB | 16 of 22 (73%) | 7.4 min | 949 tok/s at 480K | 160 tok/s at 480K | qualifies |
| [Sneo (commit 56e399c)](results/sneo-512k-win11-300w)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2) | 512K | 2941 MiB | 17 of 22 (77%) | 10.4 min | 563 tok/s at 480K | 92 tok/s at 480K | qualifies |
| [Glimmer Forge v0.2.3, Unsloth weights](results/glimmer-forge-ud-q4kxl-512k-win11)<br>Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf | Windows 11 (harness in WSL2) | 512K | 1813 MiB | 17 of 22 (77%) | 11.0 min | 1,523 tok/s at 480K | 106 tok/s at 480K | qualifies |
| [Magnitude 0.3.55, another model](results/magnitude-qwen38-flash-next-256k-win11-300w)<br>Qwen3.8-Flash-Next-GSQ-RCO-Q2_0 (2 files) | Windows 11 (harness in WSL2) | 256K | 1100 MiB | 13 of 22 (59%) | 66.4 min | 781 tok/s at 240K | 49 tok/s at 240K | out: window, full context |
| [Tundra v0.1.0](results/tundra-512k-win11-300w)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2) | 512K | 1872 MiB | pending | pending | 684 tok/s at 480K | 82 tok/s at 480K | pending: agent run |

**At another power limit.** Don't compare these times with the table above:

| Setup | OS, power limit | Window | Least free VRAM | Agent tasks passed | Time per task set | Reading, context full | Writing, context full | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| [glimmer-turbo-win v0.6.0](results/glimmer-turbo-win-512k-win11)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2), 420 W | 512K | 898 MiB | 18 of 22 (82%) | 7.3 min | 1,025 tok/s at 480K | 173 tok/s at 480K | qualifies |
| [Sneo (commit 56e399c)](results/sneo-512k-win11)<br>Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf | Windows 11 (harness in WSL2), 420 W | 512K | 1689 MiB | 19 of 22 (86%) | 9.8 min | 598 tok/s at 480K | 92 tok/s at 480K | qualifies |
| [AmpereXceed-Dense v0.8.2 (commit 1edf2c3)](results/ampere-xceed-dense-fitq-512k-win11)<br>Muse-Glimmer-1.5-30B-FITQ-4.5bpw/model.fitq | Windows 11 (harness in WSL2), 420 W | 512K | 753 MiB | 21 of 22 (95%) | 12.1 min | 1,016 tok/s at 480K | failed at 480K | out: writing at 480K |
<!-- /results -->

At 300 W, glimmer-turbo-win and Forge are 3 tasks apart. That is a tie in this method, so time decides. The other three that qualify, Sneo, Forge with the Unsloth weights and glimmer-turbo-win v0.8.1, are within one task of each other, so read their order as a tie too. [Why the newer version is behind](FINDINGS.md#v081-against-v060). Magnitude ran another model that stops at 256K, so it can't qualify. Tundra was slower in every speed test, and we didn't run its agent tasks. In the first round, FITQ on AmpereXceed-Dense passed the most tasks and is out because it couldn't write with 480K tokens loaded.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/writing-speed-dark.svg"><img src="charts/writing-speed-light.svg" alt="Writing speed at 100K, 240K and 480K tokens, at 300 W: glimmer-turbo-win 232, 217 and 164 tokens per second; Sneo 186, 138 and 92; Forge 203, 156 and 100."></picture>

The first round was measured at 420 W, before the 300 W cap became a rule. glimmer-turbo-win and Sneo were then measured again at 300 W. FITQ wasn't.

"Time per task set" is the average time to do each of the six tasks once. "Pending" means that part has not been run yet.

## Run it on your setup

You need an RTX 3090, Python 3.14, and an engine with an OpenAI-compatible server. The first tests run on Windows or Linux. The agent tasks need Linux or WSL2.

```bash
# 1. Start your engine with a 524288-token window, then:
python tools.py   http://127.0.0.1:PORT/v1 MODEL my-setup     # does it call tools correctly?
python context.py http://127.0.0.1:PORT/v1 MODEL my-setup     # speed and recall at 100K, 240K and 480K

# 2. Agent tasks, from Linux or WSL2, with the engine added to omp (see agent/README.md)
bash agent/setup.sh
python3 agent/run.py --label my-setup --model PROVIDER/MODEL --thinking high --out results/my-setup/agent.jsonl

# 3. Optional: stateless diff-auditor A/B (bare diff vs touched files + callers, synthetic repo)
python audit/run_ab.py http://127.0.0.1:PORT/v1 MODEL my-setup

# 4. Copy results/_template/setup.json to results/my-setup/, fill it in, check privacy & build the table
python report.py --check
python report.py
```

Then open a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) has the short checklist, [SECURITY.md](SECURITY.md) covers data safety, and GitHub Actions automatically verifies schemas and privacy on every PR.

## What is here

| Path | What it is |
|---|---|
| `FINDINGS.md` | What was tested, how, and what came out |
| `METHOD.md` | The rules, and what is still open |
| `SECURITY.md`, `privacy.py` | Data-safety policy and automated PII / path / IP / secret scanner |
| `tools.py` | Tool-calling test |
| `context.py`, `prompts.json` | Full-context test (growing conversation + branch) |
| `agent/` | Six coding tasks with hidden tests, and the runner |
| `audit/` | Optional stateless diff-auditor A/B (`bare` vs `full`) on minimal synthetic fixtures |
| `engines/` | How each engine was started, one folder each |
| `results/` | One folder per setup, with raw data |
| `report.py` | Applies the rules, runs `privacy.py`, and writes the table above |
| `charts.py`, `charts/` | Draws the charts from the raw data |
| `tests/` | Offline integrity tests for privacy checks, grading rules, and audit parser |

## License

MIT, see [LICENSE](LICENSE). The engines and models have their own licenses. `e_longctx` is built on your PC from the asyncio source of your Python 3.14, which is under the Python license and isn't stored here.
