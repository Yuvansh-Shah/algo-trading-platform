"""Engine entry point: `python -m engine.run` (GitHub Actions calls this every 15 min).

For each bot: skip if its market is closed -> manage stops/targets -> intraday square-off
-> call on_bar() if a new bar has closed -> record equity. Then write STATUS.md + dashboard.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import traceback
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from . import corp_actions, markets, notify, report, tv
from .broker import LiveForwarder, PaperBroker, Portfolio, fee_pct_for
from .loader import ROOT, load_strategies
from .strategy import INTERVAL_MIN, Context, Strategy

# ENGINE_PRIVATE=1 (spare PC): private bots (Telegram desk, Claude analyst) keep their books in the gitignored
# private/ folder, read config.private.yaml on top of config.yaml, and never write the public report.
PRIVATE = os.environ.get("ENGINE_PRIVATE") == "1"
BASE = ROOT / "private" if PRIVATE else ROOT
STATE = BASE / "state"
INBOX = BASE / "signals" / "inbox"
PROCESSED = BASE / "signals" / "processed"
TRADE_FIELDS = ["time", "strategy", "symbol", "side", "qty", "price", "fee", "pnl",
                "position_after", "kind", "reason", "live"]


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def load_config() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8")) or {}
    priv = ROOT / "config.private.yaml"
    if PRIVATE and priv.exists():
        extra = yaml.safe_load(priv.read_text(encoding="utf-8")) or {}
        cfg.setdefault("strategies", {}).update(extra.pop("strategies", {}) or {})
        cfg.update(extra)
    return cfg


def market_for(s: Strategy) -> str:
    return s.market or (markets.market_of_symbol(s.symbols[0]) if s.symbols else "NSE")


def bar_key(s: Strategy, market: str, now: datetime) -> str | None:
    """Identifier of the latest *closed* bar period; None = not due yet today (daily bots)."""
    mins = INTERVAL_MIN[s.interval]
    if mins < 1440:
        return str(int(now.timestamp() // 60 // mins))
    sess = markets.SESSIONS[market]
    local = now.astimezone(ZoneInfo(sess.tz))
    run_at = s.run_at or ("00:05" if sess.always_open else
                          f"{(sess.close.hour * 60 + sess.close.minute - 25) // 60:02d}:"
                          f"{(sess.close.hour * 60 + sess.close.minute - 25) % 60:02d}")
    hh, mm = map(int, run_at.split(":"))
    if (local.hour, local.minute) < (hh, mm):
        return None
    if mins == 1440:
        return local.date().isoformat()
    if mins == 10080:
        return f"{local.isocalendar()[0]}-W{local.isocalendar()[1]}" if local.weekday() >= 4 else None
    return f"{local.year}-{local.month}"


def load_signals() -> dict[str, list]:
    by_strategy: dict[str, list] = {}
    now = datetime.now(timezone.utc)
    for f in sorted(INBOX.glob("*.json")):
        raw = load_json(f, None)
        items = raw if isinstance(raw, list) else [raw] if raw else []
        for sig in items:
            exp = sig.get("expires")
            try:
                if exp and datetime.fromisoformat(exp.replace("Z", "+00:00")) < now:
                    continue
            except ValueError:
                pass
            sig["_file"] = f.name
            by_strategy.setdefault(sig.get("strategy", "external_signals"), []).append(sig)
    return by_strategy


def archive_signals(consumed_by: set[str], by_strategy: dict[str, list]):
    """Move an inbox file out once every signal in it was read (or expired/unaddressed)."""
    pending = {sig["_file"] for strat, sigs in by_strategy.items()
               if strat not in consumed_by for sig in sigs}
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for f in INBOX.glob("*.json"):
        if f.name not in pending:
            shutil.move(str(f), PROCESSED / f.name)


def append_trades(trades: list[dict]):
    if not trades:
        return
    path = STATE / "trades.csv"
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=TRADE_FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerows(trades)


def append_equity(rows: list[tuple]):
    if not rows:
        return
    path = STATE / "equity.csv"
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["time", "strategy", "equity", "cash", "open_positions"])
        w.writerows(rows)


def fmt_trade(t: dict) -> str:
    pnl = f" | P&L {t['pnl']:+,.0f}" if t.get("pnl") and abs(t["pnl"]) > t["fee"] else ""
    return f"{t['side']} {t['qty']:g} {t['symbol']} @ {t['price']:,.2f}{pnl} ({t['reason']})"


def local_day(market: str) -> str:
    return markets.local_now(market).date().isoformat()


def corporate_actions_check(pf, today, stamp):
    fetch = lambda sym, adj, bars: corp_actions.to_ist_dates(tv.ohlcv(sym, "1D", bars, adjustment=adj))
    return corp_actions.daily_guard(pf, today, fetch, stamp)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated bot names to run")
    ap.add_argument("--force", action="store_true", help="run on_bar now, ignoring market hours/schedule")
    args = ap.parse_args(argv)

    cfg = load_config()
    now = datetime.now(timezone.utc)
    stamp = now.isoformat(timespec="seconds")
    only = [x.strip() for x in args.only.split(",")] if args.only else None
    strategies, load_errors = load_strategies(only)
    runtime = load_json(STATE / "runtime.json", {})
    signals = load_signals()
    consumed: set[str] = set()
    all_trades, equity_rows, messages = [], [], []
    overrides = cfg.get("strategies") or {}
    notify_trades = cfg.get("notify", {}).get("trades", True)

    for err in load_errors:
        print(err)
        messages.append(("Strategy file error", err.splitlines()[0]))

    for s in strategies:
        o = overrides.get(s.name) or {}
        enabled = o.get("enabled", s.enabled)
        pf_path = STATE / "portfolios" / f"{s.name}.json"
        if not enabled:
            # retired bot: stays on the leaderboard (marked retired); open positions get closed
            if pf_path.exists():
                runtime.setdefault(s.name, {})["retired"] = True
                if not load_json(pf_path, {}).get("positions"):
                    continue
            else:
                continue
        else:
            runtime.setdefault(s.name, {}).pop("retired", None)
        for k in ("capital", "interval", "symbols", "intraday", "live", "run_at"):
            if k in o:
                setattr(s, k, o[k])
        market = market_for(s)
        rt = runtime.setdefault(s.name, {})
        pf = (Portfolio.from_json(load_json(pf_path, {})) if pf_path.exists()
              else Portfolio(s.name, float(s.capital), float(s.capital)))
        trades: list[dict] = []
        live = LiveForwarder(cfg.get("live")) if (s.live and cfg.get("live", {}).get("enabled")) else None
        sched = cfg.get("fee_schedule") if market in ("NSE", "BSE") else None  # e.g. "zerodha"
        broker = PaperBroker(pf, fee_pct_for(s, market, cfg), cfg.get("slippage_pct", 0.02),
                             s.allow_short, trades, live, fee_schedule=sched, intraday=bool(s.intraday))
        ctx = Context(s, broker, market, signals=signals.get(s.name, []),
                      notifier=lambda m, t: notify.send(m, t))

        rt["market"], rt["interval"] = market, s.interval
        rt["style"] = s.style
        rt["description"] = s.description or (s.__doc__ or "").strip().splitlines()[0] if (s.description or s.__doc__) else ""
        is_open = markets.is_open(market)
        if not is_open and not args.force:
            if s.intraday and pf.positions:  # left open by a missed run -> flatten at next chance
                rt["note"] = "intraday positions pending square-off at next open"
            save_json(pf_path, pf.to_json())
            continue
        broker.max_order_value = (cfg.get("risk") or {}).get("max_order_value_x_capital", 1.2) * float(s.capital)
        try:
            when = stamp
            # 0) corporate actions + bad-data halts (NSE/BSE only)
            if pf.positions and market in ("NSE", "BSE"):
                today = markets.local_now(market).date()
                if rt.get("ca_checked") != today.isoformat():
                    alerts, prev = corporate_actions_check(pf, today, stamp)
                    rt["ca_checked"], rt["prev_raw_close"] = today.isoformat(), prev
                    messages += [("Corporate action", a) for a in alerts]
                meta_q = corp_actions.quote_meta(list(pf.positions))
                broker.blocked = corp_actions.halts(pf, meta_q, rt.get("prev_raw_close") or {}, now, is_open)
                for sym, why in broker.blocked.items():
                    if rt.setdefault("halt_alerted", {}).get(sym) != local_day(market):
                        messages.append((f"{s.name}: {sym} halted", why))
                        rt["halt_alerted"][sym] = local_day(market)
                    if "corporate action" in why:
                        rt.pop("ca_checked", None)  # TradingView may publish the adjustment later today
            # 1) stops / targets / trailing stops
            if pf.positions:
                px = ctx.prices(list(pf.positions))
                broker.check_exits({k: (None if k in broker.blocked else v) for k, v in px.items()}, when)
            # 2) intraday square-off (near close, or stale positions from a previous day)
            local_today = markets.local_now(market).date().isoformat()
            stale = any(p.get("opened", "")[:10] < (now.date().isoformat())
                        for p in pf.positions.values()) if s.intraday else False
            closing = s.intraday and not args.force and not markets.SESSIONS[market].always_open and \
                markets.minutes_to_close(market) <= s.square_off_minutes
            if s.intraday and pf.positions and (closing or stale):
                ctx.close_all("intraday square-off")
            if not enabled:  # retired with open positions -> flatten, no new trades
                ctx.close_all("bot retired")
                closing = True
            # 3) strategy logic on each new closed bar
            key = bar_key(s, market, now)
            due = args.force or (key is not None and rt.get("last_bar") != key)
            if due and not closing:
                if not rt.get("started"):
                    s.on_start(ctx)
                    rt["started"] = True
                s.on_bar(ctx)
                rt["last_bar"] = key
                rt["last_run"] = stamp
                rt.pop("last_error", None)
            if ctx._signals_read or not signals.get(s.name):
                consumed.add(s.name)
            # 4) bookkeeping
            eq = pf.equity(ctx.prices(list(pf.positions)) if pf.positions else {})
            day = rt.get("day") or {}
            if day.get("date") != local_today:
                rt["day"] = {"date": local_today, "start_equity": round(eq, 2)}
            rt["equity"] = round(eq, 2)
            equity_rows.append((stamp, s.name, round(eq, 2), round(pf.cash, 2), len(pf.positions)))
        except Exception as e:
            tb = traceback.format_exc(limit=6)
            print(f"[{s.name}] ERROR\n{tb}")
            first_today = rt.get("last_error", {}).get("msg") != str(e)
            rt["last_error"] = {"time": stamp, "msg": str(e), "trace": tb[-1500:]}
            if first_today:
                messages.append((f"{s.name} crashed", str(e)[:300]))
        for r in broker.rejected:
            messages.append((f"{s.name}: order blocked", r))
        save_json(pf_path, pf.to_json())
        if trades:
            print(f"[{s.name}] " + "\n".join(fmt_trade(t) for t in trades))
            if notify_trades:
                notify.send("\n".join(fmt_trade(t) for t in trades), f"{s.name} ({market})",
                            tags="moneybag")
        all_trades += trades

    # unknown-strategy signals: archive so they don't pile up forever
    known = {s.name for s in strategies}
    consumed |= {k for k in signals if k not in known}
    archive_signals(consumed, signals)

    append_trades(all_trades)
    append_equity(equity_rows)

    # daily summary after the Indian close
    ist = datetime.now(ZoneInfo("Asia/Kolkata"))
    meta = runtime.setdefault("_meta", {})
    if cfg.get("notify", {}).get("daily_summary", True) and ist.weekday() < 5 and \
            (ist.hour, ist.minute) >= (15, 35) and meta.get("last_summary") != ist.date().isoformat():
        save_json(STATE / "runtime.json", runtime)
        board = [r for r in report.leaderboard(STATE) if not r["retired"]]
        lines = [f"{r['rank']}. {r['bot']}: {r['ret']:+.2f}% (today {r['today']:+,.0f})" for r in board[:5]]
        if len(board) > 5:
            lines.append("...")
            lines += [f"{r['rank']}. {r['bot']}: {r['ret']:+.2f}%" for r in board[-3:]]
        if lines:
            notify.send("\n".join(lines), "Daily summary", tags="bar_chart")
        meta["last_summary"] = ist.date().isoformat()
    if ist.weekday() < 5 and (ist.hour, ist.minute) >= (15, 35):
        try:  # broker analyst consensus snapshot, once a day (builds the history a revision bot needs)
            from . import consensus
            n = consensus.record()
            if n:
                print(f"consensus snapshot: {n} stocks")
        except Exception as e:
            print("consensus snapshot failed:", e)
    meta["last_engine_run"] = stamp

    for title, msg in messages:
        notify.send(msg, title, tags="warning", priority="high")

    try:  # feed-stale and analyst-missing alerts (engine/watch.py)
        from . import watch
        for a in watch.engine_checks(runtime, datetime.now(timezone.utc), ROOT,
                                     lambda m, t: notify.send(m, t, tags="warning", priority="high"),
                                     analyst_since=(cfg.get("watch") or {}).get("analyst_since")):
            print("watch alert:", a)
    except Exception as e:
        print("watch check failed:", e)

    save_json(STATE / "runtime.json", runtime)
    if not PRIVATE:
        report.build(STATE, ROOT)
    print(f"done: {len(strategies)} bots, {len(all_trades)} trades")


if __name__ == "__main__":
    main()
