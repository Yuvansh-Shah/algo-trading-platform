# Bot leaderboard

_Updated 01 Jan 2027 10:55 IST · paper trading · every bot started with ₹50,000 (crypto in USDT)_

| # | Bot | Style | Return | P&L | Today | vs NIFTY | Trades | Win % | Profit factor | Max DD | Open | Health |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **dual_momentum** | positional 1D | +14.08% | +7,038 | +80 | +1.76% | 0 | – | – | -4.9% | 1 | ok |
| 2 | **nifty_buy_hold** | benchmark 1D | +12.32% | +6,159 | +132 | +0.00% | 0 | – | – | -4.2% | 1 | ok |
| 3 | **tv_rating_swing** | swing 1D | +10.66% | +5,332 | +184 | -1.65% | 4 | 50 | 2.29 | -4.0% | 3 | ok |
| 4 | **momentum_rotation** | positional 1D | +7.34% | +3,669 | +97 | -4.98% | 9 | 44 | 3.57 | -6.7% | 3 | ok |
| 5 | **external_signals** | claude 15m | +0.00% | +0 | +0 | -12.32% | 0 | – | – | 0.0% | 0 | ok |
| 6 | **ema_crossover** | intraday 15m | -2.17% | -1,087 | -101 | -14.49% | 123 | 41 | 1.00 | -5.5% | 2 | ok |
| 7 | **house_core** | positional 1D | -2.36% | -1,179 | +81 | -14.68% | 0 | – | – | -3.8% | 2 | ok |
| 8 | **house_core_sma100** | positional 1D | -2.36% | -1,179 | +81 | -14.68% | 0 | – | – | -3.8% | 2 | ok |
| 9 | **hourly_macd_swing** | swing 1h | +2.23% | +1,115 | +0 | -10.09% | 5 | 60 | 4.63 | -0.9% | 0 | retired |
| 10 | **gap_and_go** | intraday 15m | +1.40% | +701 | +0 | -10.92% | 10 | 80 | 2.36 | -1.2% | 0 | retired |
| 11 | **vwap_pullback** | intraday 15m | +0.98% | +491 | +0 | -11.34% | 41 | 51 | 1.48 | -1.7% | 0 | retired |
| 12 | **donchian_turtle** | swing 1D | +0.79% | +395 | +0 | -11.53% | 3 | 67 | 2.04 | -2.5% | 0 | retired |
| 13 | **orb_breakout** | intraday 15m | +0.54% | +272 | +0 | -11.77% | 15 | 60 | 1.51 | -1.5% | 0 | retired |
| 14 | **bb_reversion_daily** | swing 1D | +0.47% | +236 | +0 | -11.85% | 1 | 100 | ∞ | -1.5% | 0 | retired |
| 15 | **connors_rsi2** | swing 1D | +0.00% | +0 | +0 | -12.32% | 0 | – | – | 0.0% | 0 | retired |
| 16 | **ema_trend_swing** | swing 1D | +0.00% | +0 | +0 | -12.32% | 0 | – | – | 0.0% | 0 | retired |
| 17 | **vwap_reversion** | intraday 15m | -0.33% | -166 | +0 | -12.65% | 35 | 57 | 1.09 | -1.3% | 0 | retired |
| 18 | **bb_squeeze** | intraday 15m | -0.98% | -492 | +0 | -13.30% | 20 | 40 | 0.68 | -1.4% | 0 | retired |
| 19 | **macd_adx** | intraday 15m | -1.02% | -512 | +0 | -13.34% | 22 | 32 | 0.71 | -1.4% | 0 | retired |
| 20 | **rsi2_scalper** | scalp 15m | -1.53% | -765 | +0 | -13.85% | 35 | 49 | 0.61 | -1.5% | 0 | retired |
| 21 | **tv_rating_scalper** | intraday 15m | -2.79% | -1,397 | +0 | -15.11% | 154 | 41 | 0.98 | -6.4% | 0 | retired |
| 22 | **supertrend_intraday** | intraday 15m | -4.76% | -2,378 | +0 | -17.07% | 73 | 34 | 0.67 | -6.8% | 0 | retired |
| 23 | **crypto_supertrend** | crypto 1h | -8.03% | -4,014 | +0 | -20.35% | 13 | 15 | 0.05 | -8.1% | 0 | retired |

