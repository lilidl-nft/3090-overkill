# AmpereXceed-Dense

- Source: https://github.com/wjsghk7664/AmpereXceed-Dense, v0.8.2, commit 1edf2c3.
- Model and draft: `karwin7664/Muse-Glimmer-1.5-30B-FITQ-4.5bpw` on Hugging Face, revision 2dc93ba (FITQ 1.0). `SHA256SUMS.txt` checked.
- License: MIT. The model is Apache-2.0.
- Built from source with Visual Studio 2026 (MSVC 14.50), CUDA 13.5.79, CMake and Ninja: `cmake -S . -B build-cuda -G Ninja -DCMAKE_BUILD_TYPE=Release -DAXD_CUDA_ARCH="86-real"`, then `cmake --build build-cuda --parallel 4`. The CMake file passes `--threads=0` to nvcc, so limit the processor affinity if something else is running.
- Start command for a 524,288-token window: `axd serve --model model.fitq --drafter muse_glimmer_1_5_30b_dflash2_vtq_t4.gguf --host 127.0.0.1 --port 18087 --ctx 524288 --max-slots 1 --kv-mode int8 --no-relax --device 0`
- Where the log shows the window it really kept: `INT8 KV Cache (ctx=524288)` in the start-up plan, and `n_ctx` in `/slots`.
- Problems found:
  - In the growing conversation at 480K, all 16 writing requests got the same one-line refusal. New conversations of the same size were answered. The cause was not isolated.
  - After a long answer, a new conversation with the same 480K notes was read again from zero (about 8 minutes).
  - Little free video memory: 753 MiB at worst in the agent tasks, 688 MiB in the extra diagnosis.
