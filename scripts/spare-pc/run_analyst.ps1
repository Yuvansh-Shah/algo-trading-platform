# One private Claude analyst pass: fresh data -> Claude decides -> validate. Signals go to private\signals\inbox
# and are executed by run_private.ps1; nothing is committed or published (the repo is public).
$ErrorActionPreference = "Continue"
$env:OPENBLAS_NUM_THREADS = "1"
$env:ENGINE_PRIVATE = "1"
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
if ($LASTEXITCODE -ne 0) { Log "check failed: signals discarded"; exit 1 }
Log "signals ready for the private desk"
