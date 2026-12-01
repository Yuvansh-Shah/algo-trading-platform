# Bot leaderboard

_Updated 01 Dec 2026 10:40 IST · paper trading · every bot started with ₹50,000 (crypto in USDT)_

| # | Bot | Style | Return | P&L | Today | vs NIFTY | Trades | Win % | Profit factor | Max DD | Open | Health |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **dual_momentum** | positional 1D | +16.25% | +8,127 | +96 | +1.27% | 0 | – | – | -3.6% | 1 | ok |
| 2 | **nifty_buy_hold** | benchmark 1D | +14.99% | +7,494 | -65 | +0.00% | 0 | – | – | -3.0% | 1 | ok |
| 3 | **tv_rating_swing** | swing 1D | +11.97% | +5,986 | +502 | -3.02% | 2 | 50 | 1.86 | -3.1% | 3 | ok |
| 4 | **momentum_rotation** | positional 1D | +11.15% | +5,577 | -106 | -3.83% | 3 | 100 | ∞ | -4.4% | 3 | ok |
| 5 | **bb_reversion_daily** | swing 1D | +0.47% | +236 | +0 | -14.52% | 1 | 100 | ∞ | -1.5% | 0 | ok |
| 6 | **external_signals** | claude 15m | +0.00% | +0 | +0 | -14.99% | 0 | – | – | 0.0% | 0 | ok |
| 7 | **ema_crossover** | intraday 15m | -0.92% | -461 | -141 | -15.91% | 79 | 42 | 1.06 | -4.4% | 1 | ok |
| 8 | **tv_rating_scalper** | intraday 15m | -1.90% | -949 | -111 | -16.89% | 133 | 41 | 1.02 | -5.8% | 3 | ok |
| 9 | **supertrend_intraday** | intraday 15m | -2.04% | -1,018 | -130 | -17.02% | 59 | 39 | 0.89 | -4.7% | 1 | ok |
| 10 | **hourly_macd_swing** | swing 1h | +2.23% | +1,115 | +0 | -12.76% | 5 | 60 | 4.63 | -0.9% | 0 | retired |
| 11 | **gap_and_go** | intraday 15m | +1.40% | +701 | +0 | -13.59% | 10 | 80 | 2.36 | -1.2% | 0 | retired |
| 12 | **vwap_pullback** | intraday 15m | +0.98% | +491 | +0 | -14.01% | 41 | 51 | 1.48 | -1.7% | 0 | retired |
| 13 | **donchian_turtle** | swing 1D | +0.79% | +395 | +0 | -14.20% | 3 | 67 | 2.04 | -2.5% | 0 | retired |
| 14 | **orb_breakout** | intraday 15m | +0.54% | +272 | +0 | -14.44% | 15 | 60 | 1.51 | -1.5% | 0 | retired |
| 15 | **connors_rsi2** | swing 1D | +0.00% | +0 | +0 | -14.99% | 0 | – | – | 0.0% | 0 | retired |
| 16 | **ema_trend_swing** | swing 1D | +0.00% | +0 | +0 | -14.99% | 0 | – | – | 0.0% | 0 | retired |
| 17 | **vwap_reversion** | intraday 15m | -0.33% | -166 | +0 | -15.32% | 35 | 57 | 1.09 | -1.3% | 0 | retired |
| 18 | **bb_squeeze** | intraday 15m | -0.98% | -492 | +0 | -15.97% | 20 | 40 | 0.68 | -1.4% | 0 | retired |
| 19 | **macd_adx** | intraday 15m | -1.02% | -512 | +0 | -16.01% | 22 | 32 | 0.71 | -1.4% | 0 | retired |
| 20 | **rsi2_scalper** | scalp 15m | -1.53% | -765 | +0 | -16.52% | 35 | 49 | 0.61 | -1.5% | 0 | retired |
| 21 | **crypto_supertrend** | crypto 1h | -8.03% | -4,014 | +0 | -23.02% | 13 | 15 | 0.05 | -8.1% | 0 | retired |

<details><summary>What each bot does</summary>

