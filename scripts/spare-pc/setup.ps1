# One-time setup for the spare PC (Windows). Run in PowerShell from any folder:
#   powershell -ExecutionPolicy Bypass -File setup.ps1
# It installs what is missing (Git, Python, GitHub CLI, Claude Code), downloads the repo, installs the Python
# packages and schedules the Claude analyst at 08:50 and 14:45 IST on weekdays. Two steps are yours (printed at
# the end): sign in to GitHub and to Claude once. Nothing here stores a password.
param([string]$Dir = "$env:USERPROFILE\algo-trading-platform")
$ErrorActionPreference = "Stop"

function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") }

if ((Get-TimeZone).Id -ne "India Standard Time") {
    Write-Warning "This PC's time zone is $((Get-TimeZone).Id). The schedule below uses local time; set the PC to India Standard Time."
}
foreach ($p in @(@("git", "Git.Git"), @("python", "Python.Python.3.12"), @("gh", "GitHub.cli"))) {
    if (-not (Have $p[0])) { Write-Host "Installing $($p[1])"; winget install --id $p[1] -e --accept-source-agreements --accept-package-agreements; Refresh-Path }
}
if (-not (Have "claude")) { Write-Host "Installing Claude Code"; Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression; Refresh-Path }

if (-not (Test-Path $Dir)) { git clone https://github.com/Yuvansh-Shah/algo-trading-platform.git $Dir }
Set-Location $Dir
git config user.name "Yuvansh-Shah"
git config user.email "159898955+Yuvansh-Shah@users.noreply.github.com"
python -m pip install -q -r requirements.txt

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Dir\scripts\spare-pc\run_analyst.ps1`""
$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$days = "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"
# The Claude analyst is off by default (trading-company review: no evidence of edge, and its picks must not be
# published in the public repo). Pass -EnableAnalyst only once it runs against a private repo.
if ($EnableAnalyst) { foreach ($t in @(@("Algo analyst morning", "08:50"), @("Algo analyst afternoon", "14:45"))) {
    $trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $days -At $t[1]
    Register-ScheduledTask -TaskName $t[0] -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
    Write-Host "Scheduled '$($t[0])' at $($t[1]) on weekdays"
} }

Write-Host ""
Write-Host "Two one-time steps left (they need you):"
Write-Host "  1. Create a fine-grained GitHub token (this repo only, Contents: read and write, with an expiry date), then:"
Write-Host "     gh auth login --with-token   and paste it. Do not use a full-access login on a PC that reads tip channels."
Write-Host "  2. claude             (sign in to your Claude account once, then type /exit)"
Write-Host "Then test a run now:   Start-ScheduledTask 'Algo analyst morning'   and check $Dir\analyst\runs\"
Write-Host "Keep the PC on and signed in during market days (Windows Settings > System > Power: Sleep = Never)."
