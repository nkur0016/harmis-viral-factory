param(
    [string]$Channel = "all",
    [double]$Minutes = 24,
    [switch]$Preview,
    [switch]$NoUpload,
    [string]$Privacy = "public",
    [int]$Workers = 4
)

$ErrorActionPreference = "Stop"
Set-Location "C:\GAMES\project harmis"

$argsList = @("-m", "harmis.network", "run", $Channel, "--privacy", $Privacy, "--workers", "$Workers")
if ($Preview) {
    $argsList += "--preview"
} else {
    $argsList += @("--minutes", "$Minutes")
}
if ($NoUpload) {
    $argsList += "--no-upload"
}

Write-Host "Running 5-Channel Documentary Network: python $($argsList -join ' ')"
& python @argsList
