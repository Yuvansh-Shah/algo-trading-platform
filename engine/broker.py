"""Paper broker (default) + optional live order forwarding.

Every strategy gets its own paper portfolio, so you can compare bots side by side.
Signed quantities: +qty = long, -qty = short.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass, field

import requests


@dataclass
class Portfolio:
    strategy: str
    initial: float
    cash: float
    positions: dict = field(default_factory=dict)  # sym -> {qty, avg, sl, tp, trail_pct, opened}
    realized: float = 0.0
    fees: float = 0.0
    trades: int = 0
    wins: int = 0
    losses: int = 0
    memory: dict = field(default_factory=dict)  # strategy's own persistent scratchpad

    def equity(self, prices: dict[str, float]) -> float:
        return self.cash + sum(p["qty"] * prices.get(s, p["avg"]) for s, p in self.positions.items())

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, d: dict) -> "Portfolio":
        return cls(**d)


def fee_pct_for(strategy, market: str, cfg: dict | None = None) -> float:
    """Per-side cost by trade type. Delivery (overnight) NSE trades pay 0.1% STT each way."""
    cfg = cfg or {}
    if getattr(strategy, "fees_pct", None) is not None:
        return strategy.fees_pct
    if market == "CRYPTO":
        return cfg.get("crypto_fees_pct", 0.10)
    if market in ("NSE", "BSE") and not strategy.intraday:
        return cfg.get("delivery_fees_pct", 0.11)
    return cfg.get("fees_pct", 0.05)


# ---------------------------------------------------------------- Zerodha fee schedule
# Read from https://zerodha.com/charges and
# https://support.zerodha.com/category/account-opening/charges-at-zerodha/articles/stt-etfs
# on 9 Dec 2026 (neither page shows a revision date). Rates are fractions of turnover.
ZERODHA = {
    "read_on": "2026-12-09",
    "brokerage_delivery": 0.0,
    "brokerage_intraday_pct": 0.0003, "brokerage_intraday_cap": 20.0,   # 0.03% or Rs 20 per order
    "exchange": {"NSE": 0.0000307, "BSE": 0.0000375},
    "sebi": 10 / 1e7,                                                   # Rs 10 per crore
    "gst": 0.18,                                                        # on brokerage + exchange + SEBI
    "stamp_buy": {"delivery": 0.00015, "intraday": 0.00003},
    "stt": {  # (buy, sell)
        ("stock", "delivery"): (0.001, 0.001), ("stock", "intraday"): (0.0, 0.00025),
        ("etf_equity", "delivery"): (0.0, 0.00001), ("etf_equity", "intraday"): (0.0, 0.00025),
        ("etf_exempt", "delivery"): (0.0, 0.0), ("etf_exempt", "intraday"): (0.0, 0.0),
    },
    "dp_per_scrip_sold": 15.34,  # delivery sells only; Rs 3.5 CDSL + Rs 9.5 Zerodha + GST
}
# STT does not apply to gold, silver, liquid and gilt ETFs (Zerodha support page above).
ETF_EXEMPT = {"GOLDBEES", "SILVERBEES", "LIQUIDBEES", "GOLDIETF", "SILVERIETF", "GOLD1", "LIQUIDCASE",
              "GILT5YBEES", "SETFGOLD", "HDFCGOLD", "AXISGOLD"}
ETF_EQUITY = {"NIFTYBEES", "BANKBEES", "JUNIORBEES", "NIFTYJR", "CPSEETF", "MON100", "ITBEES",
              "PSUBNKBEES", "SETFNIF50", "NIFTYIETF", "MIDCAPETF", "MOM100"}


def instrument_type(symbol: str) -> str:
    """"stock", "etf_equity" (0.001% STT on sell) or "etf_exempt" (gold/silver/liquid: no STT)."""
    t = symbol.split(":")[-1].upper()
    if t in ETF_EXEMPT:
        return "etf_exempt"
    if t in ETF_EQUITY or t.endswith("BEES") or t.endswith("ETF"):
        return "etf_equity"
    return "stock"


def zerodha_fee(symbol: str, side: str, value: float, intraday: bool, closes_long: bool = False) -> float:
    """Rupee cost of one order under Zerodha's published equity schedule (slippage not included)."""
    kind = "intraday" if intraday else "delivery"
    exch = symbol.split(":")[0].upper()
    z = ZERODHA
    brok = min(value * z["brokerage_intraday_pct"], z["brokerage_intraday_cap"]) if intraday else 0.0
    exc = value * z["exchange"].get(exch, z["exchange"]["NSE"])
    sebi = value * z["sebi"]
    gst = z["gst"] * (brok + exc + sebi)
    stt_buy, stt_sell = z["stt"][(instrument_type(symbol), kind)]
    if side == "BUY":
        return brok + exc + sebi + gst + value * stt_buy + value * z["stamp_buy"][kind]
    dp = z["dp_per_scrip_sold"] if (closes_long and not intraday) else 0.0
    return brok + exc + sebi + gst + value * stt_sell + dp


