"""Offline test for algo/stock_futures.py (fake broker / scanner, no network)."""
import datetime as dt
import logging
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from algo.config import load_config  # noqa: E402
from algo.stock_futures import StockFuturesBot, fut_charges  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
log = logging.getLogger("t")
logging.basicConfig(level=logging.WARNING)


def synth(n_days=6, drift=0.0004, seed=1):
    rng = np.random.default_rng(seed)
    rows, px = [], 1000.0
    day0 = dt.datetime.now(IST).date() - dt.timedelta(days=n_days - 1)
    for d in range(n_days):
        t = dt.datetime.combine(day0 + dt.timedelta(days=d), dt.time(9, 15), tzinfo=IST)
        for _ in range(75):
            o = px
            px = o * (1 + drift + rng.normal(0, 0.0015))
            rows.append({"time": pd.Timestamp(t), "open": o, "high": max(o, px) * 1.0005, "low": min(o, px) * 0.9995,
                         "close": px, "volume": 1000})
            t += dt.timedelta(minutes=5)
    return pd.DataFrame(rows)


class FakeBot(StockFuturesBot):
    def __init__(self, cfg, base):
        super().__init__(cfg, broker=None, log=log, notifier=None, base=base)
        self.prices = {}
        self._futs = {"AAA": {"security_id": "1", "symbol": "AAA-Dec2026-FUT", "lot": 500, "expiry": "2026-12-29"},
                      "BBB": {"security_id": "2", "symbol": "BBB-Dec2026-FUT", "lot": 250, "expiry": "2026-12-29"}}
        self.forced = {}

    def scan_lists(self):
        return ["AAA"], ["BBB"], {}

    def candles(self, stock):
        return synth(drift=0.0004 if stock == "AAA" else -0.0004, seed=1 if stock == "AAA" else 2)

    def fut_ltp(self, fut):
        return self.prices[fut["security_id"]]

    def evaluate(self, stock, now=None):
        r = super().evaluate(stock, now=dt.datetime.now(IST).replace(hour=23, minute=59))   # all synthetic candles are "closed"
        if r is not None:
            r["atr"] = r["atr"] or 5.0
            if stock in self.forced:
                r["signal"] = self.forced[stock]
        return r


def main():
    cfg = load_config()
    tmp = Path(tempfile.mkdtemp())
    (tmp / "logs").mkdir()
    # charges sanity
    assert fut_charges("BUY", 1000, 500, cfg["stock_futures"]["paper"]) > 20
    assert fut_charges("SELL", 1000, 500, cfg["stock_futures"]["paper"]) > fut_charges("BUY", 1000, 500, cfg["stock_futures"]["paper"]) - 5

    bot = FakeBot(cfg, tmp)
    # 1) real rules engine must run on synthetic candles without error
    r = bot.evaluate("AAA")
    assert r and r["signal"] in ("BULL", "BEAR", "NEUTRAL"), r
    print("rules engine ok:", r["signal"], r["score"], r["quality"], "ATR", round(r["atr"], 2))

    # 2) direction filter: gainer needs BULL, loser needs BEAR
    bot.forced = {"AAA": "BEAR", "BBB": "BEAR"}
    setups, _ = bot.find_setups()
    assert [s["stock"] for s in setups] == ["BBB"], setups
    bot.forced = {"AAA": "BULL", "BBB": "BULL"}
    setups, _ = bot.find_setups()
    assert [s["stock"] for s in setups] == ["AAA"], setups

    # 3) entries + long/short SL/target + journal
    bot.forced = {"AAA": "BULL", "BBB": "BEAR"}
    bot.prices = {"1": 1000.0, "2": 2000.0}
    now = dt.datetime.now(IST).replace(hour=11, minute=0)
    opened = bot.run_cycle(now)
    assert sorted(opened) == ["AAA", "BBB"], opened
    a, b = bot.positions["AAA"], bot.positions["BBB"]
    assert a["side"] == "BUY" and a["sl"] < a["entry"] < a["target"], a
    assert b["side"] == "SELL" and b["sl"] > b["entry"] > b["target"], b
    assert a["qty"] == 500 and b["qty"] == 250
    assert bot.run_cycle(now) == []                         # no re-entry (open / done today)

    # 4) monitor: target for long, SL for short
    bot.prices = {"1": a["target"] + 1, "2": b["sl"] + 1}
    bot.monitor(now)
    assert not bot.positions, bot.positions
    j = pd.read_csv(tmp / "logs" / "stock_futures_paper_trades.csv")
    assert list(j["reason"]) == ["TARGET", "STOP_LOSS"], j
    assert j.loc[0, "gross_pnl"] > 0 and j.loc[1, "gross_pnl"] < 0
    bot.done_today.clear()

    # 5) max_positions + EOD close + no entry after cutoff
    bot.sf["max_positions"] = 1
    bot.prices = {"1": 1000.0, "2": 2000.0}
    assert len(bot.run_cycle(now)) == 1
    assert bot.run_cycle(now.replace(hour=15, minute=0)) == []
    bot.monitor(now.replace(hour=15, minute=16))
    assert not bot.positions
    # 6) state persistence
    bot.done_today.clear(); bot.run_cycle(now)
    bot2 = FakeBot(cfg, tmp)
    assert set(bot2.positions) == set(bot.positions) and bot2.positions
    # 7) dashboard rules_setup payload (same logic the /api/scan/rules route uses)
    import threading
    from types import SimpleNamespace
    from algo.dashboard import Dashboard
    fb = FakeBot(cfg, tmp); fb.forced = {"AAA": "BULL", "BBB": "BULL"}
    fb.find_setups = lambda index=None, _o=fb.find_setups: _o()
    d = SimpleNamespace(cfg=cfg, _rules_cache={}, _rules_lock=threading.Lock(), _sfbot=fb, log=log, scan=None)
    out = Dashboard.rules_setup(d, object(), "F&O STOCKS")
    m = {r["stock"]: r["match"] for r in out["rows"]}
    assert m == {"AAA": True, "BBB": False}, m
    assert Dashboard.rules_setup(d, object(), "F&O STOCKS") is out      # cached
    print("ALL STOCK FUTURES TESTS PASSED")


if __name__ == "__main__":
    main()
