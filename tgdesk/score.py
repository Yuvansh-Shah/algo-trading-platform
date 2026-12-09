"""Score Telegram channels: replay every parsed call against real prices after the post time.

    python -m tgdesk.score <handle> [...]        # writes data/telegram/scored/<handle>.json + prints summary

Rules (deliberately strict):
- The clock starts at the post time; posts outside market hours start at the next open.
- "above X" fills only if price trades above X after the post; ranges fill only if price comes into range.
- A call is "late" if, at the post time, price had already run >1% (equity) / >5% (options) past the entry.
- Exit at the first of stop-loss or first target; both in one bar counts as the stop. Otherwise time exit:
  intraday 15:15, BTST next close, swing 10 sessions, positional 40 sessions.
- Equity/futures use TradingView 15m bars. Options use NSE/BSE daily bhavcopy for the contract plus the
  underlying's 5m bars: option price after the post = day close + delta * (underlying move), kept inside the
  contract's real daily high/low, delta calibrated from that day's ranges.
"""
from __future__ import annotations

import io
import json
import math
import os
import sys
import zipfile
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("TV_CACHE_DIR", str(ROOT / "data" / "tvcache"))
from engine import tv  # noqa: E402

from . import collect, parse as P  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
DATA = ROOT / "data" / "telegram"
BHAV = ROOT / "data" / "bhav"
NSE_H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
         "Referer": "https://www.nseindia.com/"}
INDEX_TV = {"NIFTY": "NSE:NIFTY", "BANKNIFTY": "NSE:BANKNIFTY", "FINNIFTY": "NSE:CNXFINANCE",
            "MIDCPNIFTY": "NSE:NIFTY_MID_SELECT", "SENSEX": "BSE:SENSEX", "BANKEX": "BSE:BANKEX"}
BSE_UNDERLYINGS = {"SENSEX", "BANKEX"}
EQ_COST = {"intraday": 0.0014, "other": 0.0026}   # round trip incl. slippage (0.05/0.11% per side + 0.02% slip)
OPT_SLIP = 0.01                                    # options: 1% round-trip slippage on premium
HOLD = {"intraday": 0, "btst": 1, "swing": 10, "positional": 40}


# ------------------------------------------------------------------ reference data

_EQ = None
_NAMES: list = []
_STOP = {"LIMITED", "LTD", "THE", "AND", "INDIA", "INDIAN", "COMPANY", "CORPORATION", "INDUSTRIES", "OF", "&"}


def _norm(s: str) -> str:
    return " " + " ".join(w for w in "".join(ch if ch.isalnum() else " " for ch in s.upper()).split()) + " "


def equity_symbols() -> set[str]:
    global _EQ
    if _EQ is None:
        p = ROOT / "state" / "reference" / "nse_equity_list.csv"  # committed copy, so the cloud engine needs no download
        if not p.exists():
            r = requests.get("https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv", headers=NSE_H, timeout=30)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(r.content)
        df = pd.read_csv(p)
        _EQ = set(df.iloc[:, 0].astype(str).str.upper())
        for sym, name in zip(df.iloc[:, 0].astype(str).str.upper(), df.iloc[:, 1].astype(str)):
            words = [w for w in _norm(name).split() if w not in _STOP]
            key = " ".join(words[:2]) if len(words) >= 2 else (words[0] if words else "")
            if len(key) >= 5:
                _NAMES.append((f" {key} ", sym))
        _NAMES.sort(key=lambda x: -len(x[0]))
    return _EQ


def symbol_from_text(text: str) -> str | None:
    """Find a listed company by name (first two significant words) or by its ticker as a word."""
    equity_symbols()
    t = _norm(text)
    for key, sym in _NAMES:
        if key in t:
            return f"NSE:{sym}"
    return None


