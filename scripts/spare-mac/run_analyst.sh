#!/bin/bash
# Private Claude analyst: fresh data -> Claude decides -> validate. launchd calls this every 5 minutes; it runs
# once in each slot (08:50-09:30 and 14:45-15:15 IST, weekdays). Signals go to private/signals/inbox and are
# executed by run_private.sh. Pass --now to run immediately (for testing).
source "$(dirname "$0")/common.sh"
if [ "${1:-}" != "--now" ]; then
  is_weekday || exit 0
  m=$(ist_minutes)
  if [ "$m" -ge 530 ] && [ "$m" -lt 570 ]; then slot=am
  elif [ "$m" -ge 885 ] && [ "$m" -lt 915 ]; then slot=pm
  else exit 0; fi
  done_file="private/.analyst_$(ist %F)_$slot"
  [ -f "$done_file" ] && exit 0
  touch "$done_file"
fi
log="analyst/runs/$(ist %F_%H%M).txt"
say() { echo "$(ist %T) $*" >>"$log"; }
update_code 0 >>"$log" 2>&1
"$PY" -m engine.analyst snapshot >>"$log" 2>&1 || { say "snapshot failed"; exit 1; }
say "asking Claude"
claude -p --allowedTools "Read,Write,Glob,Bash(python -m engine.analyst stock:*)" \
  <claude/ANALYST.md >>"$log" 2>&1 || say "claude exited with an error"
"$PY" -m engine.analyst check >>"$log" 2>&1 || { say "check failed: signals discarded"; exit 1; }
say "signals ready for the private desk"
