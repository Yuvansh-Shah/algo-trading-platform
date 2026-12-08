# Private desk: the Telegram bots and the Claude analyst's executor, every 5 minutes in market hours.
# Runs the same engine with ENGINE_PRIVATE=1, so books live in private\ and nothing is pushed or published.
$ErrorActionPreference = "Continue"
$env:OPENBLAS_NUM_THREADS = "1"
$env:ENGINE_PRIVATE = "1"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $repo
New-Item -ItemType Directory -Force "private\logs" | Out-Null
$log = "private\logs\$(Get-Date -Format 'yyyy-MM-dd').txt"
git pull --rebase -q 2>&1 | Out-File $log -Append -Encoding utf8
python -m engine.run --only "tg_systematixgroup,tg_vetted,claude_analyst" 2>&1 | Out-File $log -Append -Encoding utf8
