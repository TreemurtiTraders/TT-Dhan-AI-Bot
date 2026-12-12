"""Scanner -> Rule-Based setup -> stock futures (PAPER).
  python stock_futures_main.py --scan-only   # only list Top gainers/losers + setup status, no trades
  python stock_futures_main.py               # run the paper-trading loop for the day
"""
import argparse
import logging
import sys
from pathlib import Path

from algo.broker import AuthError, DhanBroker
from algo.config import load_config
from algo.notifier import Notifier
from algo.stock_futures import StockFuturesBot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--scan-only", action="store_true", help="print setups once and exit (no trades)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    base = Path(cfg["_base_dir"])
    (base / "logs").mkdir(exist_ok=True)
    log = logging.getLogger("stock_futures")
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s")
    for h in (logging.FileHandler(base / "logs" / "stock_futures.log", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        log.addHandler(h)
    acct = next((a for a in cfg["accounts"] if a.get("enabled", True)), None)
    if not acct or "YOUR_" in acct["client_id"] or "YOUR_" in acct["access_token"]:
        log.error("config.json madhe Dhan client_id / access_token bhara.")
        sys.exit(1)
    b = DhanBroker(acct, cfg, True, log)
    try:
        b.validate()
    except AuthError as e:
        log.error("%s", e)
        sys.exit(1)
    bot = StockFuturesBot(cfg, b, log, Notifier(cfg, log, tag="[PAPER FUT]"), base)
    if args.scan_only:
        setups, rows = bot.find_setups()
        for r in rows:
            log.info("%-12s %-6s want=%-4s got=%-7s score=%-4s %s", r["stock"], r["list"], r["want"], r.get("signal"),
                     r.get("score", "-"), ",".join(r.get("patterns", [])))
        log.info("SETUPS: %s", [r["stock"] for r in setups] or "none")
        return
    bot.run_forever()


if __name__ == "__main__":
    main()
