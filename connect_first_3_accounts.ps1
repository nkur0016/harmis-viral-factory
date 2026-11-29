param(
    [switch]$Instagram,
    [switch]$PublishNow,
    [switch]$SyncGitHub,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
Set-Location "C:\GAMES\project harmis"

$targets = "in1,us5,us1"

if ($Instagram) {
    Write-Host "`n=== Linking Instagram Creator Accounts for First 3 Flagship Channels (in1, us5, us1) ===" -ForegroundColor Cyan
    & python -u -m harmis.network auth-ig $targets
} else {
    Write-Host "`n=== Step 1: Connecting First 3 Flagship Accounts via Official Google OAuth ===" -ForegroundColor Cyan
    Write-Host "  1) in1 -> NeuralVortex AI (India Hinglish — 5 Shorts/Trial Reels + PDF Auto-DM)" -ForegroundColor Green
    Write-Host "  2) us5 -> AI Systems Lab  (US Tier-1 High RPM — 1 Long-Form + 4 Shorts + PDF)" -ForegroundColor Yellow
    Write-Host "  3) us1 -> Ancient Human Lab (US Tier-1 Watch-Time — 1 Long-Form + 4 Shorts)" -ForegroundColor Magenta
    Write-Host "`nChrome will open once per channel. Pick the exact Google Account / Brand Channel & click Allow.`n"
    $argsList = @("-u", "-m", "harmis.network", "auth", $targets)
    if ($Force) { $argsList += "--force" }
    & python @argsList
}

if ($PublishNow) {
    Write-Host "`n=== Step 2: Uploading & Scheduling All 15 Ready QA-Verified Videos Across Staggered Peak Slots ===" -ForegroundColor Green
    & python -u -m harmis.network publish-ready $targets --privacy public
}

if ($SyncGitHub) {
    Write-Host "`n=== Step 3: Syncing Encrypted Tokens to GitHub Actions Secrets ===" -ForegroundColor Cyan
    & python -u -m harmis.network sync-gh
}
