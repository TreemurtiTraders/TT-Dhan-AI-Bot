"""Offline sanity tests (no Dhan connection): python tests/test_offline.py"""
import datetime as dt
import logging
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from algo.config import load_config
from algo.engine import Engine, IST
from algo.indicators import classify, compute, ssl_hybrid, strategy_signals
from algo.breaker_v1 import day_extreme_breaker
from algo.notifier import Notifier
from algo.state import StateStore
from algo.manager import SymbolManager

log = logging.getLogger("t")
logging.basicConfig(level=logging.INFO)


def synth(n=300, drift=0.3, seed=1):
    rng = np.random.default_rng(seed)
    close = 24000 + np.cumsum(rng.normal(drift, 8, n))
    df = pd.DataFrame({"close": close})
    df["open"] = df["close"].shift(1).fillna(close[0])
    df["high"] = df[["open", "close"]].max(axis=1) + 3
    df["low"] = df[["open", "close"]].min(axis=1) - 3
    return df


def test_indicators():
    out = compute(synth(), load_config()["indicators"])
    assert set(out["st_dir"].unique()) <= {1, -1}
    assert out["macd"].notna().all()
    assert classify(1, 2, 1) == "BULL" and classify(-1, 1, 2) == "BEAR" and classify(1, 1, 2) == "NEUTRAL"
    print("indicators OK; last:", out.iloc[-1][["st_dir", "macd", "macd_signal"]].to_dict())


def test_macd_mt5():
    from algo.indicators import macd, macd_mt5
    df = synth(80, drift=0.2, seed=7)
    mt5 = macd_mt5(df, 12, 26, 9)
    sma_mode = macd(df, 12, 26, 9, signal_type="SMA")
    assert np.allclose(mt5["macd_mt5"], sma_mode["macd"])
    assert np.allclose(mt5["macd_mt5_signal"], sma_mode["macd_signal"])
    assert np.allclose(mt5["macd_mt5_hist"], sma_mode["macd_hist"])
    # From bar 8 onward (9-bar window), signal equals exact rolling SMA(9) of MACD
    expected_sma = mt5["macd_mt5"].rolling(9).mean().iloc[8:]
    assert np.allclose(mt5["macd_mt5_signal"].iloc[8:], expected_sma)
    cfg_sma = dict(load_config()["indicators"], macd_signal_type="SMA")
    out = compute(df, cfg_sma)
    assert np.allclose(out["macd_signal"], out["macd_mt5_signal"])
    sigs = strategy_signals(out, "macd_mt5")
    st_sigs = strategy_signals(out, "supertrend_macd_mt5")
    assert set(sigs) <= {"BULL", "BEAR", "NEUTRAL"} and set(st_sigs) <= {"BULL", "BEAR", "NEUTRAL"}
    print("macd_mt5 OK")


