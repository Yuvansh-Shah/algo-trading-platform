# Bot leaderboard

_Updated 03 Dec 2026 09:55 IST · paper trading · every bot started with ₹50,000 (crypto in USDT)_

| # | Bot | Style | Return | P&L | Today | vs NIFTY | Trades | Win % | Profit factor | Max DD | Open | Health |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **dual_momentum** | positional 1D | +15.54% | +7,770 | +140 | +1.25% | 0 | – | – | -3.6% | 1 | ok |
| 2 | **nifty_buy_hold** | benchmark 1D | +14.29% | +7,144 | +236 | +0.00% | 0 | – | – | -3.0% | 1 | ok |
| 3 | **tv_rating_swing** | swing 1D | +11.56% | +5,779 | +65 | -2.73% | 2 | 50 | 1.86 | -3.1% | 3 | ok |
| 4 | **momentum_rotation** | positional 1D | +11.15% | +5,573 | -97 | -3.14% | 4 | 75 | 31.83 | -4.4% | 3 | ok |
| 5 | **bb_reversion_daily** | swing 1D | +0.47% | +236 | +0 | -13.82% | 1 | 100 | ∞ | -1.5% | 0 | ok |
| 6 | **external_signals** | claude 15m | +0.00% | +0 | +0 | -14.29% | 0 | – | – | 0.0% | 0 | ok |
| 7 | **ema_crossover** | intraday 15m | -1.06% | -531 | -16 | -15.35% | 80 | 41 | 1.02 | -4.4% | 1 | ok |
| 8 | **supertrend_intraday** | intraday 15m | -2.42% | -1,208 | -158 | -16.70% | 62 | 37 | 0.86 | -4.7% | 3 | ok |
| 9 | **tv_rating_scalper** | intraday 15m | -2.89% | -1,445 | -148 | -17.18% | 139 | 40 | 0.98 | -5.8% | 3 | ok |
| 10 | **hourly_macd_swing** | swing 1h | +2.23% | +1,115 | +0 | -12.06% | 5 | 60 | 4.63 | -0.9% | 0 | retired |
| 11 | **gap_and_go** | intraday 15m | +1.40% | +701 | +0 | -12.89% | 10 | 80 | 2.36 | -1.2% | 0 | retired |
| 12 | **vwap_pullback** | intraday 15m | +0.98% | +491 | +0 | -13.31% | 41 | 51 | 1.48 | -1.7% | 0 | retired |
| 13 | **donchian_turtle** | swing 1D | +0.79% | +395 | +0 | -13.50% | 3 | 67 | 2.04 | -2.5% | 0 | retired |
| 14 | **orb_breakout** | intraday 15m | +0.54% | +272 | +0 | -13.74% | 15 | 60 | 1.51 | -1.5% | 0 | retired |
| 15 | **connors_rsi2** | swing 1D | +0.00% | +0 | +0 | -14.29% | 0 | – | – | 0.0% | 0 | retired |
| 16 | **ema_trend_swing** | swing 1D | +0.00% | +0 | +0 | -14.29% | 0 | – | – | 0.0% | 0 | retired |
| 17 | **vwap_reversion** | intraday 15m | -0.33% | -166 | +0 | -14.62% | 35 | 57 | 1.09 | -1.3% | 0 | retired |
| 18 | **bb_squeeze** | intraday 15m | -0.98% | -492 | +0 | -15.27% | 20 | 40 | 0.68 | -1.4% | 0 | retired |
| 19 | **macd_adx** | intraday 15m | -1.02% | -512 | +0 | -15.31% | 22 | 32 | 0.71 | -1.4% | 0 | retired |
| 20 | **rsi2_scalper** | scalp 15m | -1.53% | -765 | +0 | -15.82% | 35 | 49 | 0.61 | -1.5% | 0 | retired |
| 21 | **crypto_supertrend** | crypto 1h | -8.03% | -4,014 | +0 | -22.32% | 13 | 15 | 0.05 | -8.1% | 0 | retired |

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
| supertrend_intraday | Supertrend 10/3 flips on 15m with the NIFTY trend, entries before 11:00; 2R |
| tv_rating_scalper | TradingView 15m STRONG BUY/SELL + 1h agreement, with the NIFTY trend, entries before 11:00 |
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
| tv_rating_swing | NSE:ICICIBANK | 12 | 1,383.98 | 1,550.31 | – | 15 Oct 15:05 |
| tv_rating_swing | NSE:DRREDDY | 13 | 1,241.85 | 1,308.60 | – | 19 Oct 15:05 |
| tv_rating_swing | NSE:EICHERMOT | 2 | 8,044.61 | 7,767.36 | – | 19 Nov 15:05 |
| momentum_rotation | NSE:KOTAKBANK | 37 | 439.54 | 386.72 | – | 13 Oct 15:10 |
| momentum_rotation | NSE:HDFCBANK | 21 | 849.22 | 747.16 | – | 20 Nov 15:10 |
| momentum_rotation | NSE:BSE | 4 | 3,967.39 | 3,490.61 | – | 02 Dec 15:10 |
| ema_crossover | NSE:HDFCBANK | 18 | 868.97 | 863.33 | 879.45 | 03 Dec 09:45 |
| supertrend_intraday | NSE:RELIANCE | 11 | 1,358.77 | 1,339.42 | 1,395.76 | 03 Dec 09:45 |
| supertrend_intraday | NSE:HDFCBANK | 18 | 868.97 | 855.50 | 895.11 | 03 Dec 09:45 |
| supertrend_intraday | NSE:ICICIBANK | 9 | 1,660.13 | 1,642.28 | 1,690.05 | 03 Dec 09:45 |
| tv_rating_scalper | NSE:INFY | 13 | 1,170.83 | 1,161.24 | 1,189.33 | 03 Dec 09:30 |
| tv_rating_scalper | NSE:AXISBANK | 11 | 1,416.98 | 1,405.37 | 1,439.37 | 03 Dec 09:30 |
| tv_rating_scalper | NSE:HDFCBANK | 18 | 868.42 | 861.30 | 882.14 | 03 Dec 09:30 |

