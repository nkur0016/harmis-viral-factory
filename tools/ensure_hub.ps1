if (-not (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)) {
    New-Item -ItemType Directory -Force "C:\GAMES\project harmis\logs" | Out-Null
    Start-Process -FilePath "C:\Users\kurve\AppData\Local\Programs\Python\Python312\python.exe" -WindowStyle Hidden -ArgumentList '-u','"C:\GAMES\project harmis\tools\master_youtube_hub.py"' -WorkingDirectory "C:\GAMES\project harmis" -RedirectStandardOutput "C:\GAMES\project harmis\logs\hub.log" -RedirectStandardError "C:\GAMES\project harmis\logs\hub_err.log"
}
