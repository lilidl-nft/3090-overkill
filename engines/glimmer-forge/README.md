# Glimmer Forge

- Source: https://github.com/ApatheticMioz/glimmer-forge, v0.2.3, prebuilt binary for Windows.
- License: MIT.
- Draft and image encoder: `meta-models/Muse-Glimmer-1.5-30B-GGUF` on Hugging Face (Apache-2.0), the same files as [glimmer-turbo-win](../glimmer-turbo-win/README.md).
- Weights: the INT4 Q4_K file from the same place, or `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` from `unsloth/Muse-Glimmer-1.5-30B-GGUF`.
- Start: `powershell -ExecutionPolicy Bypass -File start-forge.ps1 -Root C:\glimmer-forge -Models C:\models`. It is Profile 1 from the engine's README, with a 524,288-token window. Add `-Model NAME` to change the weights. The runs used the same options on another address, so that WSL2 could reach it.
- The window it really kept is in `forge.log`: look for `Allocated PagedKvPool: 4096 global pages (524288 tokens`.
- It stores the global context in 4 bits (`q4_1`) and the 2,048-token sliding window in 8 bits. The other engines here ran with 8 bits.
- Problems found: none. No engine errors in either run.
