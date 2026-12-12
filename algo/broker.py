"""Dhan broker wrapper: candles, LTP, orders. Paper mode simulates fills at LTP."""
import copy
import datetime as dt
import time
from zoneinfo import ZoneInfo

import pandas as pd

from . import paper as paper_sim

IST = ZoneInfo("Asia/Kolkata")
FNO = "NSE_FNO"


def _make_client(client_id, access_token):
    try:  # dhanhq >= 2.1
        from dhanhq import DhanContext, dhanhq
        return dhanhq(DhanContext(client_id, access_token))
    except ImportError:  # dhanhq 2.0.x
        from dhanhq import dhanhq
        return dhanhq(client_id, access_token)


def retry(fn, tries=3, delay=2.0, log=None, what="call"):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa
            last = e
            if log:
                log.warning("%s failed (%d/%d): %s", what, i + 1, tries, e)
            time.sleep(delay)
    raise last


class AuthError(Exception):
    pass


class DhanBroker:
    def __init__(self, acct_cfg, cfg, paper, log):
        self.name = acct_cfg["name"]
        self.cfg, self.paper, self.log = cfg, paper, log
        self.client_id = acct_cfg["client_id"]
        self.dhan = _make_client(self.client_id, acct_cfg["access_token"])
        self.static_ip = acct_cfg.get("static_ip")

    @property
    def fno(self):
        return self.cfg["instrument"].get("fno_segment", FNO)

    def for_symbol(self, symcfg):
        """Cheap per-symbol view: shares the Dhan client/token, but reads instrument/sizing from `symcfg`."""
        v = copy.copy(self)
        v.cfg = symcfg
        return v

    # ---------- auth ----------
    @staticmethod
    def _auth_failed(resp):
        txt = str(resp).lower()
        return any(k in txt for k in ("dh-901", "invalid_authentication", "invalid token",
                                      "token expired", "access token", "unauthor"))

    def validate(self):
        """Raises AuthError if the access token is not usable."""
        resp = self.dhan.get_fund_limits()
        if not isinstance(resp, dict) or resp.get("status") != "success":
            if self._auth_failed(resp):
                raise AuthError(f"Dhan auth failed for '{self.name}' - generate a fresh access token. Resp: {resp}")
            raise AuthError(f"Dhan fund-limit check failed for '{self.name}': {resp}")
        data = resp.get("data", {})
        bal = data.get("availabelBalance", data.get("availableBalance"))
        self.log.info("[%s] token OK. Available balance: %s | static IP (configured): %s", self.name, bal, self.static_ip)
        return bal

    # ---------- market data ----------
    def get_candles(self, days=5, interval=None):
        ins = self.cfg["instrument"]
        now = dt.datetime.now(IST)
        frm = (now - dt.timedelta(days=days)).strftime("%Y-%m-%d 09:00:00")
        to = now.strftime("%Y-%m-%d %H:%M:%S")
        resp = self.dhan.intraday_minute_data(
            security_id=str(ins["index_security_id"]),
            exchange_segment=ins["index_exchange_segment"],
            instrument_type=ins["index_instrument_type"],
            from_date=frm, to_date=to, interval=int(interval or self.cfg["timeframe_minutes"]))
        if not isinstance(resp, dict) or resp.get("status") != "success":
            if self._auth_failed(resp):
                raise AuthError(f"Auth error while fetching candles: {resp}")
            raise RuntimeError(f"candle fetch failed: {resp}")
        d = resp["data"]
        if not d or not d.get("timestamp"):
            return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
        df = pd.DataFrame({"ts": d["timestamp"], "open": d["open"], "high": d["high"],
                           "low": d["low"], "close": d["close"], "volume": d.get("volume", [0] * len(d["open"]))})
        if df["ts"].min() < 946684800:  # 1980-epoch variant
            df["ts"] = df["ts"] + 315532800
        df["time"] = pd.to_datetime(df["ts"], unit="s", utc=True).dt.tz_convert(IST)
        df = df.drop(columns="ts").drop_duplicates("time").sort_values("time").reset_index(drop=True)
        return df[["time", "open", "high", "low", "close", "volume"]]

    def get_ltp(self, segment, security_id):
        sid = str(security_id)
        last = None
        for idx, method in enumerate(("ticker_data", "quote_data")):
            fn = getattr(self.dhan, method, None)
            if fn is None:
                continue
            if idx > 0:
                time.sleep(0.35)
            try:
                resp = fn({segment: [int(sid)]})
                if not isinstance(resp, dict):
                    last = resp
                    continue
                if resp.get("status") != "success" and self._auth_failed(resp):
                    raise AuthError(f"Auth error on {method}: {resp}")
                d = resp.get("data")
                if isinstance(d, dict) and "data" in d and isinstance(d["data"], dict):
                    d = d["data"]
                seg_map = d.get(segment) if isinstance(d, dict) else None
                node = seg_map.get(sid) if isinstance(seg_map, dict) else None
                if isinstance(node, dict) and node.get("last_price") is not None:
                    return float(node["last_price"])
                last = resp
            except AuthError:
                raise
            except Exception as e:  # noqa
                last = e
        raise RuntimeError(f"LTP unavailable for {segment}:{sid} -> {last}")

    # ---------- option chain (data only) ----------
    def _unwrap(self, resp, what):
        if not isinstance(resp, dict) or resp.get("status") != "success":
            if self._auth_failed(resp):
                raise AuthError(f"Auth error on {what}: {resp}")
            raise RuntimeError(f"{what} failed: {resp}")
        d = resp.get("data")
        if isinstance(d, dict) and "data" in d:
            d = d["data"]
        return d

    def expiry_list(self, under_security_id=None):
        ins = self.cfg["instrument"]
        uid = int(under_security_id or ins["index_security_id"])
        resp = self.dhan.expiry_list(under_security_id=uid,
                                     under_exchange_segment=ins["index_exchange_segment"])
        d = self._unwrap(resp, "expiry_list")
        return [str(x)[:10] for x in (d or [])]

    def option_chain(self, expiry, under_security_id=None):
        ins = self.cfg["instrument"]
        uid = int(under_security_id or ins["index_security_id"])
        resp = self.dhan.option_chain(under_security_id=uid,
                                      under_exchange_segment=ins["index_exchange_segment"], expiry=expiry)
        return self._unwrap(resp, "option_chain") or {}

    # ---------- orders ----------
    def _fill_price(self, order_id, fallback):
        for _ in range(6):
            time.sleep(1)
            try:
                r = self.dhan.get_order_by_id(order_id)
                d = r.get("data")
                if isinstance(d, list):
                    d = d[0] if d else {}
                status = str(d.get("orderStatus", "")).upper()
                if status == "TRADED":
                    px = d.get("averageTradedPrice") or d.get("price")
                    return float(px) if px else fallback, "TRADED"
                if status in ("REJECTED", "CANCELLED", "EXPIRED"):
                    return None, status + ": " + str(d.get("omsErrorDescription", ""))
            except Exception as e:  # noqa
                self.log.warning("[%s] order status poll error: %s", self.name, e)
        return fallback, "UNCONFIRMED"

    def place_market(self, security_id, side, qty, ref_ltp=None):
        """Market order (sliced by freeze qty). Returns dict(ok, filled_qty, avg_price, order_ids, error)."""
        res = {"ok": False, "filled_qty": 0, "avg_price": None, "order_ids": [], "error": None, "charges": 0.0}
        lot = self.cfg["_lot_size"]
        freeze = max(lot, (int(self.cfg["sizing"]["freeze_qty"]) // lot) * lot)
        remaining, notional = int(qty), 0.0
        while remaining > 0:
            q = min(remaining, freeze)
            if self.paper:
                px = ref_ltp if ref_ltp is not None else self.get_ltp(self.fno, security_id)
                pc = self.cfg["paper"]
                mult = int(self.cfg["instrument"].get("pnl_multiplier", 1))
                res["order_ids"].append(f"PAPER-{int(time.time()*1000)}")
                filled_px = paper_sim.slipped(px, side, pc.get("slippage_pct", 0))
                res["charges"] += paper_sim.charges(side, filled_px, q * mult, 1, pc)
            else:
                resp = self.dhan.place_order(
                    security_id=str(security_id), exchange_segment=self.fno, transaction_type=side,
                    quantity=int(q), order_type="MARKET", product_type="INTRADAY", price=0)
                self.log.info("[%s] place_order %s %s qty=%s -> %s", self.name, side, security_id, q, resp)
                if not isinstance(resp, dict) or resp.get("status") != "success":
                    res["error"] = f"order rejected by API: {resp}"
                    break
                oid = str(resp.get("data", {}).get("orderId", ""))
                res["order_ids"].append(oid)
                try:
                    fallback = ref_ltp if ref_ltp is not None else self.get_ltp(self.fno, security_id)
                except Exception:  # noqa
                    fallback = None
                filled_px, st = self._fill_price(oid, fallback)
                if filled_px is None:
                    res["error"] = f"order {oid} {st}"
                    break
                if st == "UNCONFIRMED":
                    self.log.warning("[%s] order %s status unconfirmed - using fallback price", self.name, oid)
            notional += filled_px * q
            res["filled_qty"] += q
            remaining -= q
        res["charges"] = round(res["charges"], 2)
        if res["filled_qty"] > 0:
            res["avg_price"] = round(notional / res["filled_qty"], 2)
            res["ok"] = res["error"] is None
        return res
