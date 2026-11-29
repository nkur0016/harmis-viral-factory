# Persistent Idempotent Launcher for Harmis Autonomous OS Services (Port 8765 + Port 5678)
$ErrorActionPreference = "Continue"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:HARMIS_HEADLESS = "1"

$logDir = "C:\GAMES\project harmis\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$procs = @()
# 1. Start Master Dual-Stack Hub + Auto-Watcher on port 8765 if not already listening
$hubUp = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
if (-not $hubUp) {
    $procs += Start-Process -FilePath "python.exe" `
        -ArgumentList '-u "C:\GAMES\project harmis\tools\master_youtube_hub.py"' `
        -WorkingDirectory "C:\GAMES\project harmis" `
        -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput "$logDir\master_hub_stdout.log" `
        -RedirectStandardError "$logDir\master_hub_stderr.log"
}

# 2. Start Local Self-Hosted n8n on port 5678 if not already listening
$n8nUp = Get-NetTCPConnection -LocalPort 5678 -State Listen -ErrorAction SilentlyContinue
if (-not $n8nUp) {
    $procs += Start-Process -FilePath "powershell.exe" `
        -ArgumentList '-ExecutionPolicy Bypass -File "C:\GAMES\project harmis\tools\n8n22.ps1" start' `
        -WorkingDirectory "C:\GAMES\project harmis" `
        -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput "$logDir\n8n_stdout.log" `
        -RedirectStandardError "$logDir\n8n_stderr.log"
}

# 3. Refresh Master Video Index in D:\Harmis-Autonomous-OS
python.exe "C:\GAMES\project harmis\tools\sync_master_vault.py" *>> "$logDir\vault_sync.log"

# Keep Scheduled Task session alive so Windows Task Scheduler doesn't reap child daemons
if ($procs.Count -gt 0) {
    Wait-Process -Id ($procs | ForEach-Object { $_.Id }) -ErrorAction SilentlyContinue
}