def resolve_equity(sym: str) -> str | None:
    s = sym.upper().replace(" ", "")
    eq = equity_symbols()
    if s in eq:
        return f"NSE:{s}"
    for cand in (s.replace("-", ""), s.replace("&", "_"), s + "LTD"):
        if cand in eq:
            return f"NSE:{cand}"
    starts = [e for e in eq if e.startswith(s[:6])] if len(s) >= 5 else []
    return f"NSE:{starts[0]}" if len(starts) == 1 else None


_BHAV: dict = {}


def bhav(day: date, bse: bool = False) -> pd.DataFrame | None:
    key = (day, bse)
    if key in _BHAV:
        return _BHAV[key]
    BHAV.mkdir(parents=True, exist_ok=True)
    d = day.strftime("%Y%m%d")
    path = BHAV / f"{'BSE' if bse else 'NSE'}_{d}.csv"
    if not path.exists():
        try:
            if bse:
                r = requests.get(f"https://www.bseindia.com/download/Bhavcopy/Derivative/BhavCopy_BSE_FO_0_0_0_{d}_F_0000.CSV",
                                 headers=NSE_H, timeout=40)
                content = r.content if r.ok and r.content[:6] == b"TradDt" else None
            else:
                r = requests.get(f"https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{d}_F_0000.csv.zip",
                                 headers=NSE_H, timeout=40)
                content = zipfile.ZipFile(io.BytesIO(r.content)).read(
                    zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0]) if r.ok and r.content[:2] == b"PK" else None
        except Exception:
            content = None
        if content is None:
            _BHAV[key] = None
            return None
        path.write_bytes(content)
    df = pd.read_csv(path, low_memory=False)
    df = df[df["OptnTp"].isin(["CE", "PE"])][["TckrSymb", "XpryDt", "StrkPric", "OptnTp", "OpnPric", "HghPric",
                                               "LwPric", "ClsPric", "NewBrdLotQty", "TtlTradgVol"]].copy()
    df["XpryDt"] = pd.to_datetime(df["XpryDt"]).dt.date
    _BHAV[key] = df
    return df


# ------------------------------------------------------------------ helpers

def ist(t: str) -> datetime:
    return datetime.fromisoformat(t).astimezone(IST)


def session_start(t: datetime) -> datetime:
    """First tradable moment at or after t (weekday 09:15-15:25 IST)."""
    d = t
    if d.time() > dtime(15, 25):
        d = (d + timedelta(days=1)).replace(hour=9, minute=15, second=0, microsecond=0)
    elif d.time() < dtime(9, 15):
        d = d.replace(hour=9, minute=15, second=0, microsecond=0)
    while d.weekday() >= 5:
        d = (d + timedelta(days=1)).replace(hour=9, minute=15, second=0, microsecond=0)
    return d


def horizon(c: dict) -> str:
    h = c.get("horizon")
    if h:
        return h
    return "intraday" if c["kind"] in ("option",) else "swing"


_BARS: dict = {}


def bars(sym: str, iv: str) -> pd.DataFrame:
    if (sym, iv) not in _BARS:
        df = tv.ohlcv(sym, iv, 5000)
        df.index = df.index.tz_convert(IST)
        _BARS[(sym, iv)] = df
    return _BARS[(sym, iv)]


def sessions_after(df: pd.DataFrame, start: datetime, n: int) -> datetime:
    days = sorted({d for d in df.index.date if d >= start.date()})
    last = days[min(n, len(days) - 1)] if days else start.date()
    return datetime.combine(last, dtime(15, 15), IST)


# ------------------------------------------------------------------ equity / futures

