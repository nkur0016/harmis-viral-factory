$ErrorActionPreference = "Continue"
Set-Location "C:\GAMES\project harmis"
$repos = @(
  "Tejashmakwana/motionmaxxing",
  "Leonxlnx/earshot",
  "heygen-com/hyperframes",
  "windyinwind/hyper-videocraft",
  "viettranx/3dviz-pro-max",
  "ayuuxh2/insta-p8",
  "remotion-dev/skills"
)
foreach ($r in $repos) {
  $name = $r.Split("/")[1]
  foreach ($b in "main", "master") {
    $out = python tools\raw_fetch.py $r $b "tools\plugins\$name" 2>&1
    $tot = ($out | Select-String "TOTAL").ToString()
    if ($tot -notmatch "TOTAL 0") { Write-Host "$r [$b] $tot"; break }
  }
  if ($tot -match "TOTAL 0") { Write-Host "$r : NOT FOUND" }
}
