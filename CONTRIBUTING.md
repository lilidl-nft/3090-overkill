# Contributing

## Add a result

1. Run the tests in the README without changing the scripts.
2. Create `results/ENGINE-WINDOW-OS/` with `setup.json` (from `results/_template`), `tools.jsonl`, `context.jsonl`, and `agent.jsonl` (plus optional `audit_ab.jsonl`). Partial results are fine and show as pending.
3. If the engine is new, add `engines/NAME/` with the exact start command and what you had to do to build it. Keep local servers bound to `127.0.0.1` (never `0.0.0.0`).
4. Run `python report.py --check` (which validates schemas, method rules, and runs `privacy.py`), then `python report.py` and commit the updated README. `python charts.py` redraws the charts of the setups named at its top; add yours there only if it helps the comparison.
5. Never submit private project code, real diffs, raw session transcripts, personal emails, local user paths, LAN/Tailscale IPs, or keys. Use your GitHub `noreply` email for commits and minimal synthetic fixtures for any reproduction (see [SECURITY.md](SECURITY.md)).

Results that make a favorite engine look bad are as welcome as the others.

## Improve the method

Open an issue with the "Change the method" form. Say what the current rule gets wrong and, if you can, show a setup it judges badly. Good places to start are the limits at the end of `METHOD.md`.

A different target, such as another card, a 256K window or another harness, fits better in a fork. Change the opinions in the README, the constants at the top of `report.py`, and the sizes in `context.py`.
