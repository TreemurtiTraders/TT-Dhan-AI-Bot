# Dhan Intraday Algo (NIFTY ATM options)

Headless intraday algo for **Dhan (dhanhq)**, built for **AWS Windows EC2 + Task Scheduler**.

## Strategy
- NIFTY 50 index, **5-min candles**, evaluated only on **candle close**
- Supertrend (7, 3) + MACD (12, 26, 9)
- **BULL** = Supertrend green AND MACD > Signal -> **SELL ATM PE**
- **BEAR** = Supertrend red AND MACD < Signal -> **SELL ATM CE**
- ATM = spot rounded to nearest 50, nearest weekly expiry (from Dhan scrip master)
- Exits: Stop-loss, Target (% of entry premium), Signal reversal, EOD force close (15:15 IST)
- After an SL/Target exit the same signal will not re-enter until the signal changes

## Day Low/High Breaker (ATM option buying)
Select **Breaker Block (Day Low/High · Buy CE/PE)** from the dashboard's Bot Indicator menu. This is separate from the legacy Breaker Blocks V1 backtest:
- On 5-minute candle closes, a bullish candle after the running day low arms a Long setup. The first bearish order block broken by a close above its top triggers a BUY ATM CE.
- The inverse applies to Shorts: a bearish candle after the running day high arms the setup; a close below the first bullish order block triggers a BUY ATM PE.
- Initial SL is one tick beyond the farther of the broken order-block boundary and the latest confirmed swing low/high.
- Risk is measured on the underlying spot: TP1 is 1.5R. At TP1, half the position is closed (rounded down to whole lots); with only one lot, the whole position closes because a half-lot order is not valid.
- After TP1, the remaining position's spot SL moves to the spot entry, then trails behind newly formed same-direction order blocks. The SL only moves to reduce risk.
- If the dashboard's OI Filter is enabled, its OI/COA conflict checks must also pass before entry.
- Spot levels are monitored in software; option prices are used for order fills and P&L. Normal market-close and entry cutoff times still apply.

## Folder structure
```
dhan_supertrend_macd_algo/
├── main.py              entry point
├── config.json          credentials + all settings (edit this)
├── requirements.txt
├── run_algo.bat         Task Scheduler launcher
├── positions.json       created at runtime in LIVE mode (state, restart recovery)
├── positions_paper.json created at runtime in PAPER mode (kept separate from live on purpose)
├── algo/                config, indicators, broker, instruments, engine, state, notifier, dashboard, optionchain,
│                        symbols (index specs), manager (one engine per symbol), settings, paper
├── tests/test_offline.py   offline sanity test (no broker needed)
├── logs/                supertrend_macd_live.log (strategy log), scheduler_stdout.log, paper_trades.csv (paper journal)
└── data/                daily scrip master cache
```

## Setup (EC2 Windows)
1. Set Windows time zone to **India Standard Time**.
2. Install Python 3.10+ (tick "Add to PATH"). Unzip the project, e.g. `C:\algo\dhan_supertrend_macd_algo`.
3. In a terminal:
   ```
   cd C:\algo\dhan_supertrend_macd_algo
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python tests\test_offline.py
   ```
4. Edit `config.json`: `client_id`, `access_token`, `static_ip` (informational), `lot_multiplier`; Telegram `bot_token` / `chat_id` and `"enabled": true`.
5. Run in **paper mode first** (`"paper_mode": true`, default): real Dhan data, simulated fills (see "Paper trading" below). Set `false` only after you have verified several days.

## SSL Hybrid strategy
The core SSL Hybrid signals are available for backtests and as an optional live strategy. To use it, set `"strategy_mode": "ssl_hybrid"` in `config.json` and restart the app; the default remains `"supertrend_macd"`. SSL2 continuation alerts trigger entries, and SSL3 exit-line crosses close positions. Existing stop-loss, target, and end-of-day controls still apply. The Pine Script's chart styling, plots, and risk table are not rendered in the dashboard.

## Paper trading
Dhan has no paper-trading account, so paper mode is simulated inside this algo: it uses **real Dhan market data** (token + Data API subscription still needed) but **never sends an order** (static IP not needed for paper).
To make results closer to live, every simulated fill is adjusted using `config.json` -> `paper`:
- `slippage_pct` (default 0.25): adverse fill, BUY fills higher and SELL fills lower than LTP (also applies to SL/target exits).
- `apply_charges` + rates: brokerage (Rs 20 per executed order, each freeze-qty slice counts as one order), STT on sell (0.15% of premium), NSE transaction charge, SEBI fee, stamp duty on buy, 18% GST.
- Trade P&L is **net**: `pnl = gross_pnl - charges`. The dashboard, Telegram and EOD summary show net P&L; the trade record keeps `gross_pnl` and `charges` too.
- `journal_csv`: every closed paper trade is appended to `logs/paper_trades.csv` (date, account, symbol, qty, entry/exit time and price, gross, charges, net, reason) - open it in Excel to review.
- Paper uses `positions_paper.json`, live uses `positions.json`, so a simulated position can never be recovered as a real one.
Statutory rates change (STT was raised on 1 Apr 2026): check them against Dhan's brokerage calculator and edit `paper` in `config.json` if needed. Unrealized P&L on the dashboard is still before charges. Paper fills at LTP cannot capture queue position or fast-market gaps, so live results will still differ somewhat.