class PaperBroker:
    def __init__(self, pf: Portfolio, fees_pct: float = 0.05, slippage_pct: float = 0.02,
                 allow_short: bool = False, trade_log: list | None = None, live=None,
                 fee_schedule: str | None = None, intraday: bool = False):
        """fee_schedule=None charges a flat fees_pct per side; "zerodha" itemises Zerodha's
        published charges per order (see ZERODHA), with `intraday` choosing MIS vs delivery."""
        self.pf = pf
        self.fees = fees_pct / 100
        self.slip = slippage_pct / 100
        self.allow_short = allow_short
        self.log = trade_log if trade_log is not None else []
        self.live = live  # optional LiveForwarder
        if fee_schedule not in (None, "flat", "zerodha"):
            raise ValueError(f"unknown fee_schedule {fee_schedule!r}")
        self.schedule = fee_schedule if fee_schedule != "flat" else None
        self.intraday = intraday
        self.gap_stop_fills = 0  # stop exits filled at a bar open beyond the stop (gap)
        self.blocked: dict[str, str] = {}   # sym -> reason (corporate-action / bad-data halt)
        self.max_order_value: float | None = None
        self.rejected: list[str] = []

    def _fee(self, sym: str, delta: float, fill: float, closes_long: bool) -> float:
        if self.schedule == "zerodha":
            return zerodha_fee(sym, "BUY" if delta > 0 else "SELL", abs(delta) * fill, self.intraday, closes_long)
        return abs(delta) * fill * self.fees

    def _buy_rate(self, sym: str) -> float:
        if self.schedule == "zerodha":
            return zerodha_fee(sym, "BUY", 100_000, self.intraday) / 100_000 + 0.0002
        return self.fees

    def position(self, sym: str) -> float:
        return self.pf.positions.get(sym, {}).get("qty", 0)

    def order(self, sym: str, delta: float, price: float, when: str, reason: str = "",
              sl: float | None = None, tp: float | None = None, trail_pct: float | None = None) -> dict | None:
        if not delta or not price or math.isnan(price):
            return None
        if sym in self.blocked:
            self.rejected.append(f"{sym} {delta:+g} not sent: {self.blocked[sym]}")
            return None
        pos = self.pf.positions.get(sym)
        q = pos["qty"] if pos else 0
        new_q = q + delta
        # the cap only limits orders that increase exposure; exits are never blocked (risk review fix)
        if self.max_order_value and abs(new_q) > abs(q) and abs(delta) * price > self.max_order_value:
            self.rejected.append(f"{sym} {delta:+g} @ {price:g} not sent: value {abs(delta) * price:,.0f} "
                                 f"> cap {self.max_order_value:,.0f}")
            return None
        if new_q < 0 and not self.allow_short:
            delta, new_q = -q, 0  # clamp: can only sell what we hold
            if not delta:
                return None
        fill = price * (1 + self.slip) if delta > 0 else price * (1 - self.slip)
        # opening/increasing exposure must be affordable (shorts need cash as margin)
        opening = abs(new_q) > abs(q) and (q == 0 or (q > 0) == (new_q > 0))
        if opening:
            add = abs(new_q) - abs(q)
            max_add = max(self.pf.cash, 0) / (fill * (1 + self._buy_rate(sym)))
            max_add = math.floor(max_add) if float(add).is_integer() else math.floor(max_add * 1e6) / 1e6
            if add > max_add:
                add = max_add
                delta = add if delta > 0 else -add
                new_q = q + delta
            if not delta:
                return None
        reducing = bool(q and (q > 0) != (delta > 0))
        fee = self._fee(sym, delta, fill, closes_long=reducing and q > 0)
        pnl = 0.0
        if reducing:  # reducing / flipping
            closed = min(abs(delta), abs(q))
            pnl = closed * (fill - pos["avg"]) * (1 if q > 0 else -1)
            self.pf.realized += pnl
            if pnl - fee >= 0:
                self.pf.wins += 1
            else:
                self.pf.losses += 1
        self.pf.cash -= delta * fill + fee
        self.pf.fees += fee
        self.pf.trades += 1

        if new_q == 0:
            self.pf.positions.pop(sym, None)
        elif q == 0 or (q > 0) != (new_q > 0):  # fresh position (or flipped)
            self.pf.positions[sym] = {"qty": new_q, "avg": fill, "sl": sl, "tp": tp,
                                      "trail_pct": trail_pct, "opened": when}
        else:
            p = self.pf.positions[sym]
            if abs(new_q) > abs(q):
                p["avg"] = (q * p["avg"] + delta * fill) / new_q
            p["qty"] = new_q
            for k, v in (("sl", sl), ("tp", tp), ("trail_pct", trail_pct)):
                if v is not None:
                    p[k] = v

        trade = {"time": when, "strategy": self.pf.strategy, "symbol": sym,
                 "side": "BUY" if delta > 0 else "SELL", "qty": abs(delta), "price": round(fill, 4),
                 "fee": round(fee, 2), "pnl": round(pnl - fee, 2) if pnl else round(-fee, 2),
                 "position_after": new_q, "kind": "close" if reducing else "open", "reason": reason}
        self.log.append(trade)
        if self.live:
            trade["live"] = self.live.forward(trade)
        return trade

    def check_exits(self, prices: dict[str, float], when: str, highs: dict | None = None,
                    lows: dict | None = None) -> list[dict]:
        """Stop-loss / target / trailing-stop management. Uses bar high/low when given (backtests)."""
        done = []
        for sym, p in list(self.pf.positions.items()):
            px = prices.get(sym)
            if px is None:
                continue
            hi = (highs or {}).get(sym, px)
            lo = (lows or {}).get(sym, px)
            long = p["qty"] > 0
            if p.get("trail_pct"):
                t = p["trail_pct"] / 100
                trail = hi * (1 - t) if long else lo * (1 + t)
                if p.get("sl") is None or (long and trail > p["sl"]) or (not long and trail < p["sl"]):
                    p["sl"] = trail
            sl, tp = p.get("sl"), p.get("tp")
            exit_px, why = None, None
            if sl is not None and ((long and lo <= sl) or (not long and hi >= sl)):
                exit_px, why = (min(px, sl) if long else max(px, sl)) if highs else px, "stop-loss"
                if highs and ((long and px < sl) or (not long and px > sl)):
                    self.gap_stop_fills += 1
            elif tp is not None and ((long and hi >= tp) or (not long and lo <= tp)):
                exit_px, why = (tp if highs else px), "target"
            if exit_px:
                t = self.order(sym, -p["qty"], exit_px, when, why)
                if t:
                    done.append(t)
        return done


class LiveForwarder:
    """Forwards paper fills to a real execution endpoint. OFF unless you configure it.

    `webhook`: POSTs every order as JSON to LIVE_WEBHOOK_URL (GitHub secret). Works with any
    bridge that accepts TradingView-style webhook orders (e.g. Dhan / Tradetron / your own
    server). The JSON template can be customised in config.yaml -> live.template.
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg or {}
        self.url = os.environ.get("LIVE_WEBHOOK_URL", "")

    def forward(self, trade: dict) -> str:
        if not self.url:
            return "skipped: LIVE_WEBHOOK_URL not set"
        tmpl = self.cfg.get("template")
        body = json.loads(json.dumps(tmpl)) if tmpl else dict(trade)
        if tmpl:
            body = json.loads(json.dumps(body)
                              .replace("{{symbol}}", trade["symbol"].split(":")[-1])
                              .replace("{{exchange}}", trade["symbol"].split(":")[0])
                              .replace("{{side}}", trade["side"])
                              .replace('"{{qty}}"', str(int(trade["qty"])))
                              .replace('"{{price}}"', str(trade["price"])))
        try:
            r = requests.post(self.url, json=body, timeout=15)
            return f"sent {r.status_code}"
        except Exception as e:
            return f"error: {e}"
