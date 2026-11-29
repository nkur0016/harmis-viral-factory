<#
.SYNOPSIS
  1-Click Dual-Language (Hindi + English) DarkPsych2D YouTube Publisher.
  1. Verifies ALL 4 videos (Hindi 16:9 + Hindi 9:16 Short + English 16:9 + English 9:16 Short),
     thumbnails, SRT captions, and YouTube-safe metadata.
  2. Links Hindi channel (`secrets\yt_darkpsych_hi.json`) and English channel (`secrets\yt_darkpsych_en.json`)
     separately via Google's official OAuth Allow screen (1-time only; never asks again).
  3. Publishes ALL 4 videos as Public with custom thumbnails, SRT captions, cross-linked Short->Full URLs,
     and pinned CTA comments + sends Telegram confirmation!
#>
param(
    [ValidateSet("both", "hi", "en")]
    [string]$Target = "both",
    [ValidateSet("public", "unlisted", "private")]
    [string]$Privacy = "public",
    [switch]$DryRunOnly
)

$ErrorActionPreference = "Stop"
Set-Location "C:\GAMES\project harmis"

Write-Host "`n=== STEP 1: PRE-FLIGHT MEDIA & METADATA QA ===" -ForegroundColor Cyan
python -u -m harmis.paint_history.dark_psych_publisher dry-run
if ($LASTEXITCODE -ne 0) { throw "Pre-flight QA failed! Fix reported media issues first." }

if ($DryRunOnly) {
    Write-Host "`nDry-run passed 100%. Run without -DryRunOnly to link channels & publish." -ForegroundColor Green
    exit 0
}

Write-Host "`n=== STEP 2: LINK SEPARATE HINDI & ENGLISH YOUTUBE CHANNELS (1-TIME OAUTH) ===" -ForegroundColor Yellow
Write-Host "  - When Chrome opens for HI: pick your HINDI YouTube channel -> click Allow." -ForegroundColor Gray
Write-Host "  - When Chrome opens for EN: pick your ENGLISH YouTube channel -> click Allow." -ForegroundColor Gray
python -u -m harmis.paint_history.dark_psych_publisher auth $Target

Write-Host "`n=== STEP 3: PUBLISHING 16:9 LONG-FORM + 9:16 SHORTS + THUMBNAILS + SRT + COMMENTS ===" -ForegroundColor Green
python -u -m harmis.paint_history.dark_psych_publisher publish $Target --privacy $Privacy

Write-Host "`n=== ALL DONE! STATUS SUMMARY ===" -ForegroundColor Cyan
python -u -m harmis.paint_history.dark_psych_publisher status
