# Tundra

- Source: https://github.com/alesha-pro/Tundra, v0.1.0, prebuilt ZIP for Windows (CUDA 12.8).
- License: MIT.
- Model, draft and image encoder: the same files as [glimmer-turbo-win](../glimmer-turbo-win/README.md).
- Start: `bin\tundra.cmd serve --config glimmer-512k.json`. [glimmer-512k.json](glimmer-512k.json) has the options we used, with example folders: change them to yours. The tokenizer folder holds the model's own tokenizer files.
- The window it really kept is in its first lines: look for `context 524288 tokens`. The 480K test sent 479,371 tokens and found 20 of 20 distinct facts.
- It always thinks before it answers. Asking for no thinking gives low thinking, so `context.py` ran with `max_tokens` raised by 1,024 on every answer except the 8-token ones used to measure prompts.
- Problems found: no engine errors. During the long read the desktop froze at times. The card is at full load for almost 12 minutes, which is the likely cause, but we didn't isolate it.
