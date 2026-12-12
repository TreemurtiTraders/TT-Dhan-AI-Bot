"""Option symbol specs for multi-symbol trading (NSE/BSE indices + MCX commodities).

Security ids / strike steps / freeze quantities are the commonly published values - VERIFY them once
against Dhan's scrip master and exchange circulars, and override per symbol in config.json -> "symbols_cfg".
Lot size is always read from Dhan's scrip master (never hard-coded here).
"""
import copy

MCX_TIMING = {"market_open": "09:00", "no_new_entry_after": "23:00",
              "force_close_time": "23:15", "market_close": "23:30"}

SPECS = {
    "NIFTY":      {"index_security_id": "13",  "index_exchange_segment": "IDX_I", "index_instrument_type": "INDEX",
                   "strike_step": 50,  "exchange": "NSE", "fno_segment": "NSE_FNO", "freeze_qty": 1800},
    "BANKNIFTY":  {"index_security_id": "25",  "index_exchange_segment": "IDX_I", "index_instrument_type": "INDEX",
                   "strike_step": 100, "exchange": "NSE", "fno_segment": "NSE_FNO", "freeze_qty": 600},
    "FINNIFTY":   {"index_security_id": "27",  "index_exchange_segment": "IDX_I", "index_instrument_type": "INDEX",
                   "strike_step": 50,  "exchange": "NSE", "fno_segment": "NSE_FNO", "freeze_qty": 1800},
    "MIDCPNIFTY": {"index_security_id": "442", "index_exchange_segment": "IDX_I", "index_instrument_type": "INDEX",
                   "strike_step": 25,  "exchange": "NSE", "fno_segment": "NSE_FNO", "freeze_qty": 2800},
    "SENSEX":     {"index_security_id": "51",  "index_exchange_segment": "IDX_I", "index_instrument_type": "INDEX",
                   "strike_step": 100, "exchange": "BSE", "fno_segment": "BSE_FNO", "freeze_qty": 1000},
    "GOLD":       {"index_exchange_segment": "MCX_COMM", "index_instrument_type": "FUTCOM",
                   "strike_step": 500, "exchange": "MCX", "fno_segment": "MCX_COMM", "freeze_qty": 100,
                   "pnl_multiplier": 100, "timing": MCX_TIMING},
    "SILVER":     {"index_exchange_segment": "MCX_COMM", "index_instrument_type": "FUTCOM",
                   "strike_step": 1000, "exchange": "MCX", "fno_segment": "MCX_COMM", "freeze_qty": 100,
                   "pnl_multiplier": 30, "timing": MCX_TIMING},
    "CRUDEOIL":   {"index_exchange_segment": "MCX_COMM", "index_instrument_type": "FUTCOM",
                   "strike_step": 50,  "exchange": "MCX", "fno_segment": "MCX_COMM", "freeze_qty": 100,
                   "pnl_multiplier": 100, "timing": MCX_TIMING},
}


def supported(symbol, cfg=None):
    return symbol in SPECS or symbol in ((cfg or {}).get("symbols_cfg") or {})


def symbol_cfg(cfg, symbol):
    """Deep copy of cfg whose 'instrument', 'timing', and freeze qty describe `symbol`.
    The configured primary instrument keeps whatever the user put in config.json -> instrument."""
    out = copy.deepcopy(cfg)
    primary = cfg["instrument"]["symbol"]
    ins = dict(cfg["instrument"]) if symbol == primary else {"lot_size": None}
    base = dict(SPECS.get(symbol, {}))
    over = dict((cfg.get("symbols_cfg") or {}).get(symbol, {}))
    timing = dict(base.pop("timing", {}))
    timing.update(over.pop("timing", {}))
    if symbol == primary:
        for k, v in base.items():
            ins.setdefault(k, v)
    else:
        ins.update(base)
    ins.update(over)
    ins["symbol"] = symbol
    ins.setdefault("exchange", "NSE")
    ins.setdefault("fno_segment", "NSE_FNO")
    ins.setdefault("pnl_multiplier", 1)
    out["instrument"] = ins
    if timing and symbol != primary:
        out["timing"].update(timing)
    if "freeze_qty" in ins:
        out["sizing"]["freeze_qty"] = ins["freeze_qty"]
    return out
