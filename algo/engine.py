"""Strategy engine: candle-close signals, SL/target monitor, reversal exit, EOD square-off."""
import datetime as dt
import threading
import time
import traceback
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from . import paper as paper_sim
from .broker import AuthError, FNO
from .indicators import BACKTEST_STRATEGIES, classify, compute, strategy_signals
from .state import StateStore

IST = ZoneInfo("Asia/Kolkata")


def hhmm(s):
    h, m = s.split(":")
    return dt.time(int(h), int(m))


def tick(x):
    return round(round(x * 20) / 20, 2)


class Engine:
    def __init__(self, cfg, brokers, resolver, state, notifier, log):
        self.cfg, self.brokers, self.res, self.state, self.n, self.log = cfg, brokers, resolver, state, notifier, log
        self.sym = cfg["instrument"]["symbol"]
        self.fno = cfg["instrument"].get("fno_segment", FNO)
        self.trade_enabled = True      # False = watch-only (data, chart, option chain, signals - but no entries)
        self.watch_reason = ""
        self.acfg = {a["name"]: a for a in cfg["accounts"]}
        t = cfg["timing"]
        self.t_open, self.t_noentry = hhmm(t["market_open"]), hhmm(t["no_new_entry_after"])
        self.t_force, self.t_close = hhmm(t["force_close_time"]), hhmm(t["market_close"])
        self.delay, self.poll = t["candle_delay_seconds"], t["monitor_interval_seconds"]
        self.tf = cfg["timeframe_minutes"]
        self.last_boundary = None
        self.boundary_first_try = None
        self.summary_sent = False
        self.last_alert = {}
        self.pause_entries = False
        self.req_squareoff = False
        self.status, self.sig, self.spot = "INIT", None, None
        self.last_candle, self.recent, self.bb_overlay, self.ltps, self.errors = None, [], None, {}, 0
        self.chain = None
        self._last_oi_block = None
        self.started = time.time()
        self._lock = threading.RLock()

    # ---------- helpers ----------
    @property
    def data(self):
        # looked up live so a hot-swapped token (Profile & API tab) is used immediately
        return next(iter(self.brokers.values()))

    def now(self):
        return dt.datetime.now(IST)

    def at(self, t):
        return self.now().replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)

    def throttled_alert(self, key, text, every=60):
        if time.time() - self.last_alert.get(key, 0) >= every:
            self.last_alert[key] = time.time()
            self.n.send(text)

    def positions(self):
        return {n: self.state.acct(n)["position"] for n in self.brokers if self.state.acct(n)["position"]}

    def lots_for(self, name):
        s = self.cfg["sizing"]
        base = s.get("lots_by_weekday", {}).get(self.now().strftime("%A"), s["base_lots"])
        return max(1, int(round(base * float(self.acfg[name].get("lot_multiplier", 1)))))

    def _remark(self, sig, opt, strike):
        """Human readable 'which strategy took this trade' text (shown in Remark column)."""
        mode = self.cfg.get("strategy_mode", "supertrend_macd")
        if mode == "day_low_breaker":
            return f"Day Low/High Breaker {self.tf}m | {sig} -> BUY ATM {opt} {strike}"
        if mode == "coa_ltp":
            return f"LTP Calculator (COA 1.0) {self.tf}m | {sig} -> BUY ATM {opt} {strike}"
        if mode != "supertrend_macd":
            bb = (self.cfg.get("breaker") or {}).get("length", 5)
            name = BACKTEST_STRATEGIES.get(mode, mode) + (f" (swing {bb})" if mode == "breaker_block" else "")
            action = "BUY" if mode in ("rules_engine_buy", "rules_3m_15m_buy") else "SELL"
            moneyness = "OTM" if (mode == "rules_opt_sell" and int((self.cfg.get("rules_opt_sell") or {}).get("otm_steps", 1)) > 0) else "ATM"
            return f"{name} {self.tf}m | {sig} -> {action} {moneyness} {opt} {strike}"
        ic = self.cfg["indicators"]
        return (f"Supertrend({ic['supertrend_length']},{ic['supertrend_multiplier']}) + "
                f"MACD({ic['macd_fast']}/{ic['macd_slow']}/{ic['macd_signal']}) {self.tf}m"
                f" | {sig} -> SELL ATM {opt} {strike}")

    def _coa_info(self):
        ch = getattr(self, "chain", None)
        res = getattr(ch, "result", None) if ch else None
        if not res:
            return None, None
        metric = (self.cfg.get("option_chain") or {}).get("oi_log_coa_metric", "oi")
        coa_map = res.get("coa") or {}
        return res, (coa_map.get(metric) or coa_map.get("oi"))

    def _coa_ltp_signal(self, row):
        """LTP Calculator (COA 1.0) reversal-first signal near EOS/EOR; avoids mid-range & S8/S9."""
        res, coa = self._coa_info()
        if not res or not coa or not coa.get("scenario") or coa.get("trade") == "NONE":
            return "NEUTRAL"
        near, trade, bias = coa.get("near"), coa.get("trade"), res.get("bias")
        c, o, rsi_v = float(row["close"]), float(row["open"]), float(row.get("rsi", 50.0))
        if near == "EOS" and trade in ("CE", "BOTH") and bias != "BEARISH" and (c >= o or rsi_v <= 45.0):
            return "BULL"
        if near == "EOR" and trade in ("PE", "BOTH") and bias != "BULLISH" and (c <= o or rsi_v >= 55.0):
            return "BEAR"
        return "NEUTRAL"

    def _oi_allows(self, sig, mode):
        """When ui.oi_filter is enabled, block entries that conflict with Option Chain bias or COA."""
        ui = self.cfg.get("ui") or {}
        if mode == "coa_ltp" or not ui.get("oi_filter", False):
            return True, ""
        res, coa = self._coa_info()
        if not res:
            if ui.get("require_coa_match", False):
                return False, "COA confirmation unavailable"
            return True, ""
        bias = res.get("bias")
        sc = (coa or {}).get("scenario")
        tr = (coa or {}).get("trade")
        if tr == "NONE":
            return False, f"COA Scenario {sc} (No-Trade)"
        if ui.get("require_coa_match", False):
            expected = "CE" if sig == "BULL" else "PE"
            if sc is None or tr != expected:
                return False, f"COA Scenario {sc} requires {expected} confirmation (got {tr or 'unavailable'})"
        if sig == "BULL" and (bias == "BEARISH" or (tr == "PE" and sc in (2, 4, 6))):
            return False, f"OI bias={bias} / COA S{sc} ({tr} only)"
        if sig == "BEAR" and (bias == "BULLISH" or (tr == "CE" and sc in (3, 5, 7))):
            return False, f"OI bias={bias} / COA S{sc} ({tr} only)"
        return True, ""

    def _entry_coa_note(self):
        if not (self.cfg.get("ui") or {}).get("oi_filter", False):
            return ""
        res, coa = self._coa_info()
        ch = getattr(self, "chain", None)
        updated = getattr(ch, "updated", None) or "time unavailable"
        metric = "VOL" if (self.cfg.get("option_chain") or {}).get("oi_log_coa_metric") == "vol" else "OI"
        if not res or not coa:
            return f" | COA-{metric} unavailable @ {updated}"
        scenario = coa.get("scenario")
        trade = coa.get("trade") or "unknown"
        bias = res.get("bias") or "unknown"
        return f" | COA-{metric} S{scenario if scenario is not None else '-'} {trade} / OI {bias} @ {updated}"

    def _place(self, name, symbol, security_id, side, qty, purpose, ref_ltp=None):
        """broker.place_market + record the order in the Order Book (state 'orders' list)."""
        r = self.brokers[name].place_market(security_id, side, qty, ref_ltp=ref_ltp)
        filled = int(r.get("filled_qty") or 0)
        status = "COMPLETE" if r.get("ok") else ("PARTIAL" if filled else "REJECTED")
        a = self.state.acct(name)
        a.setdefault("orders", []).append({
            "time": StateStore.stamp(), "acct": name, "symbol": symbol, "side": side,
            "qty": int(qty), "filled_qty": filled, "price": r.get("avg_price"), "status": status,
            "order_ids": r.get("order_ids", []), "purpose": purpose, "charges": r.get("charges", 0.0),
            "error": r.get("error") or "", "mode": "PAPER" if self.cfg["paper_mode"] else "LIVE"})
        return r

    def _candle_schedule(self):
        """Return (boundary_minutes, fetch_days, fetch_interval) for the active strategy_mode."""
        mode = self.cfg.get("strategy_mode", "supertrend_macd")
        if mode in ("rules_3m_15m", "rules_3m_15m_buy"):
            return 3, 10, 1
        if mode in ("rules_engine", "rules_engine_buy", "rules_opt_sell"):
            r_key = "rules_opt_sell" if mode == "rules_opt_sell" else "rules_engine"
            e_tf = int((self.cfg.get(r_key) or {}).get("entry_tf", 15))
            if e_tf < self.tf:
                return max(1, e_tf), 10, 1
            return self.tf, 30, None
        return self.tf, None, None

    def latest_boundary(self, t):
        step_tf = self._candle_schedule()[0]
        k = int((t - self.at(self.t_open)).total_seconds() // 60) // step_tf
        return self.at(self.t_open) + dt.timedelta(minutes=k * step_tf) if k >= 1 else None

    # ---------- recovery ----------
    def recover(self):
        today = self.now().strftime("%Y-%m-%d")
        self.state.load()
        self.state.new_day(today)
        for name in self.brokers:
            a = self.state.acct(name)
            p = a["position"]
            if p:
                self.log.warning("[%s] RECOVERED open position: %s qty=%s entry=%s SL=%s TGT=%s",
                                 name, p["symbol"], p["qty"], p["entry_price"], p["sl_price"], p["target_price"])
                self.n.send(f"[{name}] Recovered open position after restart: {p.get('direction', 'OPEN')} {p['symbol']} "
                            f"qty {p['qty']} @ {p['entry_price']}")
        self.state.save()

    # ---------- main loop ----------
    def run(self):
        now = self.now()
        if now.weekday() >= 5:
            self.log.info("Weekend - nothing to do. Exiting.")
            return
        if now.time() >= self.t_close:
            self.log.info("Market already closed. Exiting.")
            return
        self.recover()
        self.n.send(f"Started{'' if self.trade_enabled else ' (WATCH ONLY)'}. Mode={'PAPER' if self.cfg['paper_mode'] else 'LIVE'} "
                    f"accounts={list(self.brokers)} {self.cfg['instrument']['symbol']} "
                    f"{self.tf}m ST({self.cfg['indicators']['supertrend_length']},"
                    f"{self.cfg['indicators']['supertrend_multiplier']}) MACD")
        last_msg = 0
        self.status = "WAITING_OPEN"
        while self.now().time() < self.t_open:
            if time.time() - last_msg > 60:
                self.log.info("Waiting for market open %s (now %s)", self.t_open, self.now().strftime("%H:%M:%S"))
                last_msg = time.time()
            time.sleep(5)

        errors = 0
        self.status = "RUNNING"
        while self.now().time() < self.t_close:
            try:
                t = self.now()
                self.errors = errors
                if self.req_squareoff:
                    self.req_squareoff = False
                    self.log.warning("MANUAL SQUARE-OFF requested from dashboard")
                    self.n.send("Manual square-off requested from dashboard")
                    self.square_off_all("MANUAL_DASHBOARD")
                if t.time() >= self.t_force:
                    self.status = "EOD_CLOSING"
                    if self.positions():
                        self.square_off_all("EOD_FORCE_CLOSE")
                    elif not self.summary_sent:
                        self.eod_summary()
                else:
                    self.monitor()
                    b = self.latest_boundary(t)
                    if b is not None and b != self.last_boundary and t >= b + dt.timedelta(seconds=self.delay):
                        status = self.process_candle(b)
                        if status == "holiday":
                            self.log.info("No candles for today - market holiday. Exiting.")
                            self.n.send("No market data today (holiday?). Exiting.")
                            return
                        if status == "ok":
                            self.last_boundary, self.boundary_first_try = b, None
                        else:
                            self.boundary_first_try = self.boundary_first_try or time.time()
                            if time.time() - self.boundary_first_try > 60:
                                self.log.error("Candle %s unavailable after 60s - skipping", b)
                                self.n.send(f"Candle {b:%H:%M} unavailable - skipped")
                                self.last_boundary, self.boundary_first_try = b, None
                errors = 0
            except AuthError as e:
                self.log.error("AUTH ERROR: %s", e)
                self.throttled_alert("auth", f"AUTH ERROR - renew Dhan token! {e}", every=300)
                errors += 1
            except Exception as e:  # noqa
                errors += 1
                self.log.error("Loop error #%d: %s\n%s", errors, e, traceback.format_exc())
                self.throttled_alert("loop", f"Loop error #{errors}: {e}", every=120)
                if errors >= 30 and self.positions():
                    self.log.error("Too many consecutive errors - emergency square-off attempt")
                    try:
                        self.square_off_all("EMERGENCY_ERRORS")
                    except Exception:  # noqa
                        pass
            time.sleep(self.poll)

        if self.positions():
            self.n.send("WARNING: market closed with OPEN positions - check broker terminal NOW!")
            self.log.error("Exiting with open positions: %s", self.positions())
        if not self.summary_sent:
            self.eod_summary()
        self.status = "CLOSED"
        self.log.info("Market closed. Exiting cleanly.")
        self.n.send("Algo exited cleanly after market close.")

    # ---------- candle-close logic ----------
    def process_candle(self, boundary):
        mode = self.cfg.get("strategy_mode", "supertrend_macd")
        _, fetch_days, fetch_interval = self._candle_schedule()
        if fetch_days is not None:
            try:
                kw = {"days": fetch_days}
                if fetch_interval is not None:
                    kw["interval"] = fetch_interval
                df = self.data.get_candles(**kw)
            except TypeError:
                df = self.data.get_candles()
        else:
            df = self.data.get_candles()
        today = boundary.date()
        if df.empty or not (df["time"].dt.date == today).any():
            return "holiday" if self.now().time() >= dt.time(9, 30) else "wait"
        bar_mins = self.tf
        if fetch_interval is not None and len(df) >= 2:
            diffs = pd.to_datetime(df["time"]).diff().dropna().dt.total_seconds() / 60.0
            pos = diffs[diffs > 0]
            if not pos.empty:
                bar_mins = max(1, int(round(float(pos.median()))))
        df = df[df["time"] + pd.Timedelta(minutes=bar_mins) <= boundary]
        if df.empty or df["time"].iloc[-1] + pd.Timedelta(minutes=bar_mins) != boundary:
            self.log.info("Candle closing %s not available yet", boundary.strftime("%H:%M"))
            return "wait"
        ssl_cfg = self.cfg.get("ssl_hybrid") if mode == "ssl_hybrid" else None
        ind = compute(df.reset_index(drop=True), self.cfg["indicators"], ssl_cfg)
        r = ind.iloc[-1]
        breaker = None
        if mode == "supertrend_macd":
            sig = classify(int(r["st_dir"]), float(r["macd"]), float(r["macd_signal"]))
        elif mode == "coa_ltp":
            sig = self._coa_ltp_signal(r)
        elif mode == "day_low_breaker":
            from .breaker_v1 import day_extreme_breaker
            breaker = day_extreme_breaker(ind.reset_index(drop=True), **(self.cfg.get("breaker") or {}))
            br = breaker.iloc[-1]
            sig = "BULL" if br["long"] else "BEAR" if br["short"] else "NEUTRAL"
        elif mode in ("rules_engine", "rules_engine_buy", "rules_3m_15m", "rules_3m_15m_buy", "rules_opt_sell"):
            from .rules_engine import evaluate_rules_series, rules_cfg_for_mode
            base_rc = self.cfg.get("rules_opt_sell" if mode == "rules_opt_sell" else "rules_engine")
            r_cfg = rules_cfg_for_mode(mode, base_rc)
            r_sigs, r_assessments = evaluate_rules_series(ind, rules_cfg=r_cfg, sell_pro=(mode == "rules_opt_sell"))
            sig = r_sigs[-1] if r_sigs else "NEUTRAL"
            ra = r_assessments[-1] if r_assessments else None
            if ra is not None:
                self.log.info("RULES %s BUY=%d SELL=%d quality=%s patterns=%s loc=%s",
                              boundary.strftime("%H:%M"), ra.buy_score, ra.sell_score, ra.quality.value,
                              ",".join(ra.patterns) or "NONE", ra.location or "-")
        else:   # any strategy from algo.indicators.strategy_signals
            sig = strategy_signals(ind, mode, bb=self.cfg.get("breaker"), rules_cfg=self.cfg.get("rules_engine"))[-1]
        self.log.info("CANDLE %s O=%.2f H=%.2f L=%.2f C=%.2f | ST=%s line=%.2f | MACD=%.3f SIG=%.3f HIST=%.3f | SIGNAL=%s",
                      boundary.strftime("%H:%M"), r["open"], r["high"], r["low"], r["close"],
                      "GREEN" if r["st_dir"] == 1 else "RED", r["st_line"],
                      r["macd"], r["macd_signal"], r["macd_hist"], sig)
        spot = float(r["close"])
        self.sig, self.spot = sig, spot
        self.last_candle = {"time": boundary.strftime("%H:%M"), "close": spot, "st_dir": int(r["st_dir"]),
                            "st_line": float(r["st_line"]), "macd": float(r["macd"]),
                            "macd_signal": float(r["macd_signal"]), "hist": float(r["macd_hist"])}
        from .breaker_v1 import breaker_chart_overlay
        tail = ind.tail(80)
        bb = breaker_chart_overlay(ind, **(self.cfg.get("breaker") or {}), tail=len(tail))
        self.bb_overlay = {"levels": bb["levels"], "boxes": bb["boxes"]}
        self.recent = [{"t": x["time"].strftime("%H:%M"), "o": round(float(x["open"]), 2), "h": round(float(x["high"]), 2),
                        "l": round(float(x["low"]), 2), "c": round(float(x["close"]), 2),
                        "v": int(x.get("volume") or 0), "d": int(x["st_dir"]),
                        "st": round(float(x["st_line"]), 2), "m": round(float(x["macd"]), 3),
                        "s": round(float(x["macd_signal"]), 3), "hi": round(float(x["macd_hist"]), 3),
                        "r": round(float(x["rsi"]), 2),
                        "bl": bb["long"][idx], "bs": bb["short"][idx], "sl": bb["sl"][idx]}
                       for idx, (_, x) in enumerate(tail.iterrows())]
        can_enter = self.now().time() < self.t_noentry and not self.pause_entries and self.trade_enabled
        if sig not in ("BULL", "BEAR"):
            self._last_oi_block = None
        for name in self.brokers:
            a = self.state.acct(name)
            if a["blocked_signal"] and sig != a["blocked_signal"]:
                a["blocked_signal"] = None
            p = a["position"]
            if p and mode == "day_low_breaker" and p.get("tp1_done"):
                self._trail_breaker_stop(p, breaker.iloc[-1])
            if p and mode == "ssl_hybrid" and (
                    (p["option_type"] == "PE" and bool(r["ssl_exit_long"])) or
                    (p["option_type"] == "CE" and bool(r["ssl_exit_short"]))):
                self.exit_position(name, "SSL_EXIT")
                continue
            if p and mode == "coa_ltp":
                _, coa_now = self._coa_info()
                tr_now = (coa_now or {}).get("trade")
                if tr_now == "NONE" or (p.get("option_type") == "CE" and tr_now == "PE") or (p.get("option_type") == "PE" and tr_now == "CE"):
                    self.exit_position(name, "COA_SHIFT")
                    continue
            if p:
                is_long_p = p.get("direction") == "LONG"
                rev = ((p["option_type"] == "CE" and sig == "BEAR") or (p["option_type"] == "PE" and sig == "BULL")) if is_long_p else ((p["option_type"] == "PE" and sig == "BEAR") or (p["option_type"] == "CE" and sig == "BULL"))
                if rev:
                    self.exit_position(name, "SIGNAL_REVERSAL")
                    if not self.cfg["risk"]["reenter_on_reversal"]:
                        continue
                    p = self.state.acct(name)["position"]
            if p is None and sig in ("BULL", "BEAR") and can_enter and a["blocked_signal"] != sig:
                oi_ok, oi_why = self._oi_allows(sig, mode)
                if not oi_ok:
                    tag = f"{name}:{sig}:{oi_why}"
                    if self._last_oi_block != tag:
                        self._last_oi_block = tag
                        self.log.info("[%s] [OI Filter] Skipped %s entry: %s", name, sig, oi_why)
                    continue
                self.enter(name, sig, spot, breaker.iloc[-1] if breaker is not None else None)
        self.state.save()
        return "ok"

    # ---------- entry ----------
    def enter(self, name, sig, spot, setup=None):
        with self._lock:
            if self.state.acct(name)["position"] is not None:
                return
            mode = self.cfg.get("strategy_mode")
            is_long = mode in ("coa_ltp", "day_low_breaker", "rules_engine_buy", "rules_3m_15m_buy")
            spot_sl, spot_tp1, spot_risk = None, None, None
            if mode == "day_low_breaker":
                if setup is None:
                    self.log.error("[%s] breaker setup missing at entry", name)
                    return
                spot_sl = float(setup["long_sl"] if sig == "BULL" else setup["short_sl"])
                spot_risk = (spot - spot_sl) if sig == "BULL" else (spot_sl - spot)
                if pd.isna(spot_sl) or spot_risk <= 0:
                    self.log.warning("[%s] invalid breaker stop; skipping entry (spot=%.2f SL=%s)", name, spot, spot_sl)
                    return
                spot_tp1 = spot + 1.5 * spot_risk if sig == "BULL" else spot - 1.5 * spot_risk
            broker, opt = self.brokers[name], ("CE" if sig == "BULL" else "PE") if is_long else ("PE" if sig == "BULL" else "CE")
            side, direction = ("BUY", "LONG") if is_long else ("SELL", "SHORT")
            step = self.cfg["instrument"]["strike_step"]
            atm = int(round(spot / step) * step)
            if mode == "rules_opt_sell":
                otm_steps = max(0, int((self.cfg.get("rules_opt_sell") or {}).get("otm_steps", 1)))
                atm = atm - otm_steps * step if opt == "PE" else atm + otm_steps * step
            inst = self.res.find(atm, opt)
            if not inst:
                self.n.send(f"[{name}] Could not resolve {opt} {atm} contract - NO ENTRY")
                self.log.error("[%s] contract not found %s %s", name, atm, opt)
                return
            lot = self.cfg["instrument"]["lot_size"] or inst["lot_size"]
            self.cfg["_lot_size"] = lot
            lots = self.lots_for(name)
            qty = lots * lot
            hedge, entry_charges = None, 0.0
            if (not is_long) and self.cfg["hedge"]["enabled"]:
                off = int(self.cfg["hedge"]["offset_points"])
                hs = atm - off if opt == "PE" else atm + off
                hi = self.res.find(hs, opt)
                if not hi:
                    self.n.send(f"[{name}] Hedge contract {opt} {hs} not found - NO ENTRY")
                    return
                hr = self._place(name, hi["symbol"], hi["security_id"], "BUY", qty, "ENTRY_HEDGE")
                if not hr["ok"]:
                    self.n.send(f"[{name}] Hedge BUY failed: {hr['error']} - NO ENTRY")
                    if hr["filled_qty"]:
                        self._place(name, hi["symbol"], hi["security_id"], "SELL", hr["filled_qty"], "HEDGE_ROLLBACK")
                    return
                hedge = {"symbol": hi["symbol"], "security_id": hi["security_id"], "strike": hs,
                         "entry_price": hr["avg_price"], "qty": hr["filled_qty"]}
                entry_charges += hr.get("charges", 0.0)
            r = self._place(name, inst["symbol"], inst["security_id"], side, qty, "ENTRY")
            if r["filled_qty"] == 0:
                self.n.send(f"[{name}] {side} {inst['symbol']} REJECTED/FAILED: {r['error']}")
                self.log.error("[%s] entry failed: %s", name, r)
                if hedge:
                    self._place(name, hedge["symbol"], hedge["security_id"], "SELL", hedge["qty"], "HEDGE_ROLLBACK")
                return
            if r["error"]:
                self.n.send(f"[{name}] PARTIAL entry: {r['filled_qty']}/{qty} filled. {r['error']}")
            entry = r["avg_price"]
            entry_charges += r.get("charges", 0.0)
            rk = self.cfg["risk"]
            if mode == "day_low_breaker":
                sl, tg = spot_sl, spot_tp1
            elif is_long:
                sl = tick(max(0.05, entry * (1 - rk["stop_loss_pct"] / 100))) if rk.get("stop_loss_pct") else None
                tg = tick(entry * (1 + rk["target_pct"] / 100)) if rk.get("target_pct") else None
            else:
                sl = tick(entry * (1 + rk["stop_loss_pct"] / 100)) if rk.get("stop_loss_pct") else None
                tg = tick(entry * (1 - rk["target_pct"] / 100)) if rk.get("target_pct") else None
            coa_note = "" if mode == "day_low_breaker" else self._entry_coa_note()
            pos = {"strategy": mode or self.cfg["strategy_name"],
                   "remark": self._remark(sig, opt, atm) + coa_note, "symbol": inst["symbol"], "security_id": inst["security_id"],
                   "strike": atm, "option_type": opt, "expiry": inst["expiry"], "direction": direction,
                   "entry_price": entry, "qty": r["filled_qty"], "lots": lots, "lot_size": lot,
                   "sl_price": sl, "target_price": tg, "hedge": hedge, "signal": sig,
                   "entry_time": StateStore.stamp(), "order_ids": r["order_ids"],
                   "entry_charges": round(entry_charges, 2)}
            if mode == "day_low_breaker":
                filled_lots = r["filled_qty"] // int(lot)
                tp1_qty = r["filled_qty"] if filled_lots < 2 else (filled_lots // 2) * int(lot)
                trail_key = "bull_ob_btm" if sig == "BULL" else "bear_ob_top"
                trail_level = setup.get(trail_key)
                pos.update({
                    "risk_basis": "SPOT", "spot_entry": round(spot, 2),
                    "spot_sl_price": round(spot_sl, 2), "spot_tp1_price": round(spot_tp1, 2),
                    "spot_risk": round(spot_risk, 2), "tp1_qty_target": int(tp1_qty),
                    "tp1_closed_qty": 0, "tp1_done": False,
                    "runner_ob_level": None if pd.isna(trail_level) else float(trail_level),
                    "sl_price": round(spot_sl, 2), "target_price": round(spot_tp1, 2),
                })
            self.state.acct(name)["position"] = pos
            self.ltps[inst["security_id"]] = entry
            if hedge:
                self.ltps[hedge["security_id"]] = hedge["entry_price"]
            self.state.save()
            sl_basis = " spot" if mode == "day_low_breaker" else ""
            self.log.info("[%s] ENTRY %s %s qty=%s @%s SL=%s%s TGT=%s%s hedge=%s signal=%s%s",
                          name, direction, inst["symbol"], pos["qty"], entry, pos["sl_price"], sl_basis,
                          pos["target_price"], sl_basis, bool(hedge), sig, coa_note)
            self.n.send(f"[{name}] ENTRY {direction} {inst['symbol']} qty {pos['qty']} @ {entry} | "
                        f"SL {pos['sl_price']}{sl_basis} | TGT {pos['target_price']}{sl_basis}"
                        f"{' | hedge ' + hedge['symbol'] if hedge else ''} | signal {sig}{coa_note}")

    # ---------- exit ----------
    def exit_position(self, name, reason, ltp_hint=None):
        with self._lock:
            a = self.state.acct(name)
            p, broker = a["position"], self.brokers[name]
            if not p:
                return False
            self.cfg["_lot_size"] = p["lot_size"]
            is_long = p.get("direction") == "LONG"
            exit_side = "SELL" if is_long else "BUY"
            r = self._place(name, p["symbol"], p["security_id"], exit_side, p["qty"], "EXIT:" + reason, ref_ltp=ltp_hint)
            if not r["ok"]:
                self.log.error("[%s] EXIT FAILED (%s): %s", name, reason, r)
                self.throttled_alert(f"exitfail{name}", f"[{name}] EXIT FAILED ({reason}): {r['error']} - CHECK TERMINAL", 60)
                if r["filled_qty"]:
                    self._book_partial_fill(name, p, int(r["filled_qty"]), float(r["avg_price"]),
                                            float(r.get("charges", 0.0)), reason)
                return False
            exit_px = r["avg_price"]
            mult = int(self.cfg["instrument"].get("pnl_multiplier", 1))
            pnl = ((exit_px - p["entry_price"]) if is_long else (p["entry_price"] - exit_px)) * p["qty"] * mult
            exit_charges = r.get("charges", 0.0)
            h = p.get("hedge")
            if h:
                hr = self._place(name, h["symbol"], h["security_id"], "SELL", h["qty"], "EXIT_HEDGE:" + reason)
                if hr["ok"]:
                    pnl += (hr["avg_price"] - h["entry_price"]) * h["qty"] * mult
                    exit_charges += hr.get("charges", 0.0)
                else:
                    self.n.send(f"[{name}] HEDGE SELL FAILED: {hr['error']} - close {h['symbol']} manually")
            gross = round(pnl, 2)
            chg = round(p.get("entry_charges", 0.0) + exit_charges, 2)   # 0 in live mode (broker bills you)
            pnl = round(gross - chg, 2)                                  # paper: net of slippage (in fills) and charges
            a["realized_pnl"] = round(a["realized_pnl"] + pnl, 2)
            trade = {"symbol": p["symbol"], "entry": p["entry_price"], "exit": exit_px, "qty": p["qty"],
                     "pnl": pnl, "gross_pnl": gross, "charges": chg, "reason": reason,
                     "entry_time": p["entry_time"], "exit_time": StateStore.stamp(),
                     "strategy": p.get("strategy") or self.cfg["strategy_name"],
                     "remark": p.get("remark") or self._remark(p.get("signal", "-"), p.get("option_type", ""), p.get("strike", ""))}
            a["trades"].append(trade)
            if self.cfg["paper"].get("journal_csv", True):
                try:
                    paper_sim.append_trade(Path(self.cfg["_base_dir"]) / "logs" / ("paper_trades.csv" if self.cfg["paper_mode"] else "live_trades.csv"), {
                        "date": trade["exit_time"][:10], "account": name, "symbol": p["symbol"],
                        "direction": p["direction"], "qty": p["qty"], "entry_time": p["entry_time"],
                        "exit_time": trade["exit_time"], "entry": p["entry_price"], "exit": exit_px,
                        "gross_pnl": gross, "charges": chg, "net_pnl": pnl, "reason": reason,
                        "strategy": trade["strategy"], "remark": trade["remark"]})
                except Exception as e:  # noqa
                    self.log.warning("paper journal write failed: %s", e)
            a["position"] = None
            if reason in ("STOP_LOSS", "TARGET", "MANUAL_CLOSE"):
                a["blocked_signal"] = p["signal"]  # re-arm only after signal changes
            self.state.save()
            self.log.info("[%s] EXIT %s %s @%s gross=%s charges=%s net PnL=%s reason=%s", name, p["symbol"], p["qty"],
                          exit_px, gross, chg, pnl, reason)
            self.n.send(f"[{name}] EXIT {p['symbol']} @ {exit_px} | {reason} | P&L {pnl:+.2f}"
                        f"{f' (gross {gross:+.2f}, charges {chg:.2f})' if chg else ''} | day {a['realized_pnl']:+.2f}")
            return True

    def _unrealized(self, p, ltp, hedge_ltp=None):
        mult = int(self.cfg["instrument"].get("pnl_multiplier", 1))
        is_long = p.get("direction") == "LONG"
        unreal = ((ltp - p["entry_price"]) if is_long else (p["entry_price"] - ltp)) * p["qty"] * mult
        h = p.get("hedge")
        if h and hedge_ltp is not None:
            unreal += (hedge_ltp - h["entry_price"]) * h["qty"] * mult
        return unreal

    def _trail_breaker_stop(self, p, row):
        """After TP1, ratchet the spot stop to cost and then behind fresh same-direction OBs."""
        is_bull = p.get("signal") == "BULL"
        trail_key = "bull_ob_btm" if is_bull else "bear_ob_top"
        level = row.get(trail_key)
        if pd.isna(level):
            return
        previous_level = p.get("runner_ob_level")
        if previous_level is not None and abs(float(level) - float(previous_level)) < 0.025:
            return
        p["runner_ob_level"] = float(level)
        entry = float(p["spot_entry"])
        spot = float(self.spot) if self.spot is not None else entry
        tick_size = 0.05
        candidate = float(level) - tick_size if is_bull else float(level) + tick_size
        if is_bull:
            candidate = max(entry, candidate)
            if candidate >= spot or candidate <= p["spot_sl_price"]:
                self.state.save()
                return
        else:
            candidate = min(entry, candidate)
            if candidate <= spot or candidate >= p["spot_sl_price"]:
                self.state.save()
                return
        p["spot_sl_price"] = round(candidate / tick_size) * tick_size
        p["sl_price"] = p["spot_sl_price"]
        self.state.save()
        self.log.info("[%s] Breaker runner spot SL trailed to %.2f", p.get("symbol"), p["spot_sl_price"])

    def _book_partial_fill(self, name, p, filled, exit_px, exit_charges, reason):
        a = self.state.acct(name)
        old_qty = int(p["qty"])
        filled = min(int(filled), old_qty)
        is_long = p.get("direction") == "LONG"
        mult = int(self.cfg["instrument"].get("pnl_multiplier", 1))
        gross = (exit_px - p["entry_price"] if is_long else p["entry_price"] - exit_px) * filled * mult
        entry_charges = float(p.get("entry_charges", 0.0))
        allocated_entry_charges = entry_charges * filled / old_qty
        charges = round(allocated_entry_charges + exit_charges, 2)
        gross = round(gross, 2)
        pnl = round(gross - charges, 2)
        a["realized_pnl"] = round(a["realized_pnl"] + pnl, 2)
        trade = {
            "symbol": p["symbol"], "entry": p["entry_price"], "exit": exit_px, "qty": filled,
            "pnl": pnl, "gross_pnl": gross, "charges": charges, "reason": reason,
            "entry_time": p["entry_time"], "exit_time": StateStore.stamp(),
            "strategy": p.get("strategy") or self.cfg["strategy_name"],
            "remark": p.get("remark") or self._remark(p.get("signal", "-"), p.get("option_type", ""), p.get("strike", "")),
        }
        a["trades"].append(trade)
        if self.cfg["paper"].get("journal_csv", True):
            try:
                paper_sim.append_trade(Path(self.cfg["_base_dir"]) / "logs" / ("paper_trades.csv" if self.cfg["paper_mode"] else "live_trades.csv"), {
                    "date": trade["exit_time"][:10], "account": name, "symbol": p["symbol"],
                    "direction": p["direction"], "qty": filled, "entry_time": p["entry_time"],
                    "exit_time": trade["exit_time"], "entry": p["entry_price"], "exit": exit_px,
                    "gross_pnl": gross, "charges": charges, "net_pnl": pnl, "reason": reason,
                    "strategy": trade["strategy"], "remark": trade["remark"]})
            except Exception as e:  # noqa
                self.log.warning("paper journal write failed: %s", e)
        p["qty"] = old_qty - filled
        p["lots"] = p["qty"] // max(1, int(p.get("lot_size") or 1))
        p["entry_charges"] = round(max(0.0, entry_charges - allocated_entry_charges), 2)
        if reason == "TP1":
            p["tp1_closed_qty"] = int(p.get("tp1_closed_qty", 0)) + filled
        if p["qty"] == 0:
            a["position"] = None
        self.state.save()
        return pnl

    def partial_exit_position(self, name, qty, reason, ltp_hint=None):
        """Close part of a position and book its proportional entry charges and P&L."""
        with self._lock:
            a = self.state.acct(name)
            p = a["position"]
            if not p:
                return 0
            qty = min(int(qty), int(p["qty"]))
            lot = max(1, int(p.get("lot_size") or 1))
            if qty <= 0 or (qty != p["qty"] and qty % lot):
                raise ValueError(f"Partial exit quantity {qty} must be a positive whole-lot amount")
            self.cfg["_lot_size"] = lot
            is_long = p.get("direction") == "LONG"
            side = "SELL" if is_long else "BUY"
            r = self._place(name, p["symbol"], p["security_id"], side, qty, "EXIT:" + reason, ref_ltp=ltp_hint)
            filled = min(int(r.get("filled_qty") or 0), qty, int(p["qty"]))
            if not filled:
                self.log.error("[%s] PARTIAL EXIT FAILED (%s): %s", name, reason, r)
                self.throttled_alert(f"partialexitfail{name}", f"[{name}] PARTIAL EXIT FAILED ({reason}): {r.get('error')}", 60)
                return 0
            if not r.get("ok"):
                self.log.error("[%s] PARTIAL EXIT incomplete (%s): %s", name, reason, r)
                self.throttled_alert(f"partialexitpartial{name}", f"[{name}] PARTIAL EXIT incomplete ({reason}): {r.get('error')}", 60)

            exit_px = float(r["avg_price"])
            pnl = self._book_partial_fill(name, p, filled, exit_px, float(r.get("charges", 0.0)), reason)
            self.log.info("[%s] PARTIAL EXIT %s qty=%s @%s net PnL=%s reason=%s",
                          name, p["symbol"], filled, exit_px, pnl, reason)
            self.n.send(f"[{name}] PARTIAL EXIT {p['symbol']} qty {filled} @ {exit_px} | {reason} | P&L {pnl:+.2f}")
            return filled

    def monitor(self):
        pos = self.positions()
        if not pos:
            return
        cache = {}
        for name, p in pos.items():
            sid = p["security_id"]
            try:
                if sid not in cache:
                    cache[sid] = self.data.get_ltp(self.fno, sid)
            except Exception as e:  # noqa
                self.log.warning("LTP fetch failed for %s: %s", p["symbol"], e)
                self.throttled_alert("ltp", f"LTP fetch failing for {p['symbol']}: {e}", 300)
                continue
            ltp = cache[sid]
            spot_ltp = None
            if p.get("risk_basis") == "SPOT":
                idx_sid = self.cfg["instrument"].get("index_security_id")
                idx_seg = self.cfg["instrument"].get("index_exchange_segment", "IDX_I")
                try:
                    spot_ltp = self.data.get_ltp(idx_seg, idx_sid)
                except Exception as e:  # noqa
                    self.log.warning("Spot LTP fetch failed for breaker position %s: %s", p["symbol"], e)
                    self.throttled_alert("breaker-spot-ltp", f"Spot LTP unavailable for {p['symbol']}; breaker SL/TP check skipped: {e}", 300)
                    continue
            h = p.get("hedge")
            if h and h["security_id"] not in cache:
                try:
                    cache[h["security_id"]] = self.data.get_ltp(self.fno, h["security_id"])
                except Exception:  # noqa
                    pass
            self.ltps.update(cache)
            with self._lock:
                cur = self.state.acct(name)["position"]
                if not cur or cur.get("security_id") != p["security_id"]:
                    continue
                h_ltp = cache.get(h["security_id"]) if h else None
                unreal = self._unrealized(cur, ltp, h_ltp)
                if cur.get("risk_basis") == "SPOT":
                    bull = cur.get("signal") == "BULL"
                    spot_sl = float(cur["spot_sl_price"])
                    stop_hit = spot_ltp <= spot_sl if bull else spot_ltp >= spot_sl
                    if stop_hit:
                        self.exit_position(name, "STOP_LOSS", ltp)
                        continue

                    target = float(cur["spot_tp1_price"])
                    target_hit = spot_ltp >= target if bull else spot_ltp <= target
                    if target_hit and not cur.get("tp1_done"):
                        target_remaining = max(0, int(cur["tp1_qty_target"]) - int(cur.get("tp1_closed_qty", 0)))
                        if target_remaining == 0:
                            cur["tp1_done"] = True
                            cur["spot_sl_price"] = float(cur["spot_entry"])
                            cur["sl_price"] = cur["spot_sl_price"]
                            self.state.save()
                            continue
                        close_qty = min(target_remaining, int(cur["qty"]))
                        if close_qty >= int(cur["qty"]):
                            self.exit_position(name, "TP1", ltp)
                            continue
                        filled = self.partial_exit_position(name, close_qty, "TP1", ltp)
                        cur = self.state.acct(name)["position"]
                        if cur and int(cur.get("tp1_closed_qty", 0)) >= int(cur["tp1_qty_target"]):
                            cur["tp1_done"] = True
                            cur["spot_sl_price"] = float(cur["spot_entry"])
                            cur["sl_price"] = cur["spot_sl_price"]
                            self.state.save()
                            self.log.info("[%s] TP1 booked; breaker runner stop moved to spot cost %.2f", name, cur["spot_sl_price"])
                            self.n.send(f"[{name}] TP1 complete; runner stop moved to spot cost {cur['spot_sl_price']:.2f}")
                        elif not filled:
                            self.log.warning("[%s] TP1 close not filled; will retry while price remains beyond target", name)
                        continue
                    continue

                cost_pnl = float((self.cfg.get("risk") or {}).get("sl_to_cost_pnl") or 0)
                cost_sl = tick(cur["entry_price"])
                is_long = cur.get("direction") == "LONG"
                if cost_pnl > 0 and not cur.get("sl_to_cost_done") and unreal > cost_pnl:
                    cur["sl_to_cost_done"] = True
                    better = (cur["sl_price"] < cost_sl) if is_long else (cur["sl_price"] > cost_sl)
                    if cur.get("sl_price") is None or better:
                        cur["sl_price"] = cost_sl
                        self.log.info("[%s] SL shifted to cost %.2f (%s unrealized=+%.2f > %.2f)",
                                      name, cost_sl, cur["symbol"], unreal, cost_pnl)
                        self.n.send(f"[{name}] SL shifted to COST {cost_sl:.2f} for {cur['symbol']} "
                                    f"(unrealized {unreal:+.2f} > {cost_pnl:.0f})")
                    self.state.save()
                sl_hit = bool(cur["sl_price"] and (ltp <= cur["sl_price"] if is_long else ltp >= cur["sl_price"]))
                tg_hit = bool(cur["target_price"] and (ltp >= cur["target_price"] if is_long else ltp <= cur["target_price"]))
                if sl_hit:
                    self.exit_position(name, "STOP_LOSS", ltp)
                elif tg_hit:
                    self.exit_position(name, "TARGET", ltp)

    def square_off_all(self, reason):
        for name in list(self.positions()):
            self.exit_position(name, reason)

    def eod_summary(self):
        lines = []
        for name in self.brokers:
            a = self.state.acct(name)
            chg = sum(t.get("charges", 0.0) for t in a["trades"])
            lines.append(f"[{name}] trades={len(a['trades'])} P&L={a['realized_pnl']:+.2f}"
                         f"{f' (charges {chg:.2f})' if chg else ''}")
        self.log.info("EOD SUMMARY | %s", " | ".join(lines))
        self.n.send("EOD summary: " + " | ".join(lines))
        self.summary_sent = True

    # ---------- dashboard snapshot ----------
    def snapshot(self):
        t = self.now()
        b = self.latest_boundary(t)
        nxt = (b if b is not None else self.at(self.t_open)) + dt.timedelta(minutes=self.tf)
        if b is None:
            nxt = self.at(self.t_open) + dt.timedelta(minutes=self.tf)
        accts, tot_real, tot_unreal = [], 0.0, 0.0
        mult = int(self.cfg["instrument"].get("pnl_multiplier", 1))
        for name in self.brokers:
            a = self.state.acct(name)
            p = a["position"]
            pos, unreal = None, 0.0
            if p:
                ltp = self.ltps.get(p["security_id"])
                if ltp is not None:
                    h = p.get("hedge")
                    unreal = self._unrealized(p, ltp, self.ltps.get(h["security_id"]) if h else None)
                pos = dict(p, ltp=ltp, unrealized=round(unreal, 2))
                if not pos.get("remark"):   # position recovered from an older positions.json
                    pos["remark"] = self._remark(p.get("signal", "-"), p.get("option_type", ""), p.get("strike", ""))
            tot_real += a["realized_pnl"]
            tot_unreal += unreal
            accts.append({"name": name, "lot_multiplier": self.acfg[name].get("lot_multiplier", 1),
                          "realized": a["realized_pnl"], "unrealized": round(unreal, 2), "position": pos,
                          "trades": a["trades"], "blocked_signal": a["blocked_signal"]})
        ic, rk = self.cfg["indicators"], self.cfg["risk"]
        return {"now": t.strftime("%Y-%m-%d %H:%M:%S"), "strategy": self.cfg["strategy_name"],
                "mode": "PAPER" if self.cfg["paper_mode"] else "LIVE", "status": self.status,
                "paused": self.pause_entries, "signal": self.sig, "spot": self.spot,
                "symbol": self.sym, "trade_enabled": self.trade_enabled, "watch_reason": self.watch_reason,
                "open_positions": sum(1 for a in accts if a["position"]),
                "last_candle": self.last_candle, "next_candle_in": max(0, int((nxt - t).total_seconds())),
                "errors": self.errors, "uptime": int(time.time() - self.started),
                "totals": {"realized": round(tot_real, 2), "unrealized": round(tot_unreal, 2),
                           "net": round(tot_real + tot_unreal, 2)},
                "config": {"symbol": self.cfg["instrument"]["symbol"], "tf": self.tf,
                           "strategy_mode": self.cfg.get("strategy_mode"),
                           "st": f"{ic['supertrend_length']}/{ic['supertrend_multiplier']}",
                           "macd": f"{ic['macd_fast']}/{ic['macd_slow']}/{ic['macd_signal']}",
                           "sl_pct": rk.get("stop_loss_pct"), "tgt_pct": rk.get("target_pct"),
                           "sl_to_cost_pnl": rk.get("sl_to_cost_pnl", 1500.0),
                           "hedge": self.cfg["hedge"]["enabled"], "force_close": str(self.t_force)[:5],
                           "no_entry_after": str(self.t_noentry)[:5]},
                "accounts": accts, "candles": self.recent, "bb": self.bb_overlay}
