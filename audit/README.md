# Stateless Diff Auditor A/B (`bare` vs `full`)

An optional, reproducible A/B test comparing two ways of feeding a single-shot stateless code auditor on a local GPU:

- **`bare`**: raw `git diff` + test output only.
- **`full`**: raw `git diff` + test output + full touched file(s) + caller file(s) in one stateless turn.

## Why this test exists

With fast local prefill (1,500+ tok/s on an RTX 3090), including the touched files and their callers adds only a few hundred milliseconds per review, while targeting two classic failure modes of bare-diff reviewers:

1. **False positives** caused by missing invariants or caller-side guards outside the diff hunk.
2. **Missed cross-file regressions** when a diff updates a function and its local unit tests cleanly, but breaks a caller in another module.

## Why the fixtures are synthetic

Real project diffs often contain private code, internal architecture, or sensitive paths. All cases in `cases.json` use a minimal fictional codebase so anyone can run, inspect, and publish comparable A/B numbers without exposing a private repository.

## Run it

```bash
# Offline check of fixtures and strict JSON verdict parser (no GPU needed)
python audit/run_ab.py --self-test

# Run bare vs full A/B against any OpenAI-compatible server
python audit/run_ab.py http://127.0.0.1:PORT/v1 MODEL my-setup
```

Results are saved to `results/<label>/audit_ab.jsonl` (sanitized, without server URLs or local paths).

## Fail-closed verdict rules

- Responses must finish with `finish_reason == "stop"` (truncated outputs fail).
- Only `message.content` is parsed; `reasoning_content` is never treated as a verdict.
- The JSON object must declare `"verdict"` in `{"APPROVE", "REQUEST_CHANGES", "INCONCLUSIVE"}` and `"findings"` as a list of `{"file": ..., "reason": ...}` objects.
