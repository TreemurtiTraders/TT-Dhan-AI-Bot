"""Offline test for the stock-futures backtest (synthetic 5m data for 12 stocks, 8 days)."""
import logging
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_stock_futures import FakeBot, synth  # noqa: E402
from algo.config import load_config  # noqa: E402
from algo.stock_futures_backtest import run_backtest, summarize  # noqa: E402

log = logging.getLogger("t")


def main():
    cfg = load_config()
    tmp = Path(tempfile.mkdtemp()); (tmp / "logs").mkdir()
    bot = FakeBot(cfg, tmp)
    rng = np.random.default_rng(7)
    data, lots = {}, {}
    for i in range(12):
        data[f"S{i}"] = synth(n_days=8, drift=float(rng.normal(0, 0.0006)), seed=100 + i)
        lots[f"S{i}"] = 100 + i
    tr = run_backtest(bot, data, lots, log)
    print("trades:", len(tr))
    s = summarize(tr)
    print(s)
    if len(tr):
        assert (tr["qty"] == tr["stock"].map(lambda x: lots[x])).all()
        assert set(tr["reason"]) <= {"STOP_LOSS", "TARGET", "EOD_FORCE_CLOSE", "DATA_END"}
        assert set(tr["side"]) <= {"BUY", "SELL"}
        # one trade / stock / day, max 3 concurrent positions
        assert not tr.duplicated(["date", "stock"]).any()
        for d, g in tr.groupby("date"):
            ev = sorted([(r.entry_time, 1) for r in g.itertuples()] + [(r.exit_time, -1) for r in g.itertuples()])
            c = m = 0
            for _, v in ev:
                c += v; m = max(m, c)
            assert m <= 3, (d, m)
        assert ((tr["net_pnl"] - (tr["gross_pnl"] - tr["charges"])).abs() < 0.02).all()
        # long: target > entry > sl
        l = tr[tr.side == "BUY"]; sh = tr[tr.side == "SELL"]
        assert (l["target"] > l["entry"]).all() and (l["sl"] < l["entry"]).all()
        assert (sh["target"] < sh["entry"]).all() and (sh["sl"] > sh["entry"]).all()
    print("BACKTEST TEST PASSED")


if __name__ == "__main__":
    main()
