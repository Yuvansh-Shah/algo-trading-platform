#!/bin/bash
# Private desk: Telegram paper bots and the Claude analyst's executor. launchd calls this every 5 minutes;
# it does nothing outside weekdays 09:00-15:59 IST. Books live in private/; nothing is pushed or published.
source "$(dirname "$0")/common.sh"
is_weekday || exit 0
m=$(ist_minutes)
[ "$m" -ge 540 ] && [ "$m" -lt 960 ] || exit 0
log="private/logs/$(ist %F).txt"
{
  echo "=== $(ist %T) IST"
  update_code 60
  "$PY" -m engine.run --only "tg_systematixgroup,tg_vetted,claude_analyst"
} >>"$log" 2>&1
