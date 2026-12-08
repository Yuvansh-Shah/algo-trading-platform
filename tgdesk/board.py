"""Rank scored Telegram channels: python -m tgdesk.board
Writes state/telegram/leaderboard.json (read by the terminal) and TELEGRAM.md."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SCORED = ROOT / "data" / "telegram" / "scored"
OUT = ROOT / "data" / "telegram"  # private: never committed (public repo)


def verdict(s: dict) -> str:
    closed, avg, sim = s["closed"], s["avg_ret_pct"], s["sim"]
    if closed < 5:
        return "unscorable"
    if closed >= 20 and avg is not None and avg > 0.2 and sim["return_pct"] > 0 and sim["max_dd_pct"] > -25 \
            and (s["late_pct"] or 0) < 40:
        return "follow"
    if avg is not None and avg > 0 and sim["return_pct"] > 0:
        return "watch"
    return "avoid"


def flags(s: dict, o: dict) -> list[str]:
    f = []
    if (s.get("sl_hidden_pct") or 0) > 20:
        f.append("stop-loss hidden behind a paywall")
    if (s.get("deleted_share_pct") or 0) > 30:
        f.append(f"{s['deleted_share_pct']:.0f}% of message numbers missing (deleted posts or albums)")
    if (s.get("promo_share_pct") or 0) > 25:
        f.append(f"{s['promo_share_pct']:.0f}% of posts are promotion")
    if (s.get("late_pct") or 0) > 35:
        f.append(f"{s['late_pct']:.0f}% of calls posted after the move had started")
    if s.get("win_rate") and s.get("avg_ret_pct") is not None and s["win_rate"] > 60 and s["avg_ret_pct"] < 0:
        f.append("high win rate but losing overall: small wins, big losses")
    if s["closed"] and s["claims_win"] > 3 * max(1, round(s["closed"] * (s["win_rate"] or 0) / 100)):
        f.append(f"claims {s['claims_win']} wins vs {round(s['closed'] * (s['win_rate'] or 0) / 100)} measured")
    if s["sim"].get("max_dd_pct", 0) < -40:
        f.append(f"following it would have fallen {abs(s['sim']['max_dd_pct']):.0f}% at worst")
    return f


def build() -> list[dict]:
    rows = []
    for p in sorted(SCORED.glob("*.json")):
        o = json.loads(p.read_text(encoding="utf-8"))
        s = o["summary"]
        rows.append({"channel": o["handle"], "posts": o["posts"], "period": f"{(o['first'] or '')[:10]} to {(o['last'] or '')[:10]}",
                     "calls": s["calls_parsed"], "closed": s["closed"], "win_rate": s["win_rate"], "avg_ret_pct": s["avg_ret_pct"],
                     "median_ret_pct": s["median_ret_pct"], "sim_return_pct": s["sim"]["return_pct"],
                     "sim_max_dd_pct": s["sim"]["max_dd_pct"], "sim_trades": s["sim"]["trades"], "late_pct": s["late_pct"],
                     "deleted_share_pct": s["deleted_share_pct"], "promo_share_pct": s["promo_share_pct"],
                     "kinds": s["kinds"], "verdict": verdict(s), "flags": "; ".join(flags(s, o))})
    order = {"follow": 0, "watch": 1, "avoid": 2, "unscorable": 3}
    rows.sort(key=lambda r: (order[r["verdict"]], -(r["sim_return_pct"] or -999)))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    OUT.mkdir(parents=True, exist_ok=True)
    note = ("Calls since 1 Sep 2026, replayed after the post time with costs. Equity calls use 15-minute bars; option "
            "calls use NSE/BSE daily contract prices with the path rebuilt from the index's 5-minute bars, so option "
            "results are estimates. Sim = following every call with a Rs 50,000 account, max 5 positions.")
    (OUT / "leaderboard.json").write_text(json.dumps({"updated": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y %H:%M IST"),
                                                      "note": note, "channels": rows}, indent=1), encoding="utf-8")
    L = ["# Telegram channel scores", "", note, "",
         "| # | Channel | Verdict | Calls scored | Win % | Avg per call | Rs 50k sim | Worst dip | Late | Flags |",
         "|---:|---|---|---:|---:|---:|---:|---:|---:|---|"]
    fmt = lambda v, d=1, suf="": "-" if v is None else f"{v:+.{d}f}{suf}" if suf == "%" else f"{v:.{d}f}"
    for r in rows:
        L.append(f"| {r['rank']} | {r['channel']} | {r['verdict']} | {r['closed']} | {fmt(r['win_rate'], 0)} | "
                 f"{fmt(r['avg_ret_pct'], 2, '%')} | {fmt(r['sim_return_pct'], 1, '%')} | {fmt(r['sim_max_dd_pct'], 1)}% | "
                 f"{fmt(r['late_pct'], 0)}% | {r['flags']} |")
    (OUT / "TELEGRAM.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return rows


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for r in build():
        print(f"{r['rank']:2} {r['channel']:28} {r['verdict']:10} closed={r['closed']:3} avg={r['avg_ret_pct']} sim={r['sim_return_pct']} dd={r['sim_max_dd_pct']} | {r['flags'][:90]}")
