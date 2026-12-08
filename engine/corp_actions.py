"""Corporate-action guard and bad-data halts for the live book.

Why: the live engine prices positions with unadjusted quotes (tv.quote), while `avg`, `sl`
and `tp` were set in pre-event rupees. On a split/bonus ex-date the quote falls by the
factor and the stop fires on a price move that never happened (TECHM 2:1, ex 30 Nov 2026).

What it does, per held symbol:
1. Daily detector: fetch the last ~30 daily bars twice from TradingView ("splits" adjusted
   and "none" raw). raw/adjusted is a step function: it changes only on an ex-date, by the
   event factor. TradingView anchors the adjusted series at the latest bar, so a ratio that
   is not 1 on the last bar means an event takes effect after it (i.e. today).
2. Classify: factor >= 1.5 and within 0.1% of p/q (q <= 10) -> split/bonus: rescale qty,
   avg, sl, tp (trail_pct is a percentage and stays). Anything else (rights, demergers,
   special adjustments, consolidations) -> freeze the position and alert a human.
3. Per-run halts (no extra requests): missing quote, stale quote, and an unexplained jump of
   more than GAP_HALT vs the previous raw close -> no exits/orders on that symbol this run.
4. Order value cap: reject any single order worth more than max_order_value.
"""
from __future__ import annotations

import json
import math
import re
import time
from datetime import date, datetime, timezone
from fractions import Fraction

import pandas as pd

RATIO_TOL = 0.0005     # 0.05%: raw/adj ratio is exact between events (measured noise: 0)
CLEAN_TOL = 0.001      # factor within 0.1% of a small fraction p/q
CLEAN_MAX_DEN = 10
MIN_RESCALE = 1.5
GAP_HALT = 0.30        # a >=1.5 split/bonus moves the raw price >=33%; worst real 1-day move seen 2023-26: 28%
STALE_MIN = 35         # logged-out NSE quotes are ~15 min late; allow 20 min more


# ------------------------------------------------------------------ detection

def ratio_series(adj: pd.DataFrame, raw: pd.DataFrame) -> pd.Series:
    j = adj[["close"]].join(raw[["close"]], lsuffix="_a", rsuffix="_n", how="inner").dropna()
    return j.close_n / j.close_a


def detect(adj: pd.DataFrame, raw: pd.DataFrame, today: date | None = None) -> list[tuple[date, float]]:
    """[(ex_date, factor)] where factor = shares after / shares before (2.0 for a 1:2 split).
    `today`: the session date the engine is running in. If the last bar is before today and
    its ratio is not 1, an event effective today is reported (pre-open / no bar yet)."""
    r = ratio_series(adj, raw)
    out = []
    prev = r.shift(1)
    for d, f in (prev / r).items():
        if pd.notna(f) and abs(f - 1) > RATIO_TOL:
            out.append((_as_date(d), float(f)))
    if len(r) and today is not None and _as_date(r.index[-1]) < today and abs(r.iloc[-1] - 1) > RATIO_TOL:
        out.append((today, float(r.iloc[-1])))
    return out


def classify(f: float) -> str:
    """'rescale' for a clean split/bonus factor >= 1.5, else 'freeze'."""
    if f < MIN_RESCALE * (1 - CLEAN_TOL):  # 1.4999999 from float division is still 1.5
        return "freeze"
    frac = Fraction(f).limit_denominator(CLEAN_MAX_DEN)
    return "rescale" if abs(float(frac) - f) <= CLEAN_TOL * f else "freeze"


def clean_factor(f: float) -> float:
    return float(Fraction(f).limit_denominator(CLEAN_MAX_DEN))


def _as_date(x) -> date:
    if isinstance(x, pd.Timestamp):
        return x.tz_convert("Asia/Kolkata").date() if x.tzinfo else x.date()
    if isinstance(x, datetime):
        return x.date()
    return x


def _opened_date(p: dict) -> date | None:
    try:
        t = pd.Timestamp(p.get("opened"))
        return (t.tz_localize("UTC") if t.tzinfo is None else t).tz_convert("Asia/Kolkata").date()
    except Exception:
        return None


# ------------------------------------------------------------------ applying

