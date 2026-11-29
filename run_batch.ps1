$ErrorActionPreference = "Continue"
Set-Location "C:\GAMES\project harmis"
$slugs = @(
  "2026-11-21_digital-arrest-scam",
  "2026-11-21_google-ai-plus-students",
  "2026-11-21_android-theft-protection",
  "2026-11-21_yuva-ai-certificate",
  "2026-11-21_oracle-free-tier-halved"
)
foreach ($s in $slugs) {
  Write-Host "=== $s ==="
  python -m harmis.story "output/$s/script.json" 2>&1 | Select-String -Pattern 'v3\]|DONE|rror'
}
Write-Host "BATCH COMPLETE"