| Bot | Strategy |
|---|---|
| dual_momentum | Monthly: hold the strongest of NIFTY / Bank NIFTY / Next 50 / Gold ETFs by 6M return, else cash |
| nifty_buy_hold | Benchmark - 100% NIFTY 50 ETF (NIFTYBEES), buy once and hold |
| tv_rating_swing | NIFTY 50 names rated STRONG BUY (1D) + BUY (1W) by TradingView; 7% trailing stop |
| momentum_rotation | Hold top-3 NIFTY 50 by 3M return (above SMA50, TV rating > 0); rotate out below top 10 |
| bb_reversion_daily | Close below lower BB(20,2) while above SMA200 -> buy; exit at the middle band |
| external_signals | Executes signals Claude writes using the TradingView MCP (claude/mcp_strategies) |
| ema_crossover | EMA 9/21 cross + RSI + VWAP, with the NIFTY trend, entries before 11:00; 1.5/3 ATR |
| tv_rating_scalper | TradingView 15m STRONG BUY/SELL + 1h agreement, with the NIFTY trend, entries before 11:00 |
| supertrend_intraday | Supertrend 10/3 flips on 15m with the NIFTY trend, entries before 11:00; 2R |
| hourly_macd_swing | 1h MACD crosses above signal while above EMA200; exit on cross down; 2/4 ATR |
| gap_and_go | Gap >0.8% + first 15m candle confirms + break of its high/low, 2R |
| vwap_pullback | Trend (EMA20>EMA50) + pullback that holds VWAP, 1 ATR stop, 2R target |
| donchian_turtle | Close above prior 20-day high -> buy; exit below 10-day low; 2 ATR stop |
| orb_breakout | 15-min opening range breakout, long/short, stop at other side, 2R target |
| connors_rsi2 | Close > SMA200 and RSI(2) < 10 -> buy; exit close > SMA5 (hold 1-5 days) |
| ema_trend_swing | EMA20>EMA50 uptrend, close crosses back above EMA20 -> buy; 8% trailing stop |
| vwap_reversion | Fade 2-sigma stretches from VWAP, exit back at VWAP |
| bb_squeeze | BB width at a 30-bar low, then a close outside the band; exit at mid band |
| macd_adx | MACD histogram crosses zero with ADX>20 and EMA50 trend; exit on opposite cross |
| rsi2_scalper | RSI(2)<10 above EMA50 (or >90 below), exit on snap-back or after 4 bars |
| crypto_supertrend | BTC/ETH long while 1h Supertrend 10/3 is up (checked in NSE hours only, USDT) |

</details>

## Open positions

| Bot | Symbol | Qty | Avg | Stop | Target | Opened |
|---|---|---:|---:|---:|---:|---|
| dual_momentum | NSE:BANKBEES | 86 | 569.32 | – | – | 02 Nov 15:10 |
| nifty_buy_hold | NSE:NIFTYBEES | 192 | 256.54 | – | – | 13 Oct 09:45 |
| tv_rating_swing | NSE:ICICIBANK | 12 | 1,383.98 | 1,542.13 | – | 15 Oct 15:05 |
| tv_rating_swing | NSE:DRREDDY | 13 | 1,241.85 | 1,308.60 | – | 19 Oct 15:05 |
| tv_rating_swing | NSE:EICHERMOT | 2 | 8,044.61 | 7,767.36 | – | 19 Nov 15:05 |
| momentum_rotation | NSE:KOTAKBANK | 37 | 439.54 | 386.72 | – | 13 Oct 15:10 |
| momentum_rotation | NSE:DRREDDY | 12 | 1,365.27 | 1,201.20 | – | 04 Nov 15:10 |
| momentum_rotation | NSE:HDFCBANK | 21 | 849.22 | 747.16 | – | 20 Nov 15:10 |
| ema_crossover | NSE:AXISBANK | 11 | 1,414.48 | 1,402.09 | 1,436.32 | 01 Dec 09:45 |
| tv_rating_scalper | NSE:SBIN | 14 | 1,145.23 | 1,135.84 | 1,163.32 | 01 Dec 09:25 |
| tv_rating_scalper | NSE:LT | 3 | 4,180.84 | 4,146.56 | 4,246.88 | 01 Dec 09:25 |
| tv_rating_scalper | NSE:ICICIBANK | 9 | 1,641.73 | 1,628.27 | 1,667.66 | 01 Dec 09:30 |
| supertrend_intraday | NSE:AXISBANK | 11 | 1,414.48 | 1,379.69 | 1,481.12 | 01 Dec 09:45 |

## Last 30 fills

