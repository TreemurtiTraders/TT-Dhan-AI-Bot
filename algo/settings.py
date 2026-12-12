"""Dashboard backend for the Profile & API tab, symbol/indicator selection and trade history.
config.json is edited in place (atomic write); secrets are never sent back to the browser in full."""
import base64
import csv
import io
import json
import os
import re
import threading
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from .broker import AuthError, DhanBroker
from .indicators import BACKTEST_STRATEGIES
from .symbols import SPECS

SYMS = ["NIFTY", "BANKNIFTY", "SENSEX", "FINNIFTY", "MIDCPNIFTY", "GOLD", "SILVER", "CRUDEOIL"]
# id -> (label, implemented in this build)
INDICATORS = {
    "supertrend_macd": ("Supertrend + MACD", True),
    "supertrend_macd_mt5": ("Supertrend + MACD MT5 (SMA Signal)", True),
    "macd_mt5": ("MACD MT5 (SMA Signal)", True),
    "rules_engine": ("Rule-Based Multi-TF Scoring (H1/M15 · Sell PE/CE)", True),
    "rules_engine_buy": ("Rule-Based Multi-TF Scoring (H1/M15 · Buy CE/PE)", True),
    "rules_3m_15m": ("Rule-Based 3M + 15M (Sell PE/CE)", True),
    "rules_3m_15m_buy": ("Rule-Based 3M + 15M (Buy CE/PE)", True),
    "rules_opt_sell": ("Rule-Based Option Selling Pro (Sell OTM/ATM)", True),
    "coa_ltp": ("LTP Calculator (COA 1.0 · Buy CE/PE)", True),
    "breaker_block": ("Breaker Blocks V1 (legacy)", False),
    "day_low_breaker": ("Breaker Block (Day Low/High · Buy CE/PE)", True),
    "both": ("Both (ST+MACD & Breaker)", False),
    "chain_oi": ("Chain OI (PE + CE ADD)", False),
}
IST = ZoneInfo("Asia/Kolkata")


def hint(s):
    s = str(s or "")
    return "" if not s or "YOUR_" in s or "PUT_" in s else (s[:4] + "..." + s[-4:] if len(s) > 10 else "set")


def jwt_exp(tok):
    try:
        p = str(tok).split(".")[1]
        e = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))).get("exp")
        return dt.datetime.fromtimestamp(e, IST).strftime("%Y-%m-%d %H:%M IST") if e else None
    except Exception:  # noqa
        return None


