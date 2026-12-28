# Magnitude

- Source: https://github.com/magnitudedev/magnitude, CLI 0.3.55 for Windows.
- License: Apache-2.0.
- Model: `Qwen3.8-Flash-Next-GSQ-RCO-Q2_0`, two files, from `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF` on Hugging Face, commit `ed59f92`. Weights in 2 bits. The model and its draft take 66.4 GB on disk, so part of the experts stay in system RAM.
- Draft: `MTP/mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf` from `unsloth/Qwen3.8-Flash-Next-GGUF`, commit `084c631`.
- Window: 262,144 tokens, the most this model supports. It can't do the 512K of this method.
- Start, with the model already downloaded:

```
magnitude-launcher.exe serve
magnitude models context qwen3.8-flash-next:gguf:q2 262144
magnitude models load qwen3.8-flash-next:gguf:q2
```

- The API is at `http://127.0.0.1:10100/inference/v1`. Use `engines/forward.py` to reach it from WSL2.
- The window it really kept is in `magnitude models show qwen3.8-flash-next:gguf:q2`, and in `context_length` of the API's model list. Loading took 5.3 minutes.
- omp ran with thinking `high`, which this model turns into `xhigh`, its highest. We didn't try less.
- The server refuses `reasoning_effort` and `chat_template_kwargs` in the same request, so `context.py` ran without the second one.
- Problems found: on Windows, `serve` only started through `magnitude-launcher.exe`.
