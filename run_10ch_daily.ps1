param(
    [string]$Target = "all",
    [switch]$Preview,
    [switch]$NoUpload,
    [string]$Privacy = "public",
    [int]$Workers = 4,
    [int]$ShortsCount = 0
)

$ErrorActionPreference = "Stop"
Set-Location "C:\GAMES\project harmis"

$argsList = @("-m", "harmis.network", "daily", $Target, "--privacy", $Privacy, "--workers", "$Workers")
if ($Preview) { $argsList += "--preview" }
if ($NoUpload) { $argsList += "--no-upload" }
if ($ShortsCount -gt 0) { $argsList += @("--shorts-count", "$ShortsCount") }

Write-Host "Running 10-Channel Regional Daily Factory: python $($argsList -join ' ')"
& python @argsList