<details><summary>What each bot does</summary>

| Bot | Strategy |
|---|---|
| dual_momentum | Monthly: hold the strongest of NIFTY / Bank NIFTY / Next 50 / Gold ETFs by 6M return, else cash |
| nifty_buy_hold | Benchmark - 100% NIFTY 50 ETF (NIFTYBEES), buy once and hold |
| tv_rating_swing | NIFTY 50 names rated STRONG BUY (1D) + BUY (1W) by TradingView; 7% trailing stop |
| momentum_rotation | Hold top-3 NIFTY 50 by 3M return (above SMA50, TV rating > 0); rotate out below top 10 |
| external_signals | Executes signals Claude writes using the TradingView MCP (claude/mcp_strategies) |
| ema_crossover | EMA 9/21 cross + RSI + VWAP, with the NIFTY trend, entries before 11:00; 1.5/3 ATR |
| house_core | 30% NIFTY ETF + 70% monthly dual-momentum ETF pick (cash in LIQUIDBEES if none is up) |
| house_core_sma100 | house_core, but 100% LIQUIDBEES while NIFTY closes below its 100-day average (real-money candidate) |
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
| tv_rating_swing | NSE:ICICIBANK | 12 | 1,383.98 | 1,563.98 | – | 15 Oct 15:05 |
| tv_rating_swing | NSE:EICHERMOT | 2 | 8,044.61 | 7,960.80 | – | 19 Nov 15:05 |
| tv_rating_swing | NSE:TRENT | 5 | 3,355.97 | 3,128.71 | – | 31 Dec 15:05 |
| momentum_rotation | NSE:ETERNAL | 43 | 410.43 | 361.11 | – | 17 Dec 15:10 |
| momentum_rotation | NSE:TRENT | 5 | 3,317.16 | 2,918.52 | – | 30 Dec 15:10 |
| momentum_rotation | NSE:KOTAKBANK | 34 | 520.15 | 457.64 | – | 30 Dec 15:10 |
| ema_crossover | NSE:SUNPHARMA | -7 | 2,129.47 | 2,140.98 | 2,105.34 | 01 Jan 10:00 |
| ema_crossover | NSE:SBIN | -15 | 1,072.89 | 1,078.39 | 1,061.93 | 01 Jan 10:30 |
| house_core | NSE:NIFTYBEES | 49 | 296.17 | – | – | 09 Dec 15:10 |
| house_core | NSE:BANKBEES | 51 | 666.73 | – | – | 09 Dec 15:10 |
| house_core_sma100 | NSE:NIFTYBEES | 49 | 296.17 | – | – | 09 Dec 15:10 |
| house_core_sma100 | NSE:BANKBEES | 51 | 666.73 | – | – | 09 Dec 15:10 |

## Last 30 fills

