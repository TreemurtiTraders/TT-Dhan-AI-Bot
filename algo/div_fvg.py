"""MACD Divergence + FVG retest strategy (M5, spot-level trade plan).

LONG : bullish MACD divergence created -> wait for the 1st bullish FVG -> enter when price retests FVG TOP.
       SL = divergence swing low, TP1 = 1.5R (book 50%), TP2 = 3R (rest).
SHORT: exact opposite (bearish divergence -> 1st bearish FVG -> retest FVG BOTTOM, SL = swing high).
Divergence logic is a 1:1 port of the Pine indicator "MACD with Divergences (MT5)".
"""
import datetime as dt
import numpy as np
import pandas as pd

DEFAULTS = {
    "macd_fast": 12, "macd_slow": 26, "macd_signal": 9,
    "pivot_left": 2, "pivot_right": 1, "max_div_bars": 50,
    "fvg_wait_bars": 30,            # setup expires if no FVG / no retest within these bars
    "tp1_r": 1.5, "tp2_r": 3.0, "tp1_pct": 0.5,
    "be_after_tp1": False,          # True = move SL to entry after TP1
    "sl_buffer": 0.0,               # extra points beyond the swing
    "entry_from": "09:20", "entry_until": "15:00", "force_close": "15:15",
}


def _hhmm(s):
    h, m = str(s).split(":")
    return dt.time(int(h), int(m))


