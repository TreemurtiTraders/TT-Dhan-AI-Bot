"""Port of the Pine v5 indicator "Breaker Blocks [V1]" (swings -> order blocks -> breakers -> Long/Short
signals with trailing SL). Bar-by-bar, causal. Only the trading logic is ported (no boxes/labels/day levels).

breaker_blocks_v1(df) -> DataFrame[long, short, state, sl, entry]
    long/short : signal on that bar close (alternating: a Long only after a Short and vice-versa)
    state      : 1 = long active, -1 = short active, 0 = flat (trailing SL was hit)
    sl         : trailing SL while a trade is active
CLI backtest (spot, points/R):  python -m algo.breaker_v1 candles.csv      (time,open,high,low,close)
"""
import numpy as np
import pandas as pd


class _OB:
    __slots__ = ("top", "btm", "loc", "breaker", "break_loc")

    def __init__(self, top, btm, loc=0):
        self.top, self.btm, self.loc = top, btm, loc
        self.breaker, self.break_loc = False, None


def _run_breaker_v1(df, length=5, use_body=False):
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))
    n = len(c)
    mx = np.maximum(c, o) if use_body else h
    mn = np.minimum(c, o) if use_body else l
    os_ = 0
    top = {"y": np.nan, "x": 0, "crossed": False}
    btm = {"y": np.nan, "x": 0, "crossed": False}
    bull_obs, bear_obs = [], []                 # index 0 = most recent (Pine unshift)
    last_sig = last_dir = 0
    sl = entry = np.nan
    out = {k: np.full(n, np.nan) for k in (
        "long", "short", "state", "sl", "entry", "raw_long", "raw_short",
        "long_ob_top", "long_ob_btm", "short_ob_top", "short_ob_btm",
        "bull_ob_btm", "bear_ob_top",
    )}

    for i in range(n):
        # ---- swings() ----
        if i >= length:
            upper, lower = h[i - length + 1:i + 1].max(), l[i - length + 1:i + 1].min()
            prev_os = os_
            os_ = 0 if h[i - length] > upper else (1 if l[i - length] < lower else os_)
            if os_ == 0 and prev_os != 0:
                top = {"y": h[i - length], "x": i - length, "crossed": False}
            if os_ == 1 and prev_os != 1:
                btm = {"y": l[i - length], "x": i - length, "crossed": False}

        bear_breaker = bull_breaker = False
        broken_bear_ob = broken_bull_ob = None

        # ---- bullish OB: created when close breaks the last swing high ----
        if not np.isnan(top["y"]) and i >= 1 and c[i] > top["y"] and not top["crossed"]:
            top["crossed"] = True
            minima, maxima, loc = mx[i - 1], mn[i - 1], i - 1
            for k in range(1, i - top["x"]):
                minima = min(mn[i - k], minima)
                if minima == mn[i - k]:
                    maxima, loc = mx[i - k], i - k
            bull_obs.insert(0, _OB(maxima, minima, loc))
        for idx in range(len(bull_obs) - 1, -1, -1):
            el = bull_obs[idx]
            if not el.breaker:
                if min(c[i], o[i]) < el.btm:
                    el.breaker, el.break_loc, bear_breaker = True, i, True   # bullish OB broken down -> Short
                    if broken_bull_ob is None or el.btm > broken_bull_ob.btm:
                        broken_bull_ob = el
            elif c[i] > el.top:
                del bull_obs[idx]

        # ---- bearish OB: created when close breaks the last swing low ----
        if not np.isnan(btm["y"]) and i >= 1 and c[i] < btm["y"] and not btm["crossed"]:
            btm["crossed"] = True
            minima, maxima, loc = mn[i - 1], mx[i - 1], i - 1
            for k in range(1, i - btm["x"]):
                maxima = max(mx[i - k], maxima)
                if maxima == mx[i - k]:
                    minima, loc = mn[i - k], i - k
            bear_obs.insert(0, _OB(maxima, minima, loc))
        for idx in range(len(bear_obs) - 1, -1, -1):
            el = bear_obs[idx]
            if not el.breaker:
                if max(c[i], o[i]) > el.top:
                    el.breaker, el.break_loc, bull_breaker = True, i, True   # bearish OB broken up -> Long
                    if broken_bear_ob is None or el.top < broken_bear_ob.top:
                        broken_bear_ob = el
            elif c[i] < el.btm:
                del bear_obs[idx]

        # ---- trade management & signals ----
        long_sig = bull_breaker and last_dir != 1
        short_sig = bear_breaker and last_dir != -1
        if long_sig or short_sig:
            last_sig = 1 if long_sig else -1
            last_dir = last_sig
            entry = c[i]
            if long_sig:
                sl = bull_obs[0].btm if bull_obs else l[i]
            else:
                sl = bear_obs[0].top if bear_obs else h[i]
        if last_sig == 1 and bull_obs:
            sl = max(sl, bull_obs[0].btm)
        if last_sig == -1 and bear_obs:
            sl = min(sl, bear_obs[0].top)
        if (last_sig == 1 and l[i] <= sl) or (last_sig == -1 and h[i] >= sl):
            out["sl"][i] = sl                                      # SL level that was hit on this bar
            last_sig = 0
        else:
            out["sl"][i] = sl if last_sig != 0 else np.nan
        out["long"][i], out["short"][i] = float(long_sig), float(short_sig)
        out["state"][i], out["entry"][i] = last_sig, entry
        out["raw_long"][i], out["raw_short"][i] = float(bull_breaker), float(bear_breaker)
        if broken_bear_ob is not None:
            out["long_ob_top"][i], out["long_ob_btm"][i] = broken_bear_ob.top, broken_bear_ob.btm
        if broken_bull_ob is not None:
            out["short_ob_top"][i], out["short_ob_btm"][i] = broken_bull_ob.top, broken_bull_ob.btm
        active_bull = next((ob for ob in bull_obs if not ob.breaker), None)
        active_bear = next((ob for ob in bear_obs if not ob.breaker), None)
        if active_bull is not None:
            out["bull_ob_btm"][i] = active_bull.btm
        if active_bear is not None:
            out["bear_ob_top"][i] = active_bear.top
    return out, bull_obs, bear_obs


