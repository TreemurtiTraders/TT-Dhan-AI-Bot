"""Option chain fetch (Dhan) + advanced analysis. Feeds the dashboard only; never places orders."""
import csv
import datetime as dt
import math
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def buildup(chg, doi):
    """Classic price-vs-OI reading for one side (CE or PE)."""
    if chg == 0 or doi == 0:
        return "NEUTRAL"
    if chg > 0:
        return "LONG_BUILDUP" if doi > 0 else "SHORT_COVERING"
    return "SHORT_BUILDUP" if doi > 0 else "LONG_UNWINDING"


# which readings lean bullish / bearish for the UNDERLYING
BULL = {("pe", "SHORT_BUILDUP"), ("pe", "LONG_UNWINDING"), ("ce", "LONG_BUILDUP"), ("ce", "SHORT_COVERING")}
BEAR = {("ce", "SHORT_BUILDUP"), ("ce", "LONG_UNWINDING"), ("pe", "LONG_BUILDUP"), ("pe", "SHORT_COVERING")}


def _side(x):
    g = x.get("greeks") or {}
    oi, poi = _f(x.get("oi")), _f(x.get("previous_oi"))
    ltp, pc = _f(x.get("last_price")), _f(x.get("previous_close_price"))
    return {"oi": oi, "doi": oi - poi, "vol": _f(x.get("volume")), "iv": _f(x.get("implied_volatility")),
            "ltp": ltp, "chg": (ltp - pc) if pc else 0.0, "delta": _f(g.get("delta")), "theta": _f(g.get("theta")),
            "gamma": _f(g.get("gamma")), "vega": _f(g.get("vega")),
            "bid": _f(x.get("top_bid_price")), "ask": _f(x.get("top_ask_price"))}


# COA (Change-in-OI Analysis) 3x3 scenario map: (support state, resistance state) -> (no., trade side, note)
COA = {
    ("STRONG", "STRONG"): (1, "BOTH", "Range: buy CE at EOS (support), buy PE at EOR (resistance)"),
    ("STRONG", "UP"): (2, "PE", "Buy PE only - at every EOR / EOD"),
    ("STRONG", "DOWN"): (3, "CE", "Buy CE only - at every EOS / EOD"),
    ("UP", "STRONG"): (4, "PE", "Buy PE only - at every EOR / EOD"),
    ("DOWN", "STRONG"): (5, "CE", "Buy CE only - at every EOS / EOD"),
    ("UP", "UP"): (6, "PE", "Buy PE only - at EOR"),
    ("DOWN", "DOWN"): (7, "CE", "Buy CE only - at EOS"),
    ("UP", "DOWN"): (8, "NONE", "No trade"),
    ("DOWN", "UP"): (9, "NONE", "No trade"),
}


REMARK = {"CE": "Buy CE", "PE": "Buy PE", "BOTH": "Buy CE @EOS / PE @EOR", "NONE": "No trade"}


def coa_scenario(sup_state, res_state):
    """sup_state / res_state: STRONG, UP (= WTT, weak towards top) or DOWN (= WTB, weak towards bottom)."""
    n, trade, note = COA[(sup_state, res_state)]
    return {"scenario": n, "trade": trade, "note": note}


