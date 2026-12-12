"""Config loading with defaults merged under user's config.json."""
import copy
import json
import sys
from pathlib import Path

# When packaged as an .exe (PyInstaller) the writable folder is the one containing the .exe, not the temp unpack dir.
BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent

DEFAULTS = {
    "strategy_name": "supertrend_macd_live",
    "strategy_mode": "supertrend_macd",     # or "day_low_breaker" (day-extreme reversal + first OB break)
    "breaker": {"length": 5, "use_body": False},
    "paper_mode": True,
    # paper-mode realism (ignored in live mode). Rates as of Dec 2026 - verify on Dhan's brokerage calculator.
    "paper": {
        "slippage_pct": 0.25,          # adverse fill: BUY higher, SELL lower, % of price
        "apply_charges": True,
        "brokerage_per_order": 20.0,   # Dhan F&O flat per executed order (each freeze-qty slice = 1 order)
        "stt_sell_pct": 0.15,          # STT on option premium, sell side (since 1 Apr 2026)
        "exchange_txn_pct": 0.03553,   # NSE options txn charge incl. IPFT, % of premium, both sides
        "sebi_per_crore": 10.0,
        "stamp_buy_pct": 0.003,        # buy side only
        "gst_pct": 18.0,               # on brokerage + txn + SEBI
        "journal_csv": True,           # logs/paper_trades.csv
    },
    "instrument": {
        "symbol": "NIFTY", "index_security_id": "13",
        "index_exchange_segment": "IDX_I", "index_instrument_type": "INDEX",
        "lot_size": None, "strike_step": 50,
    },
    "timeframe_minutes": 5,
    "indicators": {
        "supertrend_length": 7, "supertrend_multiplier": 3.0,
        "macd_fast": 12, "macd_slow": 26, "macd_signal": 9, "macd_signal_type": "EMA",
    },
    "ssl_hybrid": {
        "baseline_type": "HMA", "baseline_length": 60,
        "ssl2_type": "JMA", "ssl2_length": 5, "atr_crit": 0.9,
        "exit_type": "HMA", "exit_length": 15,
        "atr_length": 14, "atr_smoothing": "WMA",
        "jurik_phase": 3, "jurik_power": 1, "kidiv": 1,
        "volatility_lookback": 10, "beta": 0.8, "feedback": False, "z": 0.5,
        "ssf_length": 20, "ssf_poles": 2,
    },
    "rules_engine": {
        "entry_tf": 15, "trend_tf": 60,
        "min_score": 70, "stop_atr": 1.2, "target_atr": 2.4, "min_reward_risk_ratio": 1.5,
        "swing_lookback": 3, "breakout_lookback": 10, "ema_fast": 50, "ema_slow": 200,
        "rsi_length": 14, "atr_length": 14,
        "news_before_minutes": 30, "news_after_minutes": 15, "block_on_news_unavailable": False,
    },
    "rules_opt_sell": {
        "entry_tf": 15, "trend_tf": 60, "otm_steps": 1,
        "min_score": 70, "stop_atr": 1.4, "target_atr": 2.0, "min_reward_risk_ratio": 1.3,
        "swing_lookback": 3, "breakout_lookback": 10, "ema_fast": 50, "ema_slow": 200,
        "rsi_length": 14, "atr_length": 14, "min_atr_ratio": 0.65, "max_atr_ratio": 2.2,
        "news_before_minutes": 30, "news_after_minutes": 15, "block_on_news_unavailable": False,
    },
    "risk": {"stop_loss_pct": 30.0, "target_pct": 50.0, "reenter_on_reversal": True, "sl_to_cost_pnl": 1500.0},
    "hedge": {"enabled": False, "offset_points": 300},
    "sizing": {"base_lots": 1, "lots_by_weekday": {}, "freeze_qty": 1800},
    "timing": {
        "market_open": "09:15", "no_new_entry_after": "15:00",
        "force_close_time": "15:15", "market_close": "15:30",
        "candle_delay_seconds": 3, "monitor_interval_seconds": 5,
    },
    "dashboard": {"enabled": True, "host": "127.0.0.1", "port": 8080, "password": "", "allow_controls": True, "browser": "vscode"},
    "option_chain": {"enabled": True, "refresh_seconds": 15, "strikes_each_side": 10, "expiry": "nearest",
                     "oi_log_minutes": 3, "oi_log_strikes_each_side": 10, "oi_log_include_atm": False, "coa_ratio_pct": 75, "oi_log_coa_metric": "oi"},
    "telegram": {"enabled": False, "bot_token": "", "chat_id": "",
                 "position_report_minutes": 15, "position_report_when_empty": True,
                 "position_report_on_change": True},
    # multi-symbol: every TICKED symbol in the dashboard symbol bar is traded by its own engine (paper mode).
    # In LIVE mode only instrument.symbol trades unless live_trading is true.
    "multi": {"enabled": True, "live_trading": False},
    "accounts": [],
}


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path=None):
    p = Path(path) if path else BASE_DIR / "config.json"
    with open(p, encoding="utf-8") as f:
        user = json.load(f)
    cfg = _merge(DEFAULTS, user)
    ui_ind = (cfg.get("ui") or {}).get("indicator")
    if ui_ind in ("supertrend_macd", "supertrend_macd_mt5", "macd_mt5", "coa_ltp", "breaker_block", "day_low_breaker", "ssl_hybrid", "rules_engine", "rules_engine_buy", "rules_3m_15m", "rules_3m_15m_buy", "rules_opt_sell") and "strategy_mode" not in user:
        cfg["strategy_mode"] = ui_ind
    cfg["_base_dir"] = str(BASE_DIR)
    return cfg
