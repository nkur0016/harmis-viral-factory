$ErrorActionPreference = "Continue"
$NodeDir = "C:\GAMES\project harmis\tools\node22"
$env:PATH = "$NodeDir;$env:PATH"
$env:N8N_USER_FOLDER = $env:USERPROFILE
$env:NODE_FUNCTION_ALLOW_BUILTIN = "fs,path"
$env:N8N_RESTRICT_FILE_ACCESS_TO = "C:\GAMES\project harmis\output;D:\stream-clip-factory\UPLOAD_READY;D:\viral-ai-factory\UPLOAD_READY;C:\Users\kurve\.gemini\antigravity\brain\0eb9c71c-1c87-40b7-99ea-eed722d37974\scratch"

$n8nBin = Join-Path $env:APPDATA "npm\node_modules\n8n\bin\n8n"
& (Join-Path $NodeDir "node.exe") $n8nBin @args
exit $LASTEXITCODE
