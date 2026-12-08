"""Point-in-time archive of what the live bots saw, and a replayer that feeds it back to them.

TradingView's screener only ever shows *now*: yesterday's ratings, yesterday's index members and
yesterday's unadjusted intraday prices cannot be fetched later (history gets split-adjusted, e.g.
NSE:TECHM's 1:1 adjustment on 30 Nov 2026 halved every earlier bar). So the bots that read ratings
(tv_rating_swing, momentum_rotation, tv_rating_scalper) can't be backtested. This module keeps a
private copy every day and can replay a bot against it.

    python -m engine.archive capture              # one snapshot now (scripts/archive_capture.cmd)
    python -m engine.archive status               # what exists, sizes, gaps
    python -m engine.archive replay tv_rating_swing --start 2026-12-01 --end 2026-12-31 --compare

Files (never in the public repo; default %OneDrive%/algo-archive, override with ARCHIVE_DIR):

    <root>/nse/<session date>/
        screener_<HHMM>.csv.gz      NIFTY 500 + indices + ETFs + held names, ~75 TradingView columns
        constituents.json.gz        index members (NIFTY, NIFTY 500, BANKNIFTY, NEXT 50, 100, MIDCAP)
        bars5m.csv.gz               the session's unadjusted 5m bars (NIFTY 50, indices, ETFs, held)
        telegram.jsonl.gz           posts collected by tgdesk with a time on that date (if any)
        manifest.json               one record per capture: time, files, rows, bytes, errors

<session date> is the date of the last NSE:NIFTY daily bar when the capture ran, so a 04:00 capture
files under the previous trading day. HHMM is the capture's IST clock time.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from websocket import create_connection

from . import tv

IST = ZoneInfo("Asia/Kolkata")
REPO = Path(__file__).resolve().parent.parent

UNIVERSES = {
    "NIFTY": "SYML:NSE;NIFTY",
    "CNX500": "SYML:NSE;CNX500",
    "CNX100": "SYML:NSE;CNX100",
    "NIFTYJR": "SYML:NSE;NIFTYJR",
    "BANKNIFTY": "SYML:NSE;BANKNIFTY",
    "CNXMIDCAP": "SYML:NSE;CNXMIDCAP",
}
SNAPSHOT_UNIVERSE = "CNX500"
INDICES = ["NSE:NIFTY", "NSE:BANKNIFTY", "NSE:CNXIT", "NSE:CNX500", "NSE:INDIAVIX"]
ETFS = ["NSE:NIFTYBEES", "NSE:BANKBEES", "NSE:JUNIORBEES", "NSE:GOLDBEES",
        "NSE:SILVERBEES", "NSE:LIQUIDBEES", "NSE:ITBEES", "NSE:MON100"]

STATIC = ["name", "description", "type", "sector"]
PRICE_COLS = ["open", "high", "low", "close", "VWAP", "price_52_week_high", "price_52_week_low"]
OTHER_COLS = ["change", "volume", "average_volume_10d_calc", "market_cap_basic", "Perf.W", "Perf.1M",
              "Perf.3M", "Perf.6M", "Perf.Y", "Perf.YTD", "Volatility.D", "relative_volume_10d_calc", "gap"]
TF_RATINGS = ["Recommend.All|1W", "Recommend.MA|1W", "Recommend.Other|1W", "RSI|1W",
              "Recommend.All|240", "Recommend.All|60", "Recommend.MA|60", "Recommend.Other|60", "RSI|60",
              "Recommend.All|15", "Recommend.MA|15", "Recommend.Other|15", "RSI|15", "Stoch.RSI.K"]
COLUMNS = STATIC + PRICE_COLS + OTHER_COLS + [c for c in tv.TECHNICAL_COLUMNS if c != "close"] + TF_RATINGS
# Ratings are fractions (e.g. 7/15) compared against 0.5 / 0.1 / -0.1 thresholds; keep them exact.
EXACT = [c for c in COLUMNS if c.startswith("Recommend")] + ["open", "high", "low", "close"]
# Intraday slots store a lean set (what the rating bots read); the close slot stores everything.
LEAN = ["name", "open", "high", "low", "close", "change", "volume", "VWAP", "RSI", "RSI|15", "RSI|60",
        "EMA20", "EMA50", "SMA50", "EMA200", "SMA200", "ATR", "ADX", "MACD.macd", "MACD.signal",
        "Perf.W", "Perf.1M", "Perf.3M"] + [c for c in COLUMNS if c.startswith("Recommend")]
FULL_FROM = os.environ.get("ARCHIVE_FULL_FROM", "15:45")  # captures at/after this IST time are full


def root() -> Path:
    if os.environ.get("ARCHIVE_DIR"):
        return Path(os.environ["ARCHIVE_DIR"])
    base = os.environ.get("OneDriveConsumer") or os.environ.get("OneDrive") or str(Path.home())
    return Path(base) / "algo-archive"


def day_dir(day: str) -> Path:
    return root() / "nse" / day


def _pause():
    time.sleep(1.5 + random.random() * 0.3)  # stay under TradingView's rate limit


def _round(v, sig):
    if v is None or isinstance(v, str) or (isinstance(v, float) and v != v):
        return v
    return float(f"{v:.{sig}g}")


def _write_gz(path: Path, data: bytes) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(gzip.compress(data, 9))
    os.replace(tmp, path)
    return path.stat().st_size


def _read_manifest(day: str) -> dict:
    p = day_dir(day) / "manifest.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"session": day, "captures": []}


def _write_manifest(day: str, m: dict):
    p = day_dir(day) / "manifest.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name("manifest.json.tmp")
    tmp.write_text(json.dumps(m, indent=1), encoding="utf-8")
    os.replace(tmp, p)


# ------------------------------------------------------------------ fetching

def fetch_bars(symbol: str, interval: str = "5m", n: int = 400, adjustment: str = "none") -> pd.DataFrame:
    """OHLCV from the chart websocket, *unadjusted* by default (what the live quote showed that day)."""
    last = None
    for attempt in range(4):
        try:
            ws = create_connection(tv.WS_URL, header=[f"{k}: {v}" for k, v in tv.HEADERS.items()], timeout=20)
            try:
                cs = "cs_" + tv._rand()
                ws.send(tv._frame("set_auth_token", ["unauthorized_user_token"]))
                ws.send(tv._frame("chart_create_session", [cs, ""]))
                ws.send(tv._frame("resolve_symbol", [cs, "sym_1", "=" + json.dumps(
                    {"symbol": symbol, "adjustment": adjustment})]))
                ws.send(tv._frame("create_series", [cs, "s1", "s1", "sym_1", tv.TF_CHART[interval], int(n)]))
                raw, t0 = "", time.time()
                while time.time() - t0 < 25:
                    msg = ws.recv()
                    for hb in re.findall(r"~m~\d+~m~(~h~\d+)", msg):
                        ws.send(f"~m~{len(hb)}~m~{hb}")
                    raw += msg
                    if "series_completed" in msg or "symbol_error" in msg or "series_error" in msg:
                        break
            finally:
                ws.close()
            if "symbol_error" in raw:
                raise ValueError(f"unknown symbol {symbol}")
            m = re.search(r'"s":\[(.*?)\],"ns"', raw)
            if not m:
                raise RuntimeError(f"no bars for {symbol}")
            rows = [b["v"][:6] for b in json.loads("[" + m.group(1) + "]")]
            df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"][:len(rows[0])])
            if "volume" not in df:
                df["volume"] = 0.0
            df.index = pd.DatetimeIndex(pd.to_datetime(df.pop("time"), unit="s", utc=True)).as_unit("ns")
            return df.astype(float)
        except ValueError:
            raise
        except Exception as e:
            last = e
            time.sleep(60 if "429" in str(e) else 3 + attempt * 3)
    raise RuntimeError(f"bars failed for {symbol}: {last}")


def session_date(now: datetime | None = None) -> tuple[str, str]:
    """(folder date, note). On a weekday after 09:15 IST the folder is today, unless NIFTY still has
    no bar for today at 09:45 (holiday: file under the last session). Before 09:15 and on weekends
    the screener still shows the last session, so the capture files under that date."""
    local = (now or datetime.now(timezone.utc)).astimezone(IST)
    last = fetch_bars("NSE:NIFTY", "1D", 3, "splits").index[-1].tz_convert(IST).date().isoformat()
    today = local.date().isoformat()
    if local.weekday() < 5 and (local.hour, local.minute) >= (9, 15):
        if last == today:
            return today, "intraday"
        if (local.hour, local.minute) < (9, 45):
            return today, "provisional: no NIFTY bar for today yet (15 min delay)"
        return last, f"holiday? no NIFTY bar for {today}"
    return last, "after close"


def held_symbols() -> list[str]:
    """Open NSE positions of every bot (state/portfolios), so the replay can price and rate them."""
    out = set()
    for f in (REPO / "state" / "portfolios").glob("*.json"):
        try:
            out |= {s for s in json.loads(f.read_text(encoding="utf-8")).get("positions", {})
                    if s.startswith(("NSE:", "BSE:"))}
        except Exception:
            pass
    return sorted(out)


def capture_constituents() -> dict[str, list[str]]:
    out = {}
    for name, symset in UNIVERSES.items():
        df = tv.screener(market="india", universe=[symset], columns=["name"], limit=1000)
        out[name] = sorted(df.symbol) if len(df) else []
        _pause()
    return out


def capture_screener(extra: list[str], lean: bool = False) -> tuple[pd.DataFrame, dict]:
    """(snapshot without the static text columns, {symbol: [description, type, sector]})."""
    df = tv.screener(market="india", universe=[UNIVERSES[SNAPSHOT_UNIVERSE]], columns=COLUMNS,
                     sort_by="market_cap_basic", limit=1000)
    missing = [s for s in extra if s not in set(df.symbol)]
    if missing:
        _pause()
        rows = tv.scan(missing, COLUMNS)
        df = pd.concat([df, pd.DataFrame([{"symbol": s, **v} for s, v in rows.items()])], ignore_index=True)
    for c in COLUMNS:
        if c in STATIC or c in EXACT or c not in df:
            continue
        df[c] = df[c].map(lambda v: _round(v, 6))
    static = {r.symbol: [r.description, r.type, r.sector] for r in df.itertuples()}
    keep = LEAN if lean else [c for c in COLUMNS if c not in STATIC or c == "name"]
    return df[["symbol"] + keep], static


def capture_bars(days_: list[str], symbols: list[str]) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Unadjusted 5m bars for each session in `days_` (IST dates). One request per symbol covers
    the last ~6 sessions, so a missed run is filled in by the next one."""
    frames: dict[str, list] = {d: [] for d in days_}
    errors = []
    for s in symbols:
        try:
            df = fetch_bars(s, "5m", 480, "none")
            dates = df.index.tz_convert(IST).strftime("%Y-%m-%d")
            for d in days_:
                part = df[dates == d]
                if len(part):
                    frames[d].append(part.assign(symbol=s))
        except Exception as e:
            errors.append(f"{s}: {e}")
        _pause()
    out = {}
    for d, fr in frames.items():
        if not fr:
            continue
        x = pd.concat(fr)
        x.index.name = "time"
        x = x.reset_index()
        x["time"] = (x["time"].astype("int64") // 10**9).astype("int64")
        out[d] = x[["symbol", "time", "open", "high", "low", "close", "volume"]]
    return out, errors


def telegram_dir() -> Path:
    return Path(os.environ.get("TG_RAW_DIR") or REPO / "data" / "telegram" / "raw")


def corporate_actions(symbols: list[str], bars: int = 60) -> dict[str, list]:
    """Split/bonus adjustments TradingView has applied to recent history: dates where the
    split-adjusted and unadjusted daily closes stop agreeing. A held position across such a date
    gets a false stop-loss in the paper broker (quote halves, stored entry price does not)."""
    out = {}
    for s in symbols:
        try:
            raw = fetch_bars(s, "1D", bars, "none").close
            _pause()
            adj = fetch_bars(s, "1D", bars, "splits").close
            _pause()
        except Exception:
            continue
        ratio = (raw / adj).dropna().round(4)
        changes = ratio[ratio != ratio.shift(-1)].iloc[:-1] if len(ratio) > 1 else ratio.iloc[0:0]
        if len(changes):
            out[s] = [(t.tz_convert(IST).date().isoformat(), float(r)) for t, r in changes.items()]
    return out


def capture_telegram(day: str) -> tuple[bytes, dict]:
    lines, last_ids = [], {}
    d = telegram_dir()
    if not d.exists():
        return b"", {}
    for f in sorted(d.glob("*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            try:
                post = json.loads(ln)
            except ValueError:
                continue
            last_ids[f.stem] = max(last_ids.get(f.stem, 0), int(post.get("id", 0)))
            t = datetime.fromisoformat(post["time"].replace("Z", "+00:00")).astimezone(IST)
            if t.date().isoformat() == day:
                lines.append(json.dumps({"channel": f.stem, **post}, ensure_ascii=False))
    return ("\n".join(lines) + "\n").encode("utf-8") if lines else b"", last_ids


def bars_complete(day: str) -> bool:
    """True once the session's bars were written at least 20 min after its 15:30 close. (Bar
    counts can't be used: TradingView's history for 13 Oct - 4 Dec 2026 stops at 15:10-15:14 IST
    for every NIFTY stock, while 7-8 Dec run to 15:29.)"""
    p = day_dir(day) / "bars5m.csv.gz"
    if not p.exists():
        return False
    written = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)
    return written >= pd.Timestamp(f"{day} 15:50", tz=IST)


def capture(slot: str | None = None, bars_days_back: int = 5) -> dict:
    """One capture: screener snapshot + constituents (first of the day) + 5m bars and Telegram for
    every recent session whose bars are missing or incomplete (so a missed run heals itself)."""
    t0 = time.time()
    now = datetime.now(timezone.utc)
    hhmm = slot or now.astimezone(IST).strftime("%H%M")
    day, note = session_date(now)
    _pause()
    rec = {"taken_utc": now.isoformat(timespec="seconds"), "slot": hhmm, "note": note,
           "files": {}, "errors": []}
    man = _read_manifest(day)

    cons = load_constituents(day)
    if not cons or "_static" not in cons:
        try:
            cons = capture_constituents()
        except Exception as e:
            rec["errors"].append(f"constituents: {e}")
            cons = cons or {}
    extra = sorted(set(INDICES + ETFS + held_symbols() + cons.get("NIFTY", [])))
    local_hm = now.astimezone(IST).strftime("%H:%M")
    lean = note.startswith(("intraday", "provisional")) and local_hm < FULL_FROM
    try:
        snap, static = capture_screener(extra, lean)
        name = f"screener_{hhmm}.csv.gz"
        rec["files"][name] = _write_gz(day_dir(day) / name, snap.to_csv(index=False).encode())
        rec["rows"], rec["profile"] = len(snap), "lean" if lean else "full"
        if "_static" not in cons:
            cons["_static"] = static
            rec["files"]["constituents.json.gz"] = _write_gz(day_dir(day) / "constituents.json.gz",
                                                            json.dumps(cons).encode())
    except Exception as e:
        rec["errors"].append(f"screener: {e}")

    # 5m bars + telegram: after the close for today, and catch-up for recent sessions
    local = now.astimezone(IST)
    after_close = (local.hour, local.minute) >= (15, 50) or local.date().isoformat() != day
    todo = [day] if after_close else []
    todo += [d for d in recent_sessions(bars_days_back) if d != day]
    bar_syms = sorted(set(INDICES + ETFS + held_symbols() + cons.get("NIFTY", [])))
    todo = [d for d in dict.fromkeys(todo) if not bars_complete(d)]
    if todo:
        got, errs = capture_bars(todo, bar_syms)
        rec["errors"] += [f"bars {e}" for e in errs]
        for d, df in got.items():
            size = _write_gz(day_dir(d) / "bars5m.csv.gz", df.to_csv(index=False).encode())
            rec["files"][f"{d}/bars5m.csv.gz"] = size
            rec.setdefault("bar_symbols", {})[d] = int(df.symbol.nunique())
        rec["bars_missing"] = [d for d in todo if d not in got]
    for d in todo:
        data, last_ids = capture_telegram(d)
        if data:
            rec["files"][f"{d}/telegram.jsonl.gz"] = _write_gz(day_dir(d) / "telegram.jsonl.gz", data)
        if last_ids:
            rec.setdefault("telegram_last_ids", {})[d] = last_ids
    if not lean:  # once a day: flag splits/bonuses on anything a bot holds
        try:
            ca = corporate_actions(held_symbols(), 15)
            if ca:
                rec["corporate_actions"] = ca
        except Exception as e:
            rec["errors"].append(f"corporate actions: {e}")
    rec["engine"] = engine_fingerprint()
    rec["seconds"] = round(time.time() - t0, 1)
    man["captures"].append(rec)
    _write_manifest(day, man)
    return rec


def backfill_bars(start: str, end: str, symbols: list[str] | None = None) -> dict:
    """One-off: unadjusted 5m bars for past sessions (TradingView keeps ~5000 5m bars, about 66
    sessions). Ratings and index membership can NOT be backfilled; only bars can."""
    cons = load_constituents(max(days())) if days() else None
    symbols = symbols or sorted(set(INDICES + ETFS + held_symbols() + ((cons or {}).get("NIFTY") or [])))
    per_day: dict[str, list] = {}
    errors = []
    for s in symbols:
        try:
            df = fetch_bars(s, "5m", 5000, "none")
            d = df.index.tz_convert(IST).strftime("%Y-%m-%d")
            for day, g in df[(d >= start) & (d <= end)].groupby(d[(d >= start) & (d <= end)]):
                per_day.setdefault(day, []).append(g.assign(symbol=s))
        except Exception as e:
            errors.append(f"{s}: {e}")
        _pause()
    sizes = {}
    for day, frames in per_day.items():
        out = pd.concat(frames)
        out.index.name = "time"
        out = out.reset_index()
        out["time"] = (out["time"].astype("int64") // 10**9).astype("int64")
        out = out[["symbol", "time", "open", "high", "low", "close", "volume"]]
        sizes[day] = _write_gz(day_dir(day) / "bars5m.csv.gz", out.to_csv(index=False).encode())
        man = _read_manifest(day)
        man["captures"].append({"taken_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "slot": "backfill", "files": {"bars5m.csv.gz": sizes[day]},
                                "bar_symbols": {day: int(out.symbol.nunique())}, "errors": []})
        _write_manifest(day, man)
    return {"days": sizes, "errors": errors}


def engine_fingerprint() -> dict:
    """Cost settings and code version in force, so a replay uses the same fees the live run did
    (delivery fees went from 0.05% to 0.11% on 19 Oct 2026, which alone moves equity ~0.09%)."""
    import hashlib
    import subprocess
    import yaml
    cfg = yaml.safe_load((REPO / "config.yaml").read_text(encoding="utf-8")) or {}
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        head = None
    bots = {f.stem: hashlib.sha1(f.read_bytes()).hexdigest()[:10] for f in (REPO / "strategies").glob("*.py")}
    return {"commit": head, "bots": bots,
            "costs": {k: cfg.get(k) for k in ("fees_pct", "delivery_fees_pct", "crypto_fees_pct", "slippage_pct")}}


def recent_sessions(n: int) -> list[str]:
    df = fetch_bars("NSE:NIFTY", "1D", n + 1, "splits")
    _pause()
    return [t.tz_convert(IST).date().isoformat() for t in df.index[-(n + 1):]]


# ------------------------------------------------------------------ reading

def days() -> list[str]:
    base = root() / "nse"
    return sorted(p.name for p in base.iterdir() if p.is_dir()) if base.exists() else []


def load_constituents(day: str) -> dict | None:
    p = day_dir(day) / "constituents.json.gz"
    return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else None


def snapshots(day: str) -> list[tuple[pd.Timestamp, Path]]:
    """[(capture time UTC, path)] for a session, oldest first."""
    out = []
    for rec in _read_manifest(day).get("captures", []):
        for f in rec.get("files", {}):
            if f.startswith("screener_") and (day_dir(day) / f).exists():
                out.append((pd.Timestamp(rec["taken_utc"]), day_dir(day) / f))
    return sorted(out)


def load_snapshot(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, float_precision="round_trip")
    static = (load_constituents(path.parent.name) or {}).get("_static", {})
    for i, col in enumerate(("description", "type", "sector")):
        if col not in df:
            df[col] = df.symbol.map(lambda s: (static.get(s) or [None] * 3)[i])
    return df.set_index("symbol", drop=False)


def load_bars(day: str) -> pd.DataFrame | None:
    p = day_dir(day) / "bars5m.csv.gz"
    if not p.exists():
        return None
    df = pd.read_csv(p)
    df["time"] = pd.to_datetime(df.time, unit="s", utc=True)
    return df


def pick_snapshot(day: str, when: pd.Timestamp, policy: str = "before") -> tuple[pd.Timestamp, Path] | None:
    """before: latest snapshot taken at or before `when` (no look-ahead).
    nearest: closest in time on the same session. after: first at or after `when`."""
    snaps = snapshots(day)
    if not snaps:
        return None
    if policy == "before":
        c = [s for s in snaps if s[0] <= when]
        return c[-1] if c else None
    if policy == "after":
        c = [s for s in snaps if s[0] >= when]
        return c[0] if c else None
    return min(snaps, key=lambda s: abs((s[0] - when).total_seconds()))


def emulate_screener(snap: pd.DataFrame, cons: dict, market="india", filters=None, columns=None,
                     sort_by="volume", order="desc", limit=50, universe=None, types=None) -> pd.DataFrame:
    """tv.screener() answered from a stored snapshot, with TradingView's filter semantics:
    in_range is inclusive, greater/less are strict, missing values never pass a filter."""
    columns = columns or ["name", "close", "change", "volume", "RSI", "Recommend.All"]
    df = snap
    if universe:
        names = {v: k for k, v in UNIVERSES.items()}
        members = set()
        for u in universe:
            if u not in names:
                raise KeyError(f"universe {u} is not archived (have {sorted(UNIVERSES.values())})")
            members |= set(cons.get(names[u], []))
        df = df[df.symbol.isin(members)]
    if types:
        df = df[df["type"].isin(types)]
    for field, rng in (filters or {}).items():
        col = df[field]
        if isinstance(rng, (list, tuple)) and len(rng) == 2:
            lo, hi = rng
            m = col.notna()
            if lo is not None and hi is not None:
                m &= (col >= lo) & (col <= hi)
            elif lo is not None:
                m &= col > lo
            elif hi is not None:
                m &= col < hi
        else:
            m = col == rng
        df = df[m]
    df = df.sort_values(sort_by, ascending=(order == "asc"), na_position="last", kind="stable")
    df = df.head(limit)
    return df[["symbol"] + [c for c in columns]].reset_index(drop=True)


# ------------------------------------------------------------------ replay

def _make_context_class():
    """engine.strategy.Context whose ctx.tv / ctx.tv_many / ctx.screener / ctx.price answer from
    the archive at the replay clock instead of from TradingView."""
    from .strategy import Context

    class _Ctx(Context):
        def __init__(self, *a, replay=None, **kw):
            super().__init__(*a, **kw)
            self._rp = replay

        def tv(self, symbol, columns):
            return self.tv_many([symbol], columns).get(symbol, {})

        def tv_many(self, symbols, columns):
            snap = self._rp.snap
            return {s: {c: (None if pd.isna(snap.at[s, c]) else snap.at[s, c]) for c in columns}
                    for s in symbols if s in snap.index}

        def technicals(self, symbol, interval=None):
            cols = tv.with_tf(tv.TECHNICAL_COLUMNS, interval or self.strategy.interval)
            row = self.tv(symbol, cols)
            snap = {c.split("|")[0]: row.get(c) for c in cols}
            snap["rating"] = tv.rating_label(snap.get("Recommend.All"))
            return snap

        def screener(self, **kw):
            return emulate_screener(self._rp.snap, self._rp.cons, **kw)

        def price(self, symbol):
            return self._rp.quote(symbol)

        def prices(self, symbols):
            return {s: self._rp.quote(s) for s in symbols}

        def data(self, symbol, interval=None, bars=300, closed_only=None):
            interval = interval or self.strategy.interval
            if interval == "5m" and self._rp.bars is not None:
                b = self._rp.bars[self._rp.bars.symbol == symbol].set_index("time")
                return b[b.index + timedelta(minutes=5) <= self.now][["open", "high", "low", "close", "volume"]].tail(bars)
            df = tv.ohlcv(symbol, interval, bars + 400)  # history; split-adjusted, so only for shapes
            return df[df.index < pd.Timestamp(self.now).normalize()].tail(bars)

    return _Ctx


class _ReplayState:
    def __init__(self, delay_min: int):
        self.snap = None
        self.cons = {}
        self.bars = None
        self.now = None
        self.delay = timedelta(minutes=delay_min)
        self.use_snapshot_price = False
        self.prev_close: dict = {}  # last close of the previous archived session (pre-open quote)

    def quote(self, symbol):
        """Live quotes are ~15 min delayed scanner closes: the close of the last 5m bar that ended
        at least `delay` ago. At a decision taken from a snapshot, the snapshot close is used."""
        if self.use_snapshot_price and self.snap is not None and symbol in self.snap.index:
            return float(self.snap.at[symbol, "close"])
        seen = self.now - self.delay
        if self.bars is not None:
            mine = self.bars[self.bars.symbol == symbol]
            b = mine[mine.time + timedelta(minutes=5) <= seen]
            if len(b):
                return float(b.close.iloc[-1])
            # NSE pre-open (09:00-09:08) fixes the opening price; once that is visible through
            # the delay the scanner shows it, i.e. the open of the first bar
            if len(mine) and seen.tz_convert(IST).strftime("%H:%M") >= "09:08" and                     seen.tz_convert(IST).date() == mine.time.iloc[0].tz_convert(IST).date():
                return float(mine.open.iloc[0])
        if symbol in self.prev_close:
            return self.prev_close[symbol]
        if self.snap is not None and symbol in self.snap.index:
            return float(self.snap.at[symbol, "close"])
        return float("nan")


def portfolio_from_trades(name: str, trades: pd.DataFrame, before: pd.Timestamp, initial: float):
    """Rebuild a bot's book from its live trade log up to (not including) `before`."""
    from .broker import Portfolio
    pf = Portfolio(name, initial, initial)
    for _, t in trades[(trades.strategy == name) & (trades.t < before)].iterrows():
        q = float(t.qty) * (1 if t.side == "BUY" else -1)
        pf.cash -= q * float(t.price) + float(t.fee)
        pf.fees += float(t.fee)
        pos = pf.positions.get(t.symbol)
        if t.side == "BUY":
            if pos:
                pos["avg"] = (pos["qty"] * pos["avg"] + q * t.price) / (pos["qty"] + q)
                pos["qty"] += q
            else:
                pf.positions[t.symbol] = {"qty": q, "avg": float(t.price), "sl": None, "tp": None,
                                          "trail_pct": None, "opened": t.t.isoformat()}
        elif pos:
            pf.realized += -q * (float(t.price) - pos["avg"])
            pos["qty"] += q
            if pos["qty"] <= 0:
                pf.positions.pop(t.symbol)
    return pf


def load_trades(path: Path) -> pd.DataFrame:
    t = pd.read_csv(path)
    t["t"] = pd.to_datetime(t.time, utc=True)
    return t


def replay(name: str, start: str, end: str, policy: str = "before", decision_at: str | None = None,
           start_pf=None, inject: list[dict] | None = None, delay_min: int = 15, step_min: int = 5,
           clock: dict | None = None, cfg: dict | None = None, fee_schedule: list | None = None,
           quiet: bool = True) -> dict:
    """Run one bot over archived sessions [start, end] the way engine.run does: at each engine
    run, check stops on ~15-min-delayed quotes; at the first run at or after run_at, call on_bar
    with ctx.tv / ctx.screener answered from the snapshot chosen by `policy`, filling at the
    snapshot's close (the scanner price the live run would have used).

    clock:    {day: [UTC Timestamps]} of real engine runs (from state/equity.csv); default is every
              `step_min` from 09:20 to 15:30 IST.
    fee_schedule: [(first_day, cfg_overrides)] for cost settings that changed over time; days with
              a capture use the costs recorded in their manifest instead.
    start_pf: Portfolio to start from (e.g. portfolio_from_trades(...) to line up with live).
    inject:   forced fills [{"t": Timestamp, "symbol", "delta", "price", "reason", "trail_pct"}],
              applied after the stop check of the run at that time (for sessions without a
              snapshot, to test the exit model against the live log)."""
    import yaml
    from .broker import PaperBroker, Portfolio, fee_pct_for
    from .loader import load_strategies

    strategies, errors = load_strategies([name])
    if not strategies:
        raise SystemExit(f"bot {name} not found: {errors}")
    s = strategies[0]
    cfg = cfg if cfg is not None else (yaml.safe_load((REPO / "config.yaml").read_text(encoding="utf-8")) or {})
    pf = start_pf or Portfolio(s.name, float(s.capital), float(s.capital))
    trades: list[dict] = []
    broker = PaperBroker(pf, fee_pct_for(s, "NSE", cfg), cfg.get("slippage_pct", 0.02), s.allow_short, trades)
    rp = _ReplayState(delay_min)
    Ctx = _make_context_class()
    ctx = Ctx(s, broker, "NSE", clock=datetime.now(timezone.utc), replay=rp,
              logger=(lambda *a: None) if quiet else print)
    run_at = decision_at or s.run_at or "15:05"
    hh, mm = map(int, run_at.split(":"))
    log, curve = [], []
    inject = sorted(inject or [], key=lambda x: x["t"])
    before = [d for d in days() if d < start and load_bars(d) is not None]
    if before:
        b0 = load_bars(before[-1])
        rp.prev_close = b0.sort_values("time").groupby("symbol").close.last().to_dict()
    for day in [d for d in days() if start <= d <= end]:
        prev_bars = rp.bars
        rp.bars = load_bars(day)
        if rp.bars is None:  # bars confirm it was a trading session; without them stops can't run
            rp.bars = prev_bars
            log.append({"day": day, "skipped": "no bars5m"})
            continue
        rp.cons = load_constituents(day) or {}
        day_cfg = dict(cfg)
        for first, over in sorted(fee_schedule or []):
            if day >= first:
                day_cfg.update(over)
        recorded = [c["engine"]["costs"] for c in _read_manifest(day).get("captures", []) if c.get("engine")]
        if recorded:
            day_cfg.update({k: v for k, v in recorded[0].items() if v is not None})
        broker.fees = fee_pct_for(s, "NSE", day_cfg) / 100
        broker.slip = day_cfg.get("slippage_pct", 0.02) / 100
        if clock is not None:
            grid = sorted(pd.Timestamp(t) for t in clock.get(day, []))
        else:
            base = pd.Timestamp(f"{day} 09:20", tz=IST)
            grid = [(base + timedelta(minutes=step_min * i)).tz_convert("UTC")
                    for i in range(int((6 * 60 + 10) / step_min) + 1)]
        due = pd.Timestamp(f"{day} {hh:02d}:{mm:02d}", tz=IST)
        decision = next((t for t in grid if t >= due), None)
        entry = {"day": day, "snapshot": None, "decided": False, "runs": len(grid)}
        for tu in grid:
            rp.now = tu
            ctx._clock = tu.to_pydatetime()
            when = tu.isoformat(timespec="seconds")
            if pf.positions:
                px = {sym: rp.quote(sym) for sym in pf.positions}
                broker.check_exits({k: v for k, v in px.items() if v == v}, when)
            for inj in [x for x in inject if x["t"] <= tu and not x.get("_done")]:
                raw = inj["price"] / ((1 + broker.slip) if inj["delta"] > 0 else (1 - broker.slip))
                if broker.order(inj["symbol"], inj["delta"], raw, inj["t"].isoformat(timespec="seconds"),
                                inj.get("reason", "injected"), trail_pct=inj.get("trail_pct")):
                    trades[-1]["injected"] = True
                inj["_done"] = True
            if tu == decision:
                pick = pick_snapshot(day, tu, policy)
                if pick is None:
                    entry["note"] = f"no snapshot for policy {policy}"
                else:
                    entry["snapshot"] = pick[0].tz_convert(IST).strftime("%m-%d %H:%M")
                    rp.snap = load_snapshot(pick[1])
                    rp.use_snapshot_price = True
                    ctx._cache, ctx._quotes = {}, {}
                    s.on_bar(ctx)
                    rp.use_snapshot_price = False
                    entry["decided"] = True
            px = {sym: rp.quote(sym) for sym in pf.positions}
            curve.append((tu, pf.equity({k: v for k, v in px.items() if v == v})))
        log.append(entry)
        rp.prev_close = rp.bars.sort_values("time").groupby("symbol").close.last().to_dict()
    return {"bot": s.name, "trades": trades, "days": log, "portfolio": pf.to_json(),
            "curve": curve, "equity": curve[-1][1] if curve else pf.cash}


def compare(replayed: list[dict], live: pd.DataFrame, name: str, start: str, end: str) -> dict:
    """Match fills by (IST date, symbol, side). Returns matched / only_live / only_replay."""
    def key(t, sym, side):
        return (pd.Timestamp(t).tz_convert(IST).date().isoformat(), sym, side)
    lv = live[(live.strategy == name)]
    lv = lv[lv.t.dt.tz_convert(IST).dt.strftime("%Y-%m-%d").between(start, end)]
    L = {key(r.t, r.symbol, r.side): r for r in lv.itertuples()}
    R = {key(t["time"], t["symbol"], t["side"]): t for t in replayed if not t.get("injected")}
    out = {"matched": [], "only_live": [], "only_replay": []}
    for k in sorted(set(L) | set(R)):
        if k in L and k in R:
            out["matched"].append({"key": k, "live_px": float(L[k].price), "replay_px": R[k]["price"],
                                   "live_reason": L[k].reason, "replay_reason": R[k]["reason"]})
        elif k in L:
            out["only_live"].append({"key": k, "price": float(L[k].price), "reason": L[k].reason})
        else:
            out["only_replay"].append({"key": k, "price": R[k]["price"], "reason": R[k]["reason"]})
    return out


# ------------------------------------------------------------------ status / CLI

def status() -> list[dict]:
    rows = []
    for d in days():
        dd = day_dir(d)
        files = {p.name: p.stat().st_size for p in dd.iterdir() if p.is_file()}
        rows.append({"day": d, "screeners": sorted(f for f in files if f.startswith("screener_")),
                     "constituents": "constituents.json.gz" in files, "bars5m": "bars5m.csv.gz" in files,
                     "bars_complete": bars_complete(d) if "bars5m.csv.gz" in files else False,
                     "telegram": "telegram.jsonl.gz" in files, "bytes": sum(files.values())})
    return rows


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m engine.archive")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--slot")
    sub.add_parser("status")
    r = sub.add_parser("replay")
    r.add_argument("bot")
    r.add_argument("--start", required=True)
    r.add_argument("--end", required=True)
    r.add_argument("--policy", default="before", choices=["before", "nearest", "after"])
    r.add_argument("--compare", action="store_true", help="start from the live book and diff fills")
    a = ap.parse_args(argv)
    if a.cmd == "capture":
        print(json.dumps(capture(a.slot), indent=1))
    elif a.cmd == "status":
        st = status()
        for row in st:
            print(f"{row['day']}  {','.join(x[9:13] for x in row['screeners']) or '-':<16} "
                  f"cons={'y' if row['constituents'] else '-'} bars={'full' if row['bars_complete'] else ('part' if row['bars5m'] else '-')} "
                  f"tg={'y' if row['telegram'] else '-'} {row['bytes'] / 1024:,.0f} KB")
        total = sum(r_['bytes'] for r_ in st)
        print(f"{len(st)} sessions, {total / 1e6:.2f} MB, {total / max(len(st), 1) * 250 / 1e6:.0f} MB/year at this rate")
    elif a.cmd == "replay":
        start_pf = None
        live = load_trades(REPO / "state" / "trades.csv") if a.compare else None
        if a.compare:
            from .loader import load_strategies
            cap = float(load_strategies([a.bot])[0][0].capital)
            start_pf = portfolio_from_trades(a.bot, live, pd.Timestamp(f"{a.start} 00:00", tz=IST), cap)
            sp = REPO / "state" / "portfolios" / f"{a.bot}.json"
            # Trailing-stop levels are not in the trade log; take today's live ones. Exact only if
            # no held name made a new high between --start and now (else replay stops are too tight).
            if sp.exists():
                livepf = json.loads(sp.read_text(encoding="utf-8"))["positions"]
                for sym, p in start_pf.positions.items():
                    if sym in livepf:
                        p["sl"], p["trail_pct"] = livepf[sym]["sl"], livepf[sym]["trail_pct"]
        res = replay(a.bot, a.start, a.end, a.policy, start_pf=start_pf)
        for d in res["days"]:
            print(d)
        for t in res["trades"]:
            print(t["time"], t["symbol"], t["side"], t["qty"], t["price"], t["reason"])
        if a.compare:
            print(json.dumps(compare(res["trades"], live, a.bot, a.start, a.end), indent=1, default=str))


if __name__ == "__main__":
    main()