def coa_levels(rows, spot, metric="oi", pct=75.0, step=50):
    """Chart-of-Accuracy levels from the whole chain.
    Support = highest PE value (OI or volume) on the OTM put side (strikes <= spot); resistance = highest CE value on the
    OTM call side (strikes >= spot). Weak if the second-highest value in that CE/PE column is >= pct % of the highest:
    higher strike -> WTT (UP), lower strike -> WTB (DOWN). EOS = support - PE LTP, EOR = resistance + CE LTP (writer breakeven)."""
    key = "oi" if metric == "oi" else "vol"

    def side(sd, eligible):
        elig = [r for r in rows if eligible(r["strike"]) and r[sd][key] > 0]
        if not elig:
            return None
        top = max(elig, key=lambda r: (r[sd][key], -abs(r["strike"] - spot)))
        o = {"strike": top["strike"], "value": top[sd][key], "ltp": top[sd]["ltp"], "state": "STRONG", "second": None}
        rest = [r for r in rows if r["strike"] != top["strike"] and r[sd][key] > 0]
        if rest:
            sec = max(rest, key=lambda r: r[sd][key])
            ratio = sec[sd][key] / o["value"] * 100
            o["second"] = {"strike": sec["strike"], "value": sec[sd][key], "pct": round(ratio, 1)}
            if ratio >= pct:
                o["state"] = "UP" if sec["strike"] > o["strike"] else "DOWN"
        return o

    sup, rsi = side("pe", lambda k: k <= spot), side("ce", lambda k: k >= spot)
    out = {"metric": metric, "pct": pct, "support": sup, "resistance": rsi, "scenario": None, "spot": spot}
    if sup:
        out["eos"] = round(sup["strike"] - sup["ltp"], 2)
    if rsi:
        out["eor"] = round(rsi["strike"] + rsi["ltp"], 2)
    if sup and rsi:
        out.update(coa_scenario(sup["state"], rsi["state"]))
        out["dist_eos"], out["dist_eor"] = round(spot - out["eos"], 1), round(out["eor"] - spot, 1)
        near = min(abs(out["dist_eos"]), abs(out["dist_eor"]))
        out["near"] = None if near > step else ("EOS" if abs(out["dist_eos"]) <= abs(out["dist_eor"]) else "EOR")
    return out


def _clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


def _L(v):
    return f"{v / 1e5:.1f}L"


