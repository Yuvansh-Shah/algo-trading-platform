# Bot leaderboard

_Updated 08 Dec 2026 10:30 IST · paper trading · every bot started with ₹50,000 (crypto in USDT)_

| # | Bot | Style | Return | P&L | Today | vs NIFTY | Trades | Win % | Profit factor | Max DD | Open | Health |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **dual_momentum** | positional 1D | +16.98% | +8,489 | +397 | +1.47% | 0 | – | – | -3.6% | 1 | ok |
| 2 | **nifty_buy_hold** | benchmark 1D | +15.51% | +7,753 | +374 | +0.00% | 0 | – | – | -3.0% | 1 | ok |
| 3 | **tv_rating_swing** | swing 1D | +14.05% | +7,025 | +350 | -1.46% | 2 | 50 | 1.86 | -3.1% | 3 | ok |
| 4 | **momentum_rotation** | positional 1D | +12.64% | +6,319 | +268 | -2.87% | 4 | 75 | 31.83 | -4.4% | 3 | ok |
| 5 | **bb_reversion_daily** | swing 1D | +0.47% | +236 | +0 | -15.03% | 1 | 100 | ∞ | -1.5% | 0 | ok |
| 6 | **external_signals** | claude 15m | +0.00% | +0 | +0 | -15.51% | 0 | – | – | 0.0% | 0 | ok |
| 7 | **ema_crossover** | intraday 15m | -1.19% | -595 | +191 | -16.70% | 87 | 41 | 1.00 | -4.4% | 2 | ok |
| 8 | **tv_rating_scalper** | intraday 15m | -2.47% | -1,233 | +167 | -17.97% | 151 | 40 | 0.98 | -6.4% | 3 | ok |
| 9 | **supertrend_intraday** | intraday 15m | -3.76% | -1,882 | +95 | -19.27% | 70 | 36 | 0.72 | -6.3% | 3 | ok |
| 10 | **hourly_macd_swing** | swing 1h | +2.23% | +1,115 | +0 | -13.28% | 5 | 60 | 4.63 | -0.9% | 0 | retired |
| 11 | **gap_and_go** | intraday 15m | +1.40% | +701 | +0 | -14.10% | 10 | 80 | 2.36 | -1.2% | 0 | retired |
| 12 | **vwap_pullback** | intraday 15m | +0.98% | +491 | +0 | -14.52% | 41 | 51 | 1.48 | -1.7% | 0 | retired |
| 13 | **donchian_turtle** | swing 1D | +0.79% | +395 | +0 | -14.72% | 3 | 67 | 2.04 | -2.5% | 0 | retired |
| 14 | **orb_breakout** | intraday 15m | +0.54% | +272 | +0 | -14.96% | 15 | 60 | 1.51 | -1.5% | 0 | retired |
| 15 | **connors_rsi2** | swing 1D | +0.00% | +0 | +0 | -15.51% | 0 | – | – | 0.0% | 0 | retired |
| 16 | **ema_trend_swing** | swing 1D | +0.00% | +0 | +0 | -15.51% | 0 | – | – | 0.0% | 0 | retired |
| 17 | **vwap_reversion** | intraday 15m | -0.33% | -166 | +0 | -15.84% | 35 | 57 | 1.09 | -1.3% | 0 | retired |
| 18 | **bb_squeeze** | intraday 15m | -0.98% | -492 | +0 | -16.49% | 20 | 40 | 0.68 | -1.4% | 0 | retired |
| 19 | **macd_adx** | intraday 15m | -1.02% | -512 | +0 | -16.53% | 22 | 32 | 0.71 | -1.4% | 0 | retired |
| 20 | **rsi2_scalper** | scalp 15m | -1.53% | -765 | +0 | -17.04% | 35 | 49 | 0.61 | -1.5% | 0 | retired |
| 21 | **crypto_supertrend** | crypto 1h | -8.03% | -4,014 | +0 | -23.53% | 13 | 15 | 0.05 | -8.1% | 0 | retired |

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
| tv_rating_swing | NSE:ICICIBANK | 12 | 1,383.98 | 1,559.33 | – | 15 Oct 15:05 |
| tv_rating_swing | NSE:DRREDDY | 13 | 1,241.85 | 1,339.66 | – | 19 Oct 15:05 |
| tv_rating_swing | NSE:EICHERMOT | 2 | 8,044.61 | 7,767.36 | – | 19 Nov 15:05 |
| momentum_rotation | NSE:KOTAKBANK | 37 | 439.54 | 386.72 | – | 13 Oct 15:10 |
| momentum_rotation | NSE:HDFCBANK | 21 | 849.22 | 747.16 | – | 20 Nov 15:10 |
| momentum_rotation | NSE:BSE | 4 | 3,967.39 | 3,490.61 | – | 02 Dec 15:10 |
| ema_crossover | NSE:ITC | 53 | 303.06 | 302.02 | 304.95 | 08 Dec 09:25 |
| ema_crossover | NSE:KOTAKBANK | 31 | 523.90 | 521.07 | 529.11 | 08 Dec 10:15 |
| tv_rating_scalper | NSE:HDFCBANK | 18 | 868.07 | 860.96 | 881.79 | 08 Dec 09:25 |
| tv_rating_scalper | NSE:SBIN | 14 | 1,134.63 | 1,125.32 | 1,152.55 | 08 Dec 09:30 |
| tv_rating_scalper | NSE:LT | 3 | 4,154.83 | 4,120.77 | 4,220.46 | 08 Dec 09:30 |
| supertrend_intraday | NSE:ICICIBANK | 9 | 1,663.83 | 1,651.10 | 1,689.20 | 08 Dec 09:45 |
| supertrend_intraday | NSE:AXISBANK | 10 | 1,449.79 | 1,433.87 | 1,477.16 | 08 Dec 10:00 |
| supertrend_intraday | NSE:KOTAKBANK | 30 | 525.36 | 519.00 | 535.19 | 08 Dec 10:30 |

