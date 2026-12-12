"""Historical strategy backtester on Dhan intraday candles."""
import datetime as dt

from . import paper as paper_sim
from .indicators import BACKTEST_STRATEGIES, compute, strategy_signals


def _hhmm(s):
    h, m = str(s).split(":")
    return dt.time(int(h), int(m))


def _auto_atm_premium(spot, cfg):
    """Estimate ATM option premium when historical option chain is unavailable."""
    is_mcx = cfg["instrument"].get("exchange") == "MCX"
    pct = 0.015 if is_mcx else 0.006
    return max(20.0, paper_sim.tick(spot * pct))


def backtest_candles(df, cfg, params=None):
    """Simulate a selectable short-option strategy across historical candles."""
    p = params or {}
    if df is None or len(df) < 30:
        return {"ok": False, "error": "Not enough candle data (need at least 30 candles)."}

    strategy = str(p.get("strategy") or "supertrend_macd").strip().lower()
    if strategy not in BACKTEST_STRATEGIES:
        return {"ok": False, "error": f"Unknown strategy: {strategy}"}

    tf = int(p.get("tf") or cfg["timeframe_minutes"])
    ind_cfg = dict(cfg["indicators"])
    if p.get("st_len"):
        ind_cfg["supertrend_length"] = max(2, int(p["st_len"]))
    if p.get("st_mult"):
        ind_cfg["supertrend_multiplier"] = max(0.5, float(p["st_mult"]))

    sl_pct = float(p["sl_pct"]) if p.get("sl_pct") not in (None, "") else float(cfg["risk"].get("stop_loss_pct") or 0)
    tgt_pct = float(p["tgt_pct"]) if p.get("tgt_pct") not in (None, "") else float(cfg["risk"].get("target_pct") or 0)
    reenter = cfg["risk"].get("reenter_on_reversal", True) if p.get("reenter") is None else bool(p["reenter"])
    lots = max(1, int(p.get("lots") or 1))
    lot_size = int(p.get("lot_size") or cfg.get("_lot_size") or cfg["instrument"].get("lot_size") or 1)
    qty = lots * lot_size
    mult = int(cfg["instrument"].get("pnl_multiplier", 1))
    prem_override = float(p.get("atm_premium") or 0)

    pc = cfg.get("paper") or {}
    slip = float(pc.get("slippage_pct", 0.0))
    freeze = max(lot_size, (int(cfg["sizing"]["freeze_qty"]) // lot_size) * lot_size)
    n_orders = max(1, (qty + freeze - 1) // freeze)

    t_open = _hhmm(cfg["timing"]["market_open"])
    t_noentry = _hhmm(cfg["timing"]["no_new_entry_after"])
    t_force = _hhmm(cfg["timing"]["force_close_time"])

    ssl_cfg = cfg.get("ssl_hybrid") if strategy == "ssl_hybrid" else None
    rules_cfg = None
    if strategy in ("rules_engine", "rules_engine_buy", "rules_3m_15m", "rules_3m_15m_buy", "rules_opt_sell"):
        from .rules_engine import rules_cfg_for_mode
        base_rc = cfg.get("rules_opt_sell" if strategy == "rules_opt_sell" else "rules_engine")
        rules_cfg = rules_cfg_for_mode(strategy, base_rc)
        if strategy in ("rules_engine", "rules_engine_buy", "rules_opt_sell"):
            if p.get("rules_entry_tf"):
                rules_cfg["entry_tf"] = max(1, int(p["rules_entry_tf"]))
            if p.get("rules_trend_tf"):
                rules_cfg["trend_tf"] = max(int(rules_cfg.get("entry_tf", 15)), int(p["rules_trend_tf"]))
    is_long = strategy in ("rules_engine_buy", "rules_3m_15m_buy")
    ind = compute(df.sort_values("time").reset_index(drop=True), ind_cfg, ssl_cfg)
    signals = strategy_signals(ind, strategy, rules_cfg=rules_cfg)
    bar_tf = tf
    if len(ind) >= 2:
        diffs = ind["time"].diff().dropna().dt.total_seconds() / 60.0
        pos = diffs[diffs > 0]
        if not pos.empty:
            bar_tf = max(1, int(round(float(pos.median()))))
    delta = 0.50

    pos = None
    blocked_signal = None
    cur_day = None
    last_bar_close = None
    trades = []

    def close_pos(exit_raw, reason, bar_ts):
        nonlocal pos, blocked_signal
        exit_side = "SELL" if is_long else "BUY"
        exit_px = paper_sim.slipped(max(0.05, paper_sim.tick(exit_raw)), exit_side, slip)
        exit_chg = paper_sim.charges(exit_side, exit_px, qty * mult, n_orders, pc)
        gross = round(((exit_px - pos["entry_px"]) if is_long else (pos["entry_px"] - exit_px)) * qty * mult, 2)
        chg = round(pos["entry_chg"] + exit_chg, 2)
        net = round(gross - chg, 2)
        trades.append({
            "date": pos["day"],
            "side": f"{'LONG' if is_long else 'SHORT'} {pos['opt']}",
            "entry_time": pos["entry_time"],
            "exit_time": bar_ts.strftime("%Y-%m-%d %H:%M"),
            "spot_entry": round(pos["spot_entry"], 2),
            "spot_exit": round(pos["last_spot"], 2),
            "entry_px": pos["entry_px"],
            "exit_px": exit_px,
            "qty": qty,
            "gross_pnl": gross,
            "charges": chg,
            "net_pnl": net,
            "reason": reason,
        })
        if reason in ("STOP_LOSS", "TARGET"):
            blocked_signal = pos["signal"]
        pos = None

    for i in range(1, len(ind)):
        r = ind.iloc[i]
        close_ts = r["time"] + dt.timedelta(minutes=bar_tf)
        day = close_ts.date().isoformat()
        if cur_day is not None and day != cur_day:
            if pos is not None and last_bar_close is not None:
                close_pos(pos["last_opt"], "EOD_CLOSE", last_bar_close)
            blocked_signal = None
        cur_day = day

        sig = signals[i]
        if blocked_signal and sig != blocked_signal:
            blocked_signal = None

        spot_c = float(r["close"])
        spot_h = float(r["high"])
        spot_l = float(r["low"])
        t = close_ts.time()
        rev_exit = False
        ssl_exit_now = strategy == "ssl_hybrid" and pos is not None and (
            (pos["opt"] == "PE" and bool(r["ssl_exit_long"])) or
            (pos["opt"] == "CE" and bool(r["ssl_exit_short"])))

        if pos is not None:
            sign = -1.0 if pos["opt"] == "PE" else 1.0
            opt_c = max(0.05, paper_sim.tick(pos["entry_px"] + sign * delta * (spot_c - pos["spot_entry"])))
            if pos["opt"] == "PE":
                opt_hi = max(0.05, paper_sim.tick(pos["entry_px"] - delta * (spot_l - pos["spot_entry"])))
                opt_lo = max(0.05, paper_sim.tick(pos["entry_px"] - delta * (spot_h - pos["spot_entry"])))
            else:
                opt_hi = max(0.05, paper_sim.tick(pos["entry_px"] + delta * (spot_h - pos["spot_entry"])))
                opt_lo = max(0.05, paper_sim.tick(pos["entry_px"] + delta * (spot_l - pos["spot_entry"])))
            pos["last_spot"] = spot_c
            pos["last_opt"] = opt_c

            sl_hit = bool(pos["sl"] and (opt_lo <= pos["sl"] if is_long else opt_hi >= pos["sl"]))
            tgt_hit = bool(pos["tgt"] and (opt_hi >= pos["tgt"] if is_long else opt_lo <= pos["tgt"]))
            rev_hit = ((pos["opt"] == "CE" and sig == "BEAR") or (pos["opt"] == "PE" and sig == "BULL")) if is_long else ((pos["opt"] == "PE" and sig == "BEAR") or (pos["opt"] == "CE" and sig == "BULL"))
            if t >= t_force:
                close_pos(opt_c, "EOD_FORCE_CLOSE", close_ts)
            elif sl_hit:
                close_pos(pos["sl"], "STOP_LOSS", close_ts)
            elif tgt_hit:
                close_pos(pos["tgt"], "TARGET", close_ts)
            elif ssl_exit_now:
                close_pos(opt_c, "SSL_EXIT", close_ts)
                rev_exit = True
            elif rev_hit:
                close_pos(opt_c, "SIGNAL_REVERSAL", close_ts)
                rev_exit = True

        if (pos is None and not ssl_exit_now and t_open <= t < t_noentry and
                sig in ("BULL", "BEAR") and blocked_signal != sig):
            if not rev_exit or reenter:
                opt = ("CE" if sig == "BULL" else "PE") if is_long else ("PE" if sig == "BULL" else "CE")
                entry_side = "BUY" if is_long else "SELL"
                base_px = prem_override if prem_override > 0 else _auto_atm_premium(spot_c, cfg)
                entry_px = paper_sim.slipped(base_px, entry_side, slip)
                entry_chg = paper_sim.charges(entry_side, entry_px, qty * mult, n_orders, pc)
                if is_long:
                    sl = max(0.05, paper_sim.tick(entry_px * (1 - sl_pct / 100.0))) if sl_pct else None
                    tgt = paper_sim.tick(entry_px * (1 + tgt_pct / 100.0)) if tgt_pct else None
                else:
                    sl = paper_sim.tick(entry_px * (1 + sl_pct / 100.0)) if sl_pct else None
                    tgt = max(0.05, paper_sim.tick(entry_px * (1 - tgt_pct / 100.0))) if tgt_pct else None
                pos = {
                    "day": day, "opt": opt, "signal": sig,
                    "spot_entry": spot_c, "last_spot": spot_c,
                    "entry_px": entry_px, "last_opt": entry_px,
                    "entry_chg": entry_chg, "sl": sl, "tgt": tgt,
                    "entry_time": close_ts.strftime("%Y-%m-%d %H:%M"),
                }

        last_bar_close = close_ts

    if pos is not None and last_bar_close is not None:
        close_pos(pos["last_opt"], "END_OF_DATA", last_bar_close)

    equity, cum, peak, max_dd = [], 0.0, 0.0, 0.0
    daily_map = {}
    for tr in trades:
        cum = round(cum + tr["net_pnl"], 2)
        equity.append(cum)
        peak = max(peak, cum)
        max_dd = max(max_dd, peak - cum)
        d = daily_map.setdefault(tr["date"], {"date": tr["date"], "trades": 0, "wins": 0, "net_pnl": 0.0})
        d["trades"] += 1
        d["wins"] += 1 if tr["net_pnl"] > 0 else 0
        d["net_pnl"] = round(d["net_pnl"] + tr["net_pnl"], 2)

    wins = [tr["net_pnl"] for tr in trades if tr["net_pnl"] > 0]
    losses = [tr["net_pnl"] for tr in trades if tr["net_pnl"] <= 0]
    sum_w = sum(wins)
    sum_l = abs(sum(losses))
    pf = round(sum_w / sum_l, 2) if sum_l > 0 else (None if not sum_w else 99.99)
    gross_tot = round(sum(tr["gross_pnl"] for tr in trades), 2)
    chg_tot = round(sum(tr["charges"] for tr in trades), 2)
    net_tot = round(sum(tr["net_pnl"] for tr in trades), 2)

    return {
        "ok": True,
        "strategy": strategy,
        "strategy_label": BACKTEST_STRATEGIES[strategy],
        "symbol": cfg["instrument"]["symbol"],
        "tf": tf,
        "candles": len(ind),
        "from_date": ind["time"].iloc[0].strftime("%Y-%m-%d"),
        "to_date": ind["time"].iloc[-1].strftime("%Y-%m-%d"),
        "qty": qty,
        "lots": lots,
        "lot_size": lot_size,
        "pnl_multiplier": mult,
        "summary": {
            "trades": len(trades),
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": round(len(wins) * 100.0 / len(trades), 1) if trades else 0.0,
            "gross_pnl": gross_tot,
            "charges": chg_tot,
            "net_pnl": net_tot,
            "max_drawdown": round(max_dd, 2),
            "profit_factor": pf,
            "avg_win": round(sum_w / len(wins), 2) if wins else 0.0,
            "avg_loss": round(-sum_l / len(losses), 2) if losses else 0.0,
        },
        "equity": equity,
        "daily": list(daily_map.values()),
        "trades": trades,
    }


def run_backtest(engine, params=None):
    """Fetch historical candles for `engine` via its Dhan broker and run `backtest_candles`."""
    p = params or {}
    days = max(1, min(90, int(p.get("days") or 15)))
    tf = int(p.get("tf") or engine.cfg["timeframe_minutes"])
    strat = str(p.get("strategy") or "supertrend_macd").strip().lower()
    fetch_tf = tf
    if strat in ("rules_3m_15m", "rules_3m_15m_buy"):
        fetch_tf = 1
    elif strat in ("rules_engine", "rules_engine_buy", "rules_opt_sell"):
        r_key = "rules_opt_sell" if strat == "rules_opt_sell" else "rules_engine"
        e_tf = int(p.get("rules_entry_tf") or (engine.cfg.get(r_key) or {}).get("entry_tf", 15))
        if e_tf < tf and e_tf % tf != 0:
            fetch_tf = 1
    df = engine.data.get_candles(days=days, interval=fetch_tf)
    return backtest_candles(df, engine.cfg, dict(p, tf=tf))
