# Starts Tundra's own engine for Muse Glimmer (tundra-glimmer.exe) with the model files, window and context precision of the glimmer-turbo-win runs.
# -Plan prints the command Tundra would run and stops there. -NoVision leaves the image encoder out.
param([string]$Root = "C:\tundra", [string]$Models = "C:\glimmer-turbo-win\models", [string]$Model = "Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf",
      [int]$Port = 18085, [int]$Context = 524288, [string]$Kv = "q8_0", [switch]$NoVision, [switch]$Plan)
$ErrorActionPreference = "Stop"
$exe = "$Root\tundra-glimmer.exe"; $cli = "$Root\bin\tundra.cmd"; $work = "$Root\3090-overkill"
$weights = "$Models\$Model"; $draft = "$Models\dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf"; $mmproj = "$Models\mmproj-Muse-Glimmer-1.5-30B-INT4.gguf"
$need = @($exe, $cli, $weights, $draft); if (-not $NoVision) { $need += $mmproj }
foreach ($f in $need) { if (-not (Test-Path -LiteralPath $f)) { throw "missing: $f" } }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw "python is not on PATH (Tundra's server needs 3.10 or newer)" }

# The server reads the tokenizer from a folder, and the engine writes that folder from the model file.
New-Item -ItemType Directory -Force $work | Out-Null
if (-not (Test-Path -LiteralPath "$work\tokenizer\vocab.json")) {
    & $exe --export-tokenizer $weights "$work\tokenizer" | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "the tokenizer export failed (exit code $LASTEXITCODE)" }
}

$list = @("--model", $weights, "--draft", $draft, "--ctx", "$Context", "--kv", $Kv, "--kv-swa", "q8_0")
$run = [ordered]@{ exe = $exe; cwd = $Root; backend = "cuda"; arch = "muse-glimmer"; model_name = "muse-glimmer-1.5-30b"; tokenizer = "$work\tokenizer"; log = "$PSScriptRoot\tundra.log" }
if (-not $NoVision) {
    $list += @("--mmproj", $mmproj, "--vision-mode", "cpu")   # on Windows, Tundra documents images on the CPU only
    $run.glimmer_mmproj = $mmproj; $run.glimmer_vision_device = "cpu"
}
$run.args = $list
[IO.File]::WriteAllText("$work\run.json", ($run | ConvertTo-Json -Depth 4))   # UTF-8 without a BOM, also in Windows PowerShell 5.1

$env:PYTHONUTF8 = "1"             # the server's output goes to a file
$env:STRATA_NO_HANDOVER = "1"     # stay on this version even if a newer Tundra is installed
$serve = @("serve", "--config", "$work\run.json", "--host", "127.0.0.1", "--port", "$Port")
if ($Plan) { & $cli @serve --plan; exit $LASTEXITCODE }
if (Test-Path -LiteralPath "$PSScriptRoot\tundra.log") { Remove-Item -LiteralPath "$PSScriptRoot\tundra.log" }   # Tundra appends to it
$line = "serve --config `"$work\run.json`" --host 127.0.0.1 --port $Port"
(Start-Process cmd.exe -ArgumentList "/c","`"`"$cli`" $line > `"$PSScriptRoot\tundra-server.log`" 2>&1`"" -WindowStyle Hidden -PassThru).Id
