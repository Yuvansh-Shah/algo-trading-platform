"""After-tax result of a backtest's trade list under Indian capital-gains rules (individual, resident).

Rules applied (current rules, applied to every past year):
  - listed equity shares and equity ETFs: held <= 12 months -> STCG 20%; held > 12 months -> LTCG 12.5%
    on the year's net LTCG above Rs 1.25 lakh.
  - gold/silver ETFs: by default the same rates (the brief's simplification). gold_rules=True instead
    taxes short-term gains at `slab` and long-term gains at 12.5% with no Rs 1.25 lakh exemption.
  - set-off: short-term losses offset short- or long-term gains, long-term losses only long-term gains;
    unabsorbed losses carry forward to later years. Year = Indian financial year (Apr-Mar).
  - lots matched FIFO; buy fees are added to cost, sell fees deducted from proceeds (STT is in fact not
    deductible; at 0.1% a side the difference is under 0.05% of turnover).
  - positions still open at the end are treated as sold at the last price on the last day.
Not modelled: intraday trades are speculative business income taxed at slab rates in reality; here they
follow the same STCG rule. Taxes are subtracted at the end (no drag on compounding mid-window).
"""
from __future__ import annotations

from collections import defaultdict, deque

import pandas as pd

from .broker import instrument_type

STCG, LTCG, LTCG_EXEMPT = 0.20, 0.125, 125_000


def _fy(ts: pd.Timestamp) -> int:
    ts = ts.tz_convert("Asia/Kolkata") if ts.tzinfo else ts
    return ts.year if ts.month >= 4 else ts.year - 1


def realised_gains(trades: list[dict], open_positions: dict | None = None, last_prices: dict | None = None,
                   end_time=None):
    """-> list of (fy, symbol, gain, long_term) for every closed lot (shorts close as short-term)."""
    lots: dict[str, deque] = defaultdict(deque)  # sym -> [qty(signed), unit_cost, time]
    out = []

    def close(sym, qty_sign, qty, px_net, when):
        q = lots[sym]
        while qty > 1e-9 and q and (q[0][0] > 0) == (qty_sign > 0):
            lq, cost, t0 = q[0]
            take = min(abs(lq), qty)
            gain = (px_net - cost) * take * (1 if lq > 0 else -1)
            long_term = lq > 0 and (when - t0) > pd.Timedelta(days=365)
            out.append((_fy(when), sym, gain, long_term))
            qty -= take
            if take >= abs(lq) - 1e-9:
                q.popleft()
            else:
                q[0][0] = lq - take * (1 if lq > 0 else -1)
        return qty

    for t in trades:
        when = pd.Timestamp(t["time"])
        sym, qty, px, fee = t["symbol"], float(t["qty"]), float(t["price"]), float(t["fee"])
        sign = 1 if t["side"] == "BUY" else -1
        unit_fee = fee / qty if qty else 0.0
        q = lots[sym]
        if q and (q[0][0] > 0) != (sign > 0):  # reduces the opposite side
            # buying back a short: cost per unit includes fee (paid more); selling a long: proceeds net of fee
            px_net = px - unit_fee if sign < 0 else px + unit_fee
            rest = close(sym, -sign, qty, px_net, when)
            if rest > 1e-9:
                q.append([sign * rest, px + unit_fee * sign, when])
        else:
            q.append([sign * qty, px + unit_fee * sign, when])
    if open_positions and last_prices is not None and end_time is not None:
        end = pd.Timestamp(end_time)
        for sym, q in lots.items():
            if q:
                total = sum(abs(l[0]) for l in q)
                sign = 1 if q[0][0] > 0 else -1
                close(sym, sign, total, float(last_prices.get(sym, q[0][1])), end)
    return out


def tax_due(gains, gold_rules: bool = False, slab: float = 0.30) -> tuple[float, dict]:
    by_fy: dict[int, dict] = defaultdict(lambda: {"st_eq": 0.0, "lt_eq": 0.0, "st_gold": 0.0, "lt_gold": 0.0})
    for fy, sym, g, lt in gains:
        gold = gold_rules and instrument_type(sym) == "etf_exempt"
        by_fy[fy][("lt_" if lt else "st_") + ("gold" if gold else "eq")] += g
    carry_st = carry_lt = 0.0  # losses carried forward (positive numbers)
    total, detail = 0.0, {}
    for fy in sorted(by_fy):
        d = by_fy[fy]
        # buckets: (amount, rate, long_term?, exemption-eligible?)
        st = [[d["st_eq"], STCG], [d["st_gold"], slab if gold_rules else STCG]]
        lt = [[d["lt_eq"], LTCG, True], [d["lt_gold"], LTCG, False]]
        st_loss = carry_st + sum(-b[0] for b in st if b[0] < 0)
        lt_loss = carry_lt + sum(-b[0] for b in lt if b[0] < 0)
        for b in st:
            b[0] = max(b[0], 0.0)
        for b in lt:
            b[0] = max(b[0], 0.0)
        # long-term losses: only against long-term gains (non-exempt bucket first)
        for b in sorted(lt, key=lambda b: b[2]):
            use = min(b[0], lt_loss); b[0] -= use; lt_loss -= use
        # short-term losses: short-term gains first (highest rate first), then long-term gains
        for b in sorted(st, key=lambda b: -b[1]):
            use = min(b[0], st_loss); b[0] -= use; st_loss -= use
        for b in sorted(lt, key=lambda b: b[2]):
            use = min(b[0], st_loss); b[0] -= use; st_loss -= use
        tax = sum(b[0] * b[1] for b in st)
        lt_exempt = max(lt[0][0] - LTCG_EXEMPT, 0.0)
        tax += lt_exempt * LTCG + lt[1][0] * LTCG
        carry_st, carry_lt = st_loss, lt_loss
        total += tax
        detail[fy] = round(tax)
    return total, detail
