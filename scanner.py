"""ABC short-sell scanner (ALERT ONLY - places no orders).  Run:  python scanner.py [--once] [--anytime]"""
import argparse
import datetime as dt
import json
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from algo.broker import DhanBroker
from algo.config import load_config
from main import setup_logging
from algo.notifier import Notifier

IST = ZoneInfo("Asia/Kolkata")
SM_URL = "https://images.dhan.co/api-data/api-scrip-master.csv"
DEF = {"min_gain_pct": 10.0, "min_volume": 100000, "top_n": 20, "scan_seconds": 60,
       "window_start": "11:00", "window_end": "15:00", "zigzag_pct": 1.0, "leg_similarity": 0.6,
       "sl_pct": 1.5, "round_snap_pct": 1.0}


def load_universe(base, log):
    """NSE EQ stocks {security_id: symbol}. Optional data/universe.csv (symbol,mcap_cr) = market-cap filter,
    data/exclude.txt = symbols to skip (e.g. Zerodha 2x-margin stocks)."""
    d = Path(base) / "data"
    p = d / "scrip_master_scanner.csv"
    if not p.exists() or dt.date.fromtimestamp(p.stat().st_mtime) != dt.date.today():
        r = requests.get(SM_URL, timeout=90); r.raise_for_status(); p.write_bytes(r.content)
    df = pd.read_csv(p, low_memory=False)
    df = df[(df["SEM_EXM_EXCH_ID"] == "NSE") & (df["SEM_INSTRUMENT_NAME"] == "EQUITY") & (df["SEM_SERIES"] == "EQ")]
    uni = {str(int(r.SEM_SMST_SECURITY_ID)): str(r.SEM_TRADING_SYMBOL) for r in df.itertuples()}
    if (d / "universe.csv").exists():
        ok = set(pd.read_csv(d / "universe.csv")["symbol"].astype(str))
        uni = {k: v for k, v in uni.items() if v in ok}
    if (d / "exclude.txt").exists():
        bad = {x.strip() for x in (d / "exclude.txt").read_text().splitlines() if x.strip()}
        uni = {k: v for k, v in uni.items() if v not in bad}
    log.info("Scanner universe: %d stocks", len(uni))
    return uni


def get_quotes(b, ids):
    out = {}
    for i in range(0, len(ids), 1000):                       # Dhan: max 1000 instruments, ~1 request/sec
        resp = b.dhan.quote_data({"NSE_EQ": [int(x) for x in ids[i:i + 1000]]})
        out.update((b._unwrap(resp, "quote_data") or {}).get("NSE_EQ", {}))
        time.sleep(1.1)
    return out


def top_gainers(quotes, uni, c):
    rows = []
    for sid, q in quotes.items():
        ltp, prev = float(q.get("last_price") or 0), float((q.get("ohlc") or {}).get("close") or 0)
        if ltp <= 0 or prev <= 0:
            continue
        pct = (ltp - prev) / prev * 100
        if pct >= c["min_gain_pct"] and float(q.get("volume") or 0) >= c["min_volume"]:
            rows.append({"sid": sid, "symbol": uni.get(str(sid), sid), "ltp": ltp, "pct": round(pct, 2),
                         "vol": int(q.get("volume") or 0), "high": float((q.get("ohlc") or {}).get("high") or ltp),
                         "ucl": float(q.get("upper_circuit_limit") or 0)})
    return sorted(rows, key=lambda r: -r["pct"])[: c["top_n"]]


def candles_1m(b, sid):
    now = dt.datetime.now(IST)
    resp = b.dhan.intraday_minute_data(security_id=str(sid), exchange_segment="NSE_EQ", instrument_type="EQUITY",
                                       from_date=now.strftime("%Y-%m-%d 09:15:00"),
                                       to_date=now.strftime("%Y-%m-%d %H:%M:%S"), interval=1)
    d = resp.get("data") if isinstance(resp, dict) else None
    if not d or not d.get("high"):
        return None
    return pd.DataFrame({"high": d["high"], "low": d["low"], "close": d["close"]})


def zigzag(df, pct):
    """Alternating swing pivots [(idx, price, 'L'|'H')] using a reversal threshold in %."""
    piv, mode, ext_i, ext_p = [], None, 0, df["close"].iloc[0]
    for i in range(len(df)):
        h, l = df["high"].iloc[i], df["low"].iloc[i]
        if mode in (None, "up") and h > ext_p and mode != "dn":
            ext_i, ext_p, mode = i, h, "up"
        elif mode in (None, "dn") and l < ext_p and mode != "up":
            ext_i, ext_p, mode = i, l, "dn"
        elif mode == "up" and l <= ext_p * (1 - pct / 100):
            piv.append((ext_i, ext_p, "H")); ext_i, ext_p, mode = i, l, "dn"
        elif mode == "dn" and h >= ext_p * (1 + pct / 100):
            piv.append((ext_i, ext_p, "L")); ext_i, ext_p, mode = i, h, "up"
    piv.append((ext_i, ext_p, "H" if mode == "up" else "L"))
    if piv[0][2] == "H":                                      # day's start low is the first pivot
        j = int(df["low"].iloc[: piv[0][0] + 1].values.argmin())
        piv.insert(0, (j, float(df["low"].iloc[j]), "L"))
    return piv


