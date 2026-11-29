param(
    [string]$Target = "all",
    [switch]$Instagram,
    [switch]$SyncGitHub,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
Set-Location "C:\GAMES\project harmis"

if ($Instagram) {
    Write-Host "`n=== Linking Instagram Professional Accounts (Official Graph API) ===" -ForegroundColor Cyan
    & python -m harmis.network auth-ig $Target
} else {
    Write-Host "`n=== Linking 10 YouTube Accounts via Official Google OAuth (Chrome Popup) ===" -ForegroundColor Cyan
    Write-Host "TIP: For each slot, Chrome will open Google's official account picker. Select the exact US or India Google Account / Brand Channel and click Allow.`n" -ForegroundColor Yellow
    $argsList = @("-m", "harmis.network", "auth", $Target)
    if ($Force) { $argsList += "--force" }
    & python @argsList
}

if ($SyncGitHub) {
    Write-Host "`n=== Syncing Encrypted Secrets to GitHub Actions ===" -ForegroundColor Green
    & python -m harmis.network sync-gh
}
