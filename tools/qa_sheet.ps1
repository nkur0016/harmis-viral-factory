$s = "C:\Users\kurve\.gemini\antigravity\brain\0eb9c71c-1c87-40b7-99ea-eed722d37974\scratch"
$slugs = "2026-11-21_digital-arrest-scam","2026-11-21_google-ai-plus-students","2026-11-21_android-theft-protection","2026-11-21_yuva-ai-certificate","2026-11-21_oracle-free-tier-halved"
$rows = @()
$r = 0
foreach ($slug in $slugs) {
  $o = "C:\GAMES\project harmis\output\$slug"
  $p = Get-Content "$o\props.json" -Raw | ConvertFrom-Json
  $idx = @(0, 2, 4, 7, 8)
  $files = @()
  $k = 0
  foreach ($i in $idx) {
    if ($i -ge $p.scenes.Count) { continue }
    $sc = $p.scenes[$i]
    $t = [Math]::Min($sc.end - 0.1, $sc.start + 1.4)
    $f = "$s\qa_${r}_$k.png"
    ffmpeg -y -v error -ss $t -i "$o\video.mp4" -frames:v 1 -vf scale=200:-1 $f
    $files += $f; $k++
  }
  $in = @(); foreach ($f in $files) { $in += "-i"; $in += $f }
  ffmpeg -y -v error @in -filter_complex "hstack=$($files.Count)" "$s\qa_row_$r.png"
  $d = ffprobe -v error -show_entries format=duration -of csv=p=0 "$o\video.mp4"
  Write-Host "$slug  $d s"
  $r++
}
