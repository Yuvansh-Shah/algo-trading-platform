# One Claude analyst pass: fresh data -> Claude decides -> validate -> commit and push.
# Scheduled at 08:50 and 14:45 IST on weekdays by setup.ps1. Local log: analyst\runs\ (not committed).
$ErrorActionPreference = "Continue"
$env:OPENBLAS_NUM_THREADS = "1"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $repo
New-Item -ItemType Directory -Force "analyst\runs" | Out-Null
$stamp = Get-Date -Format "yyyy-MM-dd_HHmm"
$log = "analyst\runs\$stamp.txt"
function Log($m) { "$(Get-Date -Format 'HH:mm:ss') $m" | Out-File -FilePath $log -Append -Encoding utf8 }

if ((Get-Date).DayOfWeek -in 'Saturday', 'Sunday') { Log "weekend, skipping"; exit 0 }
git pull --rebase -q 2>&1 | Out-File $log -Append -Encoding utf8
python -m engine.analyst snapshot 2>&1 | Out-File $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { Log "snapshot failed"; exit 1 }
$run = Get-Content "analyst\current_run.json" -Raw | ConvertFrom-Json
Log "run $($run.run_id): asking Claude"

Get-Content -Raw "claude\ANALYST.md" | claude -p --allowedTools "Read,Write,Glob,Bash(python -m engine.analyst stock:*)" 2>&1 |
    Out-File $log -Append -Encoding utf8

python -m engine.analyst check 2>&1 | Out-File $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { Log "check failed: nothing committed"; exit 1 }
git add analyst/decisions signals/inbox
git commit -q -m "claude analyst $($run.run_id)" 2>&1 | Out-File $log -Append -Encoding utf8
for ($i = 0; $i -lt 3; $i++) {
    git pull --rebase -q 2>&1 | Out-File $log -Append -Encoding utf8
    git push -q 2>&1 | Out-File $log -Append -Encoding utf8
    if ($LASTEXITCODE -eq 0) { Log "pushed"; exit 0 }
    Start-Sleep -Seconds 10
}
Log "push failed"
exit 1