def score_equity(c: dict, posted: datetime, text: str = "") -> dict:
    eq = equity_symbols()
    u = c["underlying"].upper().replace(" ", "")
    sym = f"NSE:{u}" if u in eq else (symbol_from_text(text) or resolve_equity(c["underlying"]))
    if not sym:
        return {"status": "unknown_symbol"}
    try:
        df = bars(sym, "15m")
    except Exception as e:
        return {"status": f"no_data: {str(e)[:40]}"}
    t0 = session_start(posted)
    if t0 < df.index[0] or t0 > df.index[-1]:
        return {"status": "outside_data"}
    h = horizon(c)
    after = df[df.index >= t0]
    if after.empty:
        return {"status": "outside_data"}
    ref = df[df.index <= t0]
    px0 = float(ref.close.iloc[-1]) if len(ref) else float(after.open.iloc[0])
    buy = c["side"] == "BUY"
    lo, hi = c["entry_lo"], c["entry_hi"]
    if not 0.75 <= px0 / hi <= 1.33:
        return {"symbol": sym, "status": "symbol_mismatch", "px_at_post": round(px0, 2)}
    late = (px0 > hi * 1.01) if buy else (px0 < lo * 0.99)
    entry_deadline = after.index[0].replace(hour=15, minute=0) if h == "intraday" else sessions_after(df, t0, 2)
    fill_t, fill = None, None
    for t, b in after[after.index <= entry_deadline].iterrows():
        if c["entry_mode"] == "above":
            if b.high >= hi:
                fill_t, fill = t, max(hi, b.open)
                break
        elif c["entry_mode"] == "below":
            if b.low <= lo:
                fill_t, fill = t, min(lo, b.open)
                break
        else:  # at / range: limit order at the far side of the range
            if buy and b.low <= hi:
                fill_t, fill = t, min(hi, b.open)
                break
            if not buy and b.high >= lo:
                fill_t, fill = t, max(lo, b.open)
                break
    base = {"symbol": sym, "px_at_post": round(px0, 2), "late": bool(late), "horizon": h}
    if fill is None:
        return {**base, "status": "not_triggered"}
    t1_ = c["targets"][0] if c["targets"] else None
    if (buy and (fill > hi * 1.02 or (t1_ and fill >= t1_))) or (not buy and (fill < lo * 0.98 or (t1_ and fill <= t1_))):
        return {**base, "status": "late_skip", "fill_would_be": round(fill, 2)}
    sl, t1 = c.get("sl"), (c["targets"][0] if c["targets"] else None)
    if sl is not None and ((buy and fill <= sl) or (not buy and fill >= sl)):
        # price already through the stop when the order would fill: a follower would not take it
        return {**base, "status": "sl_skip", "fill_would_be": round(fill, 2)}
    end = fill_t.replace(hour=15, minute=15) if h == "intraday" else sessions_after(df, fill_t, HOLD.get(h, 10))
    exit_px, why, exit_t = None, "time", None
    path = df[(df.index > fill_t) & (df.index <= end)]
    for t, b in path.iterrows():
        hit_sl = sl is not None and ((b.low <= sl) if buy else (b.high >= sl))
        hit_t = t1 is not None and ((b.high >= t1) if buy else (b.low <= t1))
        if hit_sl:  # a gap through the stop exits at the open, not at the stop
            exit_px, why, exit_t = (min(sl, b.open) if buy else max(sl, b.open)), "sl", t
            break
        if hit_t:
            exit_px, why, exit_t = t1, "target", t
            break
    if exit_px is None:
        if path.empty:
            return {**base, "status": "open"}
        exit_px, exit_t = float(path.close.iloc[-1]), path.index[-1]
    gross = (exit_px / fill - 1) if buy else (fill / exit_px - 1)
    cost = EQ_COST["intraday" if h == "intraday" else "other"]
    return {**base, "status": "closed", "fill": round(fill, 2), "fill_time": fill_t.isoformat(), "exit": round(exit_px, 2),
            "exit_time": exit_t.isoformat(), "why": why, "ret": round(gross - cost, 5), "ret_gross": round(gross, 5)}


# ------------------------------------------------------------------ options

