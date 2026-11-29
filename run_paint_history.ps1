param(
  [string]$Mode = "all",
  [ValidateSet("en", "hi")][string]$Lang = "en",
  [switch]$Preview,
  [switch]$NoUpload,
  [string]$Topic = ""
)
Set-Location "C:\GAMES\project harmis"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:HARMIS_HEADLESS = "1"
$log = "C:\GAMES\project harmis\logs"
New-Item -ItemType Directory -Force $log | Out-Null
$logFile = "$log\paint_history_$(Get-Date -Format yyyy-MM-dd).log"

$pyArgs = @("-m", "harmis.paint_history", $Mode, "--lang", $Lang)
if ($Preview)  { $pyArgs += "--preview" }
if ($NoUpload) { $pyArgs += "--no-upload" }
if ($Topic)    { $pyArgs += @("--topic", $Topic) }

"=== $(Get-Date -Format o) START: python $($pyArgs -join ' ') ===" | Out-File -Append -Encoding utf8 $logFile
python -m harmis.token_guard *>> $logFile
python @pyArgs *>> $logFile
"=== $(Get-Date -Format o) END (exit=$LASTEXITCODE) ===" | Out-File -Append -Encoding utf8 $logFile