## Last 30 fills

| Time (IST) | Bot | Side | Qty | Symbol | Price | P&L | Reason |
|---|---|---|---:|---|---:|---:|---|
| 08 Dec 10:30 | supertrend_intraday | BUY | 30 | NSE:KOTAKBANK | 525.36 |  | Supertrend flipped up |
| 08 Dec 10:15 | ema_crossover | BUY | 31 | NSE:KOTAKBANK | 523.90 |  | EMA9>21, RSI 57 |
| 08 Dec 10:00 | supertrend_intraday | BUY | 10 | NSE:AXISBANK | 1,449.79 |  | Supertrend flipped up |
| 08 Dec 09:45 | supertrend_intraday | BUY | 9 | NSE:ICICIBANK | 1,663.83 |  | Supertrend flipped up |
| 08 Dec 09:40 | ema_crossover | SELL | 14 | NSE:SBIN | 1,137.77 | +82 | target |
| 08 Dec 09:30 | tv_rating_scalper | BUY | 3 | NSE:LT | 4,154.83 |  | TV 15m +0.60 / 1h +0.60 |
| 08 Dec 09:30 | tv_rating_scalper | BUY | 14 | NSE:SBIN | 1,134.63 |  | TV 15m +0.65 / 1h +0.56 |
| 08 Dec 09:25 | tv_rating_scalper | BUY | 18 | NSE:HDFCBANK | 868.07 |  | TV 15m +0.60 / 1h +0.60 |
| 08 Dec 09:25 | ema_crossover | BUY | 53 | NSE:ITC | 303.06 |  | EMA9>21, RSI 59 |
| 08 Dec 09:25 | ema_crossover | BUY | 14 | NSE:SBIN | 1,131.33 |  | EMA9>21, RSI 58 |
| 07 Dec 15:15 | tv_rating_scalper | SELL | 8 | NSE:SUNPHARMA | 1,909.62 | -9 | intraday square-off |
| 07 Dec 15:15 | tv_rating_scalper | SELL | 13 | NSE:INFY | 1,221.56 | +189 | intraday square-off |
| 07 Dec 15:15 | supertrend_intraday | SELL | 11 | NSE:RELIANCE | 1,334.53 | -56 | intraday square-off |
| 07 Dec 15:15 | supertrend_intraday | SELL | 8 | NSE:SUNPHARMA | 1,909.62 | +26 | intraday square-off |
| 07 Dec 15:15 | ema_crossover | SELL | 8 | NSE:SUNPHARMA | 1,909.62 | -9 | intraday square-off |
| 07 Dec 10:45 | supertrend_intraday | BUY | 11 | NSE:RELIANCE | 1,338.97 |  | Supertrend flipped up |
| 07 Dec 10:20 | tv_rating_scalper | SELL | 6 | NSE:TCS | 2,623.28 | +256 | target |
| 07 Dec 10:00 | tv_rating_scalper | BUY | 8 | NSE:SUNPHARMA | 1,909.78 |  | TV 15m +0.51 / 1h +0.56 |
| 07 Dec 10:00 | ema_crossover | BUY | 8 | NSE:SUNPHARMA | 1,909.78 |  | EMA9>21, RSI 67 |
| 07 Dec 09:45 | tv_rating_scalper | BUY | 13 | NSE:INFY | 1,206.44 |  | TV 15m +0.51 / 1h +0.65 |
| 07 Dec 09:45 | tv_rating_scalper | SELL | 14 | NSE:SBIN | 1,125.77 | +12 | 15m rating faded (-0.42) |
| 07 Dec 09:45 | tv_rating_scalper | SELL | 13 | NSE:INFY | 1,205.96 | +288 | target |
| 07 Dec 09:45 | supertrend_intraday | BUY | 8 | NSE:SUNPHARMA | 1,905.38 |  | Supertrend flipped up |
| 07 Dec 09:30 | tv_rating_scalper | BUY | 6 | NSE:TCS | 2,579.22 |  | TV 15m +0.60 / 1h +0.56 |
| 07 Dec 09:25 | tv_rating_scalper | BUY | 14 | NSE:SBIN | 1,124.32 |  | TV 15m +0.54 / 1h +0.36 |
| 07 Dec 09:25 | tv_rating_scalper | BUY | 13 | NSE:INFY | 1,183.24 |  | TV 15m +0.65 / 1h +0.60 |
| 04 Dec 15:15 | tv_rating_scalper | SELL | 10 | NSE:AXISBANK | 1,445.01 | -11 | intraday square-off |
| 04 Dec 15:15 | tv_rating_scalper | SELL | 9 | NSE:ICICIBANK | 1,658.27 | +11 | intraday square-off |
| 04 Dec 15:15 | supertrend_intraday | SELL | 6 | NSE:TCS | 2,550.89 | +46 | intraday square-off |
| 04 Dec 15:15 | supertrend_intraday | SELL | 13 | NSE:INFY | 1,165.47 | -125 | intraday square-off |