class Settings:
    def __init__(self, engine, cfg, log, manager=None):
        self.e, self.cfg, self.log, self.m = engine, cfg, log, manager
        self.base = Path(cfg["_base_dir"])
        self.path = self.base / "config.json"
        self.lock = threading.Lock()

    # ---- config.json helpers ----
    def _read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, d):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def _ui(self):
        u = self.cfg.get("ui", {})
        return {"title": u.get("title", "Treemurti Bot"), "indicator": u.get("indicator", "supertrend_macd"),
                "oi_filter": bool(u.get("oi_filter", False)),
                "require_coa_match": bool(u.get("require_coa_match", False)),
                "custom": list(u.get("custom", [])),
                "symbols": u.get("symbols") or [self.cfg["instrument"]["symbol"]]}

    def status(self):
        accts = []
        for a in self.cfg["accounts"]:
            exp = jwt_exp(a.get("access_token"))
            accts.append({"name": a["name"], "client_id": "" if "YOUR_" in str(a.get("client_id")) else a.get("client_id", ""),
                          "token_hint": hint(a.get("access_token")), "token_exp": exp,
                          "static_ip": "" if "YOUR_" in str(a.get("static_ip")) else a.get("static_ip", ""),
                          "connected": a["name"] in self.e.brokers})
        t = self.cfg["telegram"]
        return {"accounts": accts, "telegram": {"enabled": bool(t.get("enabled")), "token_hint": hint(t.get("bot_token")),
                                                "chat_id": "" if "PUT_" in str(t.get("chat_id")) else t.get("chat_id", "")},
                "ui": self._ui(), "syms": SYMS, "active_symbol": self.cfg["instrument"]["symbol"],
                "supported": sorted(set(SPECS) | set((self.cfg.get("symbols_cfg") or {}))), "paper_mode": bool(self.cfg["paper_mode"]),
                "multi": {"enabled": bool((self.cfg.get("multi") or {}).get("enabled", True)),
                          "live_trading": bool((self.cfg.get("multi") or {}).get("live_trading", False))},
                "risk": {"stop_loss_pct": float((self.cfg.get("risk") or {}).get("stop_loss_pct") or 0),
                         "target_pct": float((self.cfg.get("risk") or {}).get("target_pct") or 0),
                         "reenter_on_reversal": bool((self.cfg.get("risk") or {}).get("reenter_on_reversal", True)),
                         "sl_to_cost_pnl": float((self.cfg.get("risk") or {}).get("sl_to_cost_pnl", 1500.0) or 0)},
                "rules_engine": {"entry_tf": int((self.cfg.get(self.cfg.get("strategy_mode") == "rules_opt_sell" and "rules_opt_sell" or "rules_engine") or {}).get("entry_tf", 15)),
                                 "trend_tf": int((self.cfg.get(self.cfg.get("strategy_mode") == "rules_opt_sell" and "rules_opt_sell" or "rules_engine") or {}).get("trend_tf", 60))},
                "indicators": [{"id": k, "label": v[0], "ready": v[1]} for k, v in INDICATORS.items()],
                "backtest_strategies": [{"id": k, "label": v} for k, v in BACKTEST_STRATEGIES.items()]}

    # ---- Dhan credentials ----
    def save_credentials(self, b):
        with self.lock:
            d = self._read()
            a = next((x for x in d["accounts"] if x["name"] == b.get("account")), None)
            if not a:
                return {"ok": False, "error": "unknown account"}
            new = dict(a)
            for k, f in (("client_id", "client_id"), ("access_token", "access_token"), ("static_ip", "static_ip")):
                v = str(b.get(f, "") or "").strip()
                if v:
                    new[k] = v
            if "YOUR_" in str(new["client_id"]) or "YOUR_" in str(new["access_token"]):
                return {"ok": False, "error": "Enter Client ID and Access Token first."}
            try:
                brk = DhanBroker(new, self.cfg, bool(self.cfg["paper_mode"]), self.log)
                brk.validate()
            except AuthError as ex:
                return {"ok": False, "error": f"Dhan rejected the token: {str(ex)[:200]}"}
            except Exception as ex:  # noqa
                return {"ok": False, "error": f"Could not reach Dhan, nothing saved: {str(ex)[:200]}"}
            a.update({k: new[k] for k in ("client_id", "access_token", "static_ip")})
            self._write(d)
            for c in self.cfg["accounts"]:
                if c["name"] == new["name"]:
                    c.update({k: new[k] for k in ("client_id", "access_token", "static_ip")})
            if self.m:
                self.m.swap_broker(new["name"], brk)              # hot-swap for every symbol engine: no restart needed
            else:
                self.e.brokers[new["name"]] = brk
            self.log.info("Dashboard: Dhan credentials updated for '%s' (token exp %s)", new["name"], jwt_exp(new["access_token"]))
            return {"ok": True, "message": "Validated and saved. Token expires: " + str(jwt_exp(new["access_token"]) or "unknown")}

    # ---- Telegram ----
    def save_telegram(self, b):
        with self.lock:
            d = self._read()
            t = d.setdefault("telegram", {})
            t["enabled"] = bool(b.get("enabled"))
            if str(b.get("bot_token", "")).strip():
                t["bot_token"] = b["bot_token"].strip()
            if str(b.get("chat_id", "")).strip():
                t["chat_id"] = str(b["chat_id"]).strip()
            self._write(d)
            self.cfg["telegram"].update(t)
            n = self.e.n
            n.enabled = bool(t["enabled"]) and "PUT_" not in str(t.get("bot_token", ""))
            n.token, n.chat = t.get("bot_token"), t.get("chat_id")
            if self.m:
                self.m.set_notifiers(t)
        if not b.get("test"):
            return {"ok": True, "message": "Telegram settings saved."}
        if not n.enabled:
            return {"ok": False, "error": "Saved, but Telegram is disabled or the bot token is missing."}
        try:
            r = requests.post(f"https://api.telegram.org/bot{n.token}/sendMessage",
                              json={"chat_id": n.chat, "text": f"{n.tag} Test alert from dashboard"}, timeout=10)
            return {"ok": r.status_code == 200, "message": "Saved. Test alert sent." if r.status_code == 200 else "",
                    "error": "" if r.status_code == 200 else f"Telegram HTTP {r.status_code}: {r.text[:150]}"}
        except Exception as ex:  # noqa
            return {"ok": False, "error": f"Saved, but test failed: {str(ex)[:150]}"}

    # ---- symbol / indicator selection (view + saved preference) ----
    def save_selection(self, b):
        with self.lock:
            d = self._read()
            u = d.setdefault("ui", {})
            cur = self._ui()
            ok = lambda s: re.fullmatch(r"[A-Z0-9&\-]{2,20}", s)
            if "symbols" in b:
                u["symbols"] = [s for s in map(lambda x: str(x).upper().strip(), b["symbols"]) if ok(s)]
            else:
                u["symbols"] = cur["symbols"]
            if b.get("add") and ok(str(b["add"]).upper().strip()):
                s = str(b["add"]).upper().strip()
                if s not in SYMS and s not in cur["custom"]:
                    u["custom"] = cur["custom"] + [s]
                if not b.get("watch_only"):          # watchlist "add" only lists the symbol, it does not start trading it
                    u["symbols"] = list(dict.fromkeys(u["symbols"] + [s]))
            if b.get("remove"):
                rm = str(b["remove"]).upper().strip()
                u["custom"] = [x for x in cur["custom"] if x != rm]
                u["symbols"] = [x for x in u.get("symbols", cur["symbols"]) if x != rm]
            if b.get("indicator") in INDICATORS and INDICATORS[b["indicator"]][1]:
                u["indicator"] = b["indicator"]
                d["strategy_mode"] = b["indicator"]
                self.cfg["strategy_mode"] = b["indicator"]
            if "oi_filter" in b:
                u["oi_filter"] = bool(b["oi_filter"])
                if not u["oi_filter"]:
                    u["require_coa_match"] = False
            if "require_coa_match" in b:
                u["require_coa_match"] = bool(b["require_coa_match"] and u.get("oi_filter", cur["oi_filter"]))
            if "rules_entry_tf" in b or "rules_trend_tf" in b:
                r_key = "rules_opt_sell" if self.cfg.get("strategy_mode") == "rules_opt_sell" else "rules_engine"
                rc = self.cfg.setdefault(r_key, {})
                try:
                    e_tf = max(1, min(240, int(b.get("rules_entry_tf", rc.get("entry_tf", 15)))))
                    t_tf = max(e_tf, min(1440, int(b.get("rules_trend_tf", rc.get("trend_tf", 60)))))
                except (TypeError, ValueError):
                    return {"ok": False, "error": "Entry TF and Trend TF must be valid numbers."}
                rc["entry_tf"], rc["trend_tf"] = e_tf, t_tf
                d.setdefault(r_key, {}).update({"entry_tf": e_tf, "trend_tf": t_tf})
            self._write(d)
            self.cfg["ui"] = {**cur, **u}
        note = ""
        if self.m:                                   # start / re-flag symbol engines right away
            try:
                self.m.apply_selection()
                for eng in self.m.engines.values():
                    for rk in ("rules_engine", "rules_opt_sell"):
                        if self.cfg.get(rk):
                            eng.cfg.setdefault(rk, {}).update(self.cfg[rk])
            except Exception as ex:  # noqa
                note = str(ex)[:150]
        elif self.e:
            self.e.cfg["ui"] = dict(self.cfg["ui"])
            if "strategy_mode" in self.cfg:
                self.e.cfg["strategy_mode"] = self.cfg["strategy_mode"]
            for rk in ("rules_engine", "rules_opt_sell"):
                if self.cfg.get(rk):
                    self.e.cfg.setdefault(rk, {}).update(self.cfg[rk])
        r_key = "rules_opt_sell" if self.cfg.get("strategy_mode") == "rules_opt_sell" else "rules_engine"
        rc_out = self.cfg.get(r_key) or {}
        return {"ok": True, "ui": self._ui(),
                "rules_engine": {"entry_tf": int(rc_out.get("entry_tf", 15)),
                                 "trend_tf": int(rc_out.get("trend_tf", 60))},
                "note": note}

    # ---- TP / SL risk defaults ----
    def save_risk(self, b):
        cur_cost = (self.cfg.get("risk") or {}).get("sl_to_cost_pnl", 1500.0)
        try:
            sl = round(float(b.get("stop_loss_pct", 0) or 0), 2)
            tgt = round(float(b.get("target_pct", 0) or 0), 2)
            sl_cost = round(float(b["sl_to_cost_pnl"] if "sl_to_cost_pnl" in b else (cur_cost or 0)), 2)
        except (TypeError, ValueError):
            return {"ok": False, "error": "SL %, Target %, and SL-to-cost P&L must be numbers."}
        if sl < 0 or sl > 500:
            return {"ok": False, "error": "SL % must be between 0 and 500 (0 = off)."}
        if tgt < 0 or tgt >= 100:
            return {"ok": False, "error": "Target % must be between 0 and 99.9 (0 = off)."}
        if sl_cost < 0:
            return {"ok": False, "error": "SL-to-cost P&L must be >= 0 (0 = off)."}
        reenter = bool(b.get("reenter_on_reversal", True))
        new_risk = {"stop_loss_pct": sl, "target_pct": tgt, "reenter_on_reversal": reenter, "sl_to_cost_pnl": sl_cost}
        with self.lock:
            if self.path.exists():
                d = self._read()
                d.setdefault("risk", {}).update(new_risk)
                self._write(d)
            self.cfg.setdefault("risk", {}).update(new_risk)
            if self.m:
                for eng in self.m.engines.values():
                    eng.cfg.setdefault("risk", {}).update(new_risk)
            else:
                self.e.cfg.setdefault("risk", {}).update(new_risk)
        self.log.info("Dashboard: risk updated SL=%s%% Target=%s%% sl_to_cost=%s reenter=%s", sl, tgt, sl_cost, reenter)
        return {"ok": True, "risk": new_risk, "message": f"Saved: SL {sl}% · Target {tgt}% · SL→Cost {sl_cost}"}

    def save_mode(self, b):
        paper = bool(b.get("paper_mode"))
        if self.m:
            res = self.m.set_paper_mode(paper)
            if not res.get("ok"):
                return res
        else:
            if self.e.positions():
                return {"ok": False, "error": "Close open positions before switching mode."}
            self.cfg["paper_mode"] = paper
            self.e.cfg["paper_mode"] = paper
            for brk in self.e.brokers.values():
                brk.paper = paper
            self.e.n.tag = "[PAPER]" if paper else "[LIVE]"
        with self.lock:
            if self.path.exists():
                d = self._read()
                d["paper_mode"] = paper
                self._write(d)
            self.cfg["paper_mode"] = paper
        lbl = "PAPER" if paper else "LIVE"
        return {"ok": True, "paper_mode": paper, "message": f"Switched to {lbl} mode."}

    # ---- trade history (CSV journal) ----
    def journal(self):
        return self.base / "logs" / ("paper_trades.csv" if self.cfg["paper_mode"] else "live_trades.csv")

    def _rows(self):
        p = self.journal()
        if not p.exists():
            return []
        with open(p, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @staticmethod
    def _mine(r, symbol):
        """Journal rows hold the contract name (e.g. BANKNIFTY-Dec2026-52000-PE); symbol None/ALL = every symbol."""
        return not symbol or symbol == "ALL" or str(r.get("symbol", "")).startswith(symbol + "-")

    def dates(self, symbol=None):
        return sorted({r["date"] for r in self._rows() if r.get("date") and self._mine(r, symbol)}, reverse=True)

    def trades(self, date, symbol=None):
        out = []
        for r in self._rows():
            if r.get("date") == date and self._mine(r, symbol):
                out.append({"acct": r["account"], "symbol": r["symbol"], "qty": r["qty"], "entry": float(r["entry"] or 0),
                            "exit": float(r["exit"] or 0), "pnl": float(r["net_pnl"] or 0), "reason": r["reason"],
                            "exit_time": r["exit_time"], "remark": r.get("remark") or r.get("strategy") or ""})
        return out

    def csv_text(self, symbol=None):
        p = self.journal()
        if p.exists() and symbol and symbol != "ALL":
            rows = [r for r in self._rows() if self._mine(r, symbol)]
            out = io.StringIO()
            w = csv.DictWriter(out, fieldnames=["date", "account", "symbol", "direction", "qty", "entry_time", "exit_time", "entry", "exit", "gross_pnl", "charges", "net_pnl", "reason", "strategy", "remark"], extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
            return out.getvalue()
        return p.read_text(encoding="utf-8") if p.exists() else "date,account,symbol,direction,qty,entry_time,exit_time,entry,exit,gross_pnl,charges,net_pnl,reason,strategy,remark\n"

    # ---- open positions & full backup ----
    POS_COLS = ["symbol_key", "account", "contract", "direction", "qty", "lots", "lot_size",
                "strike", "option_type", "expiry", "entry_price", "ltp", "sl_price",
                "target_price", "unrealized_pnl", "signal", "remark", "entry_time", "entry_charges"]

    def _engines(self, symbol=None):
        items = list(self.m.engines.items()) if self.m else [(self.e.sym, self.e)]
        if symbol and symbol != "ALL":
            sym = symbol.upper()
            items = [(k, e) for k, e in items if k == sym]
        return items

    def positions_rows(self, symbol=None):
        rows = []
        for sym_key, eng in self._engines(symbol):
            snap = eng.snapshot()
            for a in snap.get("accounts", []):
                p = a.get("position")
                if not p:
                    continue
                rows.append({
                    "symbol_key": sym_key,
                    "account": a["name"],
                    "contract": p.get("symbol", ""),
                    "direction": p.get("direction", ""),
                    "qty": p.get("qty", 0),
                    "lots": p.get("lots", 0),
                    "lot_size": p.get("lot_size", 0),
                    "strike": p.get("strike", ""),
                    "option_type": p.get("option_type", ""),
                    "expiry": p.get("expiry", ""),
                    "entry_price": p.get("entry_price", ""),
                    "ltp": "" if p.get("ltp") is None else p.get("ltp"),
                    "sl_price": "" if p.get("sl_price") is None else p.get("sl_price"),
                    "target_price": "" if p.get("target_price") is None else p.get("target_price"),
                    "unrealized_pnl": p.get("unrealized", 0.0),
                    "signal": p.get("signal", ""),
                    "remark": p.get("remark", ""),
                    "entry_time": p.get("entry_time", ""),
                    "entry_charges": p.get("entry_charges", 0.0),
                    "hedge": p.get("hedge"),
                    "order_ids": p.get("order_ids", []),
                })
        return rows

    def positions_csv_text(self, symbol=None):
        out = io.StringIO()
        w = csv.DictWriter(out, fieldnames=self.POS_COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(self.positions_rows(symbol))
        return out.getvalue()

    # ---- order book (every order the algo sent today: entry, hedge, exit) ----
    ORD_COLS = ["time", "symbol_key", "acct", "symbol", "side", "qty", "filled_qty", "price", "status",
                "purpose", "charges", "mode", "order_ids", "error"]

    def orders_rows(self, symbol=None):
        rows = []
        for sym_key, eng in self._engines(symbol):
            for name in eng.brokers:
                for o in eng.state.acct(name).get("orders", []):
                    rows.append(dict(o, symbol_key=sym_key))
        rows.sort(key=lambda o: o.get("time", ""), reverse=True)
        return rows

    def orders_csv_text(self, symbol=None):
        out = io.StringIO()
        w = csv.DictWriter(out, fieldnames=self.ORD_COLS, extrasaction="ignore")
        w.writeheader()
        for o in self.orders_rows(symbol):
            w.writerow(dict(o, order_ids=",".join(map(str, o.get("order_ids", [])))))
        return out.getvalue()

    def backup_payload(self, symbol=None):
        sym = symbol.upper() if symbol and symbol != "ALL" else "ALL"
        trades = [r for r in self._rows() if self._mine(r, sym)]
        positions = self.positions_rows(sym)
        states = {sym_key: eng.state.data for sym_key, eng in self._engines(sym)}
        return {
            "created_at": dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
            "mode": "PAPER" if self.cfg["paper_mode"] else "LIVE",
            "symbol": sym,
            "open_positions_count": len(positions),
            "trade_history_count": len(trades),
            "open_positions": positions,
            "order_book": self.orders_rows(sym),
            "trade_history": trades,
            "engine_states": states,
        }

    def save_backup(self, symbol=None):
        payload = self.backup_payload(symbol)
        stamp = dt.datetime.now(IST).strftime("%Y%m%d_%H%M%S")
        bdir = self.base / "logs" / "backups"
        bdir.mkdir(parents=True, exist_ok=True)
        jpath = bdir / f"backup_{payload['symbol']}_{stamp}.json"
        cpath = bdir / f"open_positions_{payload['symbol']}_{stamp}.csv"
        jpath.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        cpath.write_text(self.positions_csv_text(symbol), encoding="utf-8")
        self.log.info("Dashboard: backup saved -> %s (%d open, %d trades)",
                      jpath.name, payload["open_positions_count"], payload["trade_history_count"])
        return {
            "ok": True,
            "file": str(jpath),
            "csv_file": str(cpath),
            "open_positions": payload["open_positions_count"],
            "trades": payload["trade_history_count"],
            "message": f"Backup saved: {jpath.name} ({payload['open_positions_count']} open, {payload['trade_history_count']} trades)",
        }