def stance(res, hist, step=50, lookback_s=1800):
    """Market-stance summary: each signal scored 0-100 (above 55 bullish, below 45 bearish), averaged into one gauge."""
    t = res["totals"]
    sigs = []

    def add(key, label, score, note):
        sigs.append({"key": key, "label": label, "score": None if score is None else int(round(score)), "note": note})

    pcr = res["pcr"]
    add("pcr", "PCR", _clamp(50 + (pcr - 1) * 100) if pcr else None, f"{pcr:.2f}")
    dpe, dce = t["pe_doi"], t["ce_doi"]
    den = abs(dpe) + abs(dce)
    add("oiw", "OI writing", 50 + 50 * (dpe - dce) / den if den else None, f"PE {_L(dpe)} / CE {_L(dce)}")
    n = sum(1 if (k, res["buildup"][k]["reading"]) in BULL else -1 if (k, res["buildup"][k]["reading"]) in BEAR else 0 for k in ("ce", "pe"))
    add("bu", "Build-up", 50 + 25 * n, "near ATM")
    sup = (res.get("support") or [None])[0]
    rsi = (res.get("resistance") or [None])[0]
    co = (res.get("coa") or {}).get("oi") or {}
    if co.get("support") and co.get("resistance"):   # same walls as the Chart-of-Accuracy panel
        sup = {"strike": co["support"]["strike"], "oi": co["support"]["value"]}
        rsi = {"strike": co["resistance"]["strike"], "oi": co["resistance"]["value"]}
    if sup and rsi and (sup["oi"] + rsi["oi"]) > 0:
        add("wall", "Wall strength", 100 * sup["oi"] / (sup["oi"] + rsi["oi"]), f"{_L(sup['oi'])} / {_L(rsi['oi'])}")
    else:
        add("wall", "Wall strength", None, "-")
    mp, spot = res.get("max_pain"), res["spot"]
    add("mp", "Max pain pull", _clamp(50 + 50 * max(-1.0, min(1.0, (mp - spot) / (5 * step)))) if mp else None,
        f"{mp:.0f} ({mp - spot:+.0f})" if mp else "-")
    tr_s, mv_s, tr_n, mv_n = None, None, "collecting", "collecting"
    if len(hist) >= 2 and all(h.get("ts") for h in hist):
        cur = hist[-1]
        older = [h for h in hist if cur["ts"] - h["ts"] >= lookback_s]
        ref = older[-1] if older else hist[0]
        mins = (cur["ts"] - ref["ts"]) / 60
        if mins >= 5:
            a, b = cur["pe_doi"] - ref["pe_doi"], cur["ce_doi"] - ref["ce_doi"]
            tr_s = 50 + 50 * (a - b) / (abs(a) + abs(b)) if (abs(a) + abs(b)) else None
            tr_n = f"{mins:.0f}m window"
            if ref["spot"]:
                pct = (cur["spot"] / ref["spot"] - 1) * 100
                mv_s, mv_n = _clamp(50 + pct * 100), f"{pct:+.2f}% / {mins:.0f}m"
    add("trend", "OI trend", tr_s, tr_n)
    pv = res["pcr_vol"]
    add("vpc", "Volume P/C", _clamp(50 + (pv - 1) * 100) if pv else None, f"{pv:.2f}")
    add("move", "Index move", mv_s, mv_n)

    sc = [x["score"] for x in sigs if x["score"] is not None]
    bull = sum(sc) / len(sc) if sc else 50.0
    direction = "BULL" if bull > 55 else "BEAR" if bull < 45 else "NEUTRAL"
    dr = lambda v: "BULL" if v > 55 else "BEAR" if v < 45 else "NEUTRAL"  # noqa
    agree = against = None
    if direction != "NEUTRAL":
        agree = sum(1 for v in sc if dr(v) == direction)
        against = sum(1 for v in sc if dr(v) not in (direction, "NEUTRAL"))
    top = max(sup["oi"] if sup else 0, rsi["oi"] if rsi else 0) or 1

    def wall(w):
        return None if not w else {"strike": w["strike"], "oi": w["oi"], "strength": int(round(100 * w["oi"] / top))}
    return {"signals": sigs, "bull_pct": int(round(bull)), "bear_pct": int(round(100 - bull)), "direction": direction,
            "n": len(sc), "agree": agree, "against": against, "support": wall(sup), "resistance": wall(rsi),
            "max_pain": mp, "spot": spot, "totals": t}