def _contract(c: dict, day: date):
    und = c["underlying"]
    df = bhav(day, bse=und in BSE_UNDERLYINGS)
    if df is None:
        return None
    rows = df[(df.TckrSymb == und) & (df.StrkPric == c["strike"]) & (df.OptnTp == c["opt"]) & (df.XpryDt >= day)]
    if c.get("expiry_date"):
        exact = rows[rows.XpryDt == date.fromisoformat(c["expiry_date"])]
        if len(exact):
            return exact.iloc[0]
    if c.get("expiry"):
        mon = datetime.strptime(c["expiry"][2:], "%b").month
        sel = rows[[x.month == mon for x in rows.XpryDt]]
        rows = sel if len(sel) else rows
    if rows.empty:
        return None
    return rows.sort_values("XpryDt").iloc[0]


def score_option(c: dict, posted: datetime) -> dict:
    und = c["underlying"]
    usym = INDEX_TV.get(und) or resolve_equity(und)
    if not usym:
        return {"status": "unknown_symbol"}
    t0 = session_start(posted)
    day = t0.date()
    row = _contract(c, day)
    if row is None:
        return {"status": "no_contract_data"}
    try:
        u = bars(usym, "5m")
    except Exception as e:
        return {"status": f"no_data: {str(e)[:40]}"}
    uday = u[u.index.date == day]
    if uday.empty:
        return {"status": "outside_data"}
    oH, oL, oC = float(row.HghPric), float(row.LwPric), float(row.ClsPric)
    if oH <= 0:
        return {"status": "no_trades_in_contract"}
    if not (0.4 * oL <= c["entry_hi"] <= 2.5 * oH):
        return {"status": "price_mismatch", "contract": f"{und} {row.XpryDt} {c['strike']:g}{c['opt']}", "day_hi": oH, "day_lo": oL}
    delta = max(0.05, min(1.0, (oH - oL) / max(1e-9, float(uday.high.max() - uday.low.min()))))
    sgn = 1 if c["opt"] == "CE" else -1
    uclose = float(uday.close.iloc[-1])
    model = lambda ux: min(oH, max(oL, oC + sgn * delta * (ux - uclose)))
    path = uday[uday.index >= t0]
    if path.empty:
        return {"status": "outside_data"}
    ref = uday[uday.index <= t0]
    p0 = model(float(ref.close.iloc[-1]) if len(ref) else float(path.open.iloc[0]))
    lo, hi = c["entry_lo"], c["entry_hi"]
    late = p0 > hi * 1.05
    h = horizon(c)
    fill_t, fill = None, None
    for t, b in path.iterrows():
        if t.time() > dtime(15, 0):
            break
        ph, pl = (model(b.high), model(b.low)) if sgn > 0 else (model(b.low), model(b.high))
        if c["entry_mode"] == "above" and ph >= hi:
            po = model(b.open)
            fill_t, fill = t, max(hi, po if po == po else hi)  # already above the trigger -> buy at market
            break
        if c["entry_mode"] in ("at", "range") and pl <= hi:
            fill_t, fill = t, min(hi, max(pl, lo * 0.97))
            break
    lot = int(row.NewBrdLotQty) if row.NewBrdLotQty == row.NewBrdLotQty else 0
    base = {"contract": f"{und} {row.XpryDt} {c['strike']:g}{c['opt']}", "lot": lot, "px_at_post": round(p0, 2),
            "late": bool(late), "horizon": h, "day_hi": oH, "day_lo": oL, "delta_est": round(delta, 3)}
    if fill is None:
        return {**base, "status": "not_triggered"}
    sl, t1 = c.get("sl"), (c["targets"][0] if c["targets"] else None)
    if fill > hi * 1.05 or (t1 and fill >= t1):
        return {**base, "status": "late_skip", "fill_would_be": round(fill, 2)}
    exit_px, why, exit_t = None, "time", None
    for t, b in path[path.index > fill_t].iterrows():
        if t.time() > dtime(15, 15):
            break
        ph, pl = (model(b.high), model(b.low)) if sgn > 0 else (model(b.low), model(b.high))
        if sl is not None and pl <= sl:
            exit_px, why, exit_t = sl, "sl", t
            break
        if t1 is not None and ph >= t1:
            exit_px, why, exit_t = t1, "target", t
            break
    if exit_px is None:
        if h in ("btst", "swing", "positional"):
            nd = _contract({**c, "expiry": None}, day + timedelta(days=1)) if False else None
        last = path[path.index.time <= dtime(15, 15)]
        exit_px, exit_t = model(float(last.close.iloc[-1])), last.index[-1]
    # daily-only bounds for transparency
    best = "win" if (t1 and oH >= t1) else ("loss" if (sl and oL <= sl) else "flat")
    worst = "loss" if (sl and oL <= sl) else ("win" if (t1 and oH >= t1) else "flat")
    prem_in, prem_out = fill * lot, exit_px * lot
    charges = 40 + 0.001 * prem_out + 0.000356 * (prem_in + prem_out) + 0.18 * (40 + 0.000356 * (prem_in + prem_out)) \
        + 0.00003 * prem_in
    gross = exit_px / fill - 1
    net = gross - OPT_SLIP - (charges / prem_in if prem_in else 0)
    return {**base, "status": "closed", "fill": round(fill, 2), "fill_time": fill_t.isoformat(), "exit": round(exit_px, 2),
            "exit_time": exit_t.isoformat(), "why": why, "ret": round(net, 5), "ret_gross": round(gross, 5),
            "rs_per_lot": round(prem_out - prem_in - charges - OPT_SLIP * prem_in, 0), "premium_per_lot": round(prem_in, 0),
            "daily_bound_best": best, "daily_bound_worst": worst}


