# Starts the Sneo engine alone (no app), on this PC only. Settings are Sneo's defaults except the context window, and the LAN "pool door" is closed. Check master.log for the window it really kept.
param([string]$Sneo = "C:\Sneo", [int]$Port = 18090, [int]$CopyReach = 8, [int]$Context = 524288, [int]$Bits = 16)
Set-Content "$Sneo\pool.json" ('{"context":' + $Context + ',"contextBits":' + $Bits + ',"acceptRequests":false,"apiListen":"local","vision":false,"copyReach":' + $CopyReach + '}') -Encoding ascii
$p = Start-Process "$Sneo\master.exe" -ArgumentList $Port,"-","-","modelos","modelos\Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf" -WorkingDirectory $Sneo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Sneo\master.log" -RedirectStandardError "$Sneo\master.err.log"
$p.Id
