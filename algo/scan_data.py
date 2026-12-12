"""Scanner tab data: index list (live), index constituents, advances/declines, Top 5 gainers/losers.
Data = Dhan quote API (same as scanner.py). Constituent lists = data/indices/<NAME>.csv (column 'Symbol')."""
import datetime as dt
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from .indicators import classify, compute

IST = ZoneInfo("Asia/Kolkata")
SM_URL = "https://images.dhan.co/api-data/api-scrip-master.csv"
NSE_URL = "https://nsearchives.nseindia.com/content/indices/"
FNO = "F&O STOCKS"
# name -> (IDX_I security id for the live index price or None, NSE constituents csv or None)
INDICES = {
    "NIFTY 50": ("13", "ind_nifty50list.csv"),
    "NIFTY BANK": ("25", "ind_niftybanklist.csv"),
    "NIFTY NEXT 50": (None, "ind_niftynext50list.csv"),
    "NIFTY FIN SERVICE": ("27", None),
    "NIFTY MIDCAP SELECT": ("442", None),
    "SENSEX": ("51", None),
}


class ScanData:
    def __init__(self, base, log):
        self.base, self.log = Path(base), log
        self._lock, self._last_call = threading.Lock(), 0.0
        self._eq = self._fno = None
        self._cache = {}

    # ---------- static lists ----------
    def _master(self):
        d = self.base / "data"
        d.mkdir(exist_ok=True)
        p = d / "scrip_master_scanner.csv"
        if not p.exists() or dt.date.fromtimestamp(p.stat().st_mtime) != dt.date.today():
            r = requests.get(SM_URL, timeout=90)
            r.raise_for_status()
            p.write_bytes(r.content)
        return pd.read_csv(p, low_memory=False)

    def _load_master(self):
        df = self._master()
        nse = df[df["SEM_EXM_EXCH_ID"] == "NSE"]
        eq = nse[(nse["SEM_INSTRUMENT_NAME"] == "EQUITY") & (nse["SEM_SERIES"] == "EQ")]
        self._eq = {str(r.SEM_TRADING_SYMBOL): str(int(r.SEM_SMST_SECURITY_ID)) for r in eq.itertuples()}
        fut = nse[nse["SEM_INSTRUMENT_NAME"] == "FUTSTK"]
        self._fno = sorted({str(s).split("-")[0] for s in fut["SEM_TRADING_SYMBOL"]} & set(self._eq))

    def members(self, name):
        if self._eq is None:
            self._load_master()
        if name == FNO:
            return list(self._fno)
        d = self.base / "data" / "indices"
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{name}.csv"
        url = (INDICES.get(name) or (None, None))[1]
        if url and (not f.exists() or dt.date.fromtimestamp(f.stat().st_mtime) != dt.date.today()):
            try:
                r = requests.get(NSE_URL + url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
                r.raise_for_status()
                f.write_bytes(r.content)
            except Exception as e:  # noqa - keep an older copy / user's own CSV
                self.log.warning("Index list download failed for %s: %s", name, e)
        if not f.exists():
            return []
        df = pd.read_csv(f)
        col = next((c for c in df.columns if c.strip().lower() == "symbol"), df.columns[0])
        return [str(s).strip() for s in df[col].dropna()]

    def names(self):
        extra = sorted(p.stem for p in (self.base / "data" / "indices").glob("*.csv")) if (self.base / "data" / "indices").exists() else []
        return [FNO] + list(INDICES) + [n for n in extra if n not in INDICES and n != FNO]

    # ---------- live quotes ----------
    def _quotes(self, b, segment, ids):
        out = {}
        for i in range(0, len(ids), 1000):
            with self._lock:                                   # Dhan quote API ~1 request / second
                time.sleep(max(0.0, 1.1 - (time.time() - self._last_call)))
                resp = b.dhan.quote_data({segment: [int(x) for x in ids[i:i + 1000]]})
                self._last_call = time.time()
            out.update((b._unwrap(resp, "quote_data") or {}).get(segment, {}))
        return out

    @staticmethod
    def _row(sym, q):
        ltp = float(q.get("last_price") or 0)
        prev = float((q.get("ohlc") or {}).get("close") or 0)
        if ltp <= 0 or prev <= 0:
            return None
        return {"symbol": sym, "ltp": round(ltp, 2), "prev": round(prev, 2), "chg": round(ltp - prev, 2),
                "pct": round((ltp - prev) / prev * 100, 2), "vol": int(q.get("volume") or 0)}

    def payload(self, b, name=FNO, ttl=10):
        name = name if name in self.names() else FNO
        hit = self._cache.get(name)
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
        # 1) live index prices (one call)
        ids = {n: v[0] for n, v in INDICES.items() if v[0]}
        iq = self._quotes(b, "IDX_I", list(ids.values()))
        indices = []
        for n in INDICES:
            r = self._row(n, iq.get(ids.get(n), {})) if ids.get(n) else None
            indices.append(r or {"symbol": n, "ltp": None, "pct": None})
        # 2) constituents of the selected list
        syms = self.members(name)
        sid_of = {s: self._eq[s] for s in syms if s in self._eq}
        sq = self._quotes(b, "NSE_EQ", list(sid_of.values())) if sid_of else {}
        rows = [r for r in (self._row(s, sq.get(sid, {})) for s, sid in sid_of.items()) if r]
        rows.sort(key=lambda r: -r["pct"])
        out = {"name": name, "names": self.names(), "indices": indices, "rows": rows,
               "gainers": [r for r in rows if r["pct"] > 0][:5],
               "losers": [r for r in sorted(rows, key=lambda r: r["pct"]) if r["pct"] < 0][:5],
               "breadth": {"adv": sum(r["pct"] > 0 for r in rows), "dec": sum(r["pct"] < 0 for r in rows),
                           "unch": sum(r["pct"] == 0 for r in rows), "total": len(rows), "listed": len(syms)},
               "asof": dt.datetime.now().strftime("%H:%M:%S")}
        self._cache[name] = (time.time(), out)
        return out

    def stock_id(self, symbol):
        sym = str(symbol or "").upper().strip()
        if not sym:
            return None
        if self._eq is None:
            self._load_master()
        return self._eq.get(sym)

    def stock_detail(self, b, symbol, tf=5, days=5, ind_cfg=None):
        """Live quote, depth, intraday candles & Supertrend/MACD for one NSE equity stock."""
        sym = str(symbol or "").upper().strip()
        sid = self.stock_id(sym)
        if not sid:
            raise KeyError(f"{sym}: not found in NSE EQ scrip master")
        tf = tf if int(tf or 5) in (1, 5, 15, 25, 60) else 5
        sq = self._quotes(b, "NSE_EQ", [sid])
        q = sq.get(sid) or sq.get(str(int(sid))) or {}
        ohlc = q.get("ohlc") or {}
        ltp = float(q.get("last_price") or 0)
        prev = float(ohlc.get("close") or 0)
        chg = round(ltp - prev, 2) if (ltp > 0 and prev > 0) else round(float(q.get("net_change") or 0), 2)
        pct = round(chg / prev * 100, 2) if prev > 0 else 0.0
        depth = q.get("depth") if isinstance(q.get("depth"), dict) else {}
        quote = {
            "ltp": round(ltp, 2) if ltp else None,
            "open": round(float(ohlc.get("open") or 0), 2) or None,
            "high": round(float(ohlc.get("high") or 0), 2) or None,
            "low": round(float(ohlc.get("low") or 0), 2) or None,
            "prev_close": round(prev, 2) or None,
            "chg": chg,
            "pct": pct,
            "volume": int(q.get("volume") or 0),
            "avg_price": round(float(q.get("average_price") or 0), 2) or None,
            "ucl": round(float(q.get("upper_circuit_limit") or 0), 2) or None,
            "lcl": round(float(q.get("lower_circuit_limit") or 0), 2) or None,
            "buy_qty": int(q.get("buy_quantity") or 0),
            "sell_qty": int(q.get("sell_quantity") or 0),
            "depth": {
                "buy": [{"price": float(x.get("price") or 0), "qty": int(x.get("quantity") or 0), "orders": int(x.get("orders") or 0)}
                        for x in (depth.get("buy") or [])[:5]],
                "sell": [{"price": float(x.get("price") or 0), "qty": int(x.get("quantity") or 0), "orders": int(x.get("orders") or 0)}
                         for x in (depth.get("sell") or [])[:5]],
            },
        }
        now = dt.datetime.now(IST)
        frm = (now - dt.timedelta(days=days)).strftime("%Y-%m-%d 09:00:00")
        to = now.strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            time.sleep(max(0.0, 0.4 - (time.time() - self._last_call)))
            resp = b.dhan.intraday_minute_data(
                security_id=str(sid), exchange_segment="NSE_EQ", instrument_type="EQUITY",
                from_date=frm, to_date=to, interval=int(tf))
            self._last_call = time.time()
        d = b._unwrap(resp, "intraday_minute_data") if isinstance(resp, dict) else {}
        candles, sig, last_c, bb_ov = [], "NEUTRAL", None, None
        if isinstance(d, dict) and d.get("timestamp"):
            from .breaker_v1 import breaker_chart_overlay
            df = pd.DataFrame({
                "ts": d["timestamp"], "open": d["open"], "high": d["high"],
                "low": d["low"], "close": d["close"], "volume": d.get("volume", [0] * len(d["open"])),
            })
            if df["ts"].min() < 946684800:
                df["ts"] = df["ts"] + 315532800
            df["time"] = pd.to_datetime(df["ts"], unit="s", utc=True).dt.tz_convert(IST)
            df = df.drop(columns="ts").drop_duplicates("time").sort_values("time").reset_index(drop=True)
            ic = ind_cfg or {"supertrend_length": 7, "supertrend_multiplier": 3.0, "macd_fast": 12, "macd_slow": 26, "macd_signal": 9}
            ind = compute(df, ic)
            r = ind.iloc[-1]
            sig = classify(int(r["st_dir"]), float(r["macd"]), float(r["macd_signal"]))
            last_c = {"time": r["time"].strftime("%d %b %H:%M"), "close": round(float(r["close"]), 2),
                      "st_dir": int(r["st_dir"]), "st_line": round(float(r["st_line"]), 2),
                      "macd": round(float(r["macd"]), 2), "macd_signal": round(float(r["macd_signal"]), 2)}
            tail = ind.tail(150)
            bb = breaker_chart_overlay(ind, tail=len(tail))
            bb_ov = {"levels": bb["levels"], "boxes": bb["boxes"]}
            candles = [{
                "t": x["time"].strftime("%H:%M"),
                "o": round(float(x["open"]), 2), "h": round(float(x["high"]), 2),
                "l": round(float(x["low"]), 2), "c": round(float(x["close"]), 2),
                "v": int(x.get("volume") or 0),
                "d": int(x["st_dir"]), "st": round(float(x["st_line"]), 2),
                "m": round(float(x["macd"]), 3), "s": round(float(x["macd_signal"]), 3),
                "hi": round(float(x["macd_hist"]), 3), "r": round(float(x["rsi"]), 2),
                "bl": bb["long"][idx], "bs": bb["short"][idx], "sl": bb["sl"][idx],
            } for idx, (_, x) in enumerate(tail.iterrows())]
        return {"ok": True, "symbol": sym, "security_id": sid, "tf": int(tf),
                "asof": now.strftime("%H:%M:%S"), "quote": quote, "signal": sig,
                "last_candle": last_c, "candles": candles, "bb": bb_ov}
