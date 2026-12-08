"""house_core family (trading-company review, 9 Dec 2026). The real-money candidate is house_core_sma100.

house_core:        30% NIFTYBEES + 70% dual-momentum sleeve (best 6-month return among NIFTYBEES, BANKBEES,
                   JUNIORBEES, GOLDBEES; LIQUIDBEES if none is positive), sleeve re-picked monthly.
house_core_sma100: the same, but the whole book sits in LIQUIDBEES while NIFTY's last completed close is below
                   its 100-day average. Signal from yesterday's close, traded near today's close (the review's
                   realistic "lag 2" execution: 13.3% a year vs NIFTY 9.6%, worst fall 26.7% vs 59.5%, 2007-2026).
Paper note: LIQUIDBEES pays its yield as extra units, which the paper book does not credit, so paper cash
earns ~0% (the review's numbers assume a T-bill-like yield).
"""
from engine import Strategy, ta

ETFS = ["NSE:NIFTYBEES", "NSE:BANKBEES", "NSE:JUNIORBEES", "NSE:GOLDBEES"]
CASH = "NSE:LIQUIDBEES"


class HouseCore(Strategy):
    name = "house_core"
    description = "30% NIFTY ETF + 70% monthly dual-momentum ETF pick (cash in LIQUIDBEES if none is up)"
    style = "positional"
    symbols = ETFS + [CASH]
    interval = "1D"
    run_at = "15:10"
    capital = 50_000
    core_weight = 0.30
    lookback = 126
    use_sma = False

    def _sleeve(self, ctx) -> str:
        best, ret = None, -1e9
        for sym in ETFS:
            c = ctx.data(sym, "1D", self.lookback + 5, closed_only=True).close
            if len(c) > self.lookback:
                r = c.iloc[-1] / c.iloc[-self.lookback] - 1
                if r > ret:
                    best, ret = sym, r
        return best if best and ret > 0 else CASH

    def _risk_on(self, ctx) -> bool:
        idx = ctx.data("NSE:NIFTY", "1D", 130, closed_only=True)
        if not ctx.backtest and len(idx) and str(idx.index[-1].tz_convert("Asia/Kolkata").date()) == ctx.today:
            idx = idx.iloc[:-1]  # use completed closes only
        return bool(idx.close.iloc[-1] > ta.sma(idx.close, 100).iloc[-1])

    def on_bar(self, ctx):
        mem = ctx.memory
        month = ctx.today[:7]
        if mem.get("month") != month or not mem.get("sleeve"):
            mem["sleeve"], mem["month"] = self._sleeve(ctx), month
        on = self._risk_on(ctx) if self.use_sma else True
        target = {CASH: 1.0} if not on else (
            {"NSE:NIFTYBEES": 1.0} if mem["sleeve"] == "NSE:NIFTYBEES"
            else {"NSE:NIFTYBEES": self.core_weight, mem["sleeve"]: 1 - self.core_weight})
        if set(target) == set(ctx.positions()):
            return
        why = f"{'risk-on' if on else 'NIFTY below SMA100: cash'}; sleeve {mem['sleeve'].split(':')[1]}"
        for sym in list(ctx.positions()):  # sells first, so their cash funds the buys
            if sym not in target:
                ctx.close(sym, reason=why)
        eq = ctx.equity()
        for sym, w in target.items():
            if not ctx.position(sym):
                ctx.buy(sym, value=eq * w * 0.98, reason=why)


class HouseCoreSMA100(HouseCore):
    name = "house_core_sma100"
    description = "house_core, but 100% LIQUIDBEES while NIFTY closes below its 100-day average (real-money candidate)"
    use_sma = True
