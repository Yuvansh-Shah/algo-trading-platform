"""Watchdog checks that run inside the engine (GitHub side) and on the spare PC.

Engine side, called once per `engine.run`:
- feed: from 09:50 IST on an NSE trading day (per engine/nse_holidays.json) NIFTY must have
  today's daily bar. No bar -> "feed stale"; fetch error -> "feed down". On a listed holiday: quiet.
- analyst: from 09:20 IST on a trading day, analyst/decisions/<YYYYMMDD>-*.md for today must exist.

Each alert is sent once per day per kind (dedupe lives in runtime.json _meta.watch), and a
"recovered" note follows when the same check passes again later that day.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
HERE = Path(__file__).resolve().parent
FEED_DEADLINE = dtime(9, 50)       # "no bar for today" is only judged from here
FEED_FIRST = dtime(9, 15)          # a failed fetch counts as "down" from the open
ANALYST_DEADLINE = dtime(9, 25)    # PC task starts 08:50 with a 30-min limit, so 09:20 is its kill time
DAY_END = dtime(15, 30)


def _load(path: Path = HERE / "nse_holidays.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def day_kind(d: date, cal: dict | None = None) -> str:
    """'trading', 'holiday', 'weekend', 'special' (weekend session) or 'unknown' (year not loaded)."""
    cal = cal if cal is not None else _load()
    y = cal.get(str(d.year))
    ds = d.isoformat()
    if y and ds in y.get("special_sessions", []):
        return "special"
    if d.weekday() >= 5:
        return "weekend"
    if not y:
        return "unknown"
    if ds in y.get("holidays", []) or ds in y.get("extra", []):
        return "holiday"
    return "trading"


def feed_status(now: datetime, fetch=None, cal: dict | None = None) -> str | None:
    """None = nothing to check yet. Else 'ok', 'holiday', 'stale', 'down', 'stale_unknown_year'."""
    t = now.astimezone(IST)
    kind = day_kind(t.date(), cal)
    if kind == "special":   # Muhurat / Budget weekend sessions have their own hours: not checked
        return None
    if kind in ("weekend", "holiday") or not (FEED_FIRST <= t.time() <= DAY_END):
        return "holiday" if kind == "holiday" else None
    if fetch is None:
        from . import tv
        fetch = lambda: tv.ohlcv("NSE:NIFTY", "1D", 3, use_cache=False)
    try:
        bars = fetch()
    except Exception:
        return "down"
    last = bars.index[-1].tz_convert(IST).date()
    if t.time() < FEED_DEADLINE or last == t.date():
        return "ok"
    return "stale_unknown_year" if kind == "unknown" else "stale"


ANALYST_RUNS = ((ANALYST_DEADLINE, "0000"), (dtime(15, 20), "1400"))   # (deadline, earliest HHMM in file name)


def analyst_status(now: datetime, decisions: Path, cal: dict | None = None,
                   since: str | None = None) -> str | None:
    """None = not due. 'ok' or 'missing'. Morning run due by 09:25, afternoon run (file time
    14:00 or later) by 15:20. `since` (YYYY-MM-DD) = first day the analyst is expected."""
    t = now.astimezone(IST)
    if since and t.date().isoformat() < since:
        return None
    due = [hhmm for dl, hhmm in ANALYST_RUNS if dl <= t.time()]
    if day_kind(t.date(), cal) not in ("trading", "unknown") or not due or t.time() > DAY_END:
        return None
    stamps = [p.stem[9:13] for p in decisions.glob(t.strftime("%Y%m%d-") + "*.md")]
    return "ok" if any(s >= due[-1] for s in stamps) else "missing"


MESSAGES = {
    "stale": ("Feed stale", "No NIFTY daily bar for today at {hm} IST and today is not an NSE holiday. "
                            "Bots are sitting out. Check TradingView data (engine/tv.py)."),
    "stale_unknown_year": ("Feed stale or holiday", "No NIFTY bar today at {hm} IST and engine/nse_holidays.json "
                                                    "has no list for {year}. Add NSE's {year} circular."),
    "down": ("Feed down", "TradingView fetch for NSE:NIFTY failed at {hm} IST. Bots cannot trade."),
    "missing": ("Analyst missing", "No analyst decision file for this session's run at {hm} IST. "
                                   "Check the spare PC task (claude/ANALYST.md)."),
}


def engine_checks(runtime: dict, now: datetime, root: Path, notify, analyst_since: str | None = None,
                  fetch=None, cal: dict | None = None) -> list[str]:
    """Run both checks, send deduplicated alerts. Returns the list of alerts sent (for tests/logs)."""
    meta = runtime.setdefault("_meta", {}).setdefault("watch", {})
    t = now.astimezone(IST)
    today = t.date().isoformat()
    if meta.get("date") != today:
        meta.clear()
        meta["date"] = today
    sent = []
    checks = {}
    checks["feed"] = feed_status(now, fetch, cal)   # one 3-bar fetch per run, so a mid-day outage is caught too
    if analyst_since:   # off until config.yaml watch.analyst_since says the analyst is live
        checks["analyst"] = analyst_status(now, root / "analyst" / "decisions", cal, analyst_since)
    cal_years = cal if cal is not None else _load()
    if (t.month, t.day) >= (12, 15) and str(t.year + 1) not in cal_years and not meta.get("calendar"):
        notify(f"engine/nse_holidays.json has no {t.year + 1} list. Add it from NSE's circular "
               "(nseindia.com > Resources > Exchange communication > Circulars).", "Holiday list missing")
        sent.append("calendar")
        meta["calendar"] = "sent"
    for kind, st in checks.items():
        if st is None or st == "holiday":
            continue
        prev = meta.get(kind)
        if st == "ok":
            if prev and prev != "ok":
                notify(f"{kind} check passes again at {t:%H:%M} IST", f"Recovered: {kind}")
                sent.append(f"recovered:{kind}")
            meta[kind] = "ok"
        elif prev != st:
            title, msg = MESSAGES[st]
            notify(msg.format(hm=t.strftime("%H:%M"), year=t.year), title)
            sent.append(st)
            meta[kind] = st
    return sent