def round_entry(target, c):
    """Short limit just BELOW the round figure: Rs3xx -> 0.30 below, Rs4xx -> 0.40 below ... (Ashish's trick)."""
    step = 10 if target < 1000 else 50
    rf = round(target / step) * step
    if rf > 0 and abs(target - rf) / rf * 100 <= c["round_snap_pct"]:
        off = max(0.05, int(rf // 100) * 0.10)
        return round(rf - off, 2), rf
    return round(round(target / 0.05) * 0.05, 2), None


def find_abc(df, c):
    """Three roughly equal up-legs A,B,C. After B ends and a pullback low forms, C target = pullback low + avg(A,B)."""
    p = zigzag(df, c["zigzag_pct"])
    seq = [x for x in p]
    for k in range(len(seq) - 4, -1, -1):                     # latest valid L0,H1,L1,H2,L2 pattern
        w = seq[k:k + 5]
        if [x[2] for x in w] != ["L", "H", "L", "H", "L"]:
            continue
        A, B = w[1][1] - w[0][1], w[3][1] - w[2][1]
        if A <= 0 or B <= 0 or min(A, B) / max(A, B) < c["leg_similarity"] or w[2][1] <= w[0][1]:
            continue
        return {"A": round(A, 2), "B": round(B, 2), "start_c": w[4][1], "target_c": round(w[4][1] + (A + B) / 2, 2)}
    return None


def evaluate(row, df, c, black):
    abc = find_abc(df, c)
    if not abc or abc["target_c"] <= row["ltp"] * 0.998:       # C already done / not reachable
        return None
    if row["ucl"] and abc["target_c"] >= row["ucl"] * 0.995:
        return None                                             # C level at upper circuit -> skip
    entry, rf = round_entry(abc["target_c"], c)
    return dict(symbol=row["symbol"], ltp=row["ltp"], pct=row["pct"], vol=row["vol"], legA=abc["A"], legB=abc["B"],
                C_target=abc["target_c"], short_limit=entry, round_fig=rf,
                sl=round(entry * (1 + c["sl_pct"] / 100), 2), cost_to_cost_at=round(entry * (1 - c["sl_pct"] / 100), 2))


def in_window(c):
    t = dt.datetime.now(IST).time()
    return dt.time.fromisoformat(c["window_start"]) <= t <= dt.time.fromisoformat(c["window_end"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--once", action="store_true"); ap.add_argument("--anytime", action="store_true")
    args = ap.parse_args()
    cfg = load_config(); log = setup_logging(cfg); n = Notifier(cfg, log, tag="[SCANNER]")
    c = {**DEF, **cfg.get("scanner", {})}
    a = next(x for x in cfg["accounts"] if x.get("enabled", True))
    b = DhanBroker(a, cfg, True, log); b.validate()
    uni = load_universe(cfg["_base_dir"], log); ids = list(uni)
    seen, black = set(), set()                                  # black = hit upper circuit today -> never trade (rule: no re-entry)
    out = Path(cfg["_base_dir"]) / "data" / "scanner_latest.json"
    while True:
        try:
            if args.anytime or in_window(c):
                g = top_gainers(get_quotes(b, ids), uni, c)
                for r in g:
                    if r["ucl"] and r["ltp"] >= r["ucl"] * 0.999:
                        black.add(r["symbol"])
                hits = []
                for r in g:
                    if r["symbol"] in black:
                        continue
                    df = candles_1m(b, r["sid"]); time.sleep(0.3)
                    s = evaluate(r, df, c, black) if df is not None and len(df) > 10 else None
                    if s:
                        hits.append(s)
                        key = (s["symbol"], s["short_limit"])
                        if key not in seen:
                            seen.add(key)
                            n.send(f"{s['symbol']} +{s['pct']}%  LTP {s['ltp']}\nShort limit {s['short_limit']} (C target {s['C_target']})\n"
                                   f"SL {s['sl']}  |  cost-to-cost at {s['cost_to_cost_at']}\nCheck news/margin manually. Alert only.")
                out.write_text(json.dumps({"time": dt.datetime.now(IST).isoformat(timespec="seconds"), "gainers": g, "setups": hits}, indent=1))
                log.info("Gainers %d | ABC setups %d | blacklisted %d", len(g), len(hits), len(black))
                for s in hits:
                    log.info("SETUP %s", s)
            else:
                log.info("Outside %s-%s window, waiting", c["window_start"], c["window_end"])
        except Exception as e:  # noqa
            log.warning("scan error: %s", e)
        if args.once:
            break
        time.sleep(c["scan_seconds"])


if __name__ == "__main__":
    main()
