# Data Safety and Security

This repository is designed to publish **reproducible local AI benchmarks without exposing private code, personal infrastructure, or credentials**.

## 1. Never expose private projects for a reproduction

- If you test an engine or workflow on a private repository (for example, a stateless diff auditor or a custom agent task), **do not submit private diffs, file snippets, stack traces, or raw session transcripts**.
- Publish either results from the built-in synthetic fixtures in `audit/` and `agent/tasks/`, or a minimal dummy example that reproduces the behavior with fictional code and `@example.com` placeholders.

## 2. Automated privacy checks before pushing

Run both checks before committing or opening a pull request:

```bash
python privacy.py
python report.py --check
```

`privacy.py` scans every file that git tracks or would add, and any paths you pass, except itself and `tests/`, for:
- Local user home paths (`C:\Users\<name>`, `/home/<name>`, `/Users/<name>`)
- Private LAN / WSL / Tailscale IPv4 addresses (`192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`, `100.64–127.x.x`)
- Non-noreply / non-example email addresses
- Common API keys, GitHub/Hugging Face tokens, bearer headers, and private key blocks

The benchmark runners (`agent/run.py`, `audit/run_ab.py`) also sanitize captured error messages before writing JSONL output and never record server URLs or API keys.

## 3. Git identity hygiene

Use your GitHub `noreply` email in this repo so commits do not publish your personal email:

```bash
git config user.email "<id>+<username>@users.noreply.github.com"
```

## 4. Network isolation for local engines

- Bind inference servers to `127.0.0.1` (or the WSL2 host gateway only). Never bind unauthenticated local engines to `0.0.0.0`.
- `engines/sneo/start-sneo.ps1` explicitly disables Sneo's default LAN pool listener (`"acceptRequests": false, "apiListen": "local"`).
- `engines/forward.py` refuses `0.0.0.0` and `::`.
- Inspect third-party engine source code, build scripts, and binaries before running them on your workstation.
