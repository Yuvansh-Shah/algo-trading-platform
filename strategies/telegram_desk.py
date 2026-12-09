"""Telegram desk bots, created from the channel scoreboard (state/telegram/leaderboard.json):

- tg_<channel>: one paper bot per channel rated "follow". Copies every stock call exactly: waits for the
  entry condition, uses the channel's stop and first target, exits on time (intraday 15:15, BTST next day,
  swing 10 sessions, positional 40).
- tg_vetted: takes calls from every "follow" and "watch" channel, but only if they pass checks: not late
  (price within 1% of entry), stop-loss given with risk under 6%, and with the NIFTY trend.
Option calls are logged but not traded yet (paper options support is pending); stock and futures calls are
traded in the cash market.
"""
from engine import Strategy
from engine.bots import nifty_bullish
from engine.markets import market_of_symbol
from tgdesk import live
from tgdesk.score import resolve_equity, symbol_from_text

HOLD_SESSIONS = {"intraday": 0, "btst": 1, "swing": 10, "positional": 40}


class TelegramBot(Strategy):
    enabled = False  # base class; the concrete bots below are enabled
    style = "telegram"
    market = "NSE"
    interval = "5m"
    capital = 50_000
    channels: list[str] = []
    vetted = False
    alloc_pct = 20
    max_positions = 5

    def _symbol(self, c: dict, text: str):
        k = c["call"]
        if k["kind"] not in ("equity", "future") or k["side"] != "BUY":
            return None
        sym = resolve_equity(k["underlying"]) or symbol_from_text(text)
        return sym if sym and market_of_symbol(sym) == "NSE" else None

    def on_bar(self, ctx):
        mem = ctx.memory
        pending = mem.setdefault("pending", [])
        held = mem.setdefault("held", {})
        # 1) new calls -> pending orders
        for ch in self.channels:
            try:
                calls = live.new_calls(ch)
            except Exception as e:
                ctx.log("telegram fetch failed", ch, e)
                continue
            for c in calls:
                sym = self._symbol(c, c["text"])
                if not sym:
                    continue
                k = c["call"]
                horizon = k.get("horizon") or "swing"
                pending.append({"symbol": sym, "mode": k["entry_mode"], "lo": k["entry_lo"], "hi": k["entry_hi"],
                                "sl": k.get("sl"), "tp": (k["targets"] or [None])[0], "horizon": horizon,
                                "channel": ch, "posted": c["time"], "expires": ctx.today if horizon == "intraday" else None,
                                "sessions_left": 2})
        # 2) fill pending orders whose entry condition is met
        keep = []
        for o in pending:
            if o.get("expires") and o["expires"] < ctx.today:
                continue
            if ctx.position(o["symbol"]) or len(ctx.positions()) >= self.max_positions:
                keep.append(o)
                continue
            px = ctx.price(o["symbol"])
            if not px or px != px:
                keep.append(o)
                continue
            if o.get("sl") and px <= o["sl"]:  # already through the stop: the call is dead, drop it
                continue
            ok = (px >= o["hi"] and px <= o["hi"] * 1.02) if o["mode"] == "above" else (px <= o["hi"] * 1.005)
            if o.get("tp") and px >= o["tp"]:  # target already reached before we could enter
                continue
            if self.vetted:
                risk = (px - o["sl"]) / px if o.get("sl") else None
                ok = ok and risk is not None and 0 < risk <= 0.06 and px <= o["hi"] * 1.01 and nifty_bullish(ctx)
            if ok:
                ctx.buy(o["symbol"], pct=self.alloc_pct, sl=o["sl"], tp=o["tp"],
                        reason=f"{o['channel']}: {o['mode']} {o['hi']:g} SL {o['sl']} T {o['tp']}")
                held[o["symbol"]] = {"horizon": o["horizon"], "day": ctx.today, "sessions": 0}
            else:
                keep.append(o)
        mem["pending"] = keep[-50:]
        # 3) time exits
        for sym, h in list(held.items()):
            if not ctx.position(sym):
                held.pop(sym)
                continue
            if h["day"] != ctx.today:
                h["day"], h["sessions"] = ctx.today, h["sessions"] + 1
            limit = HOLD_SESSIONS.get(h["horizon"], 10)
            if (limit == 0 and ctx.local_time >= "15:15") or (limit and h["sessions"] >= limit and ctx.local_time >= "15:10"):
                ctx.close(sym, reason=f"time exit ({h['horizon']})")
                held.pop(sym)


def _make(name, chans, vetted, desc):
    cls = type(name, (TelegramBot,), {"name": name, "channels": chans, "vetted": vetted, "description": desc,
                                      "enabled": True, "__module__": __name__})
    globals()[name] = cls


for _ch in live.followed(("follow",)):
    _make(f"tg_{_ch}", [_ch], False, f"Copies every stock call from Telegram channel {_ch} (rated follow by the backtest)")
_make("tg_vetted", live.followed(("follow", "watch")), True,
      "Takes Telegram calls from follow/watch channels only if not late, stop given, risk under 6%, with NIFTY trend")
