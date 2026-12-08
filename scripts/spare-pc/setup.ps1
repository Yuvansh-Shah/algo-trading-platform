# One-time setup for the spare PC (Windows). Run in PowerShell from any folder:
#   powershell -ExecutionPolicy Bypass -File setup.ps1            (add -NoAnalyst to skip the Claude analyst)
# Installs what is missing (Git, Python, GitHub CLI, Claude Code), downloads the repo, installs packages and
# schedules the PRIVATE desk: Telegram paper bots every 5 minutes 09:00-15:55 IST, and the Claude analyst at
# 08:50 and 14:45 IST. Everything private stays on this PC (private\ folder); nothing is pushed or published.
param([string]$Dir = "$env:USERPROFILE\algo-trading-platform", [switch]$NoAnalyst)
$ErrorActionPreference = "Stop"

function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") }

if ((Get-TimeZone).Id -ne "India Standard Time") {
    Write-Warning "This PC's time zone is $((Get-TimeZone).Id). The schedule below uses local time; set the PC to India Standard Time."
}
foreach ($p in @(@("git", "Git.Git"), @("python", "Python.Python.3.12"))) {
    if (-not (Have $p[0])) { Write-Host "Installing $($p[1])"; winget install --id $p[1] -e --accept-source-agreements --accept-package-agreements; Refresh-Path }
}
if (-not $NoAnalyst -and -not (Have "claude")) { Write-Host "Installing Claude Code"; Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression; Refresh-Path }

if (-not (Test-Path $Dir)) { git clone https://github.com/Yuvansh-Shah/algo-trading-platform.git $Dir }
Set-Location $Dir
python -m pip install -q -r requirements.txt
if (-not (Test-Path "config.private.yaml")) { Copy-Item "config.private.example.yaml" "config.private.yaml" }

$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
$days = "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"

# Private desk: every 5 minutes, 09:00 to 15:55
$desk = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Dir\scripts\spare-pc\run_private.ps1`""
$trig = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $days -At "09:00"
$trig.Repetition = (New-ScheduledTaskTrigger -Once -At "09:00" -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Hours 7)).Repetition
Register-ScheduledTask -TaskName "Algo private desk" -Action $desk -Trigger $trig -Settings $settings -Force | Out-Null
Write-Host "Scheduled 'Algo private desk' every 5 minutes, 09:00-16:00 on weekdays"

if (-not $NoAnalyst) {
    $an = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Dir\scripts\spare-pc\run_analyst.ps1`""
    foreach ($t in @(@("Algo analyst morning", "08:50"), @("Algo analyst afternoon", "14:45"))) {
        Register-ScheduledTask -TaskName $t[0] -Action $an -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $days -At $t[1]) -Settings $settings -Force | Out-Null
        Write-Host "Scheduled '$($t[0])' at $($t[1]) on weekdays"
    }
}

Write-Host ""
Write-Host "Left for you:"
if (-not $NoAnalyst) { Write-Host "  - Run: claude   then sign in to your Claude account once and type /exit" }
Write-Host "  - Keep the PC on and signed in on market days (Settings > System > Power: Sleep = Never)."
Write-Host "Test now:  Start-ScheduledTask 'Algo private desk'   then read $Dir\private\logs\"
Write-Host "This PC only reads the public repo (git pull); it needs no GitHub login and never pushes."
