"""Advanced local dashboard (stdlib only). Runs in a background thread inside the algo process.
Every data endpoint takes ?symbol=NIFTY|BANKNIFTY|... so each browser tab can show its own symbol."""
import base64
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .backtest import run_backtest
from .dashboard_html import PAGE
from .manager import SymbolManager
from .settings import Settings, SYMS


class Dashboard:
    def __init__(self, engine, cfg, log, manager=None):
        self.mgr = manager or SymbolManager.from_engine(engine, cfg, log)
        self.engine, self.log, self.cfg = engine, log, cfg
        d = cfg.get("dashboard", {})
        self.enabled = d.get("enabled", True)
        self.host, self.port = d.get("host", "127.0.0.1"), int(d.get("port", 8080))
        self.password = d.get("password", "")
        self.allow_controls = d.get("allow_controls", True)
        self.chain = self.mgr.chains.get(self.mgr.primary) or self.mgr.get(self.mgr.primary)[1]
        self.settings = Settings(engine, cfg, log, self.mgr)
        from .scan_data import ScanData
        self.scan = ScanData(cfg["_base_dir"], log)
        self.log_path = Path(cfg["_base_dir"]) / "logs" / f"{cfg['strategy_name']}.log"
        self._tf_cache = {}
        self._tf_lock = threading.Lock()
        self._rules_cache, self._rules_lock, self._sfbot = {}, threading.Lock(), None

    def rules_setup(self, brk, index):
        """Top gainers -> BULL / losers -> BEAR setup check (Rule-Based engine). Cached 45s (heavy: 1 candle call per stock)."""
        from .stock_futures import StockFuturesBot
        if "stock_futures" not in self.cfg:
            raise RuntimeError("config.json has no 'stock_futures' section")
        with self._rules_lock:
            hit = self._rules_cache.get(index)
            if hit and time.time() - hit[0] < 45:
                return hit[1]
            if self._sfbot is None:
                self._sfbot = StockFuturesBot(self.cfg, brk, self.log, None, self.cfg["_base_dir"], scan=self.scan)
            _, rows = self._sfbot.find_setups(index)
            out = {"asof": time.strftime("%H:%M:%S"), "index": index,
                   "rows": [{k: r.get(k) for k in ("stock", "list", "want", "signal", "score", "quality", "patterns",
                                                   "reasons", "atr", "close", "bar")} | {"match": r.get("signal") == r["want"]}
                            for r in rows]}
            self._rules_cache[index] = (time.time(), out)
            return out

    def _chart_tf(self, eng, tf):
        """Return candles + breaker overlay for any supported intraday timeframe (cached 15s)."""
        tf = tf if tf in (1, 5, 15, 25, 60) else int(eng.tf or 5)
        if tf == int(eng.tf or 5) and eng.recent:
            return {"ok": True, "symbol": eng.sym, "tf": tf, "candles": eng.recent, "bb": eng.bb_overlay}
        key = (eng.sym, tf)
        now = time.time()
        with self._tf_lock:
            cached = self._tf_cache.get(key)
            if cached and now - cached[0] < 15.0:
                return cached[1]
        from .breaker_v1 import breaker_chart_overlay
        from .indicators import compute
        days = 4 if tf <= 5 else (10 if tf <= 15 else 25)
        df = eng.data.get_candles(days=days, interval=tf)
        if df is None or df.empty:
            return {"ok": True, "symbol": eng.sym, "tf": tf, "candles": [], "bb": None}
        ind = compute(df.reset_index(drop=True), eng.cfg["indicators"])
        tail = ind.tail(150)
        bb = breaker_chart_overlay(ind, **(eng.cfg.get("breaker") or {}), tail=len(tail))
        fmt_t = "%H:%M" if tf <= 15 else "%d/%m %H:%M"
        candles = [{
            "t": x["time"].strftime(fmt_t),
            "o": round(float(x["open"]), 2), "h": round(float(x["high"]), 2),
            "l": round(float(x["low"]), 2), "c": round(float(x["close"]), 2),
            "v": int(x.get("volume") or 0), "d": int(x["st_dir"]),
            "st": round(float(x["st_line"]), 2), "m": round(float(x["macd"]), 3),
            "s": round(float(x["macd_signal"]), 3), "hi": round(float(x["macd_hist"]), 3),
            "r": round(float(x["rsi"]), 2),
            "bl": bb["long"][idx], "bs": bb["short"][idx], "sl": bb["sl"][idx],
        } for idx, (_, x) in enumerate(tail.iterrows())]
        res = {"ok": True, "symbol": eng.sym, "tf": tf, "candles": candles,
               "bb": {"levels": bb["levels"], "boxes": bb["boxes"]}}
        with self._tf_lock:
            self._tf_cache[key] = (time.time(), res)
        return res

    @property
    def url(self):
        host = "127.0.0.1" if self.host in ("0.0.0.0", "::", "") else self.host
        return f"http://{host}:{self.port}"

    def _tail(self, sym=None, n=150):
        try:
            lines = self.log_path.read_bytes()[-120000:].decode("utf-8", "replace").splitlines()
        except Exception:  # noqa
            return []
        if sym and sym != "ALL":
            others = [s for s in self.mgr.engines if s != sym]
            lines = [x for x in lines if not any(f"| [{o}] " in x for o in others)]
        return lines[-n:]

    def all_symbols(self):
        u = self.cfg.get("ui") or {}
        return list(dict.fromkeys(SYMS + list(u.get("custom", [])) + list(u.get("symbols", []))))

    def start(self):
        if not self.enabled:
            return False
        dash = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _auth(self):
                if not dash.password:
                    return True
                hdr = self.headers.get("Authorization", "")
                if hdr.startswith("Basic "):
                    try:
                        user_pass = base64.b64decode(hdr[6:]).decode()
                        if user_pass.split(":", 1)[-1] == dash.password:
                            return True
                    except Exception:  # noqa
                        pass
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="Algo Dashboard"')
                self.end_headers()
                return False

            def _send(self, body, ctype="application/json", code=200, filename=None):
                b = body if isinstance(body, bytes) else body.encode()
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(b)))
                if filename:
                    self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(b)

            def _sym(self, body=None):
                q = parse_qs(urlparse(self.path).query)
                s = (q.get("symbol") or [None])[0] or (body or {}).get("symbol")
                return str(s).upper().strip() if s else None

            def _pair(self, sym):
                """(engine, chain) for a symbol; starts a watch-only engine on first view. None on failure."""
                try:
                    return dash.mgr.get(sym)
                except Exception as ex:  # noqa
                    self._send(json.dumps({"error": str(ex)[:200], "unsupported": True, "symbol": sym}), code=404)
                    return None

            def do_GET(self):
                if not self._auth():
                    return
                u = urlparse(self.path)
                p = u.path
                if p == "/":
                    return self._send(PAGE, "text/html; charset=utf-8")
                sym = self._sym()
                if p == "/api/status":
                    pr = self._pair(sym)
                    if pr:
                        self._send(json.dumps(pr[0].snapshot(), default=str))
                elif p == "/api/chart":
                    pr = self._pair(sym)
                    if pr:
                        q = parse_qs(u.query)
                        try:
                            tf = int((q.get("tf") or [pr[0].tf])[0] or pr[0].tf)
                        except ValueError:
                            tf = int(pr[0].tf or 5)
                        try:
                            self._send(json.dumps(dash._chart_tf(pr[0], tf), default=str))
                        except Exception as ex:  # noqa
                            self._send(json.dumps({"ok": False, "error": str(ex)[:200]}), code=500)
                elif p == "/api/chain":
                    pr = self._pair(sym)
                    if pr:
                        self._send(json.dumps(pr[1].payload(), default=str))
                elif p == "/api/overview":
                    self._send(json.dumps(dash.mgr.overview(dash.all_symbols()), default=str))
                elif p == "/api/oi_log.csv":
                    pr = self._pair(sym)
                    if pr:
                        self._send(pr[1].csv_text(), "text/csv; charset=utf-8")
                elif p == "/api/settings":
                    self._send(json.dumps(dash.settings.status()))
                elif p == "/api/trades.csv":
                    self._send(dash.settings.csv_text(sym), "text/csv; charset=utf-8")
                elif p == "/api/positions.csv":
                    self._send(dash.settings.positions_csv_text(sym), "text/csv; charset=utf-8",
                               filename=f"open_positions_{(sym or 'ALL').lower()}.csv")
                elif p == "/api/scan":
                    brk = next(iter(dash.mgr.brokers.values()), None)
                    try:
                        idx = (parse_qs(u.query).get("index") or [""])[0]
                        self._send(json.dumps(dash.scan.payload(brk, idx), default=str))
                    except Exception as ex:  # noqa
                        self._send(json.dumps({"error": str(ex)[:300]}), code=500)
                elif p == "/api/scan/rules":
                    brk = next(iter(dash.mgr.brokers.values()), None)
                    if not brk:
                        return self._send(json.dumps({"error": "No broker connected"}), code=500)
                    try:
                        idx = (parse_qs(u.query).get("index") or [""])[0] or "F&O STOCKS"
                        self._send(json.dumps(dash.rules_setup(brk, idx), default=str))
                    except Exception as ex:  # noqa
                        self._send(json.dumps({"error": str(ex)[:300]}), code=500)
                elif p == "/api/scan/stock":
                    brk = next(iter(dash.mgr.brokers.values()), None)
                    if not brk:
                        return self._send(json.dumps({"ok": False, "error": "No broker connected"}), code=500)
                    q = parse_qs(u.query)
                    stock = (q.get("stock") or q.get("symbol") or [""])[0]
                    try:
                        tf = int((q.get("tf") or ["5"])[0] or 5)
                    except ValueError:
                        tf = 5
                    try:
                        self._send(json.dumps(dash.scan.stock_detail(
                            brk, stock, tf=tf, ind_cfg=dash.cfg.get("indicators")), default=str))
                    except KeyError as ex:
                        self._send(json.dumps({"ok": False, "error": str(ex)}), code=404)
                    except Exception as ex:  # noqa
                        self._send(json.dumps({"ok": False, "error": str(ex)[:300]}), code=500)
                elif p == "/api/orders":
                    self._send(json.dumps(dash.settings.orders_rows(sym), default=str))
                elif p == "/api/orders.csv":
                    self._send(dash.settings.orders_csv_text(sym), "text/csv; charset=utf-8",
                               filename=f"order_book_{(sym or 'ALL').lower()}.csv")
                elif p == "/api/backup.json":
                    self._send(json.dumps(dash.settings.backup_payload(sym), indent=2, default=str),
                               "application/json; charset=utf-8",
                               filename=f"algo_backup_{(sym or 'ALL').lower()}.json")
                elif p == "/api/trades":
                    q = parse_qs(u.query)
                    self._send(json.dumps({"dates": dash.settings.dates(sym),
                                           "trades": dash.settings.trades(q["date"][0], sym) if "date" in q else []}))
                elif p == "/api/log":
                    self._send(json.dumps(dash._tail(sym)))
                else:
                    self._send("{}", code=404)

            def do_POST(self):
                if not self._auth():
                    return
                n = int(self.headers.get("Content-Length", 0) or 0)
                body = json.loads(self.rfile.read(n) or b"{}") if n else {}
                path = urlparse(self.path).path
                sym = self._sym(body)
                if path == "/api/chain_expiry":  # read-only view selection, allowed even if controls are off
                    pr = self._pair(sym)
                    if pr:
                        pr[1].set_expiry(body.get("expiry"))
                        self._send(json.dumps({"ok": True}))
                    return
                if path == "/api/backtest":      # read-only historical simulation
                    pr = self._pair(sym)
                    if pr:
                        try:
                            self._send(json.dumps(run_backtest(pr[0], body), default=str))
                        except Exception as ex:  # noqa
                            dash.log.warning("backtest error: %s", ex)
                            self._send(json.dumps({"ok": False, "error": str(ex)[:200]}))
                    return
                if not dash.allow_controls:
                    return self._send(json.dumps({"ok": False, "error": "controls disabled"}), code=403)
                if path in ("/api/credentials", "/api/telegram", "/api/selection", "/api/risk", "/api/mode"):
                    fn = {"/api/credentials": dash.settings.save_credentials, "/api/telegram": dash.settings.save_telegram,
                          "/api/selection": dash.settings.save_selection, "/api/risk": dash.settings.save_risk,
                          "/api/mode": dash.settings.save_mode}[path]
                    try:
                        return self._send(json.dumps(fn(body)))
                    except Exception as ex:  # noqa
                        dash.log.warning("settings error: %s", ex)
                        return self._send(json.dumps({"ok": False, "error": str(ex)[:200]}))
                if path == "/api/position_tpsl":
                    res = dash.mgr.update_position_tpsl(
                        sym, body.get("account"), body.get("sl_price"), body.get("target_price"))
                    return self._send(json.dumps(res))
                if path == "/api/close_position":
                    res = dash.mgr.close_position(sym, body.get("account"))
                    return self._send(json.dumps(res))
                if path == "/api/close_all":
                    res = dash.mgr.close_all_positions(sym or "ALL")
                    return self._send(json.dumps(res))
                if path == "/api/backup":
                    return self._send(json.dumps(dash.settings.save_backup(sym), default=str))
                if path == "/api/pause":
                    dash.mgr.pause(sym or dash.mgr.primary, body.get("paused", True))
                    pr = dash.mgr.get(sym, create=False)[0] if sym and sym != "ALL" else dash.mgr.get(None, create=False)[0]
                    return self._send(json.dumps({"ok": True, "paused": bool(pr and pr.pause_entries)}))
                if path == "/api/squareoff":
                    dash.mgr.squareoff(sym or dash.mgr.primary)
                    return self._send(json.dumps({"ok": True}))
                self._send("{}", code=404)

        try:
            srv = ThreadingHTTPServer((self.host, self.port), H)
        except OSError as ex:
            self.log.error("Dashboard could not start on %s:%s (%s)", self.host, self.port, ex)
            return False
        self.mgr.enable_chains()
        threading.Thread(target=srv.serve_forever, daemon=True, name="dashboard").start()
        self.log.info("Dashboard running at %s", self.url)
        return True
