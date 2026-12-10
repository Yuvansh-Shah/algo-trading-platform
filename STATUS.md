# Bot leaderboard

_Updated 10 Dec 2026 09:45 IST · paper trading · every bot started with ₹50,000 (crypto in USDT)_

| # | Bot | Style | Return | P&L | Today | vs NIFTY | Trades | Win % | Profit factor | Max DD | Open | Health |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **dual_momentum** | positional 1D | +16.62% | +8,310 | +108 | +1.25% | 0 | – | – | -3.6% | 1 | ok |
| 2 | **nifty_buy_hold** | benchmark 1D | +15.37% | +7,684 | +127 | +0.00% | 0 | – | – | -3.0% | 1 | ok |
| 3 | **tv_rating_swing** | swing 1D | +14.21% | +7,103 | +296 | -1.16% | 2 | 50 | 1.86 | -3.1% | 3 | ok |
| 4 | **momentum_rotation** | positional 1D | +11.93% | +5,965 | +194 | -3.44% | 4 | 75 | 31.83 | -4.4% | 3 | ok |
| 5 | **external_signals** | claude 15m | +0.00% | +0 | +0 | -15.37% | 0 | – | – | 0.0% | 0 | ok |
| 6 | **house_core** | positional 1D | -0.07% | -36 | +96 | -15.44% | 0 | – | – | -0.5% | 2 | ok |
| 7 | **house_core_sma100** | positional 1D | -0.07% | -36 | +96 | -15.44% | 0 | – | – | -0.5% | 2 | ok |
| 8 | **ema_crossover** | intraday 15m | -2.35% | -1,176 | -22 | -17.72% | 93 | 40 | 0.93 | -4.4% | 2 | ok |
| 9 | **hourly_macd_swing** | swing 1h | +2.23% | +1,115 | +0 | -13.14% | 5 | 60 | 4.63 | -0.9% | 0 | retired |
| 10 | **gap_and_go** | intraday 15m | +1.40% | +701 | +0 | -13.97% | 10 | 80 | 2.36 | -1.2% | 0 | retired |
| 11 | **vwap_pullback** | intraday 15m | +0.98% | +491 | +0 | -14.39% | 41 | 51 | 1.48 | -1.7% | 0 | retired |
| 12 | **donchian_turtle** | swing 1D | +0.79% | +395 | +0 | -14.58% | 3 | 67 | 2.04 | -2.5% | 0 | retired |
| 13 | **orb_breakout** | intraday 15m | +0.54% | +272 | +0 | -14.82% | 15 | 60 | 1.51 | -1.5% | 0 | retired |
| 14 | **bb_reversion_daily** | swing 1D | +0.47% | +236 | +0 | -14.90% | 1 | 100 | ∞ | -1.5% | 0 | retired |
| 15 | **connors_rsi2** | swing 1D | +0.00% | +0 | +0 | -15.37% | 0 | – | – | 0.0% | 0 | retired |
| 16 | **ema_trend_swing** | swing 1D | +0.00% | +0 | +0 | -15.37% | 0 | – | – | 0.0% | 0 | retired |
| 17 | **vwap_reversion** | intraday 15m | -0.33% | -166 | +0 | -15.70% | 35 | 57 | 1.09 | -1.3% | 0 | retired |
| 18 | **bb_squeeze** | intraday 15m | -0.98% | -492 | +0 | -16.35% | 20 | 40 | 0.68 | -1.4% | 0 | retired |
| 19 | **macd_adx** | intraday 15m | -1.02% | -512 | +0 | -16.39% | 22 | 32 | 0.71 | -1.4% | 0 | retired |
| 20 | **rsi2_scalper** | scalp 15m | -1.53% | -765 | +0 | -16.90% | 35 | 49 | 0.61 | -1.5% | 0 | retired |
| 21 | **tv_rating_scalper** | intraday 15m | -2.79% | -1,397 | +0 | -18.16% | 154 | 41 | 0.98 | -6.4% | 0 | retired |
| 22 | **supertrend_intraday** | intraday 15m | -4.76% | -2,378 | +0 | -20.12% | 73 | 34 | 0.67 | -6.8% | 0 | retired |
| 23 | **crypto_supertrend** | crypto 1h | -8.03% | -4,014 | +0 | -23.40% | 13 | 15 | 0.05 | -8.1% | 0 | retired |

<details><summary>What each bot does</summary>