def test_rules_engine():
    from algo.rules_engine import (
        CandlePatterns, Direction, IndicatorSummary, MarketSnapshot, NewsContext,
        NewsEvent, RuleNewsAnalyst, RuleStrategyOfficer, RuleTechnicalAnalyst,
        RulesSettings, SetupQuality, SupplyDemandZone, SwingLevel, TickQuote,
        evaluate_technical,
    )
    settings = RulesSettings.from_dict(load_config()["rules_engine"])
    m15 = IndicatorSummary(
        ema_50=24050.0, ema_200=23950.0, rsi_14=54.0, atr_14=20.0, trend_bias="BULLISH",
        supply_demand_zones=[SupplyDemandZone("DEMAND", 24090.0, 24105.0)],
        patterns=CandlePatterns(bullish_engulfing=True),
        swing_lows=[SwingLevel(24085.0, 10)],
    )
    h1 = IndicatorSummary(ema_50=24020.0, ema_200=23900.0, rsi_14=56.0, atr_14=45.0, trend_bias="BULLISH")
    snap = MarketSnapshot(tick=TickQuote(bid=24100.0, ask=24100.0), m15_indicators=m15, h1_indicators=h1)

    a = evaluate_technical(snap, settings)
    assert a.direction == Direction.BUY and a.quality == SetupQuality.HIGH and a.score == 100, a

    news_ok, _ = RuleNewsAnalyst(settings).analyze(NewsContext())
    assert not news_ok.avoid_trading
    tech_rep, _ = RuleTechnicalAnalyst(settings).analyze(snap)
    assert tech_rep.setup_quality == SetupQuality.HIGH
    dec, _ = RuleStrategyOfficer(settings).decide(snap, news_ok, tech_rep, {}, [], "t1")
    assert dec.setup_found and dec.direction == Direction.BUY and dec.stop_loss < dec.entry < dec.take_profit, dec

    # News window blocks entry via enforce_strategy_rules
    news_blk, _ = RuleNewsAnalyst(settings).analyze(NewsContext(events=[NewsEvent("CPI", "USD", 10)]))
    assert news_blk.avoid_trading
    dec_blk, _ = RuleStrategyOfficer(settings).decide(snap, news_blk, tech_rep, {}, [], "t2")
    assert not dec_blk.setup_found and dec_blk.direction == Direction.NONE, dec_blk

    # Exhausted RSI prevents HIGH quality
    m15_ex = IndicatorSummary(
        ema_50=24050.0, ema_200=23950.0, rsi_14=82.0, atr_14=20.0, trend_bias="BULLISH",
        supply_demand_zones=[SupplyDemandZone("DEMAND", 24090.0, 24105.0)],
        patterns=CandlePatterns(bullish_engulfing=True),
    )
    a_ex = evaluate_technical(MarketSnapshot(TickQuote(24100.0, 24100.0), m15_ex, h1), settings)
    assert a_ex.quality != SetupQuality.HIGH, a_ex

    # Candle adapter + strategy_signals + Engine integration
    base = dt.datetime.now(IST).replace(hour=9, minute=15, second=0, microsecond=0)
    raw = synth(240, drift=0.8, seed=11)
    raw["time"] = pd.to_datetime([base - dt.timedelta(minutes=5 * (240 - 1 - i)) for i in range(240)])
    raw["volume"] = 0
    sigs = strategy_signals(raw, "rules_engine", rules_cfg=load_config()["rules_engine"])
    assert len(sigs) == 240 and set(sigs) <= {"BULL", "BEAR", "NEUTRAL"}

    cfg = load_config()
    cfg["strategy_mode"] = "rules_engine"
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg["paper"]["journal_csv"] = False
    cfg["telegram"]["enabled"] = False
    st = StateStore(tempfile.mktemp(suffix=".json"), "t", log)
    eng = Engine(cfg, {"main": FakeBroker(raw)}, FakeRes(), st, Notifier(cfg, log), log)
    boundary = raw["time"].iloc[-1].to_pydatetime() + dt.timedelta(minutes=cfg["timeframe_minutes"])
    assert eng.process_candle(boundary) == "ok"
    assert eng.sig in ("BULL", "BEAR", "NEUTRAL")

    # Separate Option BUY strategy (rules_engine_buy): BULL -> LONG CE, BEAR -> LONG PE
    cfg_buy = load_config()
    cfg_buy["strategy_mode"] = "rules_engine_buy"
    cfg_buy["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg_buy["paper"]["journal_csv"] = False
    cfg_buy["telegram"]["enabled"] = False
    fb_buy = FakeBroker(raw)
    st_buy = StateStore(tempfile.mktemp(suffix=".json"), "t", log)
    eng_buy = Engine(cfg_buy, {"main": fb_buy}, FakeRes(), st_buy, Notifier(cfg_buy, log), log)
    assert eng_buy.process_candle(boundary) == "ok"
    eng_buy.enter("main", "BULL", 24100.0)
    pos_ce = st_buy.acct("main")["position"]
    assert pos_ce and pos_ce["direction"] == "LONG" and pos_ce["option_type"] == "CE"
    assert pos_ce["sl_price"] < pos_ce["entry_price"] < pos_ce["target_price"]
    assert "-> BUY ATM CE" in pos_ce["remark"]
    eng_buy.exit_position("main", "TEST_EXIT")
    st_buy.acct("main")["blocked_signal"] = None
    eng_buy.enter("main", "BEAR", 24100.0)
    pos_pe = st_buy.acct("main")["position"]
    assert pos_pe and pos_pe["direction"] == "LONG" and pos_pe["option_type"] == "PE"
    assert pos_pe["sl_price"] < pos_pe["entry_price"] < pos_pe["target_price"]

    # Custom multi-TF configuration via Settings (dashboard save_selection) + backtest override
    import json
    from algo.settings import Settings
    from algo.backtest import backtest_candles
    tmp_dir = Path(tempfile.mkdtemp())
    cfg_tf = load_config()
    cfg_tf["_base_dir"] = str(tmp_dir)
    (tmp_dir / "config.json").write_text(json.dumps({"ui": {"indicator": "rules_engine", "symbols": ["NIFTY"]}}), encoding="utf-8")
    s_obj = Settings(eng_buy, cfg_tf, log)
    res_sel = s_obj.save_selection({"indicator": "rules_engine_buy", "rules_entry_tf": 5, "rules_trend_tf": 30, "symbols": ["NIFTY"]})
    assert res_sel["ok"] and res_sel["rules_engine"] == {"entry_tf": 5, "trend_tf": 30}, res_sel
    assert s_obj.status()["rules_engine"] == {"entry_tf": 5, "trend_tf": 30}
    assert eng_buy.cfg["rules_engine"]["entry_tf"] == 5 and eng_buy.cfg["rules_engine"]["trend_tf"] == 30
    saved_json = json.loads((tmp_dir / "config.json").read_text(encoding="utf-8"))
    assert saved_json["rules_engine"] == {"entry_tf": 5, "trend_tf": 30}

    cfg_bt = load_config()
    cfg_bt["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg_bt["_lot_size"] = 75
    cfg_bt["paper"]["journal_csv"] = False
    bt_res = backtest_candles(raw, cfg_bt, {"strategy": "rules_engine_buy", "rules_entry_tf": 5, "rules_trend_tf": 30, "lots": 1, "sl_pct": 30, "tgt_pct": 50})
    assert bt_res["ok"] and bt_res["strategy"] == "rules_engine_buy", bt_res

    # 3M + 15M preset strategies (rules_3m_15m SELL & rules_3m_15m_buy BUY) on 1m candles
    from algo.backtest import run_backtest
    from algo.rules_engine import rules_cfg_for_mode
    assert rules_cfg_for_mode("rules_3m_15m", {"entry_tf": 15, "trend_tf": 60})["entry_tf"] == 3
    assert rules_cfg_for_mode("rules_3m_15m_buy", {"entry_tf": 15, "trend_tf": 60})["trend_tf"] == 15

    raw_1m = synth(360, drift=0.25, seed=19)
    base_1m = dt.datetime.now(IST).replace(hour=9, minute=15, second=0, microsecond=0)
    raw_1m["time"] = pd.to_datetime([base_1m + dt.timedelta(minutes=i) for i in range(360)])
    raw_1m["volume"] = 0

    class OneMinBroker(FakeBroker):
        def __init__(self, df_1m):
            super().__init__(df_1m)
            self.calls = []

        def get_candles(self, days=5, interval=None):
            self.calls.append((days, interval))
            return self.df

    cfg_3m = load_config()
    cfg_3m["strategy_mode"] = "rules_3m_15m_buy"
    cfg_3m["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg_3m["paper"]["journal_csv"] = False
    cfg_3m["telegram"]["enabled"] = False
    fb_1m = OneMinBroker(raw_1m)
    eng_3m = Engine(cfg_3m, {"main": fb_1m}, FakeRes(), StateStore(tempfile.mktemp(suffix=".json"), "t", log), Notifier(cfg_3m, log), log)
    b3 = eng_3m.latest_boundary(base_1m + dt.timedelta(minutes=18))
    assert b3 == base_1m + dt.timedelta(minutes=18), b3
    assert eng_3m.process_candle(b3) == "ok"
    assert fb_1m.calls[-1][1] == 1
    eng_3m.enter("main", "BULL", 24100.0)
    assert eng_3m.state.acct("main")["position"]["direction"] == "LONG"
    assert eng_3m.state.acct("main")["position"]["option_type"] == "CE"

    bt_3m = run_backtest(eng_3m, {"strategy": "rules_3m_15m_buy", "days": 5, "tf": 5, "lots": 1})
    assert bt_3m["ok"] and bt_3m["strategy"] == "rules_3m_15m_buy" and fb_1m.calls[-1][1] == 1
    bt_3m_sell = run_backtest(eng_3m, {"strategy": "rules_3m_15m", "days": 5, "tf": 5, "lots": 1})
    assert bt_3m_sell["ok"] and bt_3m_sell["strategy"] == "rules_3m_15m"

    # Dedicated Option Selling Pro strategy (rules_opt_sell): key-level rejection + OTM + vol veto
    from algo.rules_engine import evaluate_option_sell
    opt_sell_cfg = RulesSettings.from_dict(load_config()["rules_opt_sell"])
    m15_sell = IndicatorSummary(
        ema_50=24050.0, ema_200=23950.0, rsi_14=52.0, atr_14=20.0, trend_bias="BULLISH",
        supply_demand_zones=[SupplyDemandZone("DEMAND", 24090.0, 24105.0)],
        patterns=CandlePatterns(hammer_pin_bar=True),
        swing_lows=[SwingLevel(24085.0, 10)],
        atr_ratio=1.05,
    )
    a_sell = evaluate_option_sell(MarketSnapshot(TickQuote(24100.0, 24100.0), m15_sell, h1), opt_sell_cfg)
    assert a_sell.direction == Direction.BUY and a_sell.quality == SetupQuality.HIGH and a_sell.score == 100, a_sell

    m15_sqz = IndicatorSummary(
        ema_50=24050.0, ema_200=23950.0, rsi_14=52.0, atr_14=20.0, trend_bias="BULLISH",
        supply_demand_zones=[SupplyDemandZone("DEMAND", 24090.0, 24105.0)],
        patterns=CandlePatterns(hammer_pin_bar=True),
        atr_ratio=0.45,
    )
    a_sqz = evaluate_option_sell(MarketSnapshot(TickQuote(24100.0, 24100.0), m15_sqz, h1), opt_sell_cfg)
    assert a_sqz.quality != SetupQuality.HIGH and any("squeeze" in r.lower() for r in a_sqz.reasons), a_sqz

    m15_spk = IndicatorSummary(
        ema_50=24050.0, ema_200=23950.0, rsi_14=52.0, atr_14=20.0, trend_bias="BULLISH",
        supply_demand_zones=[SupplyDemandZone("DEMAND", 24090.0, 24105.0)],
        patterns=CandlePatterns(hammer_pin_bar=True),
        atr_ratio=2.6,
    )
    a_spk = evaluate_option_sell(MarketSnapshot(TickQuote(24100.0, 24100.0), m15_spk, h1), opt_sell_cfg)
    assert a_spk.quality != SetupQuality.HIGH and any("spike" in r.lower() for r in a_spk.reasons), a_spk

    cfg_os = load_config()
    cfg_os["strategy_mode"] = "rules_opt_sell"
    cfg_os["hedge"] = {"enabled": True, "offset_points": 300}
    cfg_os["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg_os["paper"]["journal_csv"] = False
    cfg_os["telegram"]["enabled"] = False
    st_os = StateStore(tempfile.mktemp(suffix=".json"), "t", log)
    eng_os = Engine(cfg_os, {"main": FakeBroker(raw)}, FakeRes(), st_os, Notifier(cfg_os, log), log)
    eng_os.enter("main", "BULL", 24100.0)
    pos_os = st_os.acct("main")["position"]
    assert pos_os and pos_os["direction"] == "SHORT" and pos_os["option_type"] == "PE"
    assert pos_os["strike"] == 24050 and pos_os["hedge"]["strike"] == 23750
    assert "-> SELL OTM PE 24050" in pos_os["remark"]
    eng_os.exit_position("main", "TEST_EXIT")
    st_os.acct("main")["blocked_signal"] = None
    eng_os.enter("main", "BEAR", 24100.0)
    pos_ce_os = st_os.acct("main")["position"]
    assert pos_ce_os and pos_ce_os["direction"] == "SHORT" and pos_ce_os["option_type"] == "CE"
    assert pos_ce_os["strike"] == 24150 and pos_ce_os["hedge"]["strike"] == 24450
    print("rules_engine OK")


def test_ssl_hybrid():
    close = np.concatenate((np.linspace(100, 145, 40), np.linspace(145, 95, 30),
                            np.linspace(95, 145, 30)))
    raw = pd.DataFrame({"close": close})
    raw["open"] = raw["close"].shift(1).fillna(raw["close"].iloc[0])
    raw["high"] = raw[["open", "close"]].max(axis=1) + 0.5
    raw["low"] = raw[["open", "close"]].min(axis=1) - 0.5
    cfg = {
        "baseline_type": "HMA", "baseline_length": 8,
        "ssl2_type": "JMA", "ssl2_length": 3, "atr_crit": 1.5,
        "exit_type": "HMA", "exit_length": 4,
        "atr_length": 3, "atr_smoothing": "WMA",
    }
    out = ssl_hybrid(raw, cfg)
    signals = strategy_signals(out, "ssl_hybrid")
    assert "BULL" in signals and "BEAR" in signals
    assert out["ssl_exit_long"].any() and out["ssl_exit_short"].any()
    assert out["ssl_buy_signal"].sum() <= out["ssl_buy_cont"].sum()
    assert out["ssl_sell_signal"].sum() <= out["ssl_sell_cont"].sum()

    from algo.backtest import backtest_candles
    cfg = load_config()
    cfg["ssl_hybrid"].update({
        "baseline_length": 8, "ssl2_length": 3, "atr_crit": 1.5, "exit_length": 4, "atr_length": 3,
    })
    raw["time"] = [dt.datetime.now(IST).replace(hour=9, minute=15, second=0, microsecond=0)
                   + dt.timedelta(minutes=5 * i) for i in range(len(raw))]
    result = backtest_candles(raw.iloc[:70].copy(), cfg, {
        "strategy": "ssl_hybrid", "lots": 1, "sl_pct": 0, "tgt_pct": 0,
    })
    assert result["ok"] and any(tr["reason"] == "SSL_EXIT" for tr in result["trades"]), result

    cfg["strategy_mode"] = "ssl_hybrid"
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg["paper"]["journal_csv"] = False
    boundary_index = int(np.flatnonzero(out["ssl_exit_long"].to_numpy())[0])
    fb = FakeBroker(raw[["time", "open", "high", "low", "close"]].assign(volume=0))
    state = StateStore(tempfile.mktemp(suffix=".json"), "ssl", log)
    state.acct("main")["position"] = {
        "symbol": "TEST-PE", "security_id": "1", "qty": 75, "lot_size": 75,
        "entry_price": 100.0, "entry_charges": 0.0, "option_type": "PE",
        "entry_time": StateStore.stamp(), "strike": 100, "hedge": None,
    }
    engine = Engine(cfg, {"main": fb}, FakeRes(), state, Notifier(cfg, log), log)
    boundary = raw["time"].iloc[boundary_index] + dt.timedelta(minutes=cfg["timeframe_minutes"])
    assert engine.process_candle(boundary) == "ok"
    assert state.acct("main")["position"] is None
    assert state.acct("main")["trades"][-1]["reason"] == "SSL_EXIT"
    state.path.unlink(missing_ok=True)
    print("SSL Hybrid entries and exits OK")


class FakeBroker:
    paper = True
    name = "main"

    def __init__(self, df):
        self.df, self.ltp = df, 100.0
        self.orders = []

    def get_candles(self):
        return self.df

    def get_ltp(self, seg, sid):
        return self.ltp

    def place_market(self, sid, side, qty, ref_ltp=None):
        px = ref_ltp or self.ltp
        self.orders.append((sid, side, qty, px))
        return {"ok": True, "filled_qty": qty, "avg_price": px, "order_ids": ["X"], "error": None}


class FakeRes:
    def find(self, strike, opt, today=None):
        return {"security_id": f"{opt}{strike}", "symbol": f"NIFTY-TEST-{strike}-{opt}", "lot_size": 75,
                "expiry": "2026-12-08", "strike": strike, "option_type": opt}


def test_day_extreme_breaker():
    def raw_events(n):
        raw = {k: np.full(n, np.nan) for k in (
            "long", "short", "state", "sl", "entry", "long_ob_top", "long_ob_btm",
            "short_ob_top", "short_ob_btm", "bull_ob_btm", "bear_ob_top",
        )}
        raw["raw_long"], raw["raw_short"] = np.zeros(n), np.zeros(n)
        return raw

    times = pd.date_range("2026-12-11 09:15", periods=3, freq="5min")
    long_bars = pd.DataFrame({
        "time": times, "open": [100, 91, 95], "high": [101, 96, 97],
        "low": [90, 90, 94], "close": [91, 95, 96],
    })
    raw = raw_events(len(long_bars))
    raw["raw_long"][2], raw["long_ob_top"][2], raw["long_ob_btm"][2] = 1.0, 95.0, 92.0
    with patch("algo.breaker_v1._run_breaker_v1", return_value=(raw, [], [])):
        result = day_extreme_breaker(long_bars, length=5)
    assert result["long"].tolist() == [0.0, 0.0, 1.0]
    assert np.isclose(result["long_sl"].iloc[2], 91.95)

    short_bars = pd.DataFrame({
        "time": times, "open": [108, 108, 105], "high": [110, 110, 106],
        "low": [99, 104, 99], "close": [109, 105, 100],
    })
    raw = raw_events(len(short_bars))
    raw["raw_short"][2], raw["short_ob_top"][2], raw["short_ob_btm"][2] = 1.0, 108.0, 103.0
    with patch("algo.breaker_v1._run_breaker_v1", return_value=(raw, [], [])):
        result = day_extreme_breaker(short_bars, length=5)
    assert result["short"].tolist() == [0.0, 0.0, 1.0]
    assert np.isclose(result["short_sl"].iloc[2], 108.05)

    no_reversal = long_bars.copy()
    no_reversal.loc[1, ["open", "close"]] = [92.0, 91.0]
    no_reversal.loc[2, ["open", "close"]] = [96.0, 94.0]
    raw = raw_events(len(no_reversal))
    raw["raw_long"][2], raw["long_ob_top"][2], raw["long_ob_btm"][2] = 1.0, 95.0, 92.0
    with patch("algo.breaker_v1._run_breaker_v1", return_value=(raw, [], [])):
        result = day_extreme_breaker(no_reversal, length=5)
    assert not result["long"].any()

    sample = synth(100)
    sample["time"] = pd.date_range("2026-12-11 09:15", periods=len(sample), freq="5min")
    actual = day_extreme_breaker(sample)
    assert {"long", "short", "long_sl", "short_sl", "bull_ob_btm", "bear_ob_top"} <= set(actual.columns)
    assert set(actual["long"].unique()) <= {0.0, 1.0} and set(actual["short"].unique()) <= {0.0, 1.0}
    print("day-extreme breaker signals and structural stops OK")


def test_breaker_tp1_and_runner():
    class SegmentBroker(FakeBroker):
        def __init__(self):
            super().__init__(None)
            self.option_ltp = 120.0
            self.spot_ltp = 100.0

        def get_ltp(self, seg, sid):
            return self.spot_ltp if seg == "IDX_I" else self.option_ltp

    for signal, option, tp, stop in (("BULL", "CE", 115.0, 90.0), ("BEAR", "PE", 85.0, 110.0)):
        cfg = load_config()
        cfg["strategy_mode"] = "day_low_breaker"
        cfg["paper"]["journal_csv"] = False
        cfg["telegram"]["enabled"] = False
        cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
        cfg["instrument"]["index_security_id"] = "13"
        cfg["instrument"]["index_exchange_segment"] = "IDX_I"
        broker = SegmentBroker()
        state = StateStore(tempfile.mktemp(suffix=".json"), "breaker", log)
        state.acct("main")["position"] = {
            "strategy": "day_low_breaker", "risk_basis": "SPOT", "signal": signal, "option_type": option,
            "direction": "LONG", "symbol": f"TEST-{option}", "security_id": "1",
            "qty": 150, "lot_size": 75, "lots": 2, "entry_price": 100.0, "entry_charges": 12.0,
            "entry_time": StateStore.stamp(), "sl_price": stop, "target_price": tp,
            "spot_entry": 100.0, "spot_sl_price": stop, "spot_tp1_price": tp, "spot_risk": 10.0,
            "tp1_qty_target": 75, "tp1_closed_qty": 0, "tp1_done": False,
            "runner_ob_level": None, "hedge": None,
        }
        engine = Engine(cfg, {"main": broker}, FakeRes(), state, Notifier(cfg, log), log)
        broker.spot_ltp = tp
        engine.monitor()
        p = state.acct("main")["position"]
        assert p["qty"] == 75 and p["tp1_done"] and p["spot_sl_price"] == 100.0
        assert p["entry_charges"] == 6.0 and state.acct("main")["trades"][-1]["reason"] == "TP1"
        assert broker.orders[-1][1:3] == ("SELL", 75)

        engine.spot = 110.0 if signal == "BULL" else 90.0
        row = pd.Series({"bull_ob_btm": 105.0 if signal == "BULL" else np.nan,
                         "bear_ob_top": 95.0 if signal == "BEAR" else np.nan})
        engine._trail_breaker_stop(p, row)
        expected_stop = 104.95 if signal == "BULL" else 95.05
        assert np.isclose(p["spot_sl_price"], expected_stop)

        broker.spot_ltp = expected_stop - 0.05 if signal == "BULL" else expected_stop + 0.05
        engine.monitor()
        a = state.acct("main")
        assert a["position"] is None
        assert [t["reason"] for t in a["trades"]] == ["TP1", "STOP_LOSS"]
        state.path.unlink(missing_ok=True)

    cfg = load_config()
    cfg["strategy_mode"] = "day_low_breaker"
    cfg["paper"]["journal_csv"] = False
    cfg["telegram"]["enabled"] = False
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    broker = SegmentBroker()
    state = StateStore(tempfile.mktemp(suffix=".json"), "breaker", log)
    state.acct("main")["position"] = {
        "strategy": "day_low_breaker", "risk_basis": "SPOT", "signal": "BULL", "option_type": "CE",
        "direction": "LONG", "symbol": "TEST-CE", "security_id": "1",
        "qty": 75, "lot_size": 75, "lots": 1, "entry_price": 100.0, "entry_charges": 0.0,
        "entry_time": StateStore.stamp(), "sl_price": 90.0, "target_price": 115.0,
        "spot_entry": 100.0, "spot_sl_price": 90.0, "spot_tp1_price": 115.0,
        "tp1_qty_target": 75, "tp1_closed_qty": 0, "tp1_done": False, "hedge": None,
    }
    engine = Engine(cfg, {"main": broker}, FakeRes(), state, Notifier(cfg, log), log)
    broker.spot_ltp = 115.0
    engine.monitor()
    assert state.acct("main")["position"] is None
    assert state.acct("main")["trades"][-1]["reason"] == "TP1"
    state.path.unlink(missing_ok=True)
    print("breaker TP1 partial close, cost stop, and long/short option mapping OK")


def test_breaker_entry_mapping():
    for signal, option, stop, target in (
        ("BULL", "CE", 95.0, 107.5),
        ("BEAR", "PE", 105.0, 92.5),
    ):
        cfg = load_config()
        cfg["strategy_mode"] = "day_low_breaker"
        cfg["paper"]["journal_csv"] = False
        cfg["telegram"]["enabled"] = False
        cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
        broker = FakeBroker(None)
        state = StateStore(tempfile.mktemp(suffix=".json"), "breaker", log)
        engine = Engine(cfg, {"main": broker}, FakeRes(), state, Notifier(cfg, log), log)
        setup = pd.Series({"long_sl": 95.0, "short_sl": 105.0, "bull_ob_btm": 99.0, "bear_ob_top": 101.0})
        engine.enter("main", signal, 100.0, setup)
        p = state.acct("main")["position"]
        assert p["option_type"] == option and p["direction"] == "LONG"
        assert p["spot_sl_price"] == stop and p["spot_tp1_price"] == target
        assert broker.orders[0][1:3] == ("BUY", 75)
        state.path.unlink(missing_ok=True)
    print("breaker ATM CE/PE entries and spot-based 1.5R TP1 OK")


def test_breaker_process_entry():
    cfg = load_config()
    cfg["strategy_mode"] = "day_low_breaker"
    cfg["paper"]["journal_csv"] = False
    cfg["telegram"]["enabled"] = False
    cfg["ui"]["oi_filter"] = False
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg["timing"]["no_new_entry_after"] = "23:59"
    boundary = dt.datetime.now(IST).replace(second=0, microsecond=0)
    boundary = boundary.replace(minute=(boundary.minute // 5) * 5)
    candles = pd.DataFrame([{
        "time": boundary - dt.timedelta(minutes=5), "open": 95.0, "high": 101.0,
        "low": 94.0, "close": 100.0, "volume": 0,
    }])
    broker = FakeBroker(candles)
    state = StateStore(tempfile.mktemp(suffix=".json"), "breaker", log)
    engine = Engine(cfg, {"main": broker}, FakeRes(), state, Notifier(cfg, log), log)
    setup = pd.DataFrame([{
        "long": 1.0, "short": 0.0, "long_sl": 90.0, "short_sl": np.nan,
        "bull_ob_btm": np.nan, "bear_ob_top": np.nan,
    }])
    with patch("algo.breaker_v1.day_extreme_breaker", return_value=setup):
        assert engine.process_candle(boundary) == "ok"
    p = state.acct("main")["position"]
    assert p["strategy"] == "day_low_breaker" and p["option_type"] == "CE"
    assert p["spot_sl_price"] == 90.0 and p["spot_tp1_price"] == 115.0
    state.path.unlink(missing_ok=True)
    print("breaker strategy selection reaches live entry path OK")


def test_engine_flow(seed=1, broker_cls=None, base_dir=None):
    cfg = load_config()
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 2}]
    cfg["_lot_size"] = 75
    cfg["timing"]["no_new_entry_after"] = "23:59"   # keep the test independent of the wall-clock time
    if base_dir:
        cfg["_base_dir"] = base_dir                  # paper journal goes to a temp dir
    else:
        cfg["paper"]["journal_csv"] = False          # never touch the real logs/ during tests
    base = dt.datetime.now(IST).replace(hour=9, minute=15, second=0, microsecond=0)
    raw = synth(300, 0.4, seed)
    # place last 300 candles ending at today's 12:00 close, 5-min spaced
    end = base.replace(hour=12, minute=0)
    raw["time"] = [end - dt.timedelta(minutes=5 * (len(raw) - 1 - i)) - dt.timedelta(minutes=5) for i in range(len(raw))]
    raw["time"] = pd.to_datetime(raw["time"])
    raw["volume"] = 0
    fb = (broker_cls or FakeBroker)(raw[["time", "open", "high", "low", "close", "volume"]])
    st = StateStore(tempfile.mktemp(suffix=".json"), "t", log)
    eng = Engine(cfg, {"main": fb}, FakeRes(), st, Notifier(cfg, log), log)
    boundary = end
    res = eng.process_candle(boundary)
    a = st.acct("main")
    print("status:", res, "| position:", a["position"] and (a["position"]["symbol"], a["position"]["qty"]))
    assert res == "ok"
    return a, fb, eng, st


def check_position(a, fb, eng, st):
    p = a["position"]
    assert p["qty"] == 150 and p["direction"] == "SHORT", p
    fb.ltp = p["sl_price"] + 1          # force stop-loss
    eng.monitor()
    assert a["position"] is None and a["trades"][-1]["reason"] == "STOP_LOSS" and a["blocked_signal"]
    assert Path(st.path).exists()
    print("entry + SL exit + positions.json OK | pnl", a["trades"][-1]["pnl"])


def test_dashboard():
    import json
    import urllib.request
    from algo.dashboard import Dashboard
    for seed in range(1, 60):
        a, fb, eng, st = test_engine_flow(seed)
        if a["position"]:
            break
    fb.ltp = 90.0
    eng.monitor()
    cfg = eng.cfg
    cfg["dashboard"] = {"enabled": True, "host": "127.0.0.1", "port": 8099, "password": "", "allow_controls": True}
    Dashboard(eng, cfg, log).start()
    snap = json.loads(urllib.request.urlopen("http://127.0.0.1:8099/api/status").read())
    assert snap["accounts"][0]["position"]["unrealized"] == 1500.0, snap["accounts"][0]["position"]
    html = urllib.request.urlopen("http://127.0.0.1:8099/").read().decode()
    assert len(snap["candles"]) == 80 and "<canvas" in html
    assert "zoomChart" in html and "toggleChartFS" in html and 'style="height:300px"' in html
    req = urllib.request.Request("http://127.0.0.1:8099/api/pause", data=b'{"paused": true}', method="POST")
    assert json.loads(urllib.request.urlopen(req).read())["paused"] and eng.pause_entries
    req = urllib.request.Request("http://127.0.0.1:8099/api/squareoff", data=b"{}", method="POST")
    urllib.request.urlopen(req)
    assert eng.req_squareoff
    print("dashboard OK")


if __name__ == "__main_old__":
    test_indicators()
    for seed in range(1, 60):
        a, fb, eng, st = test_engine_flow(seed)
        if a["position"]:
            check_position(a, fb, eng, st)
            break
    else:
        raise SystemExit("no entry produced in 60 seeds - check logic")
    test_dashboard()
    print("ALL OK")


class ChargingFake(FakeBroker):
    """FakeBroker that bills a flat Rs 40 per order, like the paper broker would."""
    def place_market(self, sid, side, qty, ref_ltp=None):
        r = super().place_market(sid, side, qty, ref_ltp)
        r["charges"] = 40.0
        return r


def test_paper_sim():
    from algo import paper as ps
    from algo.broker import DhanBroker
    cfg = load_config()
    pc = cfg["paper"]
    assert ps.slipped(100, "BUY", 0.25) == 100.25 and ps.slipped(100, "SELL", 0.25) == 99.75
    assert ps.slipped(100, "SELL", 0) == 100
    sell, buy = ps.charges("SELL", 100, 75, 1, pc), ps.charges("BUY", 100, 75, 1, pc)
    assert 37 < sell < 39 and buy < sell, (sell, buy)          # STT only on sell, stamp only on buy
    assert ps.charges("SELL", 100, 75, 1, dict(pc, apply_charges=False)) == 0.0
    # paper fill through the real DhanBroker code path (no network)
    cfg["_lot_size"] = 75
    b = DhanBroker.__new__(DhanBroker)
    b.cfg, b.paper, b.log, b.name = cfg, True, log, "main"
    b.get_ltp = lambda seg, sid: 100.0
    r = b.place_market("1", "SELL", 150)
    assert r["ok"] and r["avg_price"] == 99.75 and r["charges"] == ps.charges("SELL", 99.75, 150, 1, pc), r
    r = b.place_market("1", "BUY", 3600)                         # 2 freeze-qty slices -> 2 orders of brokerage
    assert r["filled_qty"] == 3600 and r["avg_price"] == 100.25
    assert abs(r["charges"] - 2 * ps.charges("BUY", 100.25, 1800, 1, pc)) < 0.02, r
    print("paper sim (slippage + charges + slicing) OK | SELL 75 lots-qty charges", sell, "BUY", buy)


def test_paper_pnl_and_journal():
    import csv
    tmp = tempfile.mkdtemp()
    for seed in range(1, 60):
        a, fb, eng, st = test_engine_flow(seed, ChargingFake, tmp)
        if a["position"]:
            break
    else:
        raise SystemExit("no entry produced in 60 seeds - check logic")
    p = a["position"]
    assert p["entry_charges"] == 40.0, p
    fb.ltp = p["sl_price"] + 1
    eng.monitor()
    t = a["trades"][-1]
    assert t["charges"] == 80.0 and t["pnl"] == round(t["gross_pnl"] - 80.0, 2) and a["realized_pnl"] == t["pnl"], t
    rows = list(csv.DictReader(open(Path(tmp) / "logs" / "paper_trades.csv", encoding="utf-8")))
    assert len(rows) == 1 and float(rows[0]["net_pnl"]) == t["pnl"] and rows[0]["reason"] == "STOP_LOSS", rows
    print("paper net P&L + CSV journal OK | gross", t["gross_pnl"], "charges", t["charges"], "net", t["pnl"])


def fake_chain(spot=24364.78, step=50, seed=3):
    rng = np.random.default_rng(seed)
    oc = {}
    for i in range(-30, 31):
        k = round(spot / step) * step + i * step
        m = (k - spot) / spot
        def leg(otm_sign):
            intr = max(0.0, otm_sign * (spot - k))
            ltp = max(0.5, intr + 120 * np.exp(-abs(m) * 60) + rng.uniform(0, 5))
            oi = float(rng.integers(2, 60) * 75 * 1000 * np.exp(-abs(m) * 25) + 1000)
            return {"greeks": {"delta": float(np.clip(0.5 + otm_sign * -m * 8, 0.02, 0.98)) * otm_sign * (1 if otm_sign > 0 else -1),
                               "theta": -rng.uniform(1, 12), "gamma": rng.uniform(0.0001, 0.003), "vega": rng.uniform(1, 9)},
                    "implied_volatility": 12 + abs(m) * 90 + rng.uniform(0, 1.5), "last_price": float(ltp), "oi": oi,
                    "previous_oi": oi * rng.uniform(0.8, 1.15), "previous_close_price": float(ltp * rng.uniform(0.8, 1.2)),
                    "volume": int(oi * rng.uniform(0.2, 1.5)), "top_bid_price": float(ltp - .1), "top_ask_price": float(ltp + .1)}
        oc[f"{k:.6f}"] = {"ce": leg(1), "pe": leg(-1)}
    return {"last_price": spot, "oc": oc}


def test_chain_analysis():
    from algo.optionchain import analyze, buildup
    assert buildup(1, 1) == "LONG_BUILDUP" and buildup(-1, 1) == "SHORT_BUILDUP"
    assert buildup(1, -1) == "SHORT_COVERING" and buildup(-1, -1) == "LONG_UNWINDING"
    d = fake_chain()
    r = analyze(d["oc"], d["last_price"], 50, 10, "2026-12-08", dt.date(2026, 12, 4))
    assert r["atm"] == 24350 and len(r["rows"]) == 21 and r["bias"] in ("BULLISH", "BEARISH", "NEUTRAL")
    assert r["max_pain"] and r["support"] and r["resistance"] and r["pcr"] > 0 and r["dte"] == 4
    # max pain sanity: one-strike toy chain
    toy = {"100": {"ce": {"oi": 10}, "pe": {"oi": 10}}, "110": {"ce": {"oi": 50}, "pe": {"oi": 5}}, "120": {"ce": {"oi": 5}, "pe": {"oi": 50}}}
    assert analyze(toy, 110, 10, 5)["max_pain"] == 110
    print("chain analysis OK:", r["bias"], r["score"], "PCR", r["pcr"], "maxpain", r["max_pain"])


def test_oi_log():
    from algo.optionchain import analyze, OptionChainService
    d = fake_chain()
    r = analyze(d["oc"], d["last_price"], 50, 10, "2026-12-08", dt.date(2026, 12, 4))
    w = r["win"]
    ks = sorted(float(k) for k in d["oc"])
    atm = r["atm"]
    exp = [k for k in ks if 0 < abs(k - atm) <= 10 * 50]
    assert w["n"] == len(exp) == 20, (w["n"], len(exp))
    assert w["ce_oi"] == sum(float(d["oc"][f"{k:.6f}"]["ce"]["oi"]) for k in exp)
    assert analyze(d["oc"], d["last_price"], 50, 10, win_atm=True)["win"]["n"] == 21
    tmp = Path(tempfile.mkdtemp())
    cfg = {"option_chain": {}, "instrument": {"strike_step": 50}, "_base_dir": str(tmp)}
    svc = OptionChainService(None, cfg, log)
    t0 = dt.datetime.now(__import__("zoneinfo").ZoneInfo("Asia/Kolkata")).replace(hour=10, minute=1, second=5, microsecond=0)
    svc.expiry = "2026-12-08"
    svc._record(r, 24350.0, t0)
    svc._record(r, 24351.0, t0 + dt.timedelta(seconds=40))   # same 3-min bucket -> ignored
    svc._record(r, 24352.0, t0 + dt.timedelta(minutes=3))    # next bucket
    assert [x["time"] for x in svc.oi_log] == ["10:00", "10:03"], svc.oi_log
    row = svc.oi_log[0]
    assert row["diff_oi"] == row["ce_oi"] - row["pe_oi"] and row["diff_coi"] == row["ce_coi"] - row["pe_coi"]   # CE - PE
    assert row["coi_diff"] is None and svc.oi_log[1]["coi_diff"] == row["diff_coi"] - svc.oi_log[1]["diff_coi"]   # older minus newer
    assert abs(row["pcr"] - row["pe_oi"] / row["ce_oi"]) < 0.01
    co = r["coa"]["oi"]
    assert row["scenario"] == co["scenario"] and row["remark"] in ("Buy CE", "Buy PE", "Buy CE @EOS / PE @EOR", "No trade")
    svc2 = OptionChainService(None, cfg, log)           # a restart must reload scenario/remark from today's CSV
    svc2._load_log()
    assert svc2.oi_log and svc2.oi_log[0]["scenario"] == row["scenario"] and svc2.oi_log[0]["remark"] == row["remark"]
    assert svc2.expiry == row["expiry"] and len(svc2.payload()["oi_log"]) == 2
    print("oi log OK:", row)


def test_oi_coa_confirmation():
    from types import SimpleNamespace
    import json
    import threading
    from algo.settings import Settings

    e = Engine.__new__(Engine)
    e.cfg = {
        "strategy_mode": "supertrend_macd",
        "ui": {"oi_filter": True, "require_coa_match": False},
        "option_chain": {"oi_log_coa_metric": "oi"},
    }
    e.chain = SimpleNamespace(
        result={"bias": "NEUTRAL", "coa": {"oi": {"scenario": 1, "trade": "BOTH"}}},
        updated="10:00:00",
    )
    assert e._oi_allows("BULL", "supertrend_macd")[0]
    assert "COA-OI S1 BOTH" in e._entry_coa_note()
    e.cfg["ui"]["require_coa_match"] = True
    ok, reason = e._oi_allows("BULL", "supertrend_macd")
    assert not ok and "COA Scenario 1" in reason
    e.chain.result = {"bias": "BULLISH", "coa": {"oi": {"scenario": 3, "trade": "CE"}}}
    assert e._oi_allows("BULL", "supertrend_macd")[0]
    e.chain.result = None
    ok, reason = e._oi_allows("BULL", "supertrend_macd")
    assert not ok and reason == "COA confirmation unavailable"

    tmp = Path(tempfile.mkdtemp())
    settings = Settings.__new__(Settings)
    settings.path = tmp / "config.json"
    settings.path.write_text(json.dumps({"ui": {"indicator": "supertrend_macd", "oi_filter": True,
                                                "symbols": ["NIFTY"], "custom": []}}), encoding="utf-8")
    settings.cfg = {"ui": {"indicator": "supertrend_macd", "oi_filter": True,
                           "symbols": ["NIFTY"], "custom": []},
                    "instrument": {"symbol": "NIFTY"}}
    settings.lock, settings.m, settings.e = threading.Lock(), None, None
    saved = settings.save_selection({"oi_filter": True, "require_coa_match": True, "symbols": ["NIFTY"]})
    assert saved["ui"]["require_coa_match"]
    saved = settings.save_selection({"oi_filter": False, "require_coa_match": False, "symbols": ["NIFTY"]})
    assert not saved["ui"]["require_coa_match"]
    saved = settings.save_selection({"indicator": "day_low_breaker", "oi_filter": False, "symbols": ["NIFTY"]})
    assert saved["ui"]["indicator"] == "day_low_breaker"
    assert settings.cfg["strategy_mode"] == "day_low_breaker"
    print("OI/COA entry confirmation OK")


def test_coa():
    from algo.optionchain import coa_scenario, coa_levels
    exp = {("STRONG", "STRONG"): 1, ("STRONG", "UP"): 2, ("STRONG", "DOWN"): 3, ("UP", "STRONG"): 4, ("DOWN", "STRONG"): 5,
           ("UP", "UP"): 6, ("DOWN", "DOWN"): 7, ("UP", "DOWN"): 8, ("DOWN", "UP"): 9}
    for (ss, rs), n in exp.items():
        assert coa_scenario(ss, rs)["scenario"] == n, (ss, rs)
    assert coa_scenario("STRONG", "STRONG")["trade"] == "BOTH" and coa_scenario("UP", "DOWN")["trade"] == "NONE"

    def rows(ce, pe):
        z = {"oi": 0, "vol": 0, "ltp": 0.0}
        ks = sorted(set(ce) | set(pe))
        return [{"strike": k, "ce": dict(z, vol=ce.get(k, 0), ltp=65.0), "pe": dict(z, vol=pe.get(k, 0), ltp=80.0)} for k in ks]
    # NIFTY example from the notes: spot 24020, resistance 24100 CE vol 10,00,000, support 24000 PE
    base_pe = {23900: 300000, 24000: 900000}
    r = coa_levels(rows({24000: 800000, 24100: 1000000, 24200: 500000}, base_pe), 24020, "vol")
    assert r["resistance"]["strike"] == 24100 and r["resistance"]["state"] == "DOWN" and r["resistance"]["second"]["pct"] == 80.0   # WTB
    assert r["support"]["strike"] == 24000 and r["support"]["state"] == "STRONG"
    assert r["eos"] == 24000 - 80 and r["eor"] == 24100 + 65                                                                    # 23,920 / 24,165
    r = coa_levels(rows({24000: 100000, 24100: 1000000, 24200: 760000}, base_pe), 24020, "vol")
    assert r["resistance"]["state"] == "UP" and r["resistance"]["second"]["pct"] == 76.0                                          # WTT
    r = coa_levels(rows({24100: 1000000, 24200: 749000}, base_pe), 24020, "vol")
    assert r["resistance"]["state"] == "STRONG"                                                                                   # 74.9% < 75%
    assert r["scenario"] == 1 and r["trade"] == "BOTH"
    r = coa_levels(rows({24100: 1000000, 24200: 760000}, {23900: 900000, 24000: 100000}), 24020, "vol")
    assert r["support"]["strike"] == 23900 and r["support"]["state"] == "STRONG" and r["scenario"] == 2   # strong S, WTT R
    print("coa OK:", r["scenario"], r["trade"])


def test_stance():
    import time
    from algo.optionchain import analyze, stance
    d = fake_chain()
    res = analyze(d["oc"], d["last_price"], 50, 10, "2026-12-08", dt.date(2026, 12, 4))
    z = stance(res, [], 50)
    assert [x["key"] for x in z["signals"]] == ["pcr", "oiw", "bu", "wall", "mp", "trend", "vpc", "move"]
    assert z["signals"][5]["score"] is None and z["n"] == 6          # no history yet -> trend/move unavailable
    assert all(x["score"] is None or 0 <= x["score"] <= 100 for x in z["signals"])
    assert abs(z["bull_pct"] + z["bear_pct"] - 100) <= 0
    c = res["coa"]["oi"]                                   # walls = Chart-of-Accuracy support / resistance by OI
    sv, rv = c["support"]["value"], c["resistance"]["value"]
    assert z["signals"][3]["score"] == round(100 * sv / (sv + rv)) and z["support"]["strike"] == c["support"]["strike"]
    assert max(z["support"]["strength"], z["resistance"]["strength"]) == 100
    t0 = time.time()
    h = [{"ts": t0 - 1800 + i * 60, "spot": 24300 + i, "ce_doi": 1e5 + i * 1e3, "pe_doi": 1e5 + i * 5e3} for i in range(31)]
    z2 = stance(res, h, 50)
    assert z2["signals"][5]["score"] > 50 and z2["signals"][7]["score"] > 50 and z2["n"] == 8, z2["signals"]
    print("stance OK:", z["direction"], z["bull_pct"], "| with history:", z2["direction"], z2["bull_pct"])


def test_chain_service():
    import json, urllib.request
    from algo.dashboard import Dashboard
    for seed in range(1, 60):
        a, fb, eng, st = test_engine_flow(seed)
        if a["position"]:
            break
    _today = dt.datetime.now(IST).date()
    _e1, _e2, _e3 = [(_today + dt.timedelta(days=d)).isoformat() for d in (1, 8, 15)]
    fb.expiry_list = lambda: [_e1, _e2, _e3]
    fb.option_chain = lambda e: fake_chain()
    cfg = eng.cfg
    cfg["dashboard"] = {"enabled": True, "host": "127.0.0.1", "port": 8097, "password": "", "allow_controls": True}
    d = Dashboard(eng, cfg, log)
    d.chain.refresh()
    d.start()
    p = json.loads(urllib.request.urlopen("http://127.0.0.1:8097/api/chain").read())
    assert p["data"]["atm"] and p["expiries"][0] == _e1 and len(p["history"]) >= 1
    req = urllib.request.Request("http://127.0.0.1:8097/api/chain_expiry", data=json.dumps({"expiry": _e2}).encode(), method="POST")
    urllib.request.urlopen(req)
    assert d.chain.expiry == _e2
    print("chain service + endpoint OK")
    return d, eng, a


def test_scanner_abc():
    import numpy as np, pandas as pd, sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
    import scanner as s
    pts, path = [100, 110, 106, 116, 112, 114], []
    for a, b in zip(pts[:-1], pts[1:]):
        path += list(np.linspace(a, b, 15))
    df = pd.DataFrame({"close": path}); df["high"] = df.close + .1; df["low"] = df.close - .1
    r = s.evaluate({"symbol": "T", "ltp": 114, "pct": 14, "vol": 5e5, "ucl": 0}, df, s.DEF, set())
    assert r and 121 < r["C_target"] < 123
    assert s.round_entry(329.9, s.DEF) == (329.7, 330)


# ---------------------------------------------------------------- multi-symbol (paper) + symbol-wise dashboard
def _series(seed, n=300):
    base = dt.datetime.now(IST).replace(hour=12, minute=0, second=0, microsecond=0)
    raw = synth(n, 0.4, seed)
    raw["time"] = pd.to_datetime([base - dt.timedelta(minutes=5 * (n - i)) for i in range(n)])
    raw["volume"] = 0
    return raw[["time", "open", "high", "low", "close", "volume"]], base


def _seed_with_signal(start, cfg):
    for sd in range(start, start + 200):
        df, _ = _series(sd)
        r = compute(df, cfg["indicators"]).iloc[-1]
        if classify(int(r["st_dir"]), float(r["macd"]), float(r["macd_signal"])) in ("BULL", "BEAR"):
            return sd
    raise SystemExit("no signal seed")


def test_multi_symbol():
    import copy, json, urllib.request, algo.manager as M
    from algo.dashboard import Dashboard
    from algo.settings import Settings
    LOT = {"NIFTY": 75, "BANKNIFTY": 30, "FINNIFTY": 65}

    class FR:                                   # stands in for Dhan's scrip master
        def __init__(self, d, symbol, lg, exchange="NSE"):
            self.symbol = symbol
            self.df = pd.DataFrame({"SEM_LOT_UNITS": [LOT[symbol]]})

        def load(self):
            pass

        def find(self, strike, opt, today=None):
            return {"security_id": f"{self.symbol}{opt}{strike}", "symbol": f"{self.symbol}-TEST-{strike}-{opt}",
                    "lot_size": LOT[self.symbol], "expiry": "2026-12-15", "strike": strike, "option_type": opt}
    M.InstrumentResolver = FR
    tmp = tempfile.mkdtemp()
    cfg = load_config()
    cfg.update({"_base_dir": tmp, "accounts": [{"name": "main", "lot_multiplier": 1}], "paper_mode": True})
    cfg["timing"]["no_new_entry_after"] = "23:59"
    cfg["ui"] = {"symbols": ["NIFTY", "BANKNIFTY"], "custom": [], "indicator": "supertrend_macd", "oi_filter": False, "title": "T"}
    seeds = {"NIFTY": _seed_with_signal(1, cfg)}
    seeds["BANKNIFTY"] = _seed_with_signal(seeds["NIFTY"] + 1, cfg)
    seeds["FINNIFTY"] = _seed_with_signal(seeds["BANKNIFTY"] + 1, cfg)

    class MB(FakeBroker):
        def for_symbol(self, symcfg):
            v = copy.copy(self)
            v.cfg, v.df = symcfg, _series(seeds[symcfg["instrument"]["symbol"]])[0]
            return v
    mgr = SymbolManager(cfg, {"main": MB(None)}, log, True)
    boundary = _series(1)[1]
    e1, e2 = mgr.ensure("NIFTY", start=False), mgr.ensure("BANKNIFTY", start=False)
    e3 = mgr.ensure("FINNIFTY", start=False)                       # only viewed, not ticked -> watch-only
    assert e1.trade_enabled and e2.trade_enabled and not e3.trade_enabled and e3.watch_reason == "not ticked"
    for e in (e1, e2, e3):
        assert e.process_candle(boundary) == "ok"
    p1, p2 = e1.state.acct("main")["position"], e2.state.acct("main")["position"]
    assert p1 and p2 and p1["symbol"].startswith("NIFTY-") and p2["symbol"].startswith("BANKNIFTY-")
    assert p1["qty"] == 75 and p2["qty"] == 30, (p1["qty"], p2["qty"])          # per-symbol lot size
    assert e3.state.acct("main")["position"] is None and e3.sig in ("BULL", "BEAR")   # signal shown, no entry
    assert e1.state.path != e2.state.path and Path(e2.state.path).name == "positions_paper_BANKNIFTY.json"
    assert Path(e1.state.path).name == "positions_paper.json"                    # primary keeps the old file name
    # live mode: only the primary instrument may trade
    live = SymbolManager(dict(cfg, paper_mode=False), {}, log, False)
    ok, why = live.trade_allowed("BANKNIFTY")
    assert live.trade_allowed("NIFTY")[0] and not ok and "LIVE" in why
    ov = mgr.overview(["NIFTY", "BANKNIFTY", "FINNIFTY", "RELIANCE"])
    rel = [r for r in ov["symbols"] if r["symbol"] == "RELIANCE"][0]
    assert ov["totals"]["open_positions"] == 2 and not rel["supported"] and not rel["running"]
    # token hot-swap reaches every symbol engine
    nb = MB(None)
    mgr.swap_broker("main", nb)
    assert all(e.brokers["main"].cfg is e.cfg for e in (e1, e2, e3))
    # dashboard: symbol-wise endpoints
    cfg["dashboard"] = {"enabled": True, "host": "127.0.0.1", "port": 8096, "password": "", "allow_controls": True}
    d = Dashboard(e1, cfg, log, mgr)
    d.start()
    g = lambda u: json.loads(urllib.request.urlopen("http://127.0.0.1:8096" + u).read())
    assert g("/api/status?symbol=BANKNIFTY")["symbol"] == "BANKNIFTY" and g("/api/status")["symbol"] == "NIFTY"
    assert g("/api/status?symbol=BANKNIFTY")["accounts"][0]["position"]["symbol"].startswith("BANKNIFTY-")
    assert g("/api/status?symbol=FINNIFTY")["trade_enabled"] is False
    try:
        urllib.request.urlopen("http://127.0.0.1:8096/api/status?symbol=RELIANCE")
        raise AssertionError("unsupported symbol should fail")
    except urllib.error.HTTPError as ex:
        assert ex.code == 404 and json.loads(ex.read())["unsupported"]
    html = urllib.request.urlopen("http://127.0.0.1:8096/?symbol=BANKNIFTY").read().decode()
    assert "clickmode" in html and "sym_" in html and "Square off ALL symbols" in html
    post = lambda u, b: json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8096" + u, data=json.dumps(b).encode(), method="POST")).read())
    post("/api/pause", {"symbol": "ALL", "paused": True})
    assert e1.pause_entries and e2.pause_entries and e3.pause_entries
    post("/api/pause", {"symbol": "ALL", "paused": False})
    post("/api/squareoff", {"symbol": "BANKNIFTY"})
    assert e2.req_squareoff and not e1.req_squareoff
    e2.req_squareoff = False
    # a stop-loss on one symbol does not touch the other
    nb.ltp = 1e6
    e2.data.ltp = p2["sl_price"] + 1
    e2.monitor()
    assert e2.state.acct("main")["position"] is None and e1.state.acct("main")["position"] is not None
    # journal / history filtered per symbol
    st = Settings(e1, cfg, log, mgr)
    assert [t["symbol"].split("-")[0] for t in st.trades(st.dates("BANKNIFTY")[0], "BANKNIFTY")] == ["BANKNIFTY"]
    assert st.trades(st.dates("ALL")[0], "NIFTY") == [] and "BANKNIFTY" in st.csv_text("BANKNIFTY")
    assert "BANKNIFTY" not in st.csv_text("NIFTY")
    print("multi-symbol OK:", p1["symbol"], p1["qty"], "|", p2["symbol"], p2["qty"], "| watch-only:", e3.sig)
    return mgr, d


def test_mcx_commodities():
    import algo.instruments as I
    from algo.symbols import symbol_cfg
    from algo.optionchain import OptionChainService
    cfg = load_config()
    cfg["paper"]["journal_csv"] = False
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    # verify symbol_cfg for GOLD, SILVER, CRUDEOIL
    for sym, step, mult in (("GOLD", 500, 100), ("SILVER", 1000, 30), ("CRUDEOIL", 50, 100)):
        sc = symbol_cfg(cfg, sym)
        assert sc["instrument"]["exchange"] == "MCX"
        assert sc["instrument"]["fno_segment"] == "MCX_COMM"
        assert sc["instrument"]["index_exchange_segment"] == "MCX_COMM"
        assert sc["instrument"]["index_instrument_type"] == "FUTCOM"
        assert sc["instrument"]["strike_step"] == step
        assert sc["instrument"]["pnl_multiplier"] == mult
        assert sc["timing"]["market_open"] == "09:00" and sc["timing"]["market_close"] == "23:30"

    # verify InstrumentResolver parses both OPTFUT + FUTCOM and nearest_future matches expiry
    tmp = tempfile.mkdtemp()
    today = dt.date.today()
    day_str = today.strftime("%Y%m%d")
    e_opt1 = (today + dt.timedelta(days=7)).isoformat()
    e_fut1 = (today + dt.timedelta(days=9)).isoformat()
    e_opt2 = (today + dt.timedelta(days=37)).isoformat()
    e_fut2 = (today + dt.timedelta(days=40)).isoformat()
    csv_path = Path(tmp) / f"scrip_master_{day_str}.csv"
    csv_path.write_text(
        "SEM_EXM_EXCH_ID,SEM_INSTRUMENT_NAME,SEM_SMST_SECURITY_ID,SEM_TRADING_SYMBOL,SEM_LOT_UNITS,SEM_EXPIRY_DATE,SEM_STRIKE_PRICE,SEM_OPTION_TYPE\n"
        f"MCX,FUTCOM,576264,CRUDEOIL-FUT1,1,{e_fut1} 23:30:00,0,XX\n"
        f"MCX,FUTCOM,580377,CRUDEOIL-FUT2,1,{e_fut2} 23:30:00,0,XX\n"
        f"MCX,OPTFUT,577001,CRUDEOIL-OPT1-8500-PE,1,{e_opt1} 23:30:00,8500,PE\n"
        f"MCX,OPTFUT,577002,CRUDEOIL-OPT1-8500-CE,1,{e_opt1} 23:30:00,8500,CE\n"
        f"MCX,OPTFUT,581001,CRUDEOIL-OPT2-8500-PE,1,{e_opt2} 23:30:00,8500,PE\n",
        encoding="utf-8",
    )
    I._CACHE["day"], I._CACHE["df"] = None, None
    try:
        res = I.InstrumentResolver(tmp, "CRUDEOIL", log, "MCX")
        res.load()
        assert len(res.df) == 3 and len(res.fut_df) == 2
        assert res.nearest_future(today=today)["security_id"] == "576264"
        assert res.nearest_future(today=today, for_expiry=e_opt2)["security_id"] == "580377"
        assert res.find(8500, "PE", today=today)["security_id"] == "577001"
    finally:
        I._CACHE["day"], I._CACHE["df"] = None, None

    # verify pnl_multiplier applies on exit P&L and MCX option chain passes matched future id
    sc = symbol_cfg(cfg, "CRUDEOIL")
    sc["instrument"]["index_security_id"] = "576264"
    sc["_lot_size"] = 1
    sc["paper"]["apply_charges"] = False
    sc["paper"]["slippage_pct"] = 0
    fb = FakeBroker(None)
    fb.ltp = 200.0
    st = StateStore(tempfile.mktemp(suffix=".json"), "t", log)
    eng = Engine(sc, {"main": fb}, res, st, Notifier(sc, log), log)
    st.acct("main")["position"] = {
        "strategy": "t", "symbol": "CRUDEOIL-OPT1-8500-PE", "security_id": "577001",
        "strike": 8500, "option_type": "PE", "expiry": e_opt1, "direction": "SHORT",
        "entry_price": 220.0, "qty": 2, "lots": 2, "lot_size": 1,
        "sl_price": 300.0, "target_price": 100.0, "hedge": None, "signal": "BULL",
        "entry_time": "2026-12-09 16:00:00", "order_ids": ["1"], "entry_charges": 0.0,
    }
    eng.exit_position("main", "MANUAL", ltp_hint=200.0)
    assert st.acct("main")["realized_pnl"] == 4000.0, st.acct("main")["realized_pnl"]

    oc_calls = []
    fb.expiry_list = lambda uid=None: [e_opt1, e_opt2]
    fb.option_chain = lambda exp, uid=None: (oc_calls.append((exp, uid)) or fake_chain())
    svc = OptionChainService(eng, sc, log)
    svc.refresh()
    assert oc_calls[-1] == (e_opt1, "576264")
    svc.set_expiry(e_opt2)
    svc.refresh()
    assert oc_calls[-1] == (e_opt2, "580377")
    assert svc._market_hours(dt.datetime.now(IST).replace(hour=22, minute=0))
    print("MCX commodities (GOLD/SILVER/CRUDEOIL) OK")


def test_backtest():
    import json
    import urllib.request
    from algo.backtest import backtest_candles
    from algo.dashboard import Dashboard

    cfg = load_config()
    cfg["accounts"] = [{"name": "main", "lot_multiplier": 1}]
    cfg["_lot_size"] = 75
    cfg["paper"]["journal_csv"] = False
    base = dt.datetime.now(IST).replace(hour=9, minute=15, second=0, microsecond=0)
    # 2 days of 5m candles (150 bars) with trend drift so signals and trades trigger
    rows = []
    for d in range(2):
        day_start = base - dt.timedelta(days=1 - d)
        raw = synth(75, 1.5 if d == 0 else -1.5, seed=10 + d)
        raw["time"] = [day_start + dt.timedelta(minutes=5 * i) for i in range(75)]
        raw["volume"] = 0
        rows.append(raw[["time", "open", "high", "low", "close", "volume"]])
    df = pd.concat(rows, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"])

    res = backtest_candles(df, cfg, {"lots": 1, "sl_pct": 30, "tgt_pct": 50})
    assert res["ok"] and res["strategy"] == "supertrend_macd" and res["candles"] == 150 and res["summary"]["trades"] >= 1, res
    assert len(res["equity"]) == res["summary"]["trades"] and len(res["daily"]) >= 1

    # test every supported backtest strategy and unknown-strategy guard
    from algo.indicators import BACKTEST_STRATEGIES
    for strat in BACKTEST_STRATEGIES:
        sr = backtest_candles(df, cfg, {"strategy": strat, "lots": 1, "sl_pct": 30, "tgt_pct": 50})
        assert sr["ok"] and sr["strategy"] == strat and sr["strategy_label"] == BACKTEST_STRATEGIES[strat], (strat, sr)
    bad_s = backtest_candles(df, cfg, {"strategy": "nonexistent"})
    assert not bad_s["ok"] and "Unknown strategy" in bad_s["error"], bad_s

    # test /api/backtest and /api/settings endpoints on dashboard
    fb = FakeBroker(df)
    fb.get_candles = lambda days=15, interval=None: df
    st = StateStore(tempfile.mktemp(suffix=".json"), "t", log)
    eng = Engine(cfg, {"main": fb}, FakeRes(), st, Notifier(cfg, log), log)
    cfg["dashboard"] = {"enabled": True, "host": "127.0.0.1", "port": 8095, "password": "", "allow_controls": True}
    d = Dashboard(eng, cfg, log)
    assert d.start() is True and d.url == "http://127.0.0.1:8095"
    settings_res = json.loads(urllib.request.urlopen("http://127.0.0.1:8095/api/settings").read())
    assert [x["id"] for x in settings_res["backtest_strategies"]] == list(BACKTEST_STRATEGIES), settings_res
    req = urllib.request.Request(
        "http://127.0.0.1:8095/api/backtest",
        data=json.dumps({"days": 5, "tf": 5, "lots": 1, "strategy": "supertrend"}).encode(),
        method="POST",
    )
    api_res = json.loads(urllib.request.urlopen(req).read())
    assert api_res["ok"] and api_res["strategy"] == "supertrend"
    html = urllib.request.urlopen("http://127.0.0.1:8095/").read().decode()
    assert "7. Backtest" in html and 'id="btStrat"' in html
    print("backtest OK:", res["summary"])


def test_tpsl_modify():
    import json
    import urllib.request
    from algo.dashboard import Dashboard

    for seed in range(1, 60):
        a, fb, eng, st = test_engine_flow(seed)
        if a["position"]:
            break
    cfg = eng.cfg
    cfg["dashboard"] = {"enabled": True, "host": "127.0.0.1", "port": 8094, "password": "", "allow_controls": True}
    d = Dashboard(eng, cfg, log)
    assert d.start() is True

    post = lambda u, b: json.loads(urllib.request.urlopen(
        urllib.request.Request("http://127.0.0.1:8094" + u, data=json.dumps(b).encode(), method="POST")).read())

    # 1. Modify default strategy TP/SL %
    r1 = post("/api/risk", {"stop_loss_pct": 20, "target_pct": 40, "reenter_on_reversal": False})
    assert r1["ok"] and eng.cfg["risk"]["stop_loss_pct"] == 20.0 and eng.cfg["risk"]["target_pct"] == 40.0
    assert eng.cfg["risk"]["reenter_on_reversal"] is False
    bad_r = post("/api/risk", {"stop_loss_pct": 20, "target_pct": 120})
    assert not bad_r["ok"]

    # 2. Modify open position SL / Target price
    bad_p = post("/api/position_tpsl", {"account": "main", "sl_price": 40, "target_price": 80})
    assert not bad_p["ok"]
    r2 = post("/api/position_tpsl", {"account": "main", "sl_price": 115.03, "target_price": 60.02})
    assert r2["ok"] and r2["sl_price"] == 115.05 and r2["target_price"] == 60.0
    assert a["position"]["sl_price"] == 115.05 and a["position"]["target_price"] == 60.0

    p = a["position"]
    p["risk_basis"] = "SPOT"
    p["spot_entry"] = 100.0
    p["signal"] = "BULL"
    good_spot = post("/api/position_tpsl", {"account": "main", "sl_price": 90, "target_price": 115})
    assert good_spot["ok"] and p["spot_sl_price"] == 90.0 and p["spot_tp1_price"] == 115.0
    bad_spot = post("/api/position_tpsl", {"account": "main", "sl_price": 120, "target_price": 90})
    assert not bad_spot["ok"]
    clear_spot = post("/api/position_tpsl", {"account": "main", "sl_price": 0, "target_price": 115})
    assert not clear_spot["ok"]
    print("TP/SL modify OK:", r1["risk"], "| pos:", a["position"]["sl_price"], a["position"]["target_price"])


def test_manual_close(mgr):
    import json
    import urllib.request
    from algo.dashboard import Dashboard

    e_nifty, _ = mgr.get("NIFTY", create=False)
    e_bank, _ = mgr.get("BANKNIFTY", create=False)
    e_bank.data.ltp = 100.0
    if not e_bank.state.acct("main")["position"]:
        e_bank.state.acct("main")["blocked_signal"] = None
        e_bank.enter("main", "BEAR", 51000.0)
    assert e_nifty.state.acct("main")["position"] is not None
    assert e_bank.state.acct("main")["position"] is not None

    cfg = dict(e_nifty.cfg)
    cfg["dashboard"] = {"enabled": True, "host": "127.0.0.1", "port": 8093, "password": "", "allow_controls": True}
    d = Dashboard(e_nifty, cfg, log, mgr)
    assert d.start() is True
    post = lambda u, b: json.loads(urllib.request.urlopen(
        urllib.request.Request("http://127.0.0.1:8093" + u, data=json.dumps(b).encode(), method="POST")).read())

    # 1. Close single open position (BANKNIFTY) without touching NIFTY
    c1 = post("/api/close_position", {"symbol": "BANKNIFTY", "account": "main"})
    assert c1["ok"] and e_bank.state.acct("main")["position"] is None
    assert e_bank.state.acct("main")["trades"][-1]["reason"] == "MANUAL_CLOSE"
    assert e_bank.state.acct("main")["blocked_signal"] is not None
    assert e_nifty.state.acct("main")["position"] is not None
    c1_again = post("/api/close_position", {"symbol": "BANKNIFTY", "account": "main"})
    assert not c1_again["ok"]

    # 2. Close ALL remaining positions across all symbols
    e_bank.state.acct("main")["blocked_signal"] = None
    e_bank.enter("main", "BEAR", 51000.0)
    ov = mgr.overview(["NIFTY", "BANKNIFTY"])
    assert ov["totals"]["open_positions"] == 2
    assert sum(len(r.get("positions", [])) for r in ov["symbols"]) == 2
    # Test backup endpoints before closing positions
    pos_csv = urllib.request.urlopen("http://127.0.0.1:8093/api/positions.csv?symbol=ALL").read().decode()
    assert "BANKNIFTY" in pos_csv and "NIFTY" in pos_csv and "contract" in pos_csv, pos_csv
    bk_json = json.loads(urllib.request.urlopen("http://127.0.0.1:8093/api/backup.json?symbol=ALL").read())
    assert bk_json["open_positions_count"] == 2 and "trade_history" in bk_json and "engine_states" in bk_json
    bk_save = post("/api/backup", {"symbol": "ALL"})
    assert bk_save["ok"] and Path(bk_save["file"]).exists() and Path(bk_save["csv_file"]).exists()
    Path(bk_save["file"]).unlink(missing_ok=True)
    Path(bk_save["csv_file"]).unlink(missing_ok=True)

    ca = post("/api/close_all", {"symbol": "ALL"})
    assert ca["ok"] and ca["closed"] == 2
    assert mgr.overview(["NIFTY", "BANKNIFTY"])["totals"]["open_positions"] == 0

    html = urllib.request.urlopen("http://127.0.0.1:8093/").read().decode()
    assert "closePos" in html and "closeAllPos" in html and "closeSymAll" in html
    assert "saveFullBackup" in html and "/api/positions.csv" in html and "/api/backup.json" in html
    print("manual close + close all + backup OK")


if __name__ == "__main__":
    test_indicators()
    test_macd_mt5()
    test_rules_engine()
    test_ssl_hybrid()
    test_day_extreme_breaker()
    test_breaker_tp1_and_runner()
    test_breaker_entry_mapping()
    test_breaker_process_entry()
    for seed in range(1, 60):
        a, fb, eng, st = test_engine_flow(seed)
        if a["position"]:
            check_position(a, fb, eng, st)
            break
    else:
        raise SystemExit("no entry produced in 60 seeds - check logic")
    test_paper_sim()
    test_paper_pnl_and_journal()
    test_dashboard()
    test_chain_analysis()
    test_oi_log()
    test_oi_coa_confirmation()
    test_coa()
    test_stance()
    test_chain_service()
    test_scanner_abc()
    mgr, _ = test_multi_symbol()
    test_mcx_commodities()
    test_backtest()
    test_tpsl_modify()
    test_manual_close(mgr)
    print("ALL OK")

