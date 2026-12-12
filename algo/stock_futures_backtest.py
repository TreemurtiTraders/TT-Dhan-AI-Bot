"""Backtest of the Stock Futures setup on past days.

For every closed 5m candle (09:45 .. no_new_entry_after):
  * rank the universe by % change vs previous day close -> Top-N gainers / Top-N losers (point-in-time, no look-ahead)
  * gainer + BULL rules setup -> BUY, loser + BEAR rules setup -> SELL (entry at the NEXT candle open, + slippage)
  * SL / Target = ATR(entry TF) x stop_atr / target_atr of the signal bar; both hit in one candle -> SL (conservative)
  * force close at force_close_time candle close. Max positions / one trade per stock per day, like live.
Futures price is approximated by the stock (cash) price - basis is ignored. Lot size = current contract lot.
"""
import datetime as dt
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .rules_engine import _infer_base_minutes, _resample_causal, _to_ns, _wilder_atr, evaluate_rules_series, rules_cfg_for_mode
from .stock_futures import IST, _hhmm, _slip, fut_charges


def fetch_universe(bot, symbols, days, cache_dir, log, refresh=False):
    """symbol -> 5m DataFrame. Cached per day in data/bt_cache so a re-run does not hit the API again."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    today, out = dt.date.today().isoformat(), {}
    bot.sf["history_days"] = days
    for i, s in enumerate(symbols, 1):
        f = cache_dir / f"{s}_{bot.sf.get('timeframe_minutes', 5)}m_{days}d_{today}.csv"
        if f.exists() and not refresh:
            df = pd.read_csv(f, parse_dates=["time"])
            df["time"] = pd.to_datetime(df["time"], utc=True).dt.tz_convert(IST)
        else:
            try:
                df = bot.candles(s)
            except Exception as e:  # noqa
                log.warning("candles %s failed: %s", s, e)
                continue
            if not df.empty:
                df.to_csv(f, index=False)
        if len(df) > 100:
            out[s] = df
        if i % 20 == 0:
            log.info("fetched %d/%d", i, len(symbols))
    return out


def _atr_per_bar(df, rules):
    base = _infer_base_minutes(df)
    m, close_ts = _resample_causal(df, int(rules["entry_tf"]), base)
    atr = _wilder_atr(m, int(rules.get("atr_length", 14)))
    bar_close = _to_ns(pd.to_datetime(df["time"]) + pd.Timedelta(minutes=base))
    idx = np.searchsorted(close_ts, bar_close, side="right") - 1
    return np.where(idx >= 0, atr[np.clip(idx, 0, len(atr) - 1)], 0.0)


def run_backtest(bot, data, lots_map, log, top_n=None):
    sf, paper, rules = bot.sf, bot.paper, bot.rules
    top_n = top_n or int(sf.get("top_n", 5))
    t_scan, t_last = _hhmm(sf.get("scan_start_after", "09:45")), _hhmm(sf["no_new_entry_after"])
    t_force, max_pos = _hhmm(sf["force_close_time"]), int(sf["max_positions"])
    one_per_day, lots = sf.get("one_trade_per_stock_per_day", True), int(sf.get("lots", 1))

    # --- per-stock precompute: signals, ATR, prev-day close, % change at every bar
    info = {}
    for s, df in data.items():
        df = df.reset_index(drop=True)
        sigs, ass = evaluate_rules_series(df, rules_cfg=rules)
        d = df["time"].dt.date
        last_close = df.groupby(d)["close"].last()
        prev = d.map(last_close.shift(1))
        df["pct"] = (df["close"] / prev - 1.0) * 100.0
        df["sig"], df["score"] = sigs, [a.score if a else 0 for a in ass]
        df["stop_atr"] = [a.stop_atr if a else 0 for a in ass]
        df["target_atr"] = [a.target_atr if a else 0 for a in ass]
        df["atr"] = _atr_per_bar(df, rules)
        df["date"] = d
        info[s] = df.set_index("time")
    wide = pd.DataFrame({s: df["pct"] for s, df in info.items()}).sort_index()
    wide = wide[wide.index.map(lambda t: t.date()) >= (wide.index.map(lambda t: t.date()).min() + dt.timedelta(days=1))]

    trades, open_pos, done = [], {}, set()
    day_now = None

    def close(s, px_raw, ts, reason):
        p = open_pos.pop(s)
        xs = "SELL" if p["side"] == "BUY" else "BUY"
        px = _slip(px_raw, xs, paper.get("slippage_pct", 0))
        gross = ((px - p["entry"]) if p["side"] == "BUY" else (p["entry"] - px)) * p["qty"]
        chg = p["chg"] + fut_charges(xs, px, p["qty"], paper)
        trades.append({"date": p["entry_ts"].strftime("%Y-%m-%d"), "stock": s, "side": p["side"], "qty": p["qty"],
                       "list": p["list"], "score": p["score"], "entry_time": p["entry_ts"].strftime("%H:%M"),
                       "exit_time": ts.strftime("%H:%M"), "entry": p["entry"], "exit": px, "sl": p["sl"],
                       "target": p["target"], "reason": reason, "gross_pnl": round(gross, 2),
                       "charges": round(chg, 2), "net_pnl": round(gross - chg, 2)})

    for ts, pct_row in wide.iterrows():
        if ts.date() != day_now:                                   # new day: nothing carries over
            for s in list(open_pos):
                close(s, info[s]["close"].asof(ts - pd.Timedelta(minutes=5)), ts, "EOD_FORCE_CLOSE")
            day_now, done = ts.date(), set()
        t = ts.time()
        # 1) manage open positions on this candle (SL first when both touched)
        for s in list(open_pos):
            row = info[s].loc[ts] if ts in info[s].index else None
            if row is None:
                continue
            p, long_ = open_pos[s], open_pos[s]["side"] == "BUY"
            if ts < p["entry_ts"]:
                continue
            hit_sl = row["low"] <= p["sl"] if long_ else row["high"] >= p["sl"]
            hit_tg = row["high"] >= p["target"] if long_ else row["low"] <= p["target"]
            if hit_sl:
                close(s, p["sl"], ts, "STOP_LOSS")
            elif hit_tg:
                close(s, p["target"], ts, "TARGET")
            elif t >= (dt.datetime.combine(dt.date.today(), t_force) - dt.timedelta(minutes=5)).time():
                close(s, row["close"], ts, "EOD_FORCE_CLOSE")
        # 2) signal bar = this closed candle; entry at the next candle open
        if not (t_scan <= t < t_last):
            continue
        ranked = pct_row.dropna().sort_values()
        losers = [s for s in ranked.index[:top_n] if ranked[s] < 0]
        gainers = [s for s in ranked.index[::-1][:top_n] if ranked[s] > 0]
        cands = []
        for lst, names, want in (("GAINER", gainers, "BULL"), ("LOSER", losers, "BEAR")):
            for s in names:
                row = info[s].loc[ts] if ts in info[s].index else None
                if row is not None and row["sig"] == want and row["atr"] > 0:
                    cands.append((row["score"], s, lst, want, row))
        for score, s, lst, want, row in sorted(cands, key=lambda x: -x[0]):
            if len(open_pos) >= max_pos:
                break
            if s in open_pos or (one_per_day and s in done) or s not in lots_map:
                continue
            nxt = info[s].index.searchsorted(ts, side="right")
            if nxt >= len(info[s]) or info[s].index[nxt].date() != ts.date():
                continue
            nts, nrow = info[s].index[nxt], info[s].iloc[nxt]
            side = "BUY" if want == "BULL" else "SELL"
            entry = _slip(float(nrow["open"]), side, paper.get("slippage_pct", 0))
            risk, reward = row["stop_atr"] * row["atr"], row["target_atr"] * row["atr"]
            qty = lots_map[s] * lots
            open_pos[s] = {"side": side, "entry": round(entry, 2), "qty": qty, "entry_ts": nts, "list": lst,
                           "score": int(score), "chg": fut_charges(side, entry, qty, paper),
                           "sl": round(entry - risk if side == "BUY" else entry + risk, 2),
                           "target": round(entry + reward if side == "BUY" else entry - reward, 2)}
            done.add(s)
    for s in list(open_pos):                                       # data ended with an open position
        close(s, info[s]["close"].iloc[-1], info[s].index[-1], "DATA_END")
    return pd.DataFrame(trades)


def summarize(tr):
    if tr.empty:
        return {"trades": 0}
    net = tr["net_pnl"]
    eq = net.cumsum()
    gp, gl = net[net > 0].sum(), -net[net < 0].sum()
    daily = tr.groupby("date")["net_pnl"].sum()
    return {"trades": int(len(tr)), "days": int(daily.size), "win_rate_%": round((net > 0).mean() * 100, 1),
            "net_pnl": round(net.sum(), 2), "gross_pnl": round(tr["gross_pnl"].sum(), 2),
            "charges": round(tr["charges"].sum(), 2), "profit_factor": round(gp / gl, 2) if gl else None,
            "avg_trade": round(net.mean(), 2), "best_day": round(daily.max(), 2), "worst_day": round(daily.min(), 2),
            "max_drawdown": round((eq - eq.cummax()).min(), 2),
            "by_side": tr.groupby("side")["net_pnl"].agg(["count", "sum"]).round(2).to_dict("index"),
            "by_reason": tr["reason"].value_counts().to_dict()}
