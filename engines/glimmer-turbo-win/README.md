# glimmer-turbo-win

- Source: https://github.com/ApatheticMioz/glimmer-turbo-win, v0.6.0 and v0.8.1, prebuilt binaries.
- License: MIT, with its upstream licenses.
- Model and draft: `meta-models/Muse-Glimmer-1.5-30B-GGUF` on Hugging Face (Apache-2.0).
- Start: `powershell -ExecutionPolicy Bypass -File start-turbo.ps1 -Root C:\glimmer-turbo-win`. `turbo-command.cmd` is the engine's own 512K preset, with every variable visible.
- v0.8.1 ran with the options and variables of `turbo-command.cmd`, its own binaries, and the `config/glimmer-compat.jinja` of that version.
- The 1M window is the engine's own preset. Against `turbo-command.cmd` it changes this: `-c 1048576 -np 8 -kvu`, `-ctk q4_1 -ctv q4_1` (the sliding window stays in `q8_0`), `--spec-draft-n-parallel 8`, `SPEC_TREE_N=16`, and `--prefill-batch-size` 512 in v0.6.0 or 1024 in v0.8.1.
- `context.py` needs a longer timeout to read 960K tokens: we changed `timeout=1800` to 7200, and ran it with `--sizes 960000`.
