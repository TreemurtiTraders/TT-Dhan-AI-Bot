"""Trading indicators and causal strategy signals."""
import numpy as np
import pandas as pd

BACKTEST_STRATEGIES = {
    "supertrend_macd": "Supertrend + MACD",
    "supertrend_macd_mt5": "Supertrend + MACD MT5",
    "supertrend": "Supertrend Only",
    "macd": "MACD Crossover",
    "macd_mt5": "MACD MT5 (SMA Signal)",
    "ema_crossover": "EMA Crossover (9/21)",
    "breaker_block": "Breaker Blocks V1 (Pine port)",
    "breaker_block_simple": "Breaker Block (SMC, simple)",
    "both": "Both (ST+MACD & Breaker)",
    "ssl_hybrid": "SSL Hybrid",
    "rules_engine": "Rule-Based Multi-TF Scoring (Option SELL)",
    "rules_engine_buy": "Rule-Based Multi-TF Scoring (Option BUY)",
    "rules_3m_15m": "Rule-Based 3M + 15M (Option SELL)",
    "rules_3m_15m_buy": "Rule-Based 3M + 15M (Option BUY)",
    "rules_opt_sell": "Rule-Based Option Selling Pro (H1/M15)",
}


def supertrend(df, length=7, multiplier=3.0):
    """Adds st_line and st_dir (+1 = green/up, -1 = red/down)."""
    high, low, close = df["high"], df["low"], df["close"]
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1.0 / length, adjust=False).mean()  # Wilder RMA
    hl2 = (high + low) / 2.0
    ub = (hl2 + multiplier * atr).to_numpy()
    lb = (hl2 - multiplier * atr).to_numpy()
    c = close.to_numpy()
    n = len(df)
    fub, flb = np.zeros(n), np.zeros(n)
    direction = np.ones(n, dtype=int)
    for i in range(n):
        if i == 0:
            fub[i], flb[i], direction[i] = ub[i], lb[i], 1
            continue
        fub[i] = ub[i] if (ub[i] < fub[i - 1] or c[i - 1] > fub[i - 1]) else fub[i - 1]
        flb[i] = lb[i] if (lb[i] > flb[i - 1] or c[i - 1] < flb[i - 1]) else flb[i - 1]
        if direction[i - 1] == -1 and c[i] > fub[i - 1]:
            direction[i] = 1
        elif direction[i - 1] == 1 and c[i] < flb[i - 1]:
            direction[i] = -1
        else:
            direction[i] = direction[i - 1]
    out = df.copy()
    out["st_dir"] = direction
    out["st_line"] = np.where(direction == 1, flb, fub)
    return out


def _macd_series(close, fast=12, slow=26, signal=9, signal_type="EMA"):
    """Compute MACD line, signal line (EMA or SMA), and histogram from a close series."""
    macd_line = close.ewm(span=fast, adjust=False).mean() - close.ewm(span=slow, adjust=False).mean()
    if str(signal_type).upper() == "SMA":
        sig_line = macd_line.rolling(max(1, int(signal)), min_periods=1).mean()
    else:
        sig_line = macd_line.ewm(span=signal, adjust=False).mean()
    return macd_line, sig_line, macd_line - sig_line


def macd(df, fast=12, slow=26, signal=9, signal_type="EMA"):
    """Compute MACD, signal (EMA default or SMA for MT5), and histogram columns."""
    out = df.copy()
    out["macd"], out["macd_signal"], out["macd_hist"] = _macd_series(
        out["close"], fast=fast, slow=slow, signal=signal, signal_type=signal_type
    )
    return out


def macd_mt5(df, fast=12, slow=26, signal=9):
    """MACD MT5 (Pine port): EMA fast/slow difference with an SMA signal line."""
    out = df.copy()
    out["macd_mt5"], out["macd_mt5_signal"], out["macd_mt5_hist"] = _macd_series(
        out["close"], fast=fast, slow=slow, signal=signal, signal_type="SMA"
    )
    return out


def rsi(df, length=14):
    """Wilder's RSI (0-100)."""
    out = df.copy()
    delta = out["close"].diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_g = gain.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()
    avg_l = loss.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()
    rs = avg_g / avg_l.replace(0.0, np.nan)
    val = 100.0 - (100.0 / (1.0 + rs))
    val = np.where((avg_l == 0) & (avg_g > 0), 100.0, np.where((avg_l == 0) & (avg_g == 0), 50.0, val))
    out["rsi"] = pd.Series(val, index=out.index).fillna(50.0)
    return out


