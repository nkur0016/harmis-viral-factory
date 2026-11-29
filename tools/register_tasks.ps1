$ErrorActionPreference = "Stop"
$root = "C:\GAMES\project harmis"
function Reg($name, $file, $arg, $trigger) {
  $a = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$root\$file`" $arg" -WorkingDirectory $root
  $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 3)
  Register-ScheduledTask -TaskPath "\Harmis\" -TaskName $name -Action $a -Trigger $trigger -Settings $s -Force | Out-Null
  Write-Host "registered $name"
}
Reg "Daily Plan+Render" "run_daily.ps1" "all" (New-ScheduledTaskTrigger -Daily -At 10:00)
foreach ($t in "12:15", "18:15", "20:45") { Reg ("Publish " + $t.Replace(":", "")) "run_daily.ps1" "publish" (New-ScheduledTaskTrigger -Daily -At $t) }
$rep = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours 2)
Reg "Comment Bot" "run_comments.ps1" "" $rep
# MS-Paint History Long-Form Factory: Mon / Wed / Fri at 11:00 AM (3 long-form videos/week -> 20 videos in ~6.5 weeks)
$paintTrig = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Wednesday, Friday -At 11:00
Reg "Paint History LongForm" "run_paint_history.ps1" "-Mode all -Lang en" $paintTrig
# 10-Channel Multi-Region Daily Factory (5 US Hybrid + 5 India 5-Shorts/IG-Trial/Auto-DM = 50 videos/day)
Reg "10-Channel Daily Factory" "run_10ch_daily.ps1" "-Target all" (New-ScheduledTaskTrigger -Daily -At 08:30)
Get-ScheduledTask -TaskPath "\Harmis\" | Select-Object TaskName, State | Format-Table -AutoSize
