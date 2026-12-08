from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from engine import watch
from tools.watchdog_pc import decide

IST = ZoneInfo("Asia/Kolkata")


def at(s):
    return datetime.fromisoformat(s).replace(tzinfo=IST)


def bars_ending(d):
    return lambda: pd.DataFrame({"close": [1.0]}, index=pd.DatetimeIndex([pd.Timestamp(d, tz="UTC")]))


def boom():
    raise RuntimeError("getaddrinfo failed")


def test_calendar():
    assert watch.day_kind(date(2026, 12, 25)) == "holiday"
    assert watch.day_kind(date(2026, 1, 15)) == "holiday"        # added after the annual circular
    assert watch.day_kind(date(2026, 11, 8)) == "special"         # Muhurat, Sunday
    assert watch.day_kind(date(2026, 12, 8)) == "trading"
    assert watch.day_kind(date(2027, 1, 4)) == "unknown"


def test_feed():
    assert watch.feed_status(at("2026-12-08T09:45"), bars_ending("2026-12-07")) == "ok"   # checked from 09:15, stale only from 09:50
    assert watch.feed_status(at("2026-12-08T09:10"), boom) is None
    assert watch.feed_status(at("2026-12-08T09:50"), bars_ending("2026-12-08 03:45")) == "ok"
    assert watch.feed_status(at("2026-12-08T09:50"), bars_ending("2026-12-07 03:45")) == "stale"
    assert watch.feed_status(at("2026-12-08T11:00"), boom) == "down"
    assert watch.feed_status(at("2026-12-25T11:00"), boom) == "holiday"
    assert watch.feed_status(at("2026-11-08T11:00"), boom) is None              # Muhurat Sunday


def test_analyst(tmp_path):
    assert watch.analyst_status(at("2026-12-08T09:19"), tmp_path) is None
    assert watch.analyst_status(at("2026-12-08T09:25"), tmp_path) == "missing"
    (tmp_path / "20261208-0851.md").write_text("x")
    assert watch.analyst_status(at("2026-12-08T09:25"), tmp_path) == "ok"
    assert watch.analyst_status(at("2026-12-08T15:20"), tmp_path) == "missing"   # afternoon run absent
    (tmp_path / "20261208-1446.md").write_text("x")
    assert watch.analyst_status(at("2026-12-08T15:20"), tmp_path) == "ok"
    assert watch.analyst_status(at("2026-11-24T09:30"), tmp_path) is None           # holiday


def test_engine_checks_dedupe(tmp_path):
    rt, sent = {}, []
    note = lambda m, t: sent.append(t)
    for minute in (0, 5, 10):
        watch.engine_checks(rt, at(f"2026-12-08T10:{minute:02d}"), tmp_path, note, fetch=boom)
    assert sent == ["Feed down"]
    watch.engine_checks(rt, at("2026-12-08T10:15"), tmp_path, note, fetch=bars_ending("2026-12-08 03:45"))
    assert sent == ["Feed down", "Recovered: feed"]


def test_pc_decide():
    st, day = {}, at("2026-12-08T00:00")
    last = day.replace(hour=10, minute=25, second=40)
    assert decide(day.replace(hour=10, minute=40), last, None, st) == []
    out = decide(day.replace(hour=10, minute=43), last, None, st)
    assert [t for t, _ in out] == ["Engine stopped"]
    assert decide(day.replace(hour=10, minute=45), last, None, st) == []             # no repeat
    assert [t for t, _ in decide(day.replace(hour=11, minute=44), last, None, st)] == ["Engine stopped"]
    assert [t for t, _ in decide(day.replace(hour=11, minute=46), day.replace(hour=11, minute=45), None, st)] \
        == ["Recovered: engine"]
    assert decide(at("2026-12-12T11:00"), last, None, {}) == []                       # Saturday
    assert decide(day.replace(hour=16, minute=15), day.replace(hour=15, minute=55), None, {}) == []


def test_calendar_reminder(tmp_path):
    sent = []
    watch.engine_checks({}, at("2026-12-15T10:00"), tmp_path, lambda m, t: sent.append(t),
                        fetch=bars_ending("2026-12-15 03:45"))
    assert sent == ["Holiday list missing"]


def test_feed_down_caught_from_open_and_stale_only_after_0950():
    import pandas as pd
    def bad():
        raise RuntimeError("bad host")
    yday = lambda: pd.DataFrame({"close": [1.0]}, index=pd.DatetimeIndex([pd.Timestamp("2026-12-07 03:45", tz="UTC")]))
    assert watch.feed_status(at("2026-12-08T09:10"), fetch=bad) is None
    assert watch.feed_status(at("2026-12-08T09:20"), fetch=bad) == "down"
    assert watch.feed_status(at("2026-12-08T09:30"), fetch=yday) == "ok"      # today's bar not due yet
    assert watch.feed_status(at("2026-12-08T09:50"), fetch=yday) == "stale"