## Advanced dashboard
Starts automatically with the algo at **http://127.0.0.1:8080** (open it in the browser on the EC2 desktop, or from your PC through an SSH/RDP tunnel).
It shows: mode/status/signal, next-candle countdown, net/realized/unrealized P&L, win rate, live 5-min candles with Supertrend line + MACD panel, open positions with live LTP and unrealized P&L, SL/target, trades table, equity curve and live log tail.
**Option chain + advanced analysis** panel (data only, never places orders), fed by Dhan's option-chain API every 15 s (Dhan allows 1 request / 3 s):
- Expiry selector, PCR (OI and volume) with session trend, max pain, ATM IV with change since start, ATM straddle and expected range, IV-based 1SD move, IV skew, total CE/PE OI and OI change
- Support / resistance walls (top OI) and fresh CE/PE writing, near-ATM buildup (long/short buildup, short covering, long unwinding), ATM Greeks
- Overall bias score with the reasons behind it, plus ALIGNED / CONFLICT versus the algo's Supertrend+MACD signal
- "Your positions vs chain": warns if OI is unwinding at the strike you are short
- Charts: OI by strike, OI change by strike, IV smile, PCR trend; full chain table (ATM +/- 10 strikes) with OI bars
Settings: `config.json` -> `option_chain` (`enabled`, `refresh_seconds`, `strikes_each_side`, `expiry`).
The bias is informational only and does not affect trading decisions.

Controls: **Pause/Resume entries** and **Square off all** (also pauses entries).
Settings in `config.json` -> `dashboard`: `enabled`, `host`, `port`, `password` (HTTP Basic, any username), `allow_controls`.
Keep `host` at `127.0.0.1`. If you set it to `0.0.0.0` you must set a `password` and restrict the port in the EC2 security group to your own IP.

## Multiple accounts
Add more objects to `accounts`. Signals are computed once; each account gets its own lots (`base_lots x lot_multiplier`), position, SL/target and P&L in `positions.json` (`positions_paper.json` in paper mode).
`sizing.lots_by_weekday` e.g. `{"Tuesday": 2}` overrides base lots on a given day (expiry-day sizing).

## Windows Task Scheduler
1. Task Scheduler -> **Create Task** (not Basic).
2. General: name `DhanAlgo`; "Run whether user is logged on or not"; "Run with highest privileges".
3. Triggers: New -> **Weekly**, Mon-Fri, **09:00**.
4. Actions: Start a program -> `C:\algo\dhan_supertrend_macd_algo\run_algo.bat`, Start in: `C:\algo\dhan_supertrend_macd_algo`.
5. Settings: stop task if runs longer than **8 hours**; "If the task fails, restart every 1 minute, up to 3 times".
6. Right-click task -> Run once to test (outside market hours it exits/waits harmlessly).

The script waits until 09:15, runs to 15:30, force-closes at 15:15, then exits.

## Dhan specifics you must handle
- **Access token expires every 24h.** Generate a new token daily (web.dhan.co -> My Profile -> DhanHQ APIs) and paste it into `config.json` before 09:00. If auth fails you get a Telegram alert and the log says so.
- **Static IP**: Dhan order APIs require a whitelisted static IP. Attach an Elastic IP to the EC2 instance and register it with Dhan.
- Orders: MARKET, product INTRADAY, sliced by `freeze_qty` (default 1800 for NIFTY - verify the current exchange limit).
- Lot size is read from the scrip master unless you set `instrument.lot_size`.
- Candle timestamps and the SDK call signatures can differ between dhanhq versions; if the log shows candle/LTP errors, check `pip show dhanhq` against Dhan's docs.

## Risk warning
Naked option selling has **unlimited theoretical risk** and high margin needs. Consider `"hedge": {"enabled": true, "offset_points": 300}` (buys a far OTM option first, sells it back after exit). Backtest, paper trade, and start with 1 lot. Nothing here is investment advice.

## Logs and alerts
- `logs/supertrend_macd_live.log`: waiting status, every candle's indicator values, entry/exit reasons, order responses, tracebacks.
- Telegram: startup, entries, exits, rejections, errors, EOD summary.

