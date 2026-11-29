Set-Location "C:\GAMES\project harmis"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:HARMIS_HEADLESS = "1"
$log = "C:\GAMES\project harmis\logs"; New-Item -ItemType Directory -Force $log | Out-Null
$mode = if ($args.Count -gt 0) { $args[0] } else { "all" }
python -m harmis.daily $mode *>> "$log\daily_$(Get-Date -Format yyyy-MM-dd).log"