# ------------------------------------------------------------------ channel

def load_posts(handle: str) -> list[dict]:
    p = DATA / "raw" / f"{handle}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def score_channel(handle: str, since: str = "2026-09-01") -> dict:
    posts = [p for p in load_posts(handle) if p["time"] >= since]
    calls, claims_win, claims_loss, promo, seen = [], 0, 0, 0, []
    for p in posts:
        txt = p.get("text") or ""
        if P.is_promo(txt):
            promo += 1
        c = P.parse(txt)
        if c is None:
            f = P.followup(txt)
            claims_win += f == "claims_win"
            claims_loss += f == "claims_loss"
            continue
        if c["side"] != "BUY" and c["kind"] == "option":
            continue  # option selling calls are rare; skip
        posted = ist(p["time"])
        # reposts / "ACTIVE" / "target hit" edits repeat the original call: keep only the first
        sig = (c["underlying"], c.get("strike"), c.get("opt"), c["entry_lo"], c["entry_hi"])
        if any(k == sig and (posted - t) < timedelta(days=3) for k, t in seen):
            continue
        seen.append((sig, posted))
        try:
            r = score_option(c, posted) if c["kind"] == "option" else score_equity(c, posted, txt)
        except Exception as e:
            r = {"status": f"error: {str(e)[:60]}"}
        calls.append({"id": p["id"], "time": posted.isoformat(), "text": txt[:200], "call": c, **r})
    ids = sorted(p["id"] for p in posts)
    missing = (ids[-1] - ids[0] + 1 - len(ids)) if len(ids) > 1 else 0
    out = {"handle": handle, "posts": len(posts), "since": since, "calls": calls, "claims_win": claims_win,
           "claims_loss": claims_loss, "promo_posts": promo, "missing_ids": missing,
           "first": posts[0]["time"] if posts else None, "last": posts[-1]["time"] if posts else None}
    out["summary"] = summarize(out)
    (DATA / "scored").mkdir(parents=True, exist_ok=True)
    (DATA / "scored" / f"{handle}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return out


def simulate(calls: list[dict], capital: float = 50_000, max_open: int = 5) -> dict:
    """Follow calls like a real Rs 50k account: at most `max_open` positions at once, equity calls get 20% of
    equity, option calls 1 lot (skipped if the lot costs more than 40% of equity or cash is short)."""
    events = sorted((c for c in calls if c.get("status") == "closed"), key=lambda c: c["fill_time"])
    eq, cash, peak, mdd, taken, skipped_cash, skipped_full = capital, capital, capital, 0.0, 0, 0, 0
    open_pos: list[tuple[str, float, float]] = []  # (exit_time, cash_used, pnl)

    def settle(until: str):
        nonlocal eq, cash, peak, mdd
        for pos in sorted([p for p in open_pos if p[0] <= until]):
            open_pos.remove(pos)
            cash += pos[1] + pos[2]
            eq += pos[2]
            peak = max(peak, eq)
            mdd = min(mdd, eq / peak - 1)

    for c in events:
        settle(c["fill_time"])
        if len(open_pos) >= max_open:
            skipped_full += 1
            continue
        if c["call"]["kind"] == "option":
            used = c.get("premium_per_lot") or 0
            if not used or used > 0.4 * eq or used > cash:
                skipped_cash += 1
                continue
            pnl = c.get("rs_per_lot", 0)
        else:
            used = min(0.2 * eq, cash)
            if used < 1000:
                skipped_cash += 1
                continue
            pnl = used * c["ret"]
        cash -= used
        open_pos.append((c["exit_time"], used, pnl))
        taken += 1
    settle("9999")
    return {"end_equity": round(eq), "return_pct": float(round((eq / capital - 1) * 100, 1)),
            "max_dd_pct": float(round(mdd * 100, 1)), "trades": taken, "skipped_full": skipped_full,
            "skipped_unaffordable": skipped_cash}


def summarize(o: dict) -> dict:
    cs = o["calls"]
    closed = [c for c in cs if c.get("status") == "closed"]
    trig = [c for c in cs if c.get("status") in ("closed", "open")]
    wins = [c for c in closed if c["ret"] > 0]
    late = [c for c in cs if c.get("late")]
    kinds = pd.Series([c["call"]["kind"] for c in cs]).value_counts().to_dict() if cs else {}
    s = {
        "calls_parsed": len(cs), "kinds": kinds, "scorable": len([c for c in cs if c.get("status") in ("closed", "open", "not_triggered")]),
        "triggered": len(trig), "closed": len(closed),
        "win_rate": round(100 * len(wins) / len(closed), 1) if closed else None,
        "avg_ret_pct": round(100 * sum(c["ret"] for c in closed) / len(closed), 2) if closed else None,
        "median_ret_pct": round(100 * float(pd.Series([c["ret"] for c in closed]).median()), 2) if closed else None,
        "late_pct": round(100 * len(late) / len(cs), 1) if cs else None,
        "sl_hidden_pct": round(100 * sum(c["call"].get("sl_hidden", False) for c in cs) / len(cs), 1) if cs else None,
        "claims_win": o["claims_win"], "claims_loss": o["claims_loss"],
        "promo_share_pct": round(100 * o["promo_posts"] / max(1, o["posts"]), 1),
        "deleted_share_pct": round(100 * o["missing_ids"] / max(1, o["posts"] + o["missing_ids"]), 1),
        "status_counts": pd.Series([c.get("status", "?")[:20] for c in cs]).value_counts().to_dict() if cs else {},
    }
    s["sim"] = simulate(cs)
    return s


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for h in sys.argv[1:]:
        o = score_channel(h)
        s = o["summary"]
        print(f"{h:28} posts={o['posts']:4} calls={s['calls_parsed']:3} closed={s['closed']:3} win={s['win_rate']} "
              f"avg={s['avg_ret_pct']}% late={s['late_pct']}% sim={s['sim']}", flush=True)


if __name__ == "__main__":
    main()