def analyze(oc, spot, step=50, n_side=10, expiry=None, today=None, win_side=10, win_atm=False, coa_pct=75.0):
    rows = []
    for k, v in (oc or {}).items():
        try:
            strike = float(k)
        except ValueError:
            continue
        rows.append({"strike": strike, "ce": _side(v.get("ce") or {}), "pe": _side(v.get("pe") or {})})
    rows.sort(key=lambda r: r["strike"])
    if not rows or not spot:
        return None
    by = {r["strike"]: r for r in rows}
    idx = min(range(len(rows)), key=lambda i: abs(rows[i]["strike"] - spot))
    atm_row, atm = rows[idx], rows[idx]["strike"]

    ce_oi, pe_oi = sum(r["ce"]["oi"] for r in rows), sum(r["pe"]["oi"] for r in rows)
    ce_doi, pe_doi = sum(r["ce"]["doi"] for r in rows), sum(r["pe"]["doi"] for r in rows)
    ce_vol, pe_vol = sum(r["ce"]["vol"] for r in rows), sum(r["pe"]["vol"] for r in rows)
    pcr = pe_oi / ce_oi if ce_oi else 0.0
    pcr_vol = pe_vol / ce_vol if ce_vol else 0.0

    # max pain
    best, best_pain = None, None
    for cand in rows:
        K = cand["strike"]
        pain = sum(r["ce"]["oi"] * max(0.0, K - r["strike"]) + r["pe"]["oi"] * max(0.0, r["strike"] - K) for r in rows)
        if best_pain is None or pain < best_pain:
            best, best_pain = K, pain

    def top(side, cond, key, n=3, positive_only=False):
        c = [r for r in rows if cond(r["strike"])]
        c = [r for r in c if r[side][key] > 0] if positive_only else c
        c.sort(key=lambda r: r[side][key], reverse=True)
        return [{"strike": r["strike"], "oi": r[side]["oi"], "doi": r[side]["doi"]} for r in c[:n]]

    resistance = top("ce", lambda s: s >= atm, "oi")
    support = top("pe", lambda s: s <= atm, "oi")
    res_add = top("ce", lambda s: s >= atm, "doi", positive_only=True)
    sup_add = top("pe", lambda s: s <= atm, "doi", positive_only=True)

    # ATM metrics
    straddle = atm_row["ce"]["ltp"] + atm_row["pe"]["ltp"]
    ivs = [x for x in (atm_row["ce"]["iv"], atm_row["pe"]["iv"]) if x > 0]
    atm_iv = sum(ivs) / len(ivs) if ivs else 0.0
    otm_p, otm_c = by.get(atm - 2 * step), by.get(atm + 2 * step)
    skew = (otm_p["pe"]["iv"] - otm_c["ce"]["iv"]) if (otm_p and otm_c and otm_p["pe"]["iv"] and otm_c["ce"]["iv"]) else None
    today = today or dt.datetime.now(IST).date()
    dte = None
    if expiry:
        try:
            dte = (dt.date.fromisoformat(str(expiry)[:10]) - today).days
        except ValueError:
            pass
    exp_move_iv = spot * atm_iv / 100.0 * math.sqrt(max(dte if dte is not None else 1, 0.25) / 365.0) if atm_iv else None

    # near-ATM buildup (ATM +/- 3 strikes) per side
    near = rows[max(0, idx - 3): idx + 4]
    summ = {}
    for s in ("ce", "pe"):
        c, d = sum(r[s]["chg"] for r in near), sum(r[s]["doi"] for r in near)
        summ[s] = {"chg": round(c, 2), "doi": d, "reading": buildup(c, d)}

    # bias score
    score, reasons = 0, []
    if pcr >= 1.2:
        score += 1; reasons.append(f"PCR(OI) {pcr:.2f} >= 1.2 (put-heavy, supportive)")
    elif pcr and pcr <= 0.8:
        score -= 1; reasons.append(f"PCR(OI) {pcr:.2f} <= 0.8 (call-heavy, capped)")
    else:
        reasons.append(f"PCR(OI) {pcr:.2f} neutral zone (0.8-1.2)")
    for s in ("ce", "pe"):
        rd = summ[s]["reading"]
        if (s, rd) in BULL:
            score += 1; reasons.append(f"Near-ATM {s.upper()} {rd.replace('_', ' ').lower()} (bullish lean)")
        elif (s, rd) in BEAR:
            score -= 1; reasons.append(f"Near-ATM {s.upper()} {rd.replace('_', ' ').lower()} (bearish lean)")
    if pe_doi > ce_doi * 1.25 and pe_doi > 0:
        score += 1; reasons.append("Fresh OI additions skew to PUTs")
    elif ce_doi > pe_doi * 1.25 and ce_doi > 0:
        score -= 1; reasons.append("Fresh OI additions skew to CALLs")
    bias = "BULLISH" if score >= 2 else "BEARISH" if score <= -2 else "NEUTRAL"

    # fixed window for the 3-minute OI log: win_side strikes below + above ATM (ATM itself optional)
    wl = rows[max(0, idx - win_side): idx + win_side + 1]
    if not win_atm:
        wl = [r for r in wl if r["strike"] != atm]
    win = None
    if wl:
        win = {"n": len(wl), "lo": wl[0]["strike"], "hi": wl[-1]["strike"],
               "ce_oi": sum(r["ce"]["oi"] for r in wl), "pe_oi": sum(r["pe"]["oi"] for r in wl),
               "ce_coi": sum(r["ce"]["doi"] for r in wl), "pe_coi": sum(r["pe"]["doi"] for r in wl)}

    lo, hi = max(0, idx - n_side), idx + n_side + 1
    return {
        "expiry": expiry, "dte": dte, "spot": spot, "atm": atm, "step": step,
        "totals": {"ce_oi": ce_oi, "pe_oi": pe_oi, "ce_doi": ce_doi, "pe_doi": pe_doi, "ce_vol": ce_vol, "pe_vol": pe_vol},
        "pcr": round(pcr, 3), "pcr_vol": round(pcr_vol, 3), "max_pain": best,
        "resistance": resistance, "support": support, "res_added": res_add, "sup_added": sup_add,
        "atm_iv": round(atm_iv, 2), "straddle": round(straddle, 2), "iv_skew": None if skew is None else round(skew, 2),
        "range_straddle": [round(spot - straddle, 1), round(spot + straddle, 1)],
        "exp_move_iv": None if exp_move_iv is None else round(exp_move_iv, 1),
        "atm_greeks": {"ce": {k: atm_row["ce"][k] for k in ("delta", "theta", "gamma", "vega")},
                       "pe": {k: atm_row["pe"][k] for k in ("delta", "theta", "gamma", "vega")}},
        "win": win, "coa": {"oi": coa_levels(rows, spot, "oi", coa_pct, step), "vol": coa_levels(rows, spot, "vol", coa_pct, step)},
        "buildup": summ, "bias": bias, "score": score, "reasons": reasons, "rows": rows[lo:hi],
    }


