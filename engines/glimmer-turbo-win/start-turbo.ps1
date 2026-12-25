# Starts glimmer-turbo-win with its 512K preset, changing only the context window (-Context) and, if asked, the precision of the stored context (-Kv).
param([string]$Root = "C:\glimmer-turbo-win", [int]$Port = 18085, [int]$Context = 524288, [string]$Kv = "q8_0", [string]$Temp = "1.0", [switch]$NoVision)
$cmd = Get-Content "$PSScriptRoot\turbo-command.cmd" -Raw
$cmd = $cmd.Replace("C:\glimmer-turbo-win", $Root).Replace("-c 524288", "-c $Context").Replace("--port 18085", "--port $Port").Replace("--temp 1.0 ", "--temp $Temp ").Replace(" q8_0", " $Kv")
if ($NoVision) { $cmd = $cmd -replace '--mmproj "[^"]*" --image-max-tokens 4096 ', '' -replace ' --mmproj-vram-swap', '' }
$cmd = $cmd -replace '> "[^"]*server.log"', "> `"$PSScriptRoot\turbo.log`""
Set-Content "$PSScriptRoot\turbo-run.cmd" $cmd -Encoding ascii
(Start-Process cmd.exe -ArgumentList "/c","`"$PSScriptRoot\turbo-run.cmd`"" -WindowStyle Hidden -PassThru).Id