## ABC Short-Sell Scanner (alert only, `scanner.py`)
Scans NSE EQ top gainers (>=10%, volume >=1 lakh) between 11:00-15:00, finds A-B-C equal up-legs on 1-min candles,
projects the C-leg high, suggests a short limit just below the round figure (Rs3xx -> 0.30 below), 1.5% SL and cost-to-cost level.
**It never places orders.** Alerts go to console, Telegram and `data/scanner_latest.json`.
- Run: `python scanner.py` (or `run_scanner.bat`); test any time: `python scanner.py --once --anytime`
- Optional `data/universe.csv` (`symbol,mcap_cr`; only these stocks are scanned - use it for the Rs700 cr market-cap filter) and `data/exclude.txt` (2x-margin stocks).
- Settings: `config.json` -> `scanner`. Verify on a live market day that Dhan's quote fields `ohlc.close` (prev close) and `upper_circuit_limit` are present.
- Stocks that touch upper circuit are blacklisted for the day (no re-entry rule). Always check news/margin manually. Short selling has unlimited risk.

## Dashboard v2 (tabs, symbol bar, Profile & API)
Open `http://127.0.0.1:8080`. Tabs: 1 Trading & Chart, 2 Option Chain, 3 COA & Stance, 4 OI Analytics & Log, 5 Trade History / Open Position, 6 Profile & API, plus "All View".
- **Profile & API**: paste the daily Dhan token -> validated with Dhan, saved to `config.json` and hot-swapped (no restart). Telegram token/chat id + "Save & Send Test Alert".
  Saving needs `dashboard.allow_controls: true`. If you ever bind to `0.0.0.0`, set a dashboard `password` first (this page edits your credentials).
- **Symbol bar / Bot indicator / OI Filter**: saved to `config.json -> ui`. Ticked symbols are traded (see "Multi-symbol paper trading" below). “Supertrend + MACD” and “Breaker Block (Day Low/High · Buy CE/PE)” can be selected for live/paper trading. The legacy Breaker Blocks V1, Both, and Chain OI entries are disabled in this build.
- **Trade history**: pick a past date or "Today (live)"; "Download Backup CSV" exports the journal (`logs/paper_trades.csv`, or `logs/live_trades.csv` in live mode).
- Brand name: `config.json -> ui.title`.


## Multi-symbol paper trading + symbol-wise dashboard tabs
**What trades:** every symbol you **tick** in the symbol bar is paper-traded by its **own independent engine** (own 5-min candles, Supertrend+MACD signal, ATM option, lot size from Dhan's scrip master, SL/target, positions file, P&L and option chain). Supported: `NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX` (index options). Specs (Dhan index security id, strike step, freeze qty) are in `algo/symbols.py` - **verify them once** and override per symbol in `config.json -> symbols_cfg`, e.g. `"symbols_cfg": {"BANKNIFTY": {"freeze_qty": 600}}`.
- Tick / untick applies immediately (no restart). Unticking stops *new entries* only; an open position keeps its SL/target/EOD exit.
- A symbol that is only **viewed** (not ticked) runs in **WATCH** mode: chart, signal and option chain, never an order.
- **Live mode safety:** only `instrument.symbol` places real orders; other ticked symbols stay watch-only unless you set `multi.live_trading` to `true` (not recommended before weeks of paper results). `multi.enabled: false` turns multi-symbol trading off completely.
- State files: `positions_paper.json` (primary symbol, unchanged) and `positions_paper_<SYMBOL>.json`. OI log: `data/oi_log_<date>.csv` (primary) and `data/oi_log_<SYMBOL>_<date>.csv`. One shared journal `logs/paper_trades.csv` (the contract name shows the symbol).
- Log lines carry a `[SYMBOL]` prefix and Telegram alerts are tagged `[PAPER][SYMBOL]`.

**Symbol bar:** each chip shows the symbol, its signal (BULL/BEAR), today's net P&L and PAPER / watch.
- Click the symbol name: **Click symbol opens** = *Same tab* updates all data in the current tab, *New tab* opens `?symbol=X` in its own browser tab (re-clicking reuses that symbol's tab). The choice is remembered.
- The arrow icon always opens the symbol in its own tab; Ctrl/Cmd/Shift-click does the same.
- Every browser tab keeps its own symbol in the URL (`http://127.0.0.1:8080/?symbol=BANKNIFTY`), so you can bookmark it or keep several symbols open side by side.
- Header buttons act on the symbol shown in that tab; the **All symbols** strip shows the combined P&L and has *Pause all entries / Resume all / Square off ALL symbols*.
- Trade history, backup CSV, OI log CSV, option chain and live log are all per symbol.
