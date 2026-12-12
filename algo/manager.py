"""SymbolManager - runs one independent Engine (+ option-chain service) per symbol.

* every engine has its own candles, signal, positions file, SL/target state and P&L, so symbols cannot
  interfere with each other (a NIFTY stop-loss never touches a BANKNIFTY position);
* all engines share the same Dhan accounts/tokens and the same CSV journal;
* a symbol that is ticked in the dashboard symbol bar is paper-traded (entries enabled); a symbol that is only
  being viewed runs in WATCH mode (data, chart, option chain, signal - but never an entry);
* LIVE mode: only the configured primary instrument may trade unless config.json -> multi.live_trading is true.
"""
import datetime as dt
import logging
import threading
import time
from pathlib import Path

from .engine import Engine, IST, hhmm, tick
from .instruments import InstrumentResolver
from .notifier import Notifier, format_position_report
from .optionchain import OptionChainService
from .state import StateStore
from .symbols import SPECS, supported, symbol_cfg


class _Prefix(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        return f"[{self.extra['sym']}] {msg}", kwargs


class SymbolManager:
    def __init__(self, cfg, brokers, log, paper, start_engines=True):
        self.cfg, self.brokers, self.log, self.paper = cfg, brokers, log, paper
        self.start_engines = start_engines
        self.primary = cfg["instrument"]["symbol"]
        cfg["_primary_symbol"] = self.primary
        self.engines, self.chains, self.threads, self.errors = {}, {}, {}, {}
        self.lock = threading.RLock()
        self.chains_on = False
        self._last_report_slot = None
        self._last_pos_sig = None

    @classmethod
    def from_engine(cls, engine, cfg, log):
        """Wrap one ready-made Engine (tests / single-symbol use)."""
        m = cls(cfg, engine.brokers, log, bool(cfg["paper_mode"]))
        m.engines[engine.sym] = engine
        m.chains[engine.sym] = OptionChainService(engine, cfg, log)
        engine.chain = m.chains[engine.sym]
        m.primary = engine.sym
        return m

    # ---------- selection / permissions ----------
    def selected(self):
        u = self.cfg.get("ui") or {}
        return list(u.get("symbols") or [self.primary])

    def multi_enabled(self):
        return bool((self.cfg.get("multi") or {}).get("enabled", True))

    def trade_allowed(self, sym):
        if sym not in self.selected():
            return False, "not ticked"
        if not supported(sym, self.cfg):
            return False, "unsupported symbol"
        if sym == self.primary:
            return True, ""
        if not self.multi_enabled():
            return False, "multi-symbol trading is off (config multi.enabled)"
        if self.paper or (self.cfg.get("multi") or {}).get("live_trading"):
            return True, ""
        return False, "LIVE mode: only " + self.primary + " trades (set multi.live_trading to change)"

    def apply_flags(self):
        ui = dict(self.cfg.get("ui") or {})
        smode = self.cfg.get("strategy_mode")
        for sym, e in self.engines.items():
            ok, why = self.trade_allowed(sym)
            e.trade_enabled, e.watch_reason = ok, why
            e.cfg.setdefault("ui", {}).update(ui)
            if smode:
                e.cfg["strategy_mode"] = smode

    def apply_selection(self):
        """Start engines for every ticked, supported symbol and refresh the trade/watch flags."""
        for sym in self.selected():
            if supported(sym, self.cfg):
                try:
                    self.ensure(sym)
                except Exception as ex:  # noqa
                    self.errors[sym] = str(ex)[:200]
                    self.log.error("Could not start %s: %s", sym, ex)
        self.apply_flags()

    # ---------- create / start ----------
    def ensure(self, sym, start=True):
        with self.lock:
            if sym in self.engines:
                return self.engines[sym]
            if not supported(sym, self.cfg):
                raise KeyError(f"{sym}: unsupported (index options only: {', '.join(SPECS)})")
            symcfg = symbol_cfg(self.cfg, sym)
            symcfg["_primary_symbol"] = self.primary
            ins = symcfg["instrument"]
            lg = _Prefix(self.log, {"sym": sym})
            res = InstrumentResolver(Path(self.cfg["_base_dir"]) / "data", sym, lg, ins.get("exchange", "NSE"))
            res.load()
            if res.df is None or res.df.empty:
                raise RuntimeError(f"no {sym} option contracts in Dhan scrip master")
            if not ins.get("index_security_id") and getattr(res, "nearest_future", None):
                fut = res.nearest_future()
                if not fut:
                    raise RuntimeError(f"no active {sym} futures contract in Dhan scrip master")
                ins["index_security_id"] = fut["security_id"]
                ins.setdefault("index_symbol", fut["symbol"])
            symcfg["_lot_size"] = ins.get("lot_size") or int(res.df["SEM_LOT_UNITS"].iloc[0])
            views = {n: b.for_symbol(symcfg) for n, b in self.brokers.items()}
            fname = ("positions_paper" if self.paper else "positions") + ("" if sym == self.primary else f"_{sym}") + ".json"
            state = StateStore(Path(self.cfg["_base_dir"]) / fname, symcfg["strategy_name"], lg)
            note = Notifier(symcfg, lg, tag=("[PAPER]" if self.paper else "[LIVE]") + f"[{sym}]")
            eng = Engine(symcfg, views, res, state, note, lg)
            self.engines[sym] = eng
            self.chains[sym] = OptionChainService(eng, symcfg, lg)
            eng.chain = self.chains[sym]
            self.apply_flags()
            run_engine = start and self.start_engines
            if run_engine:
                t = threading.Thread(target=self._run, args=(sym,), daemon=True, name=f"engine-{sym}")
                self.threads[sym] = t
                t.start()
            else:
                state.load()
                eng.status = "DASHBOARD_ONLY"
            if self.chains_on:
                self.chains[sym].start(delay=3.5 * (len(self.engines) - 1))
            mode_lbl = ("DASHBOARD ONLY" if not run_engine
                        else "TRADING (paper)" if eng.trade_enabled and self.paper
                        else "TRADING" if eng.trade_enabled else "WATCH ONLY - " + eng.watch_reason)
            self.log.info("Symbol engine started: %s (%s)", sym, mode_lbl)
            return eng

    def _run(self, sym):
        e = self.engines[sym]
        try:
            e.run()
        except Exception as ex:  # noqa
            e.status = "CRASHED"
            self.errors[sym] = str(ex)[:200]
            self.log.exception("[%s] engine crashed: %s", sym, ex)

    def enable_chains(self):
        with self.lock:
            self.chains_on = True
            for i, c in enumerate(self.chains.values()):
                c.start(delay=3.5 * i)

    def _maybe_send_position_report(self, now=None):
        """Send Telegram open-positions summary every N minutes (market hours) and whenever a position opens or closes."""
        tg = self.cfg.get("telegram") or {}
        src = next((e.n for e in self.engines.values() if e and e.n.enabled), None)
        if not src:
            return
        now = now or dt.datetime.now(IST)
        ov = self.overview()
        pos_sig = tuple(sorted(
            (p.get("symbol_key"), p.get("account"), p.get("symbol"), p.get("qty"))
            for row in (ov.get("symbols") or []) for p in (row.get("positions") or [])
        ))
        pos_changed = False
        if self._last_pos_sig is None:
            self._last_pos_sig = pos_sig
        elif pos_sig != self._last_pos_sig:
            self._last_pos_sig = pos_sig
            pos_changed = bool(tg.get("position_report_on_change", True))

        slot_due = False
        mins = int(tg.get("position_report_minutes") or 0)
        t_open = hhmm(self.cfg["timing"]["market_open"])
        t_close = hhmm(self.cfg["timing"]["market_close"])
        if mins > 0 and now.weekday() < 5 and t_open <= now.time() <= t_close:
            total_min = now.hour * 60 + now.minute
            slot = (now.date().isoformat(), total_min // mins * mins)
            if self._last_report_slot is None:
                self._last_report_slot = slot
                slot_due = (total_min % mins == 0)
            elif slot != self._last_report_slot:
                self._last_report_slot = slot
                slot_due = True
        if not pos_changed and not slot_due:
            return
        if not pos_changed and not tg.get("position_report_when_empty", True) and not (ov.get("totals") or {}).get("open_positions"):
            return
        msg = format_position_report(ov, now.strftime("%H:%M"))
        rep = Notifier({"telegram": {"enabled": True, "bot_token": src.token, "chat_id": src.chat}},
                       self.log, tag="[PAPER]" if self.paper else "[LIVE]")
        threading.Thread(target=rep.send, args=(msg,), daemon=True, name="tg-pos-report").start()

    def run_forever(self, keep_alive=False):
        """Block until every engine thread has finished (market closed), or until interrupted when keep_alive=True."""
        while True:
            self._maybe_send_position_report()
            if not keep_alive:
                with self.lock:
                    alive = [t for t in self.threads.values() if t.is_alive()]
                if not alive:
                    return
            time.sleep(1)

    # ---------- lookups for the dashboard ----------
    def get(self, sym=None, create=True):
        sym = (sym or self.primary).upper()
        if sym not in self.engines and create:
            self.ensure(sym)                 # viewing a symbol starts it in watch-only mode
        return self.engines.get(sym), self.chains.get(sym)

    def overview(self, all_syms=None):
        out = []
        for sym in dict.fromkeys(list(all_syms or []) + list(self.engines)):
            e = self.engines.get(sym)
            row = {"symbol": sym, "supported": supported(sym, self.cfg), "running": bool(e),
                   "selected": sym in self.selected(), "primary": sym == self.primary,
                   "error": self.errors.get(sym, "")}
            if e:
                s = e.snapshot()
                row.update({"trade_enabled": e.trade_enabled, "watch_reason": e.watch_reason, "status": s["status"],
                            "signal": s["signal"], "spot": s["spot"], "paused": s["paused"],
                            "net": s["totals"]["net"], "realized": s["totals"]["realized"],
                            "unrealized": s["totals"]["unrealized"], "open_positions": s["open_positions"],
                            "positions": [dict(a["position"], account=a["name"], symbol_key=sym)
                                          for a in s["accounts"] if a["position"]],
                            "trade_list": [dict(t, account=a["name"], symbol_key=sym)
                                           for a in s["accounts"] for t in a["trades"]],
                            "trades": sum(len(a["trades"]) for a in s["accounts"]),
                            "wins": sum(1 for a in s["accounts"] for t in a["trades"] if (t.get("pnl") or 0) > 0)})
            out.append(row)
        tot = {k: round(sum(r.get(k, 0) or 0 for r in out), 2) for k in ("net", "realized", "unrealized")}
        tot["open_positions"] = sum(r.get("open_positions", 0) or 0 for r in out)
        tot["trades"] = sum(r.get("trades", 0) or 0 for r in out)
        tot["wins"] = sum(r.get("wins", 0) or 0 for r in out)
        return {"symbols": out, "totals": tot, "paper": self.paper, "primary": self.primary,
                "live_multi": bool((self.cfg.get("multi") or {}).get("live_trading"))}

    # ---------- controls ----------
    def _targets(self, sym):
        return list(self.engines.values()) if (sym or "").upper() == "ALL" else [self.get(sym, create=False)[0]]

    def pause(self, sym, paused):
        for e in self._targets(sym):
            if e:
                e.pause_entries = bool(paused)
                self.log.warning("Dashboard: [%s] new entries %s", e.sym, "PAUSED" if paused else "RESUMED")
                e.n.send("Dashboard: new entries " + ("PAUSED" if paused else "RESUMED"))

    def squareoff(self, sym):
        for e in self._targets(sym):
            if e:
                e.pause_entries = True
                e.req_squareoff = True

    def close_position(self, sym, account=None):
        """Manually close a single open position immediately without pausing the engine."""
        e = self.get(sym, create=False)[0] if sym else self.get(None, create=False)[0]
        if not e:
            return {"ok": False, "error": "Symbol engine not running"}
        acct = account or next(iter(e.brokers), None)
        if not acct or acct not in e.brokers:
            return {"ok": False, "error": "Account not found"}
        p = e.state.acct(acct)["position"]
        if not p:
            return {"ok": False, "error": f"No open position for {e.sym} / {acct}"}
        contract = p["symbol"]
        try:
            closed = e.exit_position(acct, "MANUAL_CLOSE")
        except Exception as ex:  # noqa
            self.log.error("Manual close failed [%s/%s]: %s", e.sym, acct, ex)
            return {"ok": False, "error": f"Close failed for {contract}: {str(ex)[:180]}"}
        if not closed:
            return {"ok": False, "error": f"Failed to close {contract} [{acct}] - check log"}
        return {"ok": True, "symbol": e.sym, "account": acct, "contract": contract,
                "message": f"Closed {contract} [{acct}]"}

    def close_all_positions(self, sym=None):
        """Manually close all open positions for `sym` (or across ALL symbols when sym is None/'ALL')."""
        targets = self._targets(sym or "ALL")
        closed, errors = 0, []
        for e in targets:
            if not e:
                continue
            for acct, p in list(e.positions().items()):
                try:
                    if e.exit_position(acct, "MANUAL_CLOSE"):
                        closed += 1
                    else:
                        errors.append(f"{e.sym}/{acct}: exit failed")
                except Exception as ex:  # noqa
                    self.log.error("Close all error [%s/%s]: %s", e.sym, acct, ex)
                    errors.append(f"{e.sym}/{acct}: {str(ex)[:120]}")
        if errors:
            return {"ok": False, "closed": closed, "error": f"Closed {closed}, errors: {'; '.join(errors)}"}
        if closed == 0:
            return {"ok": True, "closed": 0, "message": "No open positions to close"}
        return {"ok": True, "closed": closed, "message": f"Closed {closed} open position(s)"}

    def update_position_tpsl(self, sym, account, sl_price=None, target_price=None):
        """Modify SL / Target prices of an open position immediately (software monitor)."""
        e = self.get(sym, create=False)[0] if sym else self.get(None, create=False)[0]
        if not e:
            return {"ok": False, "error": "Symbol engine not running"}
        acct = account or next(iter(e.brokers), None)
        if not acct:
            return {"ok": False, "error": "Account not found"}
        with getattr(e, "_lock", self.lock):
            p = e.state.acct(acct)["position"]
            if not p:
                return {"ok": False, "error": f"No open position for {e.sym} / {acct}"}

            def parse_px(val, label):
                if val in (None, "", 0, "0"):
                    return None
                x = tick(float(val))
                if x <= 0:
                    raise ValueError(f"{label} must be > 0 (or 0 to clear)")
                return x

            try:
                new_sl = parse_px(sl_price, "SL price")
                new_tgt = parse_px(target_price, "Target price")
            except (TypeError, ValueError) as ex:
                return {"ok": False, "error": str(ex)}

            spot_risk = p.get("risk_basis") == "SPOT"
            is_long = p.get("signal") == "BULL" if spot_risk else p.get("direction") == "LONG"
            if spot_risk and (new_sl is None or new_tgt is None):
                return {"ok": False, "error": "Breaker positions require both a spot SL and TP1"}
            if new_sl is not None and new_tgt is not None and not is_long and new_sl <= new_tgt:
                return {"ok": False, "error": "For SHORT position, SL price must be greater than Target price"}
            if new_sl is not None and new_tgt is not None and is_long and new_sl >= new_tgt:
                return {"ok": False, "error": "For LONG position, SL price must be less than Target price"}

            p["sl_price"] = new_sl
            p["target_price"] = new_tgt
            if spot_risk:
                p["spot_sl_price"] = new_sl
                p["spot_tp1_price"] = new_tgt
            e.state.save()
            basis = " spot" if spot_risk else ""
            msg = f"Modified {p['symbol']} [{acct}]: SL={new_sl}{basis} | Target={new_tgt}{basis}"
            self.log.info("Dashboard: [%s] %s", e.sym, msg)
            e.n.send("Dashboard: " + msg)
            return {"ok": True, "sl_price": new_sl, "target_price": new_tgt, "message": msg}

    # ---------- hooks used by Settings (profile tab) ----------
    def set_paper_mode(self, paper):
        """Safely switch PAPER <-> LIVE mode when no positions are open."""
        paper = bool(paper)
        with self.lock:
            if paper == self.paper:
                lbl = "PAPER" if paper else "LIVE"
                return {"ok": True, "paper_mode": self.paper, "message": f"Already in {lbl} mode."}
            open_list = [f"{sym} ({a})" for sym, e in self.engines.items() for a in e.positions()]
            if open_list:
                return {"ok": False, "error": "Close open positions before switching mode: " + ", ".join(open_list)}
            self.paper = paper
            self.cfg["paper_mode"] = paper
            for b in self.brokers.values():
                b.paper = paper
            today = dt.datetime.now(IST).date().isoformat()
            for sym, e in self.engines.items():
                with getattr(e, "_lock", self.lock):
                    e.cfg["paper_mode"] = paper
                    for b in e.brokers.values():
                        b.paper = paper
                    fname = ("positions_paper" if paper else "positions") + ("" if sym == self.primary else f"_{sym}") + ".json"
                    st = StateStore(Path(e.cfg["_base_dir"]) / fname, e.cfg["strategy_name"], e.log)
                    st.load()
                    st.new_day(today)
                    e.state = st
                    e.ltps = {}
                    e.n.tag = ("[PAPER]" if paper else "[LIVE]") + f"[{sym}]"
            self._last_pos_sig = None
            self.apply_flags()
            lbl = "PAPER" if paper else "LIVE"
            self.log.warning("Dashboard: switched mode to %s", lbl)
            pe = self.engines.get(self.primary) or next(iter(self.engines.values()), None)
            if pe:
                pe.n.send(f"Mode switched to {lbl}")
            return {"ok": True, "paper_mode": self.paper, "message": f"Switched to {lbl} mode."}

    def swap_broker(self, name, brk):
        with self.lock:
            self.brokers[name] = brk
            for e in self.engines.values():
                e.brokers[name] = brk.for_symbol(e.cfg)

    def set_notifiers(self, t):
        for e in self.engines.values():
            n = e.n
            n.enabled = bool(t.get("enabled")) and "PUT_" not in str(t.get("bot_token", ""))
            n.token, n.chat = t.get("bot_token"), t.get("chat_id")
