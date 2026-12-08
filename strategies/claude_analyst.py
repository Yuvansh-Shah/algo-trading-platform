"""Claude analyst: twice a day (spare PC, scheduled) Claude reads news, results dates and technicals for
NIFTY 50 and writes buy/close decisions; this bot executes them during market hours.
Decisions and their reasoning: analyst/decisions/. Instructions Claude follows: claude/ANALYST.md."""
from engine import Strategy


class ClaudeAnalyst(Strategy):
    description = "Claude reads news + results + technicals twice a day and picks up to 4 NIFTY 50 swing holdings"
    style = "claude"
    market = "NSE"
    interval = "15m"          # checks for new decisions every 15 minutes while NSE is open
    capital = 50_000
    max_positions = 4
    max_pct = 25

    def on_bar(self, ctx):
        # closes first so their cash is free for buys in the same batch
        sigs = sorted(ctx.signals(), key=lambda s: 0 if str(s.get("action")).lower() == "close" else 1)
        for s in sigs:
            sym, act, why = s.get("symbol", ""), str(s.get("action", "")).lower(), s.get("reason", "analyst")
            if not sym.startswith("NSE:"):
                ctx.log("ignored non-NSE signal", s)
            elif act == "close":
                if ctx.position(sym):
                    ctx.close(sym, reason=why[:120])
            elif act == "buy":
                if ctx.position(sym) or len(ctx.positions()) >= self.max_positions:
                    ctx.log("ignored buy (held or no free slot)", sym)
                    continue
                pct = min(float(s.get("pct", 20)), self.max_pct)
                stops = {k: s[k] for k in ("sl_pct", "tp_pct", "trail_pct") if s.get(k)} or {"trail_pct": 8}
                ctx.buy(sym, pct=pct, reason=why[:120], **stops)