| Time (IST) | Bot | Side | Qty | Symbol | Price | P&L | Reason |
|---|---|---|---:|---|---:|---:|---|
| 01 Dec 09:45 | supertrend_intraday | BUY | 11 | NSE:AXISBANK | 1,414.48 |  | Supertrend flipped up |
| 01 Dec 09:45 | ema_crossover | BUY | 11 | NSE:AXISBANK | 1,414.48 |  | EMA9>21, RSI 63 |
| 01 Dec 09:30 | tv_rating_scalper | BUY | 9 | NSE:ICICIBANK | 1,641.73 |  | TV 15m +0.65 / 1h +0.42 |
| 01 Dec 09:25 | tv_rating_scalper | BUY | 3 | NSE:LT | 4,180.84 |  | TV 15m +0.60 / 1h +0.56 |
| 01 Dec 09:25 | tv_rating_scalper | BUY | 14 | NSE:SBIN | 1,145.23 |  | TV 15m +0.60 / 1h +0.56 |
| 30 Nov 15:15 | tv_rating_scalper | SELL | 9 | NSE:ICICIBANK | 1,635.37 | +88 | intraday square-off |
| 30 Nov 15:15 | tv_rating_scalper | SELL | 31 | NSE:KOTAKBANK | 513.40 | +91 | intraday square-off |
| 30 Nov 15:15 | tv_rating_scalper | SELL | 18 | NSE:HDFCBANK | 872.78 | +120 | intraday square-off |
| 30 Nov 15:15 | supertrend_intraday | SELL | 13 | NSE:INFY | 1,188.66 | +221 | intraday square-off |
| 30 Nov 15:15 | supertrend_intraday | SELL | 9 | NSE:ICICIBANK | 1,635.37 | +111 | intraday square-off |
| 30 Nov 15:15 | ema_crossover | SELL | 9 | NSE:ICICIBANK | 1,635.37 | +79 | intraday square-off |
| 30 Nov 15:00 | supertrend_intraday | SELL | 11 | NSE:AXISBANK | 1,395.62 | -90 | Supertrend reversed |
| 30 Nov 14:35 | ema_crossover | SELL | 13 | NSE:INFY | 1,189.36 | +231 | target |
| 30 Nov 13:25 | ema_crossover | SELL | 31 | NSE:KOTAKBANK | 516.90 | +200 | target |
| 30 Nov 10:00 | ema_crossover | BUY | 9 | NSE:ICICIBANK | 1,625.73 |  | EMA9>21, RSI 70 |
| 30 Nov 09:45 | tv_rating_scalper | BUY | 9 | NSE:ICICIBANK | 1,624.82 |  | TV 15m +0.56 / 1h +0.47 |
| 30 Nov 09:45 | tv_rating_scalper | BUY | 31 | NSE:KOTAKBANK | 510.20 |  | TV 15m +0.60 / 1h +0.51 |
| 30 Nov 09:45 | supertrend_intraday | BUY | 11 | NSE:AXISBANK | 1,403.08 |  | Supertrend flipped up |
| 30 Nov 09:45 | supertrend_intraday | BUY | 13 | NSE:INFY | 1,171.03 |  | Supertrend flipped up |
| 30 Nov 09:45 | supertrend_intraday | BUY | 9 | NSE:ICICIBANK | 1,622.22 |  | Supertrend flipped up |
| 30 Nov 09:45 | ema_crossover | BUY | 31 | NSE:KOTAKBANK | 510.20 |  | EMA9>21, RSI 67 |
| 30 Nov 09:45 | ema_crossover | BUY | 13 | NSE:INFY | 1,171.03 |  | EMA9>21, RSI 62 |
| 30 Nov 09:30 | tv_rating_scalper | BUY | 18 | NSE:HDFCBANK | 865.67 |  | TV 15m +0.51 / 1h +0.47 |
| 27 Nov 10:30 | tv_rating_scalper | SELL | 14 | NSE:SBIN | 1,141.47 | -65 | 15m rating faded (-0.20) |
| 27 Nov 10:00 | tv_rating_scalper | BUY | 14 | NSE:SBIN | 1,145.53 |  | TV 15m +0.56 / 1h +0.35 |
| 27 Nov 09:35 | tv_rating_scalper | SELL | 13 | NSE:INFY | 1,159.47 | -265 | stop-loss |
| 27 Nov 09:30 | tv_rating_scalper | SELL | 32 | NSE:KOTAKBANK | 507.25 | +29 | 15m rating faded (-0.36) |
| 27 Nov 09:30 | tv_rating_scalper | SELL | 6 | NSE:TCS | 2,592.48 | -235 | stop-loss |
| 27 Nov 09:25 | tv_rating_scalper | BUY | 32 | NSE:KOTAKBANK | 506.10 |  | TV 15m +0.56 / 1h +0.51 |
| 27 Nov 09:25 | tv_rating_scalper | BUY | 6 | NSE:TCS | 2,630.43 |  | TV 15m +0.56 / 1h +0.56 |