| Bot | Strategy |
|---|---|
| dual_momentum | Monthly: hold the strongest of NIFTY / Bank NIFTY / Next 50 / Gold ETFs by 6M return, else cash |
| nifty_buy_hold | Benchmark - 100% NIFTY 50 ETF (NIFTYBEES), buy once and hold |
| tv_rating_swing | NIFTY 50 names rated STRONG BUY (1D) + BUY (1W) by TradingView; 7% trailing stop |
| momentum_rotation | Hold top-3 NIFTY 50 by 3M return (above SMA50, TV rating > 0); rotate out below top 10 |
| external_signals | Executes signals Claude writes using the TradingView MCP (claude/mcp_strategies) |
| house_core | 30% NIFTY ETF + 70% monthly dual-momentum ETF pick (cash in LIQUIDBEES if none is up) |
| house_core_sma100 | house_core, but 100% LIQUIDBEES while NIFTY closes below its 100-day average (real-money candidate) |
| ema_crossover | EMA 9/21 cross + RSI + VWAP, with the NIFTY trend, entries before 11:00; 1.5/3 ATR |
| hourly_macd_swing | 1h MACD crosses above signal while above EMA200; exit on cross down; 2/4 ATR |
| gap_and_go | Gap >0.8% + first 15m candle confirms + break of its high/low, 2R |
| vwap_pullback | Trend (EMA20>EMA50) + pullback that holds VWAP, 1 ATR stop, 2R target |
| donchian_turtle | Close above prior 20-day high -> buy; exit below 10-day low; 2 ATR stop |
| orb_breakout | 15-min opening range breakout, long/short, stop at other side, 2R target |
| bb_reversion_daily | Close below lower BB(20,2) while above SMA200 -> buy; exit at the middle band |
| connors_rsi2 | Close > SMA200 and RSI(2) < 10 -> buy; exit close > SMA5 (hold 1-5 days) |
| ema_trend_swing | EMA20>EMA50 uptrend, close crosses back above EMA20 -> buy; 8% trailing stop |
| vwap_reversion | Fade 2-sigma stretches from VWAP, exit back at VWAP |
| bb_squeeze | BB width at a 30-bar low, then a close outside the band; exit at mid band |
| macd_adx | MACD histogram crosses zero with ADX>20 and EMA50 trend; exit on opposite cross |
| rsi2_scalper | RSI(2)<10 above EMA50 (or >90 below), exit on snap-back or after 4 bars |
| tv_rating_scalper | TradingView 15m STRONG BUY/SELL + 1h agreement, with the NIFTY trend, entries before 11:00 |
| supertrend_intraday | Supertrend 10/3 flips on 15m with the NIFTY trend, entries before 11:00; 2R |
| crypto_supertrend | BTC/ETH long while 1h Supertrend 10/3 is up (checked in NSE hours only, USDT) |

</details>

## Open positions

| Bot | Symbol | Qty | Avg | Stop | Target | Opened |
|---|---|---:|---:|---:|---:|---|
| dual_momentum | NSE:BANKBEES | 86 | 569.32 | – | – | 02 Nov 15:10 |
| nifty_buy_hold | NSE:NIFTYBEES | 192 | 256.54 | – | – | 13 Oct 09:45 |
| tv_rating_swing | NSE:ICICIBANK | 12 | 1,383.98 | 1,562.40 | – | 15 Oct 15:05 |
| tv_rating_swing | NSE:DRREDDY | 13 | 1,241.85 | 1,347.85 | – | 19 Oct 15:05 |
| tv_rating_swing | NSE:EICHERMOT | 2 | 8,044.61 | 7,767.36 | – | 19 Nov 15:05 |
| momentum_rotation | NSE:KOTAKBANK | 37 | 439.54 | 386.72 | – | 13 Oct 15:10 |
| momentum_rotation | NSE:HDFCBANK | 21 | 849.22 | 747.16 | – | 20 Nov 15:10 |
| momentum_rotation | NSE:BSE | 4 | 3,967.39 | 3,490.61 | – | 02 Dec 15:10 |
| house_core | NSE:NIFTYBEES | 49 | 296.17 | – | – | 09 Dec 15:10 |
| house_core | NSE:BANKBEES | 51 | 666.73 | – | – | 09 Dec 15:10 |
| house_core_sma100 | NSE:NIFTYBEES | 49 | 296.17 | – | – | 09 Dec 15:10 |
| house_core_sma100 | NSE:BANKBEES | 51 | 666.73 | – | – | 09 Dec 15:10 |
| ema_crossover | NSE:HDFCBANK | 18 | 867.32 | 862.12 | 874.20 | 10 Dec 09:45 |
| ema_crossover | NSE:SBIN | 14 | 1,142.53 | 1,135.03 | 1,153.53 | 10 Dec 09:45 |

## Last 30 fills

