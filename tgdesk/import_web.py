"""Import private-channel messages collected from a logged-in Telegram Web session.

    python -m tgdesk.import_web <export.json> [--ref 2026-12-09]

The export is {"<chat id>": {"title": ..., "slug": ..., "messages": [{"id", "date", "time", "text", ...}]}}
where date is Telegram Web's group label ("Today", "Yesterday", "Monday", "November 13", "November 13, 2025")
and time is "04:30 PM". Writes data/telegram/raw/<slug>.jsonl in the same format as tgdesk.collect.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .collect import RAW, save

IST = ZoneInfo("Asia/Kolkata")
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def label_to_date(label: str, ref: date) -> date | None:
    l = label.strip().lower()
    if l == "today":
        return ref
    if l == "yesterday":
        return ref - timedelta(days=1)
    if l in WEEKDAYS:
        back = (ref.weekday() - WEEKDAYS.index(l)) % 7 or 7
        return ref - timedelta(days=back)
    for fmt in ("%B %d, %Y", "%B %d", "%d %B %Y", "%d %B"):
        try:
            d = datetime.strptime(label.strip(), fmt).date()
            if "%Y" not in fmt:
                d = d.replace(year=ref.year)
                if d > ref:
                    d = d.replace(year=ref.year - 1)
            return d
        except ValueError:
            continue
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--ref", default=datetime.now(IST).date().isoformat())
    a = ap.parse_args()
    ref = date.fromisoformat(a.ref)
    data = json.load(open(a.export, encoding="utf-8"))
    for key, ch in data.items():
        posts = {}
        for m in ch["messages"]:
            d = label_to_date(m.get("date", ""), ref)
            tm = re.match(r"(\d{1,2}):(\d{2})\s*([AP]M)?", m.get("time", "") or "")
            if not d or not tm:
                continue
            h, mi = int(tm.group(1)), int(tm.group(2))
            if tm.group(3):
                h = h % 12 + (12 if tm.group(3).upper() == "PM" else 0)
            t = datetime(d.year, d.month, d.day, h, mi, tzinfo=IST).astimezone(timezone.utc)
            posts[int(m["id"])] = {"id": int(m["id"]), "time": t.isoformat(), "text": m.get("text", ""),
                                   "views": None, "edited": bool(m.get("edited")), "has_media": bool(m.get("media"))}
        save(ch["slug"], posts)
        ids = sorted(posts)
        print(f"{ch['slug']:28} {len(posts):5} posts {posts[ids[0]]['time'][:10] if ids else '-'}..{posts[ids[-1]]['time'][:10] if ids else '-'}")


if __name__ == "__main__":
    main()