def apply_events(pf, sym: str, events: list[tuple[date, float]], raw_close_on: dict | None = None,
                 now: str = "") -> list[str]:
    """Apply detected events to one position, idempotently. Returns alert lines."""
    p = pf.positions.get(sym)
    if not p:
        return []
    opened = _opened_date(p)
    done = set(p.get("ca_applied", []))
    alerts = []
    for d, f in sorted(events):
        key = f"{d.isoformat()}:{f:.5f}"
        if key in done or (opened and opened >= d):  # bought on/after ex-date: already post-event prices
            continue
        kind = classify(f)
        if kind == "rescale":
            f = clean_factor(f)
            old = dict(p)
            exact = p["qty"] * f
            new_q = math.floor(exact + 1e-9)
            frac = exact - new_q
            if frac > 1e-9 and raw_close_on and raw_close_on.get(d):
                pf.cash += frac * raw_close_on[d]  # NSE sells fractional bonus entitlements, pays cash
            p["qty"] = new_q
            p["avg"] = p["avg"] / f
            for k in ("sl", "tp"):
                if p.get(k) is not None:
                    p[k] = p[k] / f
            alerts.append(f"{sym}: x{f:g} split/bonus ex {d}: qty {old['qty']:g}->{new_q:g}, "
                          f"avg {old['avg']:.2f}->{p['avg']:.2f}, sl {_fmt(old.get('sl'))}->{_fmt(p.get('sl'))}")
        else:
            p["frozen"] = {"since": now or d.isoformat(), "ex_date": d.isoformat(), "factor": round(f, 5),
                           "why": "price adjustment not a clean split/bonus (rights, demerger, special)"}
            alerts.append(f"{sym}: adjustment x{f:.4f} ex {d} is not a clean split/bonus. Position FROZEN "
                          f"(no stop/target/orders) until a human sets qty/avg/sl and deletes 'frozen'.")
        done.add(key)
    p["ca_applied"] = sorted(done)
    return alerts


def _fmt(x):
    return "-" if x is None else f"{x:.2f}"


# ------------------------------------------------------------------ per-run halts

def quote_meta(symbols: list[str]) -> dict[str, dict]:
    """close + timestamps from the scanner in one request (same endpoint as tv.quote)."""
    from . import tv
    return tv.scan(symbols, ["close", "time", "last_bar_update_time", "current_session"])


def halts(pf, quotes: dict[str, dict], prev_raw_close: dict[str, float], now: datetime,
          market_open: bool = True) -> dict[str, str]:
    """{symbol: reason} for held symbols that must not trade or hit stops this run."""
    out = {}
    for sym, p in pf.positions.items():
        if p.get("frozen"):
            out[sym] = "frozen: " + p["frozen"].get("why", "")
            continue
        q = quotes.get(sym) or {}
        px = q.get("close")
        if px is None or (isinstance(px, float) and math.isnan(px)) or px <= 0:
            out[sym] = "missing price"
            continue
        upd = q.get("last_bar_update_time")
        if market_open and upd and (now.timestamp() - upd) / 60 > STALE_MIN:
            out[sym] = f"stale price ({(now.timestamp() - upd) / 60:.0f} min old)"
            continue
        pc = prev_raw_close.get(sym)
        if pc and abs(px / pc - 1) > GAP_HALT:
            out[sym] = f"price {px:g} is {px / pc - 1:+.0%} vs previous close {pc:g}: possible unapplied corporate action"
    return out


def check_order_value(delta: float, price: float, cap: float | None) -> str | None:
    if cap and abs(delta) * price > cap:
        return f"order value {abs(delta) * price:,.0f} exceeds cap {cap:,.0f}"
    return None


# ------------------------------------------------------------------ live glue

def to_ist_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.index = [pd.Timestamp(i).tz_convert("Asia/Kolkata").date() for i in df.index]
    return out


def daily_guard(pf, today: date, fetch, now: str = "") -> tuple[list[str], dict[str, float]]:
    """Run once per session per bot. `fetch(symbol, adjustment, bars)` -> DataFrame indexed by
    IST date. Returns (alerts, {sym: last completed raw close before today})."""
    alerts, prev_close = [], {}
    for sym in list(pf.positions):
        if not re.match(r"^(NSE|BSE):", sym):
            continue
        try:
            adj, raw = fetch(sym, "splits", 30), fetch(sym, "none", 30)
        except Exception as e:
            alerts.append(f"{sym}: corporate-action check failed ({e}); stops still use raw quotes")
            continue
        raw_before = raw[[_as_date(i) < today for i in raw.index]]
        if len(raw_before):
            prev_close[sym] = float(raw_before.close.iloc[-1])
        closes = {_as_date(i): float(c) for i, c in raw.close.items()}
        on_ex = {}
        for d, _ in detect(adj, raw, today):
            on_ex[d] = closes.get(d)
        alerts += apply_events(pf, sym, detect(adj, raw, today), on_ex, now)
        # after a rescale, the gap check must compare against the post-event previous close
        for d, f in detect(adj, raw, today):
            if d == today and classify(f) == "rescale" and sym in prev_close:
                prev_close[sym] = prev_close[sym] / clean_factor(f)
    return alerts, prev_close