def run(df, **kw):
    """df columns: time, open, high, low, close (M5). Returns (trades list, stats dict)."""
    p = dict(DEFAULTS, **kw)
    df = df.sort_values("time").reset_index(drop=True)
    t_arr = pd.to_datetime(df["time"]).to_numpy()
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))
    n = len(df)
    close_s = pd.Series(c)
    macd = (close_s.ewm(span=p["macd_fast"], adjust=False).mean()
            - close_s.ewm(span=p["macd_slow"], adjust=False).mean()).to_numpy()
    L, R, MAXB = p["pivot_left"], p["pivot_right"], p["max_div_bars"]
    t_from, t_until, t_force = _hhmm(p["entry_from"]), _hhmm(p["entry_until"]), _hhmm(p["force_close"])

    prev_bull = prev_bear = None          # (macd, price, bar)
    setup = None                          # dict(dir, div_bar, swing, fvg=None|(bottom, top, bar))
    pos = None
    trades = []
    cur_day = None

    def close_trade(exit_px, reason, i):
        nonlocal pos
        d, e, r_ = pos["dir"], pos["entry"], pos["risk"]
        parts = pos["exits"] + [(pos["remaining"], exit_px, reason)]
        tot_r = sum(f * d * (px - e) / r_ for f, px, _ in parts)
        trades.append({
            "side": "LONG" if d == 1 else "SHORT", "entry_time": pos["entry_time"], "exit_time": pd.Timestamp(t_arr[i]),
            "entry": round(e, 2), "sl": round(pos["sl0"], 2), "tp1": round(pos["tp1"], 2), "tp2": round(pos["tp2"], 2),
            "tp1_hit": any(x[2] == "TP1" for x in parts), "exit_reason": reason,
            "points": round(sum(f * d * (px - e) for f, px, _ in parts), 2), "R": round(tot_r, 3)})
        pos = None

    for i in range(n):
        ts = pd.Timestamp(t_arr[i])
        day, tm = ts.date(), ts.time()
        if cur_day is not None and day != cur_day:
            if pos is not None:
                close_trade(c[i - 1], "EOD", i - 1)
            setup = prev_bull = prev_bear = None
        cur_day = day

        # ---------- 1) divergence detection (port of the Pine code) ----------
        pv = i - R
        if pv - L >= 0:
            left_l, right_l = macd[pv - L:pv], macd[pv + 1:pv + R + 1]
            if macd[pv] < left_l.min() and macd[pv] < right_l.min():          # pivot low on MACD
                if prev_bull is not None and pv - prev_bull[2] <= MAXB:
                    if l[pv] < prev_bull[1] and macd[pv] > prev_bull[0] and macd[pv] < 0:
                        setup = {"dir": 1, "div_bar": i, "swing": l[pv], "fvg": None}
                prev_bull = (macd[pv], l[pv], pv)
            if macd[pv] > left_l.max() and macd[pv] > right_l.max():          # pivot high on MACD
                if prev_bear is not None and pv - prev_bear[2] <= MAXB:
                    if h[pv] > prev_bear[1] and macd[pv] < prev_bear[0] and macd[pv] > 0:
                        setup = {"dir": -1, "div_bar": i, "swing": h[pv], "fvg": None}
                prev_bear = (macd[pv], h[pv], pv)

        # ---------- 2) manage open trade ----------
        if pos is not None:
            d = pos["dir"]
            stop = pos["sl"]
            if d == 1:
                sl_hit, tp1_hit, tp2_hit = l[i] <= stop, h[i] >= pos["tp1"], h[i] >= pos["tp2"]
            else:
                sl_hit, tp1_hit, tp2_hit = h[i] >= stop, l[i] <= pos["tp1"], l[i] <= pos["tp2"]
            if sl_hit:                                # SL first when both touched (conservative)
                close_trade(stop, "SL" if not pos["tp1_done"] else ("BE" if p["be_after_tp1"] else "SL_AFTER_TP1"), i)
            else:
                if tp1_hit and not pos["tp1_done"]:
                    pos["exits"].append((p["tp1_pct"], pos["tp1"], "TP1"))
                    pos["remaining"] = round(1 - p["tp1_pct"], 6)
                    pos["tp1_done"] = True
                    if p["be_after_tp1"]:
                        pos["sl"] = pos["entry"]
                if pos["tp1_done"] and tp2_hit:
                    close_trade(pos["tp2"], "TP2", i)
                elif tm >= t_force:
                    close_trade(c[i], "EOD_FORCE", i)
        elif tm >= t_force:
            setup = None

        # ---------- 3) FVG + retest for the waiting setup ----------
        if pos is None and setup is not None:
            d = setup["dir"]
            if i - setup["div_bar"] > p["fvg_wait_bars"]:
                setup = None
            elif setup["fvg"] is None:
                if i >= 2 and i > setup["div_bar"]:
                    if d == 1 and l[i] > h[i - 2]:
                        setup["fvg"] = (h[i - 2], l[i], i)          # bottom, top, bar
                    elif d == -1 and h[i] < l[i - 2]:
                        setup["fvg"] = (h[i], l[i - 2], i)          # bottom, top, bar
            elif i > setup["fvg"][2]:
                bottom, top, _ = setup["fvg"]
                if (d == 1 and (c[i] < bottom or l[i] < setup["swing"])) or \
                   (d == -1 and (c[i] > top or h[i] > setup["swing"])):
                    setup = None                                     # FVG failed / swing broken
                elif t_from <= tm < t_until and ((d == 1 and l[i] <= top) or (d == -1 and h[i] >= bottom)):
                    if d == 1:
                        entry, sl = (top if o[i] >= top else o[i]), setup["swing"] - p["sl_buffer"]
                    else:
                        entry, sl = (bottom if o[i] <= bottom else o[i]), setup["swing"] + p["sl_buffer"]
                    risk = d * (entry - sl)
                    if risk > 0:
                        pos = {"dir": d, "entry": entry, "sl": sl, "sl0": sl, "risk": risk, "entry_bar": i,
                               "entry_time": ts, "tp1": entry + d * p["tp1_r"] * risk, "tp2": entry + d * p["tp2_r"] * risk,
                               "tp1_done": False, "remaining": 1.0, "exits": []}
                        setup = None
                        # SL check on the entry bar itself
                        if (d == 1 and l[i] <= sl) or (d == -1 and h[i] >= sl):
                            close_trade(sl, "SL", i)
                    else:
                        setup = None

    if pos is not None:
        close_trade(c[-1], "END_OF_DATA", n - 1)
    return trades, stats(trades)


def stats(trades):
    if not trades:
        return {"trades": 0}
    r = np.array([t["R"] for t in trades])
    eq = np.cumsum(r)
    dd = float(np.max(np.maximum.accumulate(eq) - eq))
    win, loss = r[r > 0].sum(), -r[r <= 0].sum()
    return {"trades": len(r), "win_rate_pct": round(float(100 * (r > 0).mean()), 1), "total_R": round(float(r.sum()), 2),
            "avg_R": round(float(r.mean()), 3), "profit_factor": round(float(win / loss), 2) if loss > 0 else None,
            "max_drawdown_R": round(dd, 2), "tp1_hit_pct": round(float(100 * np.mean([t["tp1_hit"] for t in trades])), 1),
            "long_trades": sum(t["side"] == "LONG" for t in trades), "short_trades": sum(t["side"] == "SHORT" for t in trades)}


if __name__ == "__main__":      # python -m algo.div_fvg candles.csv   (columns: time,open,high,low,close)
    import sys
    data = pd.read_csv(sys.argv[1])
    tr, st = run(data)
    print(st)
    pd.DataFrame(tr).to_csv("div_fvg_trades.csv", index=False)
    print("trades saved -> div_fvg_trades.csv")
