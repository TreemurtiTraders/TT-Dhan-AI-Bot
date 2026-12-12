"""Scanner -> Rule-Based setup -> STOCK FUTURES paper trading.

Flow (every closed 5-min candle):
  1. Scanner: Top-N gainers and Top-N losers of the F&O universe (Dhan quote API, via ScanData).
  2. For each of them fetch 5m candles and run the V12 Rule-Based Multi-TF engine (algo/rules_engine.py).
  3. Gainer + BULL setup  -> BUY  current-month stock future.
     Loser  + BEAR setup  -> SELL current-month stock future.
  4. SL / Target = ATR(entry TF) x rules stop_atr / target_atr. Force close at force_close_time.

PAPER ONLY. No order is ever sent to Dhan from this module (live mode is deliberately not implemented).
"""
import datetime as dt
import json
import math
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from . import paper as paper_sim
from .rules_engine import _infer_base_minutes, _resample_causal, _wilder_atr, evaluate_rules_series, rules_cfg_for_mode
from .scan_data import FNO, ScanData

IST = ZoneInfo("Asia/Kolkata")
JOURNAL = "stock_futures_paper_trades.csv"


def _hhmm(s):
    h, m = str(s).split(":")[:2]
    return dt.time(int(h), int(m))


def fut_charges(side, price, qty, pc):
    """Charges for one futures leg (one order). Rates come from config -> stock_futures.paper (verify them)."""
    if not pc.get("apply_charges", True):
        return 0.0
    turnover = price * qty
    brokerage = pc["brokerage_per_order"]
    txn = turnover * pc["exchange_txn_pct"] / 100.0
    sebi = turnover * pc["sebi_per_crore"] / 1e7
    stt = turnover * pc["stt_sell_pct"] / 100.0 if side == "SELL" else 0.0
    stamp = turnover * pc["stamp_buy_pct"] / 100.0 if side == "BUY" else 0.0
    gst = (brokerage + txn + sebi) * pc["gst_pct"] / 100.0
    return round(brokerage + txn + sebi + stt + stamp + gst, 2)


def _slip(price, side, pct):
    if not pct:
        return round(price, 2)
    return round(price * (1 + pct / 100.0) if side == "BUY" else price * (1 - pct / 100.0), 2)


