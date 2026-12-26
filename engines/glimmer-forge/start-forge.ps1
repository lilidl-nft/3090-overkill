# Starts Glimmer Forge with Profile 1 from its README. Only the window (-Context) and the address change.
param([string]$Root = "C:\glimmer-forge", [string]$Models = "C:\models", [string]$Model = "Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf", [int]$Port = 18085, [int]$Context = 524288)
$list = "--model `"$Models\$Model`" --draft `"$Models\dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`" --mmproj `"$Models\mmproj-Muse-Glimmer-1.5-30B-INT4.gguf`" " +
  "--max-ctx $Context --max-slots 8 --max-batch 1024 serve --host 127.0.0.1 --port $Port --draft-slots 8 --mixed-batch 192 --alias muse-glimmer-1.5-30b"
(Start-Process cmd.exe -ArgumentList "/c","`"`"$Root\glimmer-forge.exe`" $list > `"$PSScriptRoot\forge.log`" 2>&1`"" -WindowStyle Hidden -PassThru).Id
