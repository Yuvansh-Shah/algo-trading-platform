"""Data and guard rails for the Claude analyst bot (see claude/ANALYST.md).

    python -m engine.analyst snapshot          # writes analyst/snapshot.md + analyst/current_run.json
    python -m engine.analyst stock NSE:TCS     # deeper look at one stock (technicals, bars, news)
    python -m engine.analyst check             # validates this run's signals + decision log

Everything here uses TradingView's public, logged-out endpoints: no account is touched.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from . import markets, ta, tv
from .bots import NIFTY50
from .loader import ROOT

BOT = "claude_analyst"
PRIVATE = __import__("os").environ.get("ENGINE_PRIVATE") == "1"  # spare PC: keep picks out of the public repo
BASE = ROOT / "private" if PRIVATE else ROOT
SIG_PREFIX = "private/" if PRIVATE else ""
IST = ZoneInfo("Asia/Kolkata")
ADIR = ROOT / "analyst"
RUN_FILE = ADIR / "current_run.json"
MAX_POSITIONS = 4
MAX_PCT = 25

SCAN_COLS = ["name", "close", "change", "Perf.W", "Perf.1M", "Perf.3M", "Recommend.All", "Recommend.All|1W",
             "RSI", "EMA20", "EMA50", "SMA200", "price_52_week_high", "earnings_release_next_date"]


def _fmt_date(epoch) -> str:
    try:
        return datetime.fromtimestamp(float(epoch), IST).strftime("%d %b")
    except (TypeError, ValueError):
        return "-"


def _news_lines(sym: str, n: int, days: int = 5) -> list[str]:
    try:
        return [f"  - {x['time'].astimezone(IST).strftime('%d %b %H:%M')} {x['source']}: {x['title']}"
                for x in tv.news(sym, n, days)]
    except Exception as e:
        return [f"  - (news unavailable: {e})"]


def _portfolio() -> dict:
    p = BASE / "state" / "portfolios" / f"{BOT}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"initial": 50000.0, "cash": 50000.0, "positions": {}}


def snapshot() -> int:
    now = datetime.now(IST)
    run_id = now.strftime("%Y%m%d-%H%M")
    ADIR.mkdir(exist_ok=True)
    (ADIR / "decisions").mkdir(exist_ok=True)
    pf = _portfolio()
    held = list(pf["positions"])

    nifty = tv.ohlcv("NSE:NIFTY", "1D", 260)
    c = nifty.close
    e20, e50, s200 = ta.ema(c, 20).iloc[-1], ta.ema(c, 50).iloc[-1], ta.sma(c, 200).iloc[-1]
    nrate = tv.scan(["NSE:NIFTY"], ["Recommend.All", "Recommend.All|1W"]).get("NSE:NIFTY", {})

    board = tv.scan(sorted(set(NIFTY50 + held)), SCAN_COLS)
    df = pd.DataFrame([{"symbol": s, **v} for s, v in board.items()])
    for col in ("Recommend.All", "Recommend.All|1W", "Perf.3M"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["score"] = df["Recommend.All"].fillna(0) + df["Recommend.All|1W"].fillna(0) + \
        df["Perf.3M"].rank(pct=True).fillna(0) * 0.5
    df["from_high"] = (df.close / df.price_52_week_high - 1) * 100
    cands = df[~df.symbol.isin(held)].sort_values("score", ascending=False).head(12)

    prices = {r.symbol: r.close for r in df.itertuples()}
    equity = pf["cash"] + sum(p["qty"] * prices.get(s, p["avg"]) for s, p in pf["positions"].items())
    L = [f"# Analyst snapshot {now:%a %d %b %Y %H:%M} IST",
         "",
         "Prices are TradingView logged-out data, about 15 minutes delayed during market hours.",
         "",
         "## Market",
         f"- NIFTY {c.iloc[-1]:,.0f} | 5-day {c.iloc[-1] / c.iloc[-6] - 1:+.1%} | 1-month {c.iloc[-1] / c.iloc[-22] - 1:+.1%}",
         f"- vs EMA20 {c.iloc[-1] / e20 - 1:+.1%}, EMA50 {c.iloc[-1] / e50 - 1:+.1%}, SMA200 {c.iloc[-1] / s200 - 1:+.1%}",
         f"- TradingView rating: daily {nrate.get('Recommend.All', 0):+.2f}, weekly {nrate.get('Recommend.All|1W', 0):+.2f} "
         f"(+0.5 strong buy, -0.5 strong sell)",
         "- Market headlines:", *_news_lines("NSE:NIFTY", 6, 3),
         "",
         f"## Your book ({BOT})",
         f"- Equity Rs {equity:,.0f} | cash Rs {pf['cash']:,.0f} | started Rs {pf['initial']:,.0f} "
         f"({equity / pf['initial'] - 1:+.1%}) | {len(held)} of {MAX_POSITIONS} slots used"]
    for s, p in pf["positions"].items():
        r = board.get(s, {})
        px = prices.get(s, p["avg"])
        opened = datetime.fromisoformat(p["opened"]).astimezone(IST)
        L += [f"- {s}: {p['qty']:g} @ {p['avg']:,.2f}, now {px:,.2f} ({px / p['avg'] - 1:+.1%}), held "
              f"{(now - opened).days}d, stop {p.get('sl') or 0:,.2f}, rating 1D {r.get('Recommend.All') or 0:+.2f} / "
              f"1W {r.get('Recommend.All|1W') or 0:+.2f}, RSI {r.get('RSI') or 0:.0f}, "
              f"next results {_fmt_date(r.get('earnings_release_next_date'))}",
              *_news_lines(s, 4)]
    if not held:
        L.append("- No open positions.")
    L += ["",
          "## Strongest NIFTY 50 names you don't hold (ranked by TradingView daily + weekly rating and 3M return)",
          "",
          "| Symbol | Close | Day | 1W | 1M | 3M | Rating 1D | 1W | RSI | vs EMA50 | vs 52w high | Next results |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    num = lambda v, f: format(v, f) if isinstance(v, (int, float)) and v == v else "-"
    for r in cands.to_dict("records"):
        L.append(f"| {r['symbol']} | {num(r['close'], ',.2f')} | {num(r['change'], '+.1f')}% | "
                 f"{num(r['Perf.W'], '+.1f')}% | {num(r['Perf.1M'], '+.1f')}% | {num(r['Perf.3M'], '+.1f')}% | "
                 f"{num(r['Recommend.All'], '+.2f')} | {num(r['Recommend.All|1W'], '+.2f')} | {num(r['RSI'], '.0f')} | "
                 f"{num((r['close'] / r['EMA50'] - 1) * 100, '+.1f')}% | {num(r['from_high'], '+.1f')}% | "
                 f"{_fmt_date(r['earnings_release_next_date'])} |")
    L += ["", "## Headlines for the top 6 candidates"]
    for sym in cands.symbol.head(6):
        L += [f"- {sym}", *_news_lines(sym, 3)]
    L += ["", f"Run id: {run_id}. Write signals to {SIG_PREFIX}signals/inbox/analyst-{run_id}.json and the decision log to "
              f"analyst/decisions/{run_id}.md."]
    (ADIR / "snapshot.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    RUN_FILE.write_text(json.dumps({
        "run_id": run_id, "created": now.isoformat(),
        "signals": f"{SIG_PREFIX}signals/inbox/analyst-{run_id}.json", "log": f"analyst/decisions/{run_id}.md",
        "held": held, "market_open_today": markets.in_hours("NSE") and markets.is_open("NSE"),
    }, indent=2), encoding="utf-8")
    print(f"snapshot written: analyst/snapshot.md (run {run_id}, {len(held)} held, {len(cands)} candidates)")
    return 0


def stock(sym: str) -> int:
    t = tv.technicals(sym, "1D")
    h = tv.technicals(sym, "1h")
    bars = tv.ohlcv(sym, "1D", 60)
    ex = tv.scan([sym], ["earnings_release_next_date", "earnings_release_date", "price_52_week_high",
                         "price_52_week_low", "market_cap_basic", "price_earnings_ttm"]).get(sym, {})
    keys = ["rating", "Recommend.All", "RSI", "MACD.macd", "MACD.signal", "ADX", "EMA20", "EMA50", "SMA200",
            "BB.upper", "BB.lower", "ATR", "close"]
    print(f"# {sym}")
    print("Daily:  " + ", ".join(f"{k} {t.get(k):.2f}" if isinstance(t.get(k), float) else f"{k} {t.get(k)}" for k in keys))
    print("Hourly: " + ", ".join(f"{k} {h.get(k):.2f}" if isinstance(h.get(k), float) else f"{k} {h.get(k)}" for k in keys[:5]))
    print(f"52w high {ex.get('price_52_week_high')}, low {ex.get('price_52_week_low')}, P/E {ex.get('price_earnings_ttm')}, "
          f"last results {_fmt_date(ex.get('earnings_release_date'))}, next results {_fmt_date(ex.get('earnings_release_next_date'))}")
    print("Last 15 daily closes: " + ", ".join(f"{v:,.1f}" for v in bars.close.tail(15)))
    print("Headlines (10 days):")
    print("\n".join(_news_lines(sym, 10, 10)))
    return 0


def check() -> int:
    """Validate the signals file Claude wrote. Exit 0 = safe to commit, 1 = problem (nothing committed)."""
    if not RUN_FILE.exists():
        print("no current run: run `snapshot` first"); return 1
    run = json.loads(RUN_FILE.read_text(encoding="utf-8"))
    sig_path, log_path = ROOT / run["signals"], ROOT / run["log"]
    if not log_path.exists():
        print(f"missing decision log {run['log']}"); return 1
    if not sig_path.exists():
        print("no signals this run (that's allowed): only the decision log will be committed"); return 0
    try:
        sigs = json.loads(sig_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"signals file is not valid JSON: {e}"); return 1
    sigs = sigs if isinstance(sigs, list) else [sigs]
    held = set(run["held"])
    problems, buys = [], 0
    end_of_day = datetime.now(IST).replace(hour=15, minute=25, second=0, microsecond=0).astimezone(timezone.utc)
    for i, s in enumerate(sigs):
        s.setdefault("strategy", BOT)
        s.setdefault("expires", end_of_day.isoformat().replace("+00:00", "Z"))
        act, sym = str(s.get("action", "")).lower(), s.get("symbol", "")
        if s["strategy"] != BOT:
            problems.append(f"#{i}: strategy must be {BOT}")
        if act not in ("buy", "close"):
            problems.append(f"#{i}: action must be buy or close (long only), got {act!r}")
        if not sym.startswith("NSE:"):
            problems.append(f"#{i}: symbol must be NSE:TICKER, got {sym!r}")
        if act == "close" and sym not in held:
            problems.append(f"#{i}: close {sym} but it is not held")
        if act == "buy":
            buys += 1
            if sym in held:
                problems.append(f"#{i}: {sym} is already held")
            if not 0 < float(s.get("pct", 0)) <= MAX_PCT:
                problems.append(f"#{i}: buy needs pct between 1 and {MAX_PCT}")
            if not (s.get("trail_pct") or s.get("sl_pct")):
                problems.append(f"#{i}: buy needs trail_pct or sl_pct")
        if not s.get("reason"):
            problems.append(f"#{i}: reason is required")
    closes = sum(1 for s in sigs if str(s.get("action")).lower() == "close")
    if len(held) - closes + buys > MAX_POSITIONS:
        problems.append(f"would hold {len(held) - closes + buys} positions, max is {MAX_POSITIONS}")
    if problems:
        print("signals rejected:\n  " + "\n  ".join(problems)); return 1
    sig_path.write_text(json.dumps(sigs, indent=2), encoding="utf-8")
    print(f"ok: {len(sigs)} signal(s) - " + ", ".join(f"{s['action']} {s['symbol']}" for s in sigs))
    return 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = argv if argv is not None else sys.argv[1:]
    if a[:1] == ["snapshot"]:
        return snapshot()
    if a[:1] == ["stock"] and len(a) == 2:
        return stock(a[1])
    if a[:1] == ["check"]:
        return check()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