def _wma(series, length):
    weights = np.arange(1, length + 1, dtype=float)
    return series.rolling(length, min_periods=length).apply(
        lambda values: np.dot(values, weights) / weights.sum(), raw=True)


def _pine_ma(source, length, kind, cfg):
    length = max(1, int(length))
    kind = str(kind).upper()
    if kind == "SMA":
        return source.rolling(length, min_periods=length).mean()
    if kind == "EMA":
        return source.ewm(span=length, adjust=False, min_periods=length).mean()
    if kind == "RMA":
        return source.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()
    if kind == "WMA":
        return _wma(source, length)
    if kind == "DEMA":
        ema = _pine_ma(source, length, "EMA", cfg)
        return 2 * ema - _pine_ma(ema, length, "EMA", cfg)
    if kind == "TEMA":
        ema1 = _pine_ma(source, length, "EMA", cfg)
        ema2 = _pine_ma(ema1, length, "EMA", cfg)
        ema3 = _pine_ma(ema2, length, "EMA", cfg)
        return 3 * ema1 - 3 * ema2 + ema3
    if kind == "TMA":
        first = max(1, int(np.ceil(length / 2)))
        second = max(1, int(np.floor(length / 2)) + 1)
        return _pine_ma(_pine_ma(source, first, "SMA", cfg), second, "SMA", cfg)
    if kind == "LSMA":
        if length == 1:
            return source
        x = np.arange(length, dtype=float)
        x_mean = x.mean()
        denom = np.square(x - x_mean).sum()

        def endpoint(values):
            slope = np.dot(x - x_mean, values - values.mean()) / denom
            return values.mean() + slope * (length - 1 - x_mean)

        return source.rolling(length, min_periods=length).apply(endpoint, raw=True)
    if kind == "HMA":
        half = max(1, length // 2)
        root = max(1, int(round(np.sqrt(length))))
        return _wma(2 * _wma(source, half) - _wma(source, length), root)
    if kind == "VAMA":
        mid = _pine_ma(source, length, "EMA", cfg)
        dev = source - mid
        lookback = max(1, int(cfg.get("volatility_lookback", 10)))
        return mid + (dev.rolling(lookback).max() + dev.rolling(lookback).min()) / 2
    if kind == "KIJUN V2":
        divider = max(1, int(cfg.get("kidiv", 1)))
        conversion_length = max(1, length // divider)
        kijun = (source.rolling(length).max() + source.rolling(length).min()) / 2
        conversion = (source.rolling(conversion_length).max() +
                      source.rolling(conversion_length).min()) / 2
        return (kijun + conversion) / 2
    if kind == "JMA":
        phase = int(cfg.get("jurik_phase", 3))
        phase_ratio = 0.5 if phase < -100 else 2.5 if phase > 100 else phase / 100.0 + 1.5
        beta = 0.45 * (length - 1) / (0.45 * (length - 1) + 2) if length > 1 else 0.0
        alpha = beta ** max(1, int(cfg.get("jurik_power", 1)))
        values = source.to_numpy(dtype=float)
        result = np.zeros(len(values))
        e0 = np.zeros(len(values))
        e1 = np.zeros(len(values))
        e2 = np.zeros(len(values))
        for i, value in enumerate(values):
            prev_e0 = e0[i - 1] if i else 0.0
            prev_e1 = e1[i - 1] if i else 0.0
            prev_e2 = e2[i - 1] if i else 0.0
            prev_jma = result[i - 1] if i else 0.0
            e0[i] = (1 - alpha) * value + alpha * prev_e0
            e1[i] = (value - e0[i]) * (1 - beta) + beta * prev_e1
            e2[i] = ((e0[i] + phase_ratio * e1[i] - prev_jma) * (1 - alpha) ** 2
                     + alpha ** 2 * prev_e2)
            result[i] = e2[i] + prev_jma
        return pd.Series(result, index=source.index)
    if kind == "MCGINLEY":
        ema = _pine_ma(source, length, "EMA", cfg).to_numpy(dtype=float)
        values = source.to_numpy(dtype=float)
        result = np.full(len(values), np.nan)
        for i, value in enumerate(values):
            if i == 0:
                result[i] = ema[i]
            elif np.isnan(result[i - 1]):
                result[i] = ema[i]
            elif result[i - 1] != 0:
                result[i] = result[i - 1] + (value - result[i - 1]) / (
                    length * (value / result[i - 1]) ** 4)
            else:
                result[i] = value
        return pd.Series(result, index=source.index)
    if kind == "MF":
        values = source.to_numpy(dtype=float)
        result = np.zeros(len(values))
        b = np.zeros(len(values))
        c = np.zeros(len(values))
        os = np.zeros(len(values))
        alpha = 2.0 / (length + 1)
        beta = float(cfg.get("beta", 0.8))
        weight = float(cfg.get("z", 0.5))
        for i, value in enumerate(values):
            prev_ts = result[i - 1] if i else value
            prev_b = b[i - 1] if i else value
            prev_c = c[i - 1] if i else value
            a = weight * value + (1 - weight) * prev_ts if cfg.get("feedback", False) else value
            b_candidate = alpha * a + (1 - alpha) * prev_b
            c_candidate = alpha * a + (1 - alpha) * prev_c
            b[i] = a if a > b_candidate else b_candidate
            c[i] = a if a < c_candidate else c_candidate
            os[i] = 1 if a == b[i] else 0 if a == c[i] else (os[i - 1] if i else 0)
            upper = beta * b[i] + (1 - beta) * c[i]
            lower = beta * c[i] + (1 - beta) * b[i]
            result[i] = os[i] * upper + (1 - os[i]) * lower
        return pd.Series(result, index=source.index)
    if kind == "EDSMA":
        values = source.to_numpy(dtype=float)
        zeros = source - source.shift(2)
        avg_zeros = ((zeros + zeros.shift(1)) / 2).to_numpy(dtype=float)
        ssf_length = max(1, int(cfg.get("ssf_length", 20)))
        poles = int(cfg.get("ssf_poles", 2))
        ssf = np.full(len(values), np.nan)
        if poles == 2:
            arg = np.sqrt(2) * np.pi / ssf_length
            a1 = np.exp(-arg)
            b1 = 2 * a1 * np.cos(arg)
            c2, c3 = b1, -(a1 ** 2)
            c1 = 1 - c2 - c3
            for i, value in enumerate(avg_zeros):
                if not np.isnan(value):
                    ssf[i] = c1 * value + c2 * (ssf[i - 1] if i and not np.isnan(ssf[i - 1]) else 0) + c3 * (
                        ssf[i - 2] if i > 1 and not np.isnan(ssf[i - 2]) else 0)
        else:
            arg = np.pi / ssf_length
            a1 = np.exp(-arg)
            b1 = 2 * a1 * np.cos(1.738 * arg)
            c1 = a1 ** 2
            coef2 = b1 + c1
            coef3 = -(c1 + b1 * c1)
            coef4 = c1 ** 2
            coef1 = 1 - coef2 - coef3 - coef4
            for i, value in enumerate(avg_zeros):
                if not np.isnan(value):
                    prev = lambda k: ssf[i - k] if i >= k and not np.isnan(ssf[i - k]) else 0
                    ssf[i] = coef1 * value + coef2 * prev(1) + coef3 * prev(2) + coef4 * prev(3)
        deviation = pd.Series(ssf, index=source.index).rolling(length).std(ddof=0).to_numpy()
        scaled = np.divide(ssf, deviation, out=np.zeros(len(values)), where=deviation != 0)
        alpha = 5 * np.abs(scaled) / length
        result = np.zeros(len(values))
        for i, value in enumerate(values):
            prev = result[i - 1] if i else 0.0
            result[i] = alpha[i] * value + (1 - alpha[i]) * prev
        return pd.Series(result, index=source.index)
    raise ValueError(f"Unsupported SSL Hybrid moving average: {kind}")


def ssl_hybrid(df, cfg):
    """Calculate SSL Hybrid core signals and alert flags from its Pine Script rules."""
    out = df.copy()
    close, high, low = out["close"], out["high"], out["low"]
    baseline_length = max(1, int(cfg.get("baseline_length", 60)))
    ssl2_length = max(1, int(cfg.get("ssl2_length", 5)))
    exit_length = max(1, int(cfg.get("exit_length", 15)))

    baseline = _pine_ma(close, baseline_length, cfg.get("baseline_type", "HMA"), cfg)
    ssl1_high = _pine_ma(high, baseline_length, cfg.get("baseline_type", "HMA"), cfg)
    ssl1_low = _pine_ma(low, baseline_length, cfg.get("baseline_type", "HMA"), cfg)
    ssl2_high = _pine_ma(high, ssl2_length, cfg.get("ssl2_type", "JMA"), cfg)
    ssl2_low = _pine_ma(low, ssl2_length, cfg.get("ssl2_type", "JMA"), cfg)
    exit_high = _pine_ma(high, exit_length, cfg.get("exit_type", "HMA"), cfg)
    exit_low = _pine_ma(low, exit_length, cfg.get("exit_type", "HMA"), cfg)

    def direction(high_ma, low_ma):
        state = np.zeros(len(out), dtype=int)
        previous = 0
        for i, (price, upper, lower) in enumerate(zip(close, high_ma, low_ma)):
            if not np.isnan(upper) and price > upper:
                previous = 1
            elif not np.isnan(lower) and price < lower:
                previous = -1
            state[i] = previous
        return state

    hlv1 = direction(ssl1_high, ssl1_low)
    hlv2 = direction(ssl2_high, ssl2_low)
    hlv3 = direction(exit_high, exit_low)
    ssl1 = pd.Series(np.where(hlv1 < 0, ssl1_high, ssl1_low), index=out.index)
    ssl2 = pd.Series(np.where(hlv2 < 0, ssl2_high, ssl2_low), index=out.index)
    ssl_exit = pd.Series(np.where(hlv3 < 0, exit_high, exit_low), index=out.index)

    tr = pd.concat([high - low, (high - close.shift(1)).abs(),
                    (low - close.shift(1)).abs()], axis=1).max(axis=1)
    atr_length = max(1, int(cfg.get("atr_length", 14)))
    smoothing = str(cfg.get("atr_smoothing", "WMA")).upper()
    atr = _pine_ma(tr, atr_length, smoothing, cfg)
    atr_crit = float(cfg.get("atr_crit", 0.9))
    buy_atr = ((close - atr * atr_crit < ssl2) & (close > baseline) & (close > ssl2))
    sell_atr = ((close + atr * atr_crit > ssl2) & (close < baseline) & (close < ssl2))
    previous_buy = buy_atr.shift(1).fillna(False).astype(bool)
    previous_sell = sell_atr.shift(1).fillna(False).astype(bool)

    previous_close, previous_exit = close.shift(1), ssl_exit.shift(1)
    out["ssl_baseline"] = baseline
    out["ssl1"] = ssl1
    out["ssl2"] = ssl2
    out["ssl_exit"] = ssl_exit
    out["ssl_atr"] = atr
    out["ssl_buy_cont"] = buy_atr
    out["ssl_sell_cont"] = sell_atr
    out["ssl_buy_signal"] = buy_atr & ~previous_buy
    out["ssl_sell_signal"] = sell_atr & ~previous_sell
    out["ssl_exit_long"] = (close < ssl_exit) & (previous_close >= previous_exit)
    out["ssl_exit_short"] = (close > ssl_exit) & (previous_close <= previous_exit)
    return out


def compute(df, ind_cfg, ssl_cfg=None):
    out = supertrend(df, ind_cfg["supertrend_length"], ind_cfg["supertrend_multiplier"])
    out = macd(
        out,
        ind_cfg["macd_fast"],
        ind_cfg["macd_slow"],
        ind_cfg["macd_signal"],
        signal_type=ind_cfg.get("macd_signal_type", "EMA"),
    )
    out = macd_mt5(out, ind_cfg["macd_fast"], ind_cfg["macd_slow"], ind_cfg["macd_signal"])
    out = rsi(out, int(ind_cfg.get("rsi_length", 14)))
    return ssl_hybrid(out, ssl_cfg) if ssl_cfg is not None else out


def classify(st_dir, macd_v, sig_v):
    """BULL: green ST + MACD > signal.  BEAR: red ST + MACD < signal."""
    if st_dir == 1 and macd_v > sig_v:
        return "BULL"
    if st_dir == -1 and macd_v < sig_v:
        return "BEAR"
    return "NEUTRAL"


def breaker_signals_simple(df, lookback=3):
    """Causal SMC Breaker Block signals ('BULL' / 'BEAR' / 'NEUTRAL') on OHLC bars."""
    n = len(df)
    if n < lookback * 2 + 2:
        return ["NEUTRAL"] * n
    o = df["open"].to_numpy(dtype=float)
    h = df["high"].to_numpy(dtype=float)
    l = df["low"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)

    signals = ["NEUTRAL"] * n
    swing_highs, swing_lows = [], []
    bull_cand = None   # (swept_low, last_bull_candle_low)
    bear_cand = None   # (swept_high, last_bear_candle_high)
    active = "NEUTRAL"
    inval = None

    for i in range(n):
        p = i - lookback
        if p >= lookback:
            win_h = h[p - lookback: p + lookback + 1]
            win_l = l[p - lookback: p + lookback + 1]
            if h[p] == np.max(win_h) and h[p] > np.max(h[p + 1: p + lookback + 1]):
                if swing_highs and h[p] > swing_highs[-1][1]:
                    # Higher high after prior swing high: find last bearish candle before p
                    ob_hi = h[p]
                    for j in range(p - 1, max(-1, p - lookback * 3), -1):
                        if c[j] < o[j]:
                            ob_hi = h[j]
                            break
                    bear_cand = (float(h[p]), float(ob_hi))
                swing_highs.append((p, float(h[p])))
            if l[p] == np.min(win_l) and l[p] < np.min(l[p + 1: p + lookback + 1]):
                if swing_lows and l[p] < swing_lows[-1][1]:
                    # Lower low after prior swing low: find last bullish candle before p
                    ob_lo = l[p]
                    for j in range(p - 1, max(-1, p - lookback * 3), -1):
                        if c[j] > o[j]:
                            ob_lo = l[j]
                            break
                    bull_cand = (float(l[p]), float(ob_lo))
                swing_lows.append((p, float(l[p])))

        # Confirm structural break (BOS) into active breaker bias
        if bull_cand is not None and swing_highs and c[i] > swing_highs[-1][1]:
            active, inval = "BULL", bull_cand[0]
            bull_cand = None
        elif bear_cand is not None and swing_lows and c[i] < swing_lows[-1][1]:
            active, inval = "BEAR", bear_cand[0]
            bear_cand = None

        # Invalidate if price breaks beyond the swept swing extreme
        if active == "BULL" and inval is not None and c[i] < inval:
            active, inval = "NEUTRAL", None
        elif active == "BEAR" and inval is not None and c[i] > inval:
            active, inval = "NEUTRAL", None

        signals[i] = active
    return signals


def breaker_signals(df, length=5, use_body=False):
    """Breaker Blocks [V1] (Pine port): 'BULL' while a Long is active, 'BEAR' while a Short is active, else 'NEUTRAL'."""
    from .breaker_v1 import breaker_blocks_v1
    st = breaker_blocks_v1(df, length, use_body)["state"].to_numpy()
    return ["BULL" if x == 1 else "BEAR" if x == -1 else "NEUTRAL" for x in st]


def strategy_signals(ind, strategy="supertrend_macd", ema_fast=9, ema_slow=21, bb=None, rules_cfg=None):
    """Return per-bar ('BULL'|'BEAR'|'NEUTRAL') signal list for `strategy` on computed `ind`."""
    if strategy in ("supertrend_macd", "supertrend_macd_mt5"):
        use_mt5 = strategy == "supertrend_macd_mt5" and "macd_mt5" in ind
        m_col = "macd_mt5" if use_mt5 else "macd"
        s_col = "macd_mt5_signal" if use_mt5 else "macd_signal"
        return [classify(int(d), float(m), float(s))
                for d, m, s in zip(ind["st_dir"], ind[m_col], ind[s_col])]
    if strategy == "supertrend":
        return ["BULL" if int(d) == 1 else "BEAR" for d in ind["st_dir"]]
    if strategy in ("macd", "macd_mt5"):
        use_mt5 = strategy == "macd_mt5" and "macd_mt5" in ind
        m_col = "macd_mt5" if use_mt5 else "macd"
        s_col = "macd_mt5_signal" if use_mt5 else "macd_signal"
        return ["BULL" if m > s else "BEAR" if m < s else "NEUTRAL"
                for m, s in zip(ind[m_col], ind[s_col])]
    if strategy == "ema_crossover":
        ef = ind["close"].ewm(span=ema_fast, adjust=False).mean()
        es = ind["close"].ewm(span=ema_slow, adjust=False).mean()
        return ["BULL" if a > b else "BEAR" if a < b else "NEUTRAL" for a, b in zip(ef, es)]
    if strategy == "breaker_block":
        return breaker_signals(ind, **(bb or {}))
    if strategy == "breaker_block_simple":
        return breaker_signals_simple(ind)
    if strategy == "both":
        st_sigs = strategy_signals(ind, "supertrend_macd")
        bb_sigs = breaker_signals(ind, **(bb or {}))
        return [a if a == b and a in ("BULL", "BEAR") else "NEUTRAL" for a, b in zip(st_sigs, bb_sigs)]
    if strategy == "ssl_hybrid":
        return ["BULL" if buy else "BEAR" if sell else "NEUTRAL"
                for buy, sell in zip(ind["ssl_buy_signal"], ind["ssl_sell_signal"])]
    if strategy in ("rules_engine", "rules_engine_buy", "rules_3m_15m", "rules_3m_15m_buy", "rules_opt_sell"):
        from .rules_engine import rules_cfg_for_mode, rules_engine_signals
        return rules_engine_signals(
            ind,
            rules_cfg=rules_cfg_for_mode(strategy, rules_cfg),
            sell_pro=(strategy == "rules_opt_sell"),
        )
    raise ValueError(f"Unknown strategy: {strategy}")
