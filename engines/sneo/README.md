# Sneo

- Source: https://github.com/oscarsantanaarias/Sneo, commit `56e399c500d01580e55f75910934bb3632944625`.
- License: MIT.
- Model and draft: the same files as [glimmer-turbo-win](../glimmer-turbo-win/README.md).
- Built from source. MSVC 14.50 rejects its longest strings, so `split_literals.py SNEO_FOLDER BUILD_FOLDER` makes a copy that stores the same bytes as arrays.
- Start: `powershell -ExecutionPolicy Bypass -File start-sneo.ps1 -Sneo C:\Sneo`. The script closes the port that Sneo opens to the local network by default.
- The window it really kept is in `master.log`: look for `little video memory free`.
- It answers only on 127.0.0.1. Use `engines/forward.py` to reach it from WSL2.
- Use `-Bits 8` for the full 524,288 tokens. With the default 16 bits it kept 503,808 and left 599 MiB free.
