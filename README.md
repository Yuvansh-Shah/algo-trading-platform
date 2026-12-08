# Algo Trading Platform

Personal research and paper trading only. Nothing here is a recommendation; no signals are offered or sold.


Runs your trading bots in the cloud **for free**. Your computer can be off.

```
 cron-job.org (free clock) -> GitHub Actions (free compute), every 5 min in NSE hours
   └─ engine/run.py
        ├─ loads every bot in strategies/*.py
        ├─ data: TradingView public endpoints (same source as the TradingView MCP)
        ├─ paper broker per bot: stops, targets, trailing stops, intraday square-off
        ├─ phone notifications (ntfy / Telegram)
        └─ commits state/ + STATUS.md + dashboard/ back to the repo
 Claude + TradingView MCP (optional)
   └─ claude/mcp_strategies/*.md -> signals/inbox/*.json -> executed by strategies/external_signals.py
```

## The bot arena

Paper bots, **₹50,000 each**, trading NSE, ranked live in **[STATUS.md](STATUS.md)** (and
`dashboard/index.html`). After each close your phone gets the top 5 and bottom 3.
**[BACKTESTS.md](BACKTESTS.md)** has the 19 Oct 2026 review: what was tested, what was retired and why.

| Style | Active bots |
|---|---|
| Intraday (15m, entries 09:30-11:00 with the NIFTY trend, square-off 15:15) | `ema_crossover`, `supertrend_intraday`, `tv_rating_scalper` |
| Swing (days) | `bb_reversion_daily`, `tv_rating_swing` |
| Positional (weeks to months) | `momentum_rotation` (top-3 NIFTY 50 by 3M strength), `dual_momentum` (strongest of NIFTY / Bank / Next 50 / Gold ETFs, else cash) |
| Reference | `nifty_buy_hold` (benchmark every bot must beat), `external_signals` (Claude + MCP) |

Retired on 19 Oct 2026 (still shown on the leaderboard): `orb_breakout`, `vwap_pullback`, `vwap_reversion`,
`rsi2_scalper`, `macd_adx`, `bb_squeeze`, `gap_and_go`, `connors_rsi2`, `donchian_turtle`, `ema_trend_swing`,
`hourly_macd_swing`, `crypto_supertrend`. Bring one back with `enabled: true` in `config.yaml`.

Costs are modelled per side: 0.05% intraday, 0.11% for trades held overnight (0.1% STT on both buy
and sell), plus 0.02% slippage. Test a change on history before switching it on:
`python -m engine.backtest <bot> --days 280` (set `TV_CACHE_DIR` to reuse downloaded bars).

## Daily use

| I want to… | Do this |
|---|---|
| See how bots are doing | Open **STATUS.md** in the repo (GitHub app works) or download `dashboard/index.html` |
| Get trade alerts on my phone | Install the **ntfy** app → subscribe to your topic (see below) |
| Add a bot | Copy `strategies/_template.py` → `strategies/my_bot.py`, edit, push |
| Test a bot on history first | `python -m engine.backtest my_bot` |
| Pause a bot | `config.yaml` → `my_bot: {enabled: false}` → push |
| Run now / debug | GitHub → Actions → trading-engine → Run workflow (tick *force*) |
| Use Claude + TradingView MCP | In Claude desktop in this folder: "run my MCP strategies" |

Or just ask Claude: *"turn this idea into a bot and backtest it"*.

## Writing a bot

```python
from engine import Strategy, ta

class RsiBounce(Strategy):
    symbols = ["NSE:SBIN", "NSE:ITC"]
    interval = "15m"
    capital = 100_000
    intraday = True

    def on_bar(self, ctx):
        for sym in self.symbols:
            df = ctx.data(sym)                                  # OHLCV from TradingView
            tvr = ctx.technicals(sym, "1h")                     # TradingView rating/indicators (= MCP)
            if ta.crossover(ta.rsi(df.close), 30) and tvr["rating"] in ("BUY", "STRONG_BUY"):
                ctx.buy(sym, pct=25, sl_pct=1, tp_pct=2, reason="RSI bounce + TV buy")
```

Full `ctx` reference is at the top of `strategies/_template.py`.
Any TradingView screener column works through `ctx.tv(sym, [...])`, e.g. `"RSI|15"`,
`"Recommend.All|240"`, `"MACD.macd|60"`, `"price_earnings_ttm"`, `"market_cap_basic"`.

**About custom Pine indicators:** your own TradingView indicators run only inside TradingView and
can't be read by any API. To use one in a bot, port its logic to Python (Claude can do that from the
Pine source) using `engine/ta.py`. Built-in TradingView indicators and ratings are available directly.

## TradingView safety

The engine never logs in to TradingView. It only uses public, logged-out data endpoints, so it
**cannot see or change any account**: layouts, indicators, alerts and watchlists stay exactly as they are.
The Claude side is limited to read-only MCP tools (`CLAUDE.md` + deny rules in `.claude/settings.json`).

## Notifications

`NTFY_TOPIC` is already set as a repo secret. On your phone: install **ntfy** (Play Store / App
Store) → + → subscribe to the topic name you were given. Telegram is optional: add
`TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` secrets.

## Limits to know

- **Paper trading only.** Nothing is sent to a broker. `config.yaml → live` can forward orders
  to a webhook later, but in India SEBI's retail-algo rules need broker-registered API access from a
  static IP, which GitHub's servers don't have. See "Going live" below.
- **NSE/BSE prices are ~15 min delayed** (TradingView logged-out feed). Fine for swing and slower
  intraday bots, not for scalping. Crypto is real-time.
- **Cadence:** every 5 min, 09:00-15:55 IST, weekdays. The clock is a free cron-job.org job that
  presses the workflow's "Run" button through GitHub's API (GitHub's own scheduler ran hours late).
  If the bots ever stop, check the job's history on cron-job.org: a 401 means the GitHub token expired.
  Crypto bots are only checked during NSE hours.
- **Public repo:** needed for unlimited free Actions minutes. Secrets (ntfy topic etc.) stay hidden.
- **Holidays** are detected automatically (if NIFTY has no bar today, the market is shut).

## Going live later (still free)

Oracle Cloud "Always Free" VM (4 CPU / 24 GB, free static IP): `git clone`, `pip install -r
requirements.txt`, crontab `*/5 * * * * cd ~/algo && python -m engine.run && git add -A && git commit -qm run && git push`.
A static IP there lets you register with a broker API (Dhan, Angel One SmartAPI, Fyers, Upstox and
Zerodha all have free personal APIs). Add a broker adapter next to `LiveForwarder` in `engine/broker.py`.
