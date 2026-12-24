# Contributing

## Add a result

1. Run the three tests in the README without changing the scripts.
2. Create `results/ENGINE-WINDOW-OS/` with `setup.json` (from `results/_template`), `tools.jsonl`, `context.jsonl` and `agent.jsonl`. Partial results are fine and show as pending.
3. If the engine is new, add `engines/NAME/` with the exact start command and what you had to do to build it.
4. Run `python report.py` and commit the updated README.
5. Look for your user name, paths, IPs and keys in the files before you push.

Results that make a favorite engine look bad are as welcome as the others.

## Improve the method

Open an issue with the "Change the method" form. Say what the current rule gets wrong and, if you can, show a setup it judges badly. Good places to start are the limits at the end of `METHOD.md`.

A different target, such as another card, a 256K window or another harness, fits better in a fork. Change the opinions in the README and the constants at the top of `report.py`.