def breaker_blocks_v1(df, length=5, use_body=False):
    out, _, _ = _run_breaker_v1(df, length, use_body)
    return pd.DataFrame(out, index=df.index)


def day_extreme_breaker(df, length=5, use_body=False):
    """Day-low/high reversal followed by the first opposing breaker-block break."""
    n = len(df)
    if not n:
        return pd.DataFrame(index=df.index, columns=(
            "long", "short", "long_sl", "short_sl", "bull_ob_btm", "bear_ob_top",
        ))

    raw, _, _ = _run_breaker_v1(df, length, use_body)
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))
    if "time" in df:
        dates = pd.to_datetime(df["time"]).dt.date.to_numpy()
    else:
        dates = np.zeros(n, dtype=int)

    long_sig, short_sig = np.zeros(n), np.zeros(n)
    long_sl, short_sl = np.full(n, np.nan), np.full(n, np.nan)
    swing_low, swing_high = np.nan, np.nan
    day_low, day_high = np.nan, np.nan
    long_armed = short_armed = False
    long_done = short_done = False
    prev_day = None
    tick_size = 0.05

    for i in range(n):
        day = dates[i]
        if day != prev_day:
            day_low, day_high = l[i], h[i]
            long_armed = short_armed = False
            long_done = short_done = False
            swing_low = swing_high = np.nan
            prev_day = day
        else:
            if l[i] < day_low:
                day_low, long_armed, long_done = l[i], False, False
            if h[i] > day_high:
                day_high, short_armed, short_done = h[i], False, False

        pivot = i - int(length)
        left = pivot - int(length)
        if left >= 0 and dates[left] == day and dates[i] == day:
            window_l, window_h = l[left:i + 1], h[left:i + 1]
            if l[pivot] == np.min(window_l):
                swing_low = l[pivot]
            if h[pivot] == np.max(window_h):
                swing_high = h[pivot]

        if c[i] > o[i] and c[i] > day_low:
            long_armed = True
        if c[i] < o[i] and c[i] < day_high:
            short_armed = True

        if (raw["raw_long"][i] and long_armed and not long_done
                and c[i] > raw["long_ob_top"][i]):
            block_low = raw["long_ob_btm"][i]
            if not np.isnan(block_low):
                structural_low = min(block_low, swing_low) if not np.isnan(swing_low) else block_low
                stop = round((structural_low - tick_size) / tick_size) * tick_size
                if stop < c[i]:
                    long_sig[i], long_sl[i], long_done = 1.0, stop, True

        if (raw["raw_short"][i] and short_armed and not short_done
                and c[i] < raw["short_ob_btm"][i]):
            block_high = raw["short_ob_top"][i]
            if not np.isnan(block_high):
                structural_high = max(block_high, swing_high) if not np.isnan(swing_high) else block_high
                stop = round((structural_high + tick_size) / tick_size) * tick_size
                if stop > c[i]:
                    short_sig[i], short_sl[i], short_done = 1.0, stop, True

    ambiguous = (long_sig > 0) & (short_sig > 0)
    long_sig[ambiguous], short_sig[ambiguous] = 0.0, 0.0
    long_sl[ambiguous], short_sl[ambiguous] = np.nan, np.nan
    return pd.DataFrame({
        "long": long_sig, "short": short_sig, "long_sl": long_sl, "short_sl": short_sl,
        "bull_ob_btm": raw["bull_ob_btm"], "bear_ob_top": raw["bear_ob_top"],
    }, index=df.index)


