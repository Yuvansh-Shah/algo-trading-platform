"""Daily snapshot of broker analyst consensus for every covered NSE stock (TradingView public scanner).

TradingView only serves today's consensus, and research finds the CHANGE in consensus is what predicts
returns, so we record it once a day after the close: state/consensus/YYYY-MM-DD.csv.
    python -m engine.consensus            # record today's snapshot (also runs from engine.run after 15:35 IST)
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from . import tv
from .loader import ROOT

COLS = ["name", "close", "recommendation_mark", "recommendation_buy", "recommendation_over", "recommendation_hold",
        "recommendation_under", "recommendation_sell", "recommendation_total", "price_target_average",
        "price_target_median", "price_target_high", "price_target_low", "price_target_1y_delta", "AnalystRating",
        "market_cap_basic"]
DIR = ROOT / "state" / "consensus"


def record(day: str | None = None) -> int:
    day = day or datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    path = DIR / f"{day}.csv"
    if path.exists():
        return 0
    df = tv.screener(market="india", filters={"recommendation_total": [1, None], "exchange": "NSE"}, columns=COLS,
                     sort_by="market_cap_basic", limit=1500, types=["stock"])
    if df.empty:
        return 0
    DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return len(df)


def latest_changes(symbols: list[str]) -> dict[str, dict]:
    """Consensus now vs ~a week ago for the given symbols (empty until history builds up)."""
    files = sorted(DIR.glob("*.csv"))
    if not files:
        return {}
    now = pd.read_csv(files[-1]).set_index("symbol")
    old = pd.read_csv(files[max(0, len(files) - 6)]).set_index("symbol")
    out = {}
    for s in symbols:
        if s in now.index:
            r = now.loc[s]
            d = {"analysts": int(r.recommendation_total), "buy": int(r.recommendation_buy + r.recommendation_over),
                 "sell": int(r.recommendation_sell + r.recommendation_under), "target_median": r.price_target_median,
                 "upside_pct": round((r.price_target_median / r.close - 1) * 100, 1) if r.close else None,
                 "rating": r.AnalystRating}
            if s in old.index and len(files) > 1:
                o = old.loc[s]
                d["mark_change"] = round(float(o.recommendation_mark - r.recommendation_mark), 2)  # + = more bullish
                d["target_change_pct"] = round((r.price_target_median / o.price_target_median - 1) * 100, 1) \
                    if o.price_target_median else None
            out[s] = d
    return out


if __name__ == "__main__":
    print(f"recorded {record()} stocks")
