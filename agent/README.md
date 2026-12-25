# Agent tasks

1. Install omp on Linux or WSL2. If it isn't in your `PATH`, set `OMP=/path/to/omp`.
2. Run `bash setup.sh` once. It builds the long task and checks the grader.
3. Make a separate omp folder, so your own settings stay as they are: `mkdir ~/overkill-omp && cp omp-config.yml ~/overkill-omp/config.yml`, then `export PI_CODING_AGENT_DIR=~/overkill-omp`.
4. Describe your engine in `~/overkill-omp/models.yml`:

```yaml
providers:
  my-engine:
    baseUrl: http://ENGINE_IP:PORT/v1
    api: openai-completions
    auth: none
    compat:
      supportsDeveloperRole: false
      supportsReasoningEffort: true
      thinkingFormat: openai
    models:
      - id: MODEL
        name: My setup
        reasoning: true
        input: [text]
        contextWindow: 524288
        maxTokens: 32768
        thinking: {mode: effort, efforts: [low, medium, high, xhigh], defaultLevel: high}
        cost: {input: 0, output: 0, cacheRead: 0, cacheWrite: 0}
```

From WSL2, an engine on Windows is reached at the address that `ip route | awk '/default/ {print $3}'` prints. If the engine only answers on 127.0.0.1, run `python engines/forward.py THAT_IP:18092 ENGINE_PORT` on Windows and use port 18092.

`overlay.yml` sets temperature 0. `overlay-meta-t1.yml` sets 1, for an extra run with `--config`.

## Trying another harness

The ranking uses omp. To see how much the harness matters, `run.py --harness pi` runs the same tasks with [Pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent). Add the engine to Pi's `models.json`, and set `PI` if the command isn't `pi`. Pi has no temperature option, so set it on the server (`start-turbo.ps1 -Temp 0`). Keep these files in `extra/`.