class OptionChainService:
    def __init__(self, engine, cfg, log):
        o = cfg.get("option_chain", {})
        self.engine, self.log = engine, log
        self.enabled = o.get("enabled", True)
        self.refresh_s = max(5, int(o.get("refresh_seconds", 15)))
        self.n_side = int(o.get("strikes_each_side", 10))
        self.step = cfg["instrument"]["strike_step"]
        self.symbol = cfg["instrument"].get("symbol", "NIFTY")
        self.primary = cfg.get("_primary_symbol", self.symbol)
        self.pref_expiry = o.get("expiry", "nearest")
        self.expiry, self.expiries, self.exp_day = None, [], None
        self.result, self.error, self.updated = None, None, None
        self.history, self.force = [], threading.Event()
        self.log_min = max(1, int(o.get("oi_log_minutes", 3)))
        self.win_side = int(o.get("oi_log_strikes_each_side", 10))
        self.win_atm = bool(o.get("oi_log_include_atm", False))
        self.coa_pct = float(o.get("coa_ratio_pct", 75))
        self.coa_metric = "vol" if o.get("oi_log_coa_metric") == "vol" else "oi"
        self.oi_log = []
        self.oi_dir = Path(cfg["_base_dir"]) / "data"
        self.t_open = getattr(engine, "t_open", dt.time(9, 15))
        self.t_close = getattr(engine, "t_close", dt.time(15, 30))

    def _under_sid(self, expiry=None):
        ins = self.engine.cfg["instrument"]
        if ins.get("index_instrument_type") == "FUTCOM" and getattr(self.engine.res, "nearest_future", None):
            fut = self.engine.res.nearest_future(for_expiry=expiry)
            if fut:
                return fut["security_id"]
        return None

    def set_expiry(self, e):
        if e in self.expiries:
            self.expiry = e
            self.history = []
            self.force.set()

    def _expiries(self):
        today = dt.datetime.now(IST).date()
        if self.exp_day != today or not self.expiries:
            lst = []
            try:
                uid = self._under_sid()
                lst = self.engine.data.expiry_list(uid) if uid else self.engine.data.expiry_list()
            except Exception as e:  # noqa
                self.log.warning("expiry_list failed (%s) - using scrip master", e)
            if not lst:
                try:
                    lst = sorted({str(x) for x in self.engine.res.df["expiry"].unique() if x >= today})[:6]
                except Exception:  # noqa
                    lst = []
            self.expiries = [e for e in sorted(lst) if e >= today.isoformat()][:8]
            self.exp_day = today
            if self.pref_expiry not in ("nearest", None, "") and self.pref_expiry in self.expiries:
                self.expiry = self.pref_expiry
            elif self.expiry not in self.expiries:
                self.expiry = self.expiries[0] if self.expiries else None

    def refresh(self):
        self._expiries()
        if not self.expiry:
            raise RuntimeError("no expiry available")
        uid = self._under_sid(self.expiry)
        d = self.engine.data.option_chain(self.expiry, uid) if uid else self.engine.data.option_chain(self.expiry)
        spot = _f(d.get("last_price")) or (self.engine.spot or 0)
        res = analyze(d.get("oc"), spot, self.step, self.n_side, self.expiry,
                      win_side=self.win_side, win_atm=self.win_atm, coa_pct=self.coa_pct)
        if not res:
            raise RuntimeError("empty option chain")
        now = dt.datetime.now(IST)
        self.history.append({"t": now.strftime("%H:%M:%S"), "spot": spot, "pcr": res["pcr"], "iv": res["atm_iv"],
                             "straddle": res["straddle"], "ts": time.time(), "ce_doi": res["totals"]["ce_doi"], "pe_doi": res["totals"]["pe_doi"]})
        self.history = self.history[-300:]
        self.result, self.error, self.updated = res, None, now.strftime("%H:%M:%S")
        if now.weekday() < 5 and self.t_open <= now.time() <= self.t_close:
            self._record(res, spot, now)

    # ---------- 3-minute OI / change-in-OI log (ATM +/- N strikes) ----------
    OI_COLS = ["date", "time", "expiry", "ce_oi", "pe_oi", "ce_coi", "pe_coi", "diff_oi", "diff_coi", "coi_diff",
               "pcr", "pcr_coi", "spot", "strikes", "scenario", "remark"]

    def _csv_path(self, day):
        # the primary symbol keeps the original file name; every other symbol gets its own file
        return self.oi_dir / (f"oi_log_{day}.csv" if self.symbol == self.primary else f"oi_log_{self.symbol}_{day}.csv")

    def _record(self, res, spot, now):
        w = res.get("win")
        if not w:
            return
        m = (now.hour * 60 + now.minute) // self.log_min * self.log_min
        label, day = f"{m // 60:02d}:{m % 60:02d}", now.date().isoformat()
        if any(r["date"] == day and r["expiry"] == res["expiry"] and r["time"] == label for r in self.oi_log):
            return
        ce_oi, pe_oi, ce_c, pe_c = int(w["ce_oi"]), int(w["pe_oi"]), int(w["ce_coi"]), int(w["pe_coi"])
        row = {"date": day, "time": label, "expiry": res["expiry"], "ce_oi": ce_oi, "pe_oi": pe_oi,
               "ce_coi": ce_c, "pe_coi": pe_c, "diff_oi": ce_oi - pe_oi, "diff_coi": ce_c - pe_c, "coi_diff": None,
               "pcr": round(pe_oi / ce_oi, 2) if ce_oi else 0.0, "pcr_coi": round(pe_c / ce_c, 2) if ce_c else 0.0,
               "spot": round(spot, 2), "strikes": f"{w['lo']:.0f}-{w['hi']:.0f}"}
        co = (res.get("coa") or {}).get(self.coa_metric) or {}      # Chart-of-Accuracy scenario at this moment
        row["scenario"] = co.get("scenario")
        row["remark"] = REMARK.get(co.get("trade"), "") if co.get("scenario") else ""
        self._link(row)
        self.oi_log.append(row)
        try:
            path = self._csv_path(day)
            new = not path.exists()
            path.parent.mkdir(exist_ok=True)
            with open(path, "a", newline="", encoding="utf-8") as f:
                wr = csv.DictWriter(f, fieldnames=self.OI_COLS)
                if new:
                    wr.writeheader()
                wr.writerow(row)
        except Exception as e:  # noqa
            self.log.warning("OI log CSV write failed: %s", e)

    def _link(self, row):
        """CE-PE differences + COI Diff = previous record's Diff-COI minus this record's (sheet formula =G(next)-G(this))."""
        row["diff_oi"], row["diff_coi"] = row["ce_oi"] - row["pe_oi"], row["ce_coi"] - row["pe_coi"]
        prev = next((r for r in reversed(self.oi_log) if r["date"] == row["date"] and r["expiry"] == row["expiry"]), None)
        row["coi_diff"] = prev["diff_coi"] - row["diff_coi"] if prev else None

    def _load_log(self):
        path = self._csv_path(dt.datetime.now(IST).date().isoformat())
        if not path.exists():
            return
        last_expiry = None
        try:
            with open(path, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    for k in ("ce_oi", "pe_oi", "ce_coi", "pe_coi", "diff_oi", "diff_coi"):
                        r[k] = int(float(r[k]))
                    for k in ("pcr", "pcr_coi", "spot"):
                        r[k] = float(r[k])
                    v = r.get("scenario")
                    r["scenario"] = int(float(v)) if v not in (None, "", "None") else None
                    r["remark"] = r.get("remark") or ""
                    self._link(r)          # recomputed from the raw OI columns, so older files stay consistent
                    self.oi_log.append(r)
                    last_expiry = r["expiry"]
            if last_expiry:
                self.expiry = last_expiry
            self.log.info("Loaded %d OI-log rows from %s", len(self.oi_log), path.name)
        except Exception as e:  # noqa
            self.log.warning("OI log load failed: %s", e)

    def csv_text(self):
        day = dt.datetime.now(IST).date().isoformat()
        lines = [",".join(self.OI_COLS)] + [",".join("" if r.get(c) is None else str(r.get(c)) for c in self.OI_COLS) for r in self.oi_log if r["date"] == day]
        return "\n".join(lines) + "\n"

    def payload(self):
        day = dt.datetime.now(IST).date().isoformat()
        win = (self.result or {}).get("win")
        return {"symbol": self.symbol, "stance": stance(self.result, self.history, self.step) if self.result else None, "coa": (self.result or {}).get("coa"), "oi_log": [r for r in self.oi_log if r["date"] == day and r["expiry"] == self.expiry],
                "oi_win": win and {"n": win["n"], "lo": win["lo"], "hi": win["hi"], "minutes": self.log_min},
                "enabled": self.enabled, "expiry": self.expiry, "expiries": self.expiries, "updated": self.updated,
                "error": self.error, "data": self.result, "history": self.history}

    def _market_hours(self, n=None):
        n = n or dt.datetime.now(IST)
        if n.weekday() >= 5:
            return False
        o = (dt.datetime.combine(n.date(), self.t_open) - dt.timedelta(minutes=5)).time()
        c = (dt.datetime.combine(n.date(), self.t_close) + dt.timedelta(minutes=5)).time()
        return o <= n.time() <= c

    def _loop(self, delay=0):
        if delay:
            self.force.wait(timeout=delay)     # stagger symbols so they do not hit Dhan in the same second
            self.force.clear()
        while True:
            try:
                self.refresh()
            except Exception as e:  # noqa
                self.error = str(e)[:300]
                self.log.warning("Option chain refresh failed: %s", e)
            wait = self.refresh_s if self._market_hours() else 120
            self.force.wait(timeout=wait)
            self.force.clear()

    def start(self, delay=0):
        if self.enabled:
            self._load_log()
            threading.Thread(target=self._loop, args=(delay,), daemon=True, name=f"optionchain-{self.symbol}").start()
            self.log.info("Option chain service started (refresh %ss)", self.refresh_s)
