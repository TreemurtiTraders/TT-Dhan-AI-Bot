"""Backtest: Top-N gainers -> BULL setup (BUY fut) / Top-N losers -> BEAR setup (SELL fut), past days.
  python stock_futures_backtest_main.py --days 30
  python stock_futures_backtest_main.py --days 20 --max-stocks 40      # quick trial on 40 stocks
Needs a valid Dhan token (historical 5m candles). Results: logs/stock_futures_backtest_trades.csv
"""
import argparse
import json
import logging
import sys
from pathlib import Path

from algo.broker import AuthError, DhanBroker
from algo.config import load_config
from algo.stock_futures import StockFuturesBot
from algo.stock_futures_backtest import fetch_universe, run_backtest, summarize


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--days", type=int, default=30, help="calendar days of 5m history (Dhan max ~90)")
    ap.add_argument("--universe", default=None, help='e.g. "F&O STOCKS" (default) or "NIFTY 50"')
    ap.add_argument("--top-n", type=int, default=None)
    ap.add_argument("--max-stocks", type=int, default=0, help="limit stocks for a quick trial")
    ap.add_argument("--refresh", action="store_true", help="ignore today's cached candles")
    a = ap.parse_args()
    cfg = load_config(a.config)
    base = Path(cfg["_base_dir"])
    (base / "logs").mkdir(exist_ok=True)
    log = logging.getLogger("sf_bt")
    log.setLevel(logging.INFO)
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
    log.addHandler(h)
    acct = next((x for x in cfg["accounts"] if x.get("enabled", True)), None)
    if not acct or "YOUR_" in acct["client_id"] or "YOUR_" in acct["access_token"]:
        log.error("config.json madhe Dhan client_id / access_token bhara.")
        sys.exit(1)
    b = DhanBroker(acct, cfg, True, log)
    try:
        b.validate()
    except AuthError as e:
        log.error("%s", e)
        sys.exit(1)
    bot = StockFuturesBot(cfg, b, log, None, base)
    futs = bot.load_futures()
    syms = [s for s in bot.scan.members(a.universe or bot.sf.get("universe", "F&O STOCKS")) if s in futs]
    if a.max_stocks:
        syms = syms[:a.max_stocks]
    log.info("Backtest: %d stocks, %d days. First run fetches candles (~0.4s per stock), later runs use the cache.", len(syms), a.days)
    data = fetch_universe(bot, syms, a.days, base / "data" / "bt_cache", log, a.refresh)
    tr = run_backtest(bot, data, {s: futs[s]["lot"] for s in futs}, log, a.top_n)
    out = base / "logs" / "stock_futures_backtest_trades.csv"
    tr.to_csv(out, index=False)
    log.info("SUMMARY\n%s", json.dumps(summarize(tr), indent=1, default=str))
    log.info("Trades saved: %s", out)


if __name__ == "__main__":
    main()