def breaker_chart_overlay(df, length=5, use_body=False, tail=80, show_bull=1, show_bear=1):
    """Return Pine [V1] chart overlays (day levels, OB/breaker boxes, signals, trailing SL) for the last `tail` bars."""
    n = len(df)
    if n == 0:
        return {"levels": {}, "boxes": [], "long": [], "short": [], "sl": []}
    out, bull_obs, bear_obs = _run_breaker_v1(df, length, use_body)
    start = max(0, n - tail)
    levels = {}
    if "time" in df:
        dates = pd.to_datetime(df["time"]).dt.date
        today = dates.iloc[-1]
        cur = df[dates == today]
        if not cur.empty:
            levels["th"] = round(float(cur["high"].max()), 2)
            levels["tl"] = round(float(cur["low"].min()), 2)
        prev_dates = [d for d in dates.unique() if d < today]
        if prev_dates:
            prev = df[dates == prev_dates[-1]]
            levels["pdh"] = round(float(prev["high"].max()), 2)
            levels["pdl"] = round(float(prev["low"].min()), 2)
            levels["pdc"] = round(float(prev["close"].iloc[-1]), 2)
    boxes = []
    for kind, obs, lim in (("bull", bull_obs, show_bull), ("bear", bear_obs, show_bear)):
        for ob in obs[:max(0, int(lim))]:
            boxes.append({
                "kind": kind, "top": round(float(ob.top), 2), "btm": round(float(ob.btm), 2),
                "i0": int(ob.loc - start),
                "bi": None if ob.break_loc is None else int(ob.break_loc - start),
                "breaker": bool(ob.breaker),
            })
    sl_slice = [None if np.isnan(v) else round(float(v), 2) for v in out["sl"][start:]]
    return {
        "levels": levels, "boxes": boxes,
        "long": [int(v) for v in out["long"][start:]],
        "short": [int(v) for v in out["short"][start:]],
        "sl": sl_slice,
    }


def spot_backtest(df, length=5, use_body=False):
    """Simple spot-level simulation of the indicator: enter on signal close, exit on trailing SL or reverse signal,
    flat at day end. Returns (trades, stats). R is measured against the initial SL (only if SL is beyond entry)."""
    r = breaker_blocks_v1(df, length, use_body)
    t = pd.to_datetime(df["time"]).reset_index(drop=True) if "time" in df else None
    c = df["close"].to_numpy(dtype=float)
    trades, pos = [], None
    state_prev = 0
    for i in range(len(df)):
        day_change = t is not None and i > 0 and t[i].date() != t[i - 1].date()
        if pos and day_change:
            trades.append(_close(pos, c[i - 1], "EOD", t[i - 1] if t is not None else i - 1))
            pos = None
        st, ls, ss = r["state"].iat[i], r["long"].iat[i], r["short"].iat[i]
        if pos and (ls or ss) and ((ls and pos["dir"] == -1) or (ss and pos["dir"] == 1)):
            trades.append(_close(pos, c[i], "REVERSE", t[i] if t is not None else i))
            pos = None
        if pos and st == 0:
            trades.append(_close(pos, r["sl"].iat[i], "SL", t[i] if t is not None else i))
            pos = None
        if (ls or ss) and pos is None and st != 0:
            d = 1 if ls else -1
            pos = {"dir": d, "entry": c[i], "sl0": r["sl"].iat[i], "time": t[i] if t is not None else i}
    if pos:
        trades.append(_close(pos, c[-1], "END", t.iloc[-1] if t is not None else len(c) - 1))
    pts = np.array([x["points"] for x in trades]) if trades else np.array([])
    rs = [x["R"] for x in trades if x["R"] is not None]
    st = {"trades": len(trades)}
    if len(trades):
        st.update({"win_rate_pct": round(float((pts > 0).mean() * 100), 1), "total_points": round(float(pts.sum()), 1),
                   "avg_R": round(float(np.mean(rs)), 3) if rs else None,
                   "signals_long": int(r["long"].sum()), "signals_short": int(r["short"].sum())})
    return trades, st


def _close(pos, px, why, when):
    risk = pos["dir"] * (pos["entry"] - pos["sl0"])
    pts = pos["dir"] * (px - pos["entry"])
    return {"side": "LONG" if pos["dir"] == 1 else "SHORT", "entry_time": pos["time"], "exit_time": when,
            "entry": round(pos["entry"], 2), "sl0": round(float(pos["sl0"]), 2), "exit": round(float(px), 2),
            "exit_reason": why, "points": round(float(pts), 2), "R": round(float(pts / risk), 3) if risk > 0 else None}


if __name__ == "__main__":
    import sys
    data = pd.read_csv(sys.argv[1])
    tr, st = spot_backtest(data)
    print(st)
    pd.DataFrame(tr).to_csv("breaker_v1_trades.csv", index=False)
    print("trades saved -> breaker_v1_trades.csv")
