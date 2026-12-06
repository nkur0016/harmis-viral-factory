$ErrorActionPreference = "Continue"
$HarmisRoot = "C:\GAMES\project harmis"
$VaultRoot  = "D:\Harmis-Autonomous-OS"
$LogDir     = "$VaultRoot\Drive_Vault\logs"
$PyExe      = "C:\Users\kurve\AppData\Local\Programs\Python\Python312\python.exe"
$CfExe      = "$VaultRoot\bin\cloudflared.exe"
$TunLog     = "$LogDir\tunnel_8765.log"
$TunOut     = "$LogDir\tunnel_8765_out.log"

New-Item -ItemType Directory -Force -Path "$HarmisRoot\logs", $LogDir | Out-Null

# 1. Ensure Master Hub (:8765) is running AND responding cleanly over HTTP (<4s)
$hubHealthy = $false
try {
    $null = curl.exe -fsS --max-time 4 "http://127.0.0.1:8765/status" 2>$null
    if ($LASTEXITCODE -eq 0) { $hubHealthy = $true }
} catch {}

if (-not $hubHealthy) {
    Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandLine -match "master_youtube_hub\.py"
    } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Milliseconds 700
    Start-Process -FilePath $PyExe -WindowStyle Hidden -ArgumentList @("-u", "tools\master_youtube_hub.py") -WorkingDirectory $HarmisRoot -RedirectStandardOutput "$HarmisRoot\logs\hub.log" -RedirectStandardError "$HarmisRoot\logs\hub_err.log"
    Start-Sleep -Seconds 3
}

# 2. Download cloudflared if missing
if (-not (Test-Path $CfExe) -or (Get-Item $CfExe).Length -lt 10000000) {
    curl.exe -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -o $CfExe
}

# 3. Ensure dedicated self-healing cloudflared tunnel for 127.0.0.1:8765
$cf8765 = Get-CimInstance Win32_Process -Filter "Name = 'cloudflared.exe'" -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -match "127\.0\.0\.1:8765"
}

$needRestart = (-not $cf8765) -or (-not (Test-Path $TunLog)) -or ((Get-Item $TunLog -ErrorAction SilentlyContinue).Length -lt 50)
if ($cf8765 -and (Test-Path $TunLog)) {
    $tail = (Get-Content -Path $TunLog -Tail 20 -ErrorAction SilentlyContinue) -join "`n"
    if ($tail -match "Unauthorized: Tunnel not found|failed to request quick Tunnel|failed to sufficiently increase receive buffer.*fatal") {
        $needRestart = $true
    }
}

if ($needRestart -and (Test-Path $CfExe)) {
    foreach ($proc in $cf8765) {
        Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Milliseconds 600
    Remove-Item -Path $TunLog, $TunOut -Force -ErrorAction SilentlyContinue
    Start-Process -FilePath $CfExe -ArgumentList "tunnel --protocol http2 --url http://127.0.0.1:8765 --no-autoupdate" -WorkingDirectory $VaultRoot -WindowStyle Hidden -RedirectStandardOutput $TunOut -RedirectStandardError $TunLog

    # Wait up to 15 seconds for real 4-word trycloudflare.com URL to appear
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 500
        if (Test-Path $TunLog) {
            $txt = Get-Content -Path $TunLog -Raw -ErrorAction SilentlyContinue
            if ($txt -match "https://[a-z0-9]+-[a-z0-9]+-[a-z0-9-]+\.trycloudflare\.com") {
                break
            }
        }
    }
}

# 4. Push fresh 17-channel snapshot + live :8765 tunnel URL to 24/7 Cloudflare Hub KV
if (Test-Path $PyExe) {
    & $PyExe "$HarmisRoot\tools\sync_hub_to_cloud.py" *>> "$LogDir\hub_cloud_sync.log"
}
