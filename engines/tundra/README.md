# Tundra

**Not measured yet.** The start script was only checked against stand-in programs, not on a 3090. There are no results for this engine.

- Source: https://github.com/alesha-pro/Tundra, v0.1.0, prebuilt binaries for Windows (`tundra-0.1.0-windows-x86_64-cuda12.8.zip`, SHA-256 `3e3d2769404511d8430dce41ea0d6f4a3309bd015dcabc2a65f691fd986d35aa`).
- License: MIT.
- Model, draft and image encoder: `meta-models/Muse-Glimmer-1.5-30B-GGUF` on Hugging Face (Apache-2.0), the same files as [glimmer-turbo-win](../glimmer-turbo-win/README.md).
- Install: unzip it to `C:\tundra` and run `python -m pip install -r C:\tundra\requirements.txt`. The server is written in Python and needs 3.10 or newer.
- Start: `powershell -ExecutionPolicy Bypass -File start-tundra.ps1 -Root C:\tundra -Models C:\glimmer-turbo-win\models`. It opens a 524,288-token window with the context in 8 bits, like the glimmer-turbo-win runs. Add `-Plan` to see the command without loading the model.
- The script writes `run.json` and the tokenizer to `C:\tundra\3090-overkill`.
- The window it really kept is in `tundra.log`: look for `[glimmer] ready:`. It should say `ctx=524288`, `kv_global=q8_0(res=13/13,host_mib=0.0)` and `cpu_ffn=0/0`. A lower `res`, or anything above zero in the other two, means that part of the context or of the model went to system RAM, and the speed is not comparable.
- Startup errors of the server are in `tundra-server.log`.
- From WSL2, go through [forward.py](../forward.py): the server listens on 127.0.0.1 and refuses other Host headers.

## Before comparing it

- This is not the engine behind the speeds Tundra publishes for the 3090. Those come from `tundra-glimmer-sm86`, which is Linux only and stops at 262,144 tokens.
- Thinking can't be turned off. Tundra turns `reasoning_effort: none` into `low`. `context.py` asks for no thinking and gives the recall questions 20 tokens, so the model can spend them thinking and the recall score will look worse than it is. Its exact edits can be cut short for the same reason. The reading and writing speeds are still measured, but the writing speed includes the thinking.
- On Windows it reads images on the CPU. `-NoVision` leaves the image encoder out.
- Run `tools.py` and `context.py` first. In the 300 W run, glimmer-turbo-win wrote at 164 tok/s at 480K. If Tundra is far below that, the 22 agent runs are not worth the time.