class StockFuturesBot:
    def __init__(self, cfg, broker, log, notifier=None, base=None, scan=None):
        self.cfg = cfg
        self.sf = cfg["stock_futures"]
        self.b, self.log, self.n = broker, log, notifier
        self.base = Path(base or cfg.get("_base_dir") or ".")
        self.scan = scan or ScanData(self.base, log)
        self.paper = self.sf["paper"]
        self.rules = rules_cfg_for_mode("rules_engine", self.sf.get("rules"))
        self.state_path = self.base / "positions_paper_stockfut.json"
        self.positions, self.done_today, self.day = {}, set(), None
        self._futs = None
        self._load_state()

    # ------------------------------------------------------------------ state
    def _load_state(self):
        try:
            s = json.loads(self.state_path.read_text(encoding="utf-8"))
            self.positions = s.get("positions", {})
            self.day = s.get("day")
            self.done_today = set(s.get("done_today", []))
        except Exception:  # noqa
            pass
        if self.day != dt.date.today().isoformat():           # new day: carry nothing over except open positions
            self.day, self.done_today = dt.date.today().isoformat(), set()

    def _save_state(self):
        self.state_path.write_text(json.dumps({"day": self.day, "positions": self.positions,
                                               "done_today": sorted(self.done_today)}, indent=1), encoding="utf-8")

    def _say(self, text):
        self.log.info(text)
        if self.n:
            self.n.send(text)

    # ------------------------------------------------------------------ futures contracts
    def load_futures(self):
        """stock -> {security_id, symbol, lot, expiry} for the nearest non-expired FUTSTK contract."""
        if self._futs is not None:
            return self._futs
        df = self.scan._master()
        df = df[(df["SEM_EXM_EXCH_ID"] == "NSE") & (df["SEM_INSTRUMENT_NAME"] == "FUTSTK")].copy()
        df["expiry"] = pd.to_datetime(df["SEM_EXPIRY_DATE"], errors="coerce").dt.date
        df = df.dropna(subset=["expiry"])
        today = dt.date.today()
        df = df[df["expiry"] >= today].sort_values("expiry")
        out = {}
        for r in df.itertuples():
            stock = str(r.SEM_TRADING_SYMBOL).split("-")[0]
            if stock not in out:                                 # sorted by expiry -> first = nearest
                out[stock] = {"security_id": str(int(r.SEM_SMST_SECURITY_ID)), "symbol": str(r.SEM_TRADING_SYMBOL),
                              "lot": int(r.SEM_LOT_UNITS), "expiry": str(r.expiry)}
        self._futs = out
        self.log.info("Stock futures loaded: %d contracts", len(out))
        return out

    # ------------------------------------------------------------------ data
    def scan_lists(self, index=None):
        p = self.scan.payload(self.b, index or self.sf.get("universe", FNO), ttl=5)
        n = int(self.sf.get("top_n", 5))
        return [r["symbol"] for r in p["gainers"][:n]], [r["symbol"] for r in p["losers"][:n]], p

    def candles(self, stock):
        sid = self.scan.stock_id(stock)
        if not sid:
            raise KeyError(f"{stock}: not in NSE EQ scrip master")
        tf = int(self.sf.get("timeframe_minutes", 5))
        now = dt.datetime.now(IST)
        frm = (now - dt.timedelta(days=int(self.sf.get("history_days", 10)))).strftime("%Y-%m-%d 09:00:00")
        with self.scan._lock:
            time.sleep(max(0.0, 0.4 - (time.time() - self.scan._last_call)))
            resp = self.b.dhan.intraday_minute_data(security_id=str(sid), exchange_segment="NSE_EQ",
                                                    instrument_type="EQUITY", from_date=frm,
                                                    to_date=now.strftime("%Y-%m-%d %H:%M:%S"), interval=tf)
            self.scan._last_call = time.time()
        d = self.b._unwrap(resp, "intraday_minute_data") if isinstance(resp, dict) else {}
        if not isinstance(d, dict) or not d.get("timestamp"):
            return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
        df = pd.DataFrame({"ts": d["timestamp"], "open": d["open"], "high": d["high"], "low": d["low"],
                           "close": d["close"], "volume": d.get("volume", [0] * len(d["open"]))})
        if df["ts"].min() < 946684800:
            df["ts"] = df["ts"] + 315532800
        df["time"] = pd.to_datetime(df["ts"], unit="s", utc=True).dt.tz_convert(IST)
        df = df.drop(columns="ts").drop_duplicates("time").sort_values("time").reset_index(drop=True)
        return df[["time", "open", "high", "low", "close", "volume"]]

    def fut_ltp(self, fut):
        return self.b.get_ltp("NSE_FNO", fut["security_id"])

    # ------------------------------------------------------------------ setup detection
    def evaluate(self, stock, now=None):
        """Run the rules engine on the last CLOSED candle. Returns dict(signal, score, ...) or None."""
        df = self.candles(stock)
        if df.empty:
            return None
        now = now or dt.datetime.now(IST)
        tf = int(self.sf.get("timeframe_minutes", 5))
        df = df[df["time"] + pd.Timedelta(minutes=tf) <= now].reset_index(drop=True)   # closed candles only
        if len(df) < 60 or df["time"].iloc[-1].date() != now.date():      # need history + today's candles
            return None
        sigs, ass = evaluate_rules_series(df, rules_cfg=self.rules)
        sig, a = sigs[-1], ass[-1]
        if a is None:
            return None
        base = _infer_base_minutes(df)
        m, _ = _resample_causal(df, int(self.rules["entry_tf"]), base)
        atr = float(_wilder_atr(m, int(self.rules.get("atr_length", 14)))[-1]) if len(m) > 15 else 0.0
        return {"stock": stock, "signal": sig, "score": a.score, "quality": a.quality.value,
                "buy_score": a.buy_score, "sell_score": a.sell_score, "patterns": list(a.patterns),
                "reasons": list(a.reasons)[:4], "stop_atr": a.stop_atr, "target_atr": a.target_atr,
                "atr": atr, "close": float(df["close"].iloc[-1]), "bar": df["time"].iloc[-1].strftime("%H:%M")}

    def find_setups(self, index=None):
        """Gainers -> need BULL, losers -> need BEAR. Returns (setups, all_rows)."""
        gain, lose, _ = self.scan_lists(index) if index else self.scan_lists()
        rows, setups = [], []
        for side, names, want in (("GAINER", gain, "BULL"), ("LOSER", lose, "BEAR")):
            for s in names:
                try:
                    r = self.evaluate(s)
                except Exception as e:  # noqa
                    self.log.warning("evaluate %s failed: %s", s, e)
                    r = None
                row = {"stock": s, "list": side, "want": want, **(r or {"signal": "NA"})}
                rows.append(row)
                if r and r["signal"] == want:
                    setups.append(row)
        return setups, rows

    # ------------------------------------------------------------------ trading (PAPER)
    def _open(self, st):
        s = st["stock"]
        futs = self.load_futures()
        fut = futs.get(s)
        if not fut:
            self.log.info("%s: no stock-future contract - skipped", s)
            return
        if st["atr"] <= 0:
            self.log.info("%s: ATR unavailable - skipped", s)
            return
        px = self.fut_ltp(fut) or st["close"]
        side = "BUY" if st["signal"] == "BULL" else "SELL"
        entry = _slip(px, side, self.paper.get("slippage_pct", 0))
        risk, reward = st["stop_atr"] * st["atr"], st["target_atr"] * st["atr"]
        sl = entry - risk if side == "BUY" else entry + risk
        tgt = entry + reward if side == "BUY" else entry - reward
        qty = fut["lot"] * int(self.sf.get("lots", 1))
        self.positions[s] = {"stock": s, "fut_symbol": fut["symbol"], "security_id": fut["security_id"], "side": side,
                             "qty": qty, "lot": fut["lot"], "entry": round(entry, 2), "sl": round(sl, 2),
                             "target": round(tgt, 2), "entry_time": dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M"),
                             "entry_chg": fut_charges(side, entry, qty, self.paper), "score": st["score"],
                             "list": st["list"], "patterns": st["patterns"]}
        self.done_today.add(s)
        self._save_state()
        self._say(f"[PAPER FUT] {side} {fut['symbol']} x{qty} @ {entry:.2f} | SL {sl:.2f} | TGT {tgt:.2f} | "
                  f"{st['list']} score={st['score']} {','.join(st['patterns']) or '-'}")

    def _close(self, s, raw_px, reason):
        p = self.positions.pop(s)
        exit_side = "SELL" if p["side"] == "BUY" else "BUY"
        px = _slip(raw_px, exit_side, self.paper.get("slippage_pct", 0))
        gross = round(((px - p["entry"]) if p["side"] == "BUY" else (p["entry"] - px)) * p["qty"], 2)
        chg = round(p["entry_chg"] + fut_charges(exit_side, px, p["qty"], self.paper), 2)
        net = round(gross - chg, 2)
        row = {"date": p["entry_time"][:10], "account": "paper", "symbol": p["fut_symbol"], "direction": p["side"],
               "qty": p["qty"], "entry_time": p["entry_time"], "exit_time": dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M"),
               "entry": p["entry"], "exit": px, "gross_pnl": gross, "charges": chg, "net_pnl": net,
               "reason": reason, "strategy": "rules_engine_stock_futures", "remark": f"{p['list']} score={p['score']}"}
        paper_sim.append_trade(self.base / "logs" / JOURNAL, row)
        self._save_state()
        self._say(f"[PAPER FUT] EXIT {p['fut_symbol']} {reason} @ {px:.2f} | gross {gross:+,.2f} | net {net:+,.2f}")
        return net

    def monitor(self, now=None):
        """Check SL / target / EOD for every open position (uses the futures LTP)."""
        now = now or dt.datetime.now(IST)
        t_force = _hhmm(self.sf["force_close_time"])
        for s in list(self.positions):
            p = self.positions[s]
            try:
                ltp = self.fut_ltp(p)
            except Exception as e:  # noqa
                self.log.warning("LTP %s failed: %s", s, e)
                continue
            if not ltp:
                continue
            long_ = p["side"] == "BUY"
            if now.time() >= t_force:
                self._close(s, ltp, "EOD_FORCE_CLOSE")
            elif (ltp <= p["sl"]) if long_ else (ltp >= p["sl"]):
                self._close(s, p["sl"], "STOP_LOSS")
            elif (ltp >= p["target"]) if long_ else (ltp <= p["target"]):
                self._close(s, p["target"], "TARGET")

    def run_cycle(self, now=None):
        """One candle-close cycle: scan -> setups -> paper entries (respecting all limits)."""
        now = now or dt.datetime.now(IST)
        if now.time() < _hhmm(self.sf.get("scan_start_after", "09:45")) or now.time() >= _hhmm(self.sf["no_new_entry_after"]):
            return []
        setups, rows = self.find_setups()
        self.log.info("SCAN %s | %s", now.strftime("%H:%M"),
                      " ".join(f"{r['stock']}:{r['list'][0]}:{r.get('signal')}:{r.get('score', '-')}" for r in rows))
        opened = []
        for st in sorted(setups, key=lambda x: -x["score"]):
            if len(self.positions) >= int(self.sf["max_positions"]):
                break
            if st["stock"] in self.positions or (self.sf.get("one_trade_per_stock_per_day", True) and st["stock"] in self.done_today):
                continue
            self._open(st)
            opened.append(st["stock"])
        return opened

    def run_forever(self):
        t_open, t_close = _hhmm(self.sf["market_open"]), _hhmm(self.sf["market_close"])
        tf = int(self.sf.get("timeframe_minutes", 5))
        last_boundary = None
        self.log.info("Stock futures PAPER bot running (universe=%s, top %s)", self.sf.get("universe"), self.sf.get("top_n"))
        while True:
            now = dt.datetime.now(IST)
            if now.weekday() >= 5 or now.time() >= t_close:
                if not self.positions:
                    self.log.info("Market closed - stopping.")
                    return
            if now.time() >= t_open:
                self.monitor(now)
                mins = now.hour * 60 + now.minute
                boundary = (mins // tf) * tf
                if boundary != last_boundary and now.second >= int(self.sf.get("candle_delay_seconds", 5)):
                    last_boundary = boundary
                    try:
                        self.run_cycle(now)
                    except Exception as e:  # noqa
                        self.log.exception("cycle failed: %s", e)
            time.sleep(int(self.sf.get("monitor_interval_seconds", 15)))