## Last 30 fills

| Time (IST) | Bot | Side | Qty | Symbol | Price | P&L | Reason |
|---|---|---|---:|---|---:|---:|---|
| 03 Dec 09:45 | supertrend_intraday | BUY | 9 | NSE:ICICIBANK | 1,660.13 |  | Supertrend flipped up |
| 03 Dec 09:45 | supertrend_intraday | BUY | 18 | NSE:HDFCBANK | 868.97 |  | Supertrend flipped up |
| 03 Dec 09:45 | supertrend_intraday | BUY | 11 | NSE:RELIANCE | 1,358.77 |  | Supertrend flipped up |
| 03 Dec 09:45 | ema_crossover | BUY | 18 | NSE:HDFCBANK | 868.97 |  | EMA9>21, RSI 71 |
| 03 Dec 09:30 | tv_rating_scalper | BUY | 18 | NSE:HDFCBANK | 868.42 |  | TV 15m +0.56 / 1h +0.47 |
| 03 Dec 09:30 | tv_rating_scalper | BUY | 11 | NSE:AXISBANK | 1,416.98 |  | TV 15m +0.60 / 1h +0.47 |
| 03 Dec 09:30 | tv_rating_scalper | BUY | 13 | NSE:INFY | 1,170.83 |  | TV 15m +0.60 / 1h +0.47 |
| 02 Dec 15:10 | momentum_rotation | BUY | 4 | NSE:BSE | 3,967.39 |  | 3M perf +24.0% |
| 02 Dec 15:10 | momentum_rotation | SELL | 12 | NSE:DRREDDY | 1,360.63 | -74 | dropped out of top 10 momentum |
| 02 Dec 09:45 | tv_rating_scalper | SELL | 8 | NSE:SUNPHARMA | 1,907.22 | -97 | 15m rating faded (-0.38) |
| 02 Dec 09:35 | supertrend_intraday | SELL | 18 | NSE:HDFCBANK | 856.23 | -65 | stop-loss |
| 02 Dec 09:30 | tv_rating_scalper | SELL | 11 | NSE:AXISBANK | 1,398.52 | -58 | 15m rating faded (-0.49) |
| 02 Dec 09:30 | tv_rating_scalper | SELL | 18 | NSE:HDFCBANK | 859.08 | -63 | 15m rating faded (-0.47) |
| 02 Dec 09:30 | supertrend_intraday | BUY | 18 | NSE:HDFCBANK | 859.42 |  | Supertrend flipped up |
| 02 Dec 09:30 | supertrend_intraday | SELL | 18 | NSE:HDFCBANK | 859.08 | -63 | stop-loss |
| 02 Dec 09:25 | tv_rating_scalper | BUY | 8 | NSE:SUNPHARMA | 1,918.38 |  | TV 15m +0.56 / 1h +0.42 |
| 02 Dec 09:25 | tv_rating_scalper | BUY | 11 | NSE:AXISBANK | 1,403.08 |  | TV 15m +0.56 / 1h +0.49 |
| 02 Dec 09:25 | tv_rating_scalper | BUY | 18 | NSE:HDFCBANK | 862.17 |  | TV 15m +0.60 / 1h +0.47 |
| 02 Dec 09:25 | supertrend_intraday | BUY | 18 | NSE:HDFCBANK | 862.17 |  | Supertrend flipped up |
| 01 Dec 15:15 | supertrend_intraday | SELL | 11 | NSE:AXISBANK | 1,414.32 | -10 | intraday square-off |
| 01 Dec 14:15 | tv_rating_scalper | SELL | 9 | NSE:ICICIBANK | 1,642.87 | +3 | 15m rating faded (-0.05) |
| 01 Dec 12:45 | tv_rating_scalper | SELL | 3 | NSE:LT | 4,159.17 | -71 | 15m rating faded (+0.00) |
| 01 Dec 10:45 | tv_rating_scalper | SELL | 14 | NSE:SBIN | 1,135.27 | -147 | stop-loss |
| 01 Dec 10:45 | ema_crossover | SELL | 11 | NSE:AXISBANK | 1,398.22 | -187 | stop-loss |
| 01 Dec 09:45 | supertrend_intraday | BUY | 11 | NSE:AXISBANK | 1,414.48 |  | Supertrend flipped up |
| 01 Dec 09:45 | ema_crossover | BUY | 11 | NSE:AXISBANK | 1,414.48 |  | EMA9>21, RSI 63 |
| 01 Dec 09:30 | tv_rating_scalper | BUY | 9 | NSE:ICICIBANK | 1,641.73 |  | TV 15m +0.65 / 1h +0.42 |
| 01 Dec 09:25 | tv_rating_scalper | BUY | 3 | NSE:LT | 4,180.84 |  | TV 15m +0.60 / 1h +0.56 |
| 01 Dec 09:25 | tv_rating_scalper | BUY | 14 | NSE:SBIN | 1,145.23 |  | TV 15m +0.60 / 1h +0.56 |
| 30 Nov 15:15 | tv_rating_scalper | SELL | 9 | NSE:ICICIBANK | 1,635.37 | +88 | intraday square-off |