| Time (IST) | Bot | Side | Qty | Symbol | Price | P&L | Reason |
|---|---|---|---:|---|---:|---:|---|
| 01 Jan 10:30 | ema_crossover | SELL | 15 | NSE:SBIN | 1,072.89 |  | EMA9<21, RSI 41 |
| 01 Jan 10:00 | ema_crossover | SELL | 7 | NSE:SUNPHARMA | 2,129.47 |  | EMA9<21, RSI 44 |
| 31 Dec 15:05 | tv_rating_swing | BUY | 5 | NSE:TRENT | 3,355.97 |  | TV STRONG BUY +0.65, RSI 63 |
| 31 Dec 15:05 | tv_rating_swing | SELL | 3 | NSE:TITAN | 4,706.76 | -445 | TV rating turned SELL (-0.34) |
| 31 Dec 11:45 | ema_crossover | BUY | 7 | NSE:SUNPHARMA | 2,111.62 | +216 | target |
| 31 Dec 10:15 | ema_crossover | SELL | 7 | NSE:SUNPHARMA | 2,143.47 |  | EMA9<21, RSI 42 |
| 30 Dec 15:10 | momentum_rotation | BUY | 34 | NSE:KOTAKBANK | 520.15 |  | 3M perf +22.1% |
| 30 Dec 15:10 | momentum_rotation | BUY | 5 | NSE:TRENT | 3,317.16 |  | 3M perf +26.8% |
| 30 Dec 15:10 | momentum_rotation | SELL | 10 | NSE:ICICIBANK | 1,632.17 | -120 | dropped out of top 10 momentum |
| 30 Dec 15:10 | momentum_rotation | SELL | 4 | NSE:BSE | 4,040.09 | -1,057 | dropped out of top 10 momentum |
| 29 Dec 15:15 | ema_crossover | BUY | 14 | NSE:INFY | 1,079.42 | +65 | intraday square-off |
| 29 Dec 15:10 | momentum_rotation | BUY | 10 | NSE:ICICIBANK | 1,642.43 |  | 3M perf +26.8% |
| 29 Dec 15:10 | momentum_rotation | SELL | 21 | NSE:HDFCBANK | 847.58 | -54 | dropped out of top 10 momentum |
| 29 Dec 12:45 | ema_crossover | BUY | 14 | NSE:SBIN | 1,081.22 | +121 | target |
| 29 Dec 11:20 | ema_crossover | BUY | 13 | NSE:RELIANCE | 1,219.54 | +138 | target |
| 29 Dec 10:45 | ema_crossover | SELL | 14 | NSE:SBIN | 1,090.38 |  | EMA9<21, RSI 39 |
| 29 Dec 10:00 | ema_crossover | SELL | 14 | NSE:INFY | 1,084.58 |  | EMA9<21, RSI 46 |
| 29 Dec 09:25 | ema_crossover | SELL | 13 | NSE:RELIANCE | 1,230.75 |  | EMA9<21, RSI 48 |
| 28 Dec 11:15 | ema_crossover | BUY | 18 | NSE:HDFCBANK | 861.02 | -29 | stop-loss |
| 28 Dec 10:35 | ema_crossover | BUY | 14 | NSE:SBIN | 1,093.92 | -87 | stop-loss |
| 28 Dec 10:35 | ema_crossover | BUY | 9 | NSE:ICICIBANK | 1,634.53 | -90 | stop-loss |
| 28 Dec 10:30 | ema_crossover | SELL | 14 | NSE:SBIN | 1,088.28 |  | EMA9<21, RSI 45 |
| 28 Dec 09:45 | ema_crossover | SELL | 9 | NSE:ICICIBANK | 1,625.37 |  | EMA9<21, RSI 39 |
| 28 Dec 09:25 | ema_crossover | SELL | 18 | NSE:HDFCBANK | 859.83 |  | EMA9<21, RSI 40 |
| 24 Dec 14:15 | ema_crossover | BUY | 52 | NSE:ITC | 296.71 | +204 | target |
| 24 Dec 12:40 | ema_crossover | BUY | 7 | NSE:SUNPHARMA | 2,135.83 | +117 | target |
| 24 Dec 11:35 | ema_crossover | BUY | 8 | NSE:BHARTIARTL | 1,934.99 | +183 | target |
| 24 Dec 09:45 | ema_crossover | SELL | 52 | NSE:ITC | 300.79 |  | EMA9<21, RSI 38 |
| 24 Dec 09:45 | ema_crossover | SELL | 8 | NSE:BHARTIARTL | 1,958.81 |  | EMA9<21, RSI 32 |
| 24 Dec 09:25 | ema_crossover | SELL | 7 | NSE:SUNPHARMA | 2,153.57 |  | EMA9<21, RSI 45 |