| Time (IST) | Bot | Side | Qty | Symbol | Price | P&L | Reason |
|---|---|---|---:|---|---:|---:|---|
| 10 Dec 09:45 | ema_crossover | BUY | 14 | NSE:SBIN | 1,142.53 |  | EMA9>21, RSI 66 |
| 10 Dec 09:45 | ema_crossover | BUY | 18 | NSE:HDFCBANK | 867.32 |  | EMA9>21, RSI 53 |
| 09 Dec 15:10 | house_core_sma100 | BUY | 51 | NSE:BANKBEES | 666.73 |  | risk-on; sleeve BANKBEES |
| 09 Dec 15:10 | house_core_sma100 | BUY | 49 | NSE:NIFTYBEES | 296.17 |  | risk-on; sleeve BANKBEES |
| 09 Dec 15:10 | house_core | BUY | 51 | NSE:BANKBEES | 666.73 |  | risk-on; sleeve BANKBEES |
| 09 Dec 15:10 | house_core | BUY | 49 | NSE:NIFTYBEES | 296.17 |  | risk-on; sleeve BANKBEES |
| 09 Dec 13:20 | ema_crossover | SELL | 9 | NSE:ICICIBANK | 1,665.27 | -86 | stop-loss |
| 09 Dec 10:50 | ema_crossover | SELL | 14 | NSE:SBIN | 1,129.67 | -91 | stop-loss |
| 09 Dec 10:45 | ema_crossover | SELL | 7 | NSE:BHARTIARTL | 2,045.99 | -96 | stop-loss |
| 09 Dec 10:00 | ema_crossover | BUY | 7 | NSE:BHARTIARTL | 2,058.61 |  | EMA9>21, RSI 62 |
| 09 Dec 09:45 | ema_crossover | BUY | 14 | NSE:SBIN | 1,135.63 |  | EMA9>21, RSI 61 |
| 09 Dec 09:45 | ema_crossover | BUY | 9 | NSE:ICICIBANK | 1,674.03 |  | EMA9>21, RSI 66 |
| 08 Dec 15:15 | tv_rating_scalper | SELL | 3 | NSE:LT | 4,161.47 | +14 | intraday square-off |
| 08 Dec 15:15 | tv_rating_scalper | SELL | 18 | NSE:HDFCBANK | 873.18 | +84 | intraday square-off |
| 08 Dec 14:15 | supertrend_intraday | SELL | 9 | NSE:ICICIBANK | 1,662.67 | -18 | Supertrend reversed |
| 08 Dec 12:30 | tv_rating_scalper | SELL | 14 | NSE:SBIN | 1,129.17 | -84 | 15m rating faded (-0.02) |
| 08 Dec 12:30 | supertrend_intraday | SELL | 10 | NSE:AXISBANK | 1,435.31 | -152 | Supertrend reversed |
| 08 Dec 12:25 | supertrend_intraday | SELL | 30 | NSE:KOTAKBANK | 518.65 | -209 | stop-loss |
| 08 Dec 12:10 | ema_crossover | SELL | 31 | NSE:KOTAKBANK | 520.05 | -128 | stop-loss |
| 08 Dec 11:15 | ema_crossover | SELL | 12 | NSE:RELIANCE | 1,330.93 | -119 | stop-loss |
| 08 Dec 10:45 | ema_crossover | BUY | 12 | NSE:RELIANCE | 1,340.17 |  | EMA9>21, RSI 60 |
| 08 Dec 10:40 | ema_crossover | SELL | 53 | NSE:ITC | 305.14 | +102 | target |
| 08 Dec 10:30 | supertrend_intraday | BUY | 30 | NSE:KOTAKBANK | 525.36 |  | Supertrend flipped up |
| 08 Dec 10:15 | ema_crossover | BUY | 31 | NSE:KOTAKBANK | 523.90 |  | EMA9>21, RSI 57 |
| 08 Dec 10:00 | supertrend_intraday | BUY | 10 | NSE:AXISBANK | 1,449.79 |  | Supertrend flipped up |
| 08 Dec 09:45 | supertrend_intraday | BUY | 9 | NSE:ICICIBANK | 1,663.83 |  | Supertrend flipped up |
| 08 Dec 09:40 | ema_crossover | SELL | 14 | NSE:SBIN | 1,137.77 | +82 | target |
| 08 Dec 09:30 | tv_rating_scalper | BUY | 3 | NSE:LT | 4,154.83 |  | TV 15m +0.60 / 1h +0.60 |
| 08 Dec 09:30 | tv_rating_scalper | BUY | 14 | NSE:SBIN | 1,134.63 |  | TV 15m +0.65 / 1h +0.56 |
| 08 Dec 09:25 | tv_rating_scalper | BUY | 18 | NSE:HDFCBANK | 868.07 |  | TV 15m +0.60 / 1h +0.60 |
