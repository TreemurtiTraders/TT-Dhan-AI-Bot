"""Rule-based (no API) multi-timeframe analysts and strategy officer.

Technical scoring (per direction, max 100):
    H1 trend alignment       30   price vs EMA50/EMA200 + H1 trend bias
    M15 alignment            20   M15 trend bias + price vs EMA50
    M15 RSI momentum         10   not over-extended
    Key-level location       20   inside a demand/supply zone or the 38.2-61.8% fib pull-back
    Candle/structure trigger 20   engulfing, pin bar, breakout or break of structure
A setup is HIGH quality only if score >= min_score, a trigger exists, the H1 trend is not against
the trade, and RSI is not exhausted.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import logging
import time
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

RULES_MODEL_NAME = "rules-engine-v1"
MEDIUM_SCORE = 60

DEFAULT_RULES_CFG: dict[str, Any] = {
    "entry_tf": 15,
    "trend_tf": 60,
    "min_score": 70,
    "stop_atr": 1.2,
    "target_atr": 2.4,
    "min_reward_risk_ratio": 1.5,
    "swing_lookback": 3,
    "breakout_lookback": 10,
    "ema_fast": 50,
    "ema_slow": 200,
    "rsi_length": 14,
    "atr_length": 14,
    "min_atr_ratio": 0.65,
    "max_atr_ratio": 2.2,
    "news_before_minutes": 30,
    "news_after_minutes": 15,
    "block_on_news_unavailable": False,
}

DEFAULT_OPT_SELL_CFG: dict[str, Any] = {
    **DEFAULT_RULES_CFG,
    "otm_steps": 1,
    "stop_atr": 1.4,
    "target_atr": 2.0,
    "min_reward_risk_ratio": 1.3,
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Direction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NONE = "NONE"


class Sentiment(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


class SetupQuality(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class RiskWindow(str, Enum):
    NONE = "NONE"
    BEFORE_EVENT = "BEFORE_EVENT"
    DURING_EVENT = "DURING_EVENT"
    AFTER_EVENT = "AFTER_EVENT"


class NewsFreshness(str, Enum):
    FRESH = "FRESH"
    STALE = "STALE"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass
class RulesSettings:
    entry_tf: int = 15
    trend_tf: int = 60
    rules_min_score: int = 70
    rules_stop_atr: float = 1.2
    rules_target_atr: float = 2.4
    min_reward_risk_ratio: float = 1.5
    swing_lookback: int = 3
    breakout_lookback: int = 10
    ema_fast: int = 50
    ema_slow: int = 200
    rsi_length: int = 14
    atr_length: int = 14
    min_atr_ratio: float = 0.65
    max_atr_ratio: float = 2.2
    rules_news_before_minutes: int = 30
    rules_news_after_minutes: int = 15
    rules_block_on_news_unavailable: bool = False

    @classmethod
    def from_dict(cls, cfg: dict[str, Any] | None = None) -> "RulesSettings":
        c = {**DEFAULT_RULES_CFG, **(cfg or {})}
        entry_tf = max(1, int(c["entry_tf"]))
        trend_tf = max(entry_tf, int(c["trend_tf"]))
        return cls(
            entry_tf=entry_tf,
            trend_tf=trend_tf,
            rules_min_score=int(c["min_score"]),
            rules_stop_atr=float(c["stop_atr"]),
            rules_target_atr=float(c["target_atr"]),
            min_reward_risk_ratio=float(c["min_reward_risk_ratio"]),
            swing_lookback=max(1, int(c["swing_lookback"])),
            breakout_lookback=max(2, int(c["breakout_lookback"])),
            ema_fast=max(2, int(c["ema_fast"])),
            ema_slow=max(5, int(c["ema_slow"])),
            rsi_length=max(2, int(c["rsi_length"])),
            atr_length=max(2, int(c["atr_length"])),
            min_atr_ratio=float(c.get("min_atr_ratio", 0.65)),
            max_atr_ratio=float(c.get("max_atr_ratio", 2.2)),
            rules_news_before_minutes=int(c["news_before_minutes"]),
            rules_news_after_minutes=int(c["news_after_minutes"]),
            rules_block_on_news_unavailable=bool(c["block_on_news_unavailable"]),
        )


@dataclass
class SupplyDemandZone:
    kind: str  # "DEMAND" or "SUPPLY"
    low: float
    high: float


@dataclass
class FibLevels:
    direction: str  # "UP" or "DOWN"
    level_382: float
    level_618: float


@dataclass
class SwingLevel:
    price: float
    bar_index: int = 0


@dataclass
class CandlePatterns:
    bullish_engulfing: bool = False
    bearish_engulfing: bool = False
    hammer_pin_bar: bool = False
    shooting_star: bool = False
    breakout_up: bool = False
    breakout_down: bool = False
    structure_break: str | None = None


@dataclass
class IndicatorSummary:
    ema_50: float
    ema_200: float
    rsi_14: float
    atr_14: float
    trend_bias: str = "NEUTRAL"  # "BULLISH" | "BEARISH" | "NEUTRAL"
    supply_demand_zones: list[SupplyDemandZone] = field(default_factory=list)
    fib_levels: FibLevels | None = None
    patterns: CandlePatterns = field(default_factory=CandlePatterns)
    swing_highs: list[SwingLevel] = field(default_factory=list)
    swing_lows: list[SwingLevel] = field(default_factory=list)
    atr_ratio: float = 1.0


@dataclass
class NewsEvent:
    title: str
    currency: str
    minutes_from_now: int


@dataclass
class NewsContext:
    events: list[NewsEvent] = field(default_factory=list)
    freshness: NewsFreshness = NewsFreshness.FRESH


@dataclass
class TickQuote:
    bid: float
    ask: float


@dataclass
class SymbolSpec:
    digits: int = 2


@dataclass
class MarketSnapshot:
    tick: TickQuote
    m15_indicators: IndicatorSummary
    h1_indicators: IndicatorSummary
    symbol_spec: SymbolSpec = field(default_factory=SymbolSpec)


@dataclass
class NewsAnalystReport:
    sentiment: Sentiment
    confidence: int
    reasoning: str
    risk_window: RiskWindow
    avoid_trading: bool


@dataclass
class TechnicalAnalystReport:
    technical_bias: Sentiment
    setup_quality: SetupQuality
    pattern_detected: str
    key_level_reaction: str
    suggested_direction: Direction
    suggested_stop_distance_atr: float
    suggested_target_distance_atr: float


@dataclass
class LearningNote:
    note: str = ""


@dataclass
class StrategyDecision:
    setup_found: bool
    direction: Direction
    entry: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None
    confidence_score: int = 0
    rationale: list[str] = field(default_factory=list)
    invalidation_reason: str = ""
    decision_id: str = ""


@dataclass
class AgentCallResult:
    agent_name: str
    model: str
    raw_text: str
    parsed: dict[str, Any] | None
    latency_ms: float
    repair_attempted: bool = False
    error: str | None = None


def _serialize_dc(obj: Any) -> Any:
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, list):
        return [_serialize_dc(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialize_dc(v) for k, v in obj.items()}
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize_dc(v) for k, v in asdict(obj).items()}
    return obj


def _result(agent_name: str, started: float, payload: Any | None, notes: list[str]) -> AgentCallResult:
    return AgentCallResult(
        agent_name=agent_name,
        model=RULES_MODEL_NAME,
        raw_text="; ".join(notes),
        parsed=_serialize_dc(payload) if payload is not None else None,
        latency_ms=round((time.perf_counter() - started) * 1000.0, 3),
        repair_attempted=False,
        error=None,
    )


def enforce_strategy_rules(
    decision: StrategyDecision,
    news_report: NewsAnalystReport,
    tech_report: TechnicalAnalystReport,
    min_rr: float,
    decision_id: str,
) -> StrategyDecision:
    """Apply deterministic guardrails: calendar pause, HIGH quality requirement, and minimum R:R."""
    if not decision.setup_found or decision.direction == Direction.NONE:
        return decision
    if news_report.avoid_trading:
        return StrategyDecision(
            setup_found=False,
            direction=Direction.NONE,
            confidence_score=0,
            rationale=[news_report.reasoning],
            invalidation_reason="Blocked by high-impact news window",
            decision_id=decision_id,
        )
    if tech_report.setup_quality != SetupQuality.HIGH:
        return StrategyDecision(
            setup_found=False,
            direction=Direction.NONE,
            confidence_score=0,
            rationale=[f"Setup quality {tech_report.setup_quality.value} is below HIGH"],
            invalidation_reason="Technical setup quality below HIGH",
            decision_id=decision_id,
        )
    if decision.entry is None or decision.stop_loss is None or decision.take_profit is None:
        return StrategyDecision(
            setup_found=False,
            direction=Direction.NONE,
            confidence_score=0,
            rationale=["Missing entry, stop_loss, or take_profit"],
            invalidation_reason="Incomplete order levels",
            decision_id=decision_id,
        )
    risk = abs(decision.entry - decision.stop_loss)
    reward = abs(decision.take_profit - decision.entry)
    rr = (reward / risk) if risk > 0 else 0.0
    if rr < min_rr:
        return StrategyDecision(
            setup_found=False,
            direction=Direction.NONE,
            confidence_score=0,
            rationale=[f"Reward:Risk {rr:.2f} below required {min_rr:.2f}"],
            invalidation_reason="Insufficient reward-to-risk ratio",
            decision_id=decision_id,
        )
    return decision


# --------------------------------------------------------------------------------------
# Agent 1 (rules): calendar timing
# --------------------------------------------------------------------------------------
class RuleNewsAnalyst:
    """Blocks trading around high-impact calendar events. Never judges sentiment."""

    def __init__(self, settings: RulesSettings) -> None:
        self._settings = settings

    def analyze(
        self,
        news_context: NewsContext,
        now_utc: datetime | None = None,
    ) -> tuple[NewsAnalystReport, AgentCallResult]:
        started = time.perf_counter()
        before = self._settings.rules_news_before_minutes
        after = self._settings.rules_news_after_minutes
        near = [e for e in news_context.events if -after <= e.minutes_from_now <= before]

        if near:
            ev = min(near, key=lambda e: abs(e.minutes_from_now))
            mins = ev.minutes_from_now
            if mins > 0:
                window = RiskWindow.BEFORE_EVENT
                when = f"in {mins} min"
            elif mins >= -10:
                window = RiskWindow.DURING_EVENT
                when = f"{abs(mins)} min ago"
            else:
                window = RiskWindow.AFTER_EVENT
                when = f"{abs(mins)} min ago"
            report = NewsAnalystReport(
                sentiment=Sentiment.NEUTRAL,
                confidence=100,
                reasoning=f"High-impact event '{ev.title}' ({ev.currency}) {when}; trading paused around it.",
                risk_window=window,
                avoid_trading=True,
            )
        elif news_context.freshness == NewsFreshness.UNAVAILABLE and self._settings.rules_block_on_news_unavailable:
            report = NewsAnalystReport(
                sentiment=Sentiment.NEUTRAL,
                confidence=100,
                reasoning="Economic calendar unavailable and block_on_news_unavailable=true.",
                risk_window=RiskWindow.NONE,
                avoid_trading=True,
            )
        else:
            note = ""
            if news_context.freshness == NewsFreshness.UNAVAILABLE:
                note = " (calendar unavailable - timing risk not checked)"
            report = NewsAnalystReport(
                sentiment=Sentiment.NEUTRAL,
                confidence=0,
                reasoning=f"No high-impact event within -{after}/+{before} min{note}.",
                risk_window=RiskWindow.NONE,
                avoid_trading=False,
            )
        return report, _result("news_analyst", started, report, [report.reasoning])


# --------------------------------------------------------------------------------------
# Agent 2 (rules): technical scoring
# --------------------------------------------------------------------------------------
@dataclass
class SideScore:
    direction: Direction
    score: int = 0
    reasons: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)
    trend_ok: bool = False
    trigger: bool = False
    exhausted: bool = False
    location: str = ""


@dataclass
class TechAssessment:
    direction: Direction
    score: int
    quality: SetupQuality
    reasons: list[str]
    patterns: list[str]
    location: str
    stop_atr: float
    target_atr: float
    bias: Sentiment
    buy_score: int
    sell_score: int


def _find_key_level(
    price: float,
    atr: float,
    m15: IndicatorSummary,
    h1: IndicatorSummary,
    up: bool,
    zone_atr_mult: float = 0.5,
    fib_atr_mult: float = 0.25,
) -> str:
    zone_kind = "DEMAND" if up else "SUPPLY"
    margin = zone_atr_mult * atr
    for tf_name, tf in (("M15", m15), ("H1", h1)):
        for z in tf.supply_demand_zones:
            if z.kind == zone_kind and z.low - margin <= price <= z.high + margin:
                return f"{tf_name} {zone_kind.lower()} zone {z.low:.2f}-{z.high:.2f}"
    for tf_name, tf in (("M15", m15), ("H1", h1)):
        fib = tf.fib_levels
        if fib is not None and fib.direction == ("UP" if up else "DOWN"):
            lo_p, hi_p = sorted((fib.level_382, fib.level_618))
            if lo_p - fib_atr_mult * atr <= price <= hi_p + fib_atr_mult * atr:
                return f"{tf_name} fib 38.2-61.8% pull-back zone"
    return ""


def _collect_triggers(m15: IndicatorSummary, h1: IndicatorSummary, up: bool) -> list[str]:
    names: list[str] = []
    for tf in (m15, h1):
        p = tf.patterns
        if up:
            if p.bullish_engulfing:
                names.append("bullish_engulfing")
            if p.hammer_pin_bar:
                names.append("hammer_pin_bar")
            if p.breakout_up:
                names.append("breakout_up")
            if p.structure_break == "BULLISH_BOS":
                names.append("BULLISH_BOS")
        else:
            if p.bearish_engulfing:
                names.append("bearish_engulfing")
            if p.shooting_star:
                names.append("shooting_star")
            if p.breakout_down:
                names.append("breakout_down")
            if p.structure_break == "BEARISH_BOS":
                names.append("BEARISH_BOS")
    return sorted(set(names))


def _score_side(side: Direction, price: float, m15: IndicatorSummary, h1: IndicatorSummary) -> SideScore:
    up = side == Direction.BUY
    tag = "BUY" if up else "SELL"
    want_bias = "BULLISH" if up else "BEARISH"
    out = SideScore(direction=side)
    atr = m15.atr_14

    # 1) H1 trend (30)
    aligned = (price > h1.ema_50 > h1.ema_200) if up else (price < h1.ema_50 < h1.ema_200)
    bias_ok = h1.trend_bias == want_bias
    if aligned and bias_ok:
        out.score += 30
        out.reasons.append(f"H1 trend fully aligned for {tag} (price/EMA50/EMA200 + bias)")
    elif aligned or bias_ok:
        out.score += 15
        out.reasons.append(f"H1 trend partly aligned for {tag}")
    out.trend_ok = aligned or bias_ok

    # 2) M15 alignment (20)
    pts = 0
    if m15.trend_bias == want_bias:
        pts += 12
    if (price > m15.ema_50) if up else (price < m15.ema_50):
        pts += 8
    if pts:
        out.score += pts
        out.reasons.append(f"M15 alignment {pts}/20")

    # 3) RSI (10) + exhaustion veto
    rsi = m15.rsi_14
    if up:
        if 40 <= rsi <= 65:
            out.score += 10
            out.reasons.append(f"M15 RSI {rsi:.0f} healthy")
        elif 65 < rsi <= 72:
            out.score += 5
        out.exhausted = rsi > 78
    else:
        if 35 <= rsi <= 60:
            out.score += 10
            out.reasons.append(f"M15 RSI {rsi:.0f} healthy")
        elif 28 <= rsi < 35:
            out.score += 5
        out.exhausted = rsi < 22

    # 4) Key-level location (20)
    loc = _find_key_level(price, atr, m15, h1, up)
    if loc:
        out.score += 20
        out.location = loc
        out.reasons.append(f"Price at key level: {loc}")

    # 5) Trigger (20)
    out.patterns = _collect_triggers(m15, h1, up)
    if out.patterns:
        out.trigger = True
        out.score += 20
        out.reasons.append("Trigger: " + ", ".join(out.patterns))
    return out


def _score_option_sell_side(side: Direction, price: float, m15: IndicatorSummary, h1: IndicatorSummary) -> SideScore:
    """Option-selling oriented scoring: favors H1 trend protection + key-level rejections."""
    up = side == Direction.BUY
    opt_tag = "PE SELL (BULL)" if up else "CE SELL (BEAR)"
    want_bias = "BULLISH" if up else "BEARISH"
    out = SideScore(direction=side)
    atr = m15.atr_14

    # 1) H1 trend protection (30)
    aligned = (price > h1.ema_50 > h1.ema_200) if up else (price < h1.ema_50 < h1.ema_200)
    bias_ok = h1.trend_bias == want_bias
    if aligned and bias_ok:
        out.score += 30
        out.reasons.append(f"H1 trend protects {opt_tag}")
    elif aligned or bias_ok:
        out.score += 15
        out.reasons.append(f"H1 trend partly supports {opt_tag}")
    out.trend_ok = aligned or bias_ok

    # 2) M15 structure alignment (15)
    pts = (9 if m15.trend_bias == want_bias else 0) + (6 if ((price > m15.ema_50) if up else (price < m15.ema_50)) else 0)
    if pts:
        out.score += pts
        out.reasons.append(f"M15 alignment {pts}/15")

    # 3) M15 RSI sweet-spot (10) + two-sided extreme veto
    rsi = m15.rsi_14
    if up:
        if 40 <= rsi <= 65:
            out.score += 10
        elif 35 <= rsi < 40:
            out.score += 5
    else:
        if 35 <= rsi <= 60:
            out.score += 10
        elif 60 < rsi <= 65:
            out.score += 5
    out.exhausted = rsi > 75 or rsi < 25

    # 4) Key-level rejection / Fib pull-back zone (25)
    loc = _find_key_level(price, atr, m15, h1, up, zone_atr_mult=0.6, fib_atr_mult=0.3)
    if loc:
        out.score += 25
        out.location = loc
        out.reasons.append(f"Rejection/support at {loc}")

    # 5) Rejection/BOS trigger (20) vs breakout-only (12)
    out.patterns = _collect_triggers(m15, h1, up)
    if out.patterns:
        out.trigger = True
        rejection_set = {"bullish_engulfing", "hammer_pin_bar", "BULLISH_BOS", "bearish_engulfing", "shooting_star", "BEARISH_BOS"}
        has_rej = any(p in rejection_set for p in out.patterns)
        out.score += 20 if has_rej else 12
        out.reasons.append("Trigger: " + ", ".join(out.patterns))
    return out


def _finalize_assessment(
    buy: SideScore,
    sell: SideScore,
    price: float,
    m15: IndicatorSummary,
    h1: IndicatorSummary,
    settings: RulesSettings,
    vol_veto_reason: str = "",
) -> TechAssessment:
    bias = {"BULLISH": Sentiment.BULLISH, "BEARISH": Sentiment.BEARISH}.get(h1.trend_bias, Sentiment.NEUTRAL)
    best = buy if buy.score > sell.score else sell

    if buy.score == sell.score:
        direction, quality = Direction.NONE, SetupQuality.LOW
    elif (
        best.score >= settings.rules_min_score
        and best.trigger
        and best.trend_ok
        and not best.exhausted
        and not vol_veto_reason
    ):
        direction, quality = best.direction, SetupQuality.HIGH
    elif best.score >= MEDIUM_SCORE:
        direction, quality = best.direction, SetupQuality.MEDIUM
    else:
        direction, quality = Direction.NONE, SetupQuality.LOW

    reasons = list(best.reasons)
    if direction != Direction.NONE and quality != SetupQuality.HIGH:
        if not best.trigger:
            reasons.append("No candle/structure trigger yet")
        if not best.trend_ok:
            reasons.append("H1 trend not aligned")
        if best.exhausted:
            reasons.append("RSI exhausted")
        if vol_veto_reason:
            reasons.append(vol_veto_reason)
        if best.score < settings.rules_min_score:
            reasons.append(f"Score {best.score} < required {settings.rules_min_score}")

    stop_atr = _structural_stop_atr(best.direction, price, m15, settings.rules_stop_atr)
    target_atr = round(max(settings.rules_target_atr, stop_atr * (settings.min_reward_risk_ratio + 0.2)), 2)
    return TechAssessment(
        direction=direction,
        score=best.score,
        quality=quality,
        reasons=reasons,
        patterns=best.patterns,
        location=best.location,
        stop_atr=stop_atr,
        target_atr=target_atr,
        bias=bias,
        buy_score=buy.score,
        sell_score=sell.score,
    )


def _structural_stop_atr(side: Direction, price: float, m15: IndicatorSummary, base: float) -> float:
    """Widen the stop to sit just beyond the nearest swing, capped at max(base, 2.5) ATR."""
    atr = m15.atr_14
    if atr <= 0:
        return base
    if side == Direction.BUY:
        levels = [s.price for s in m15.swing_lows if s.price < price]
        dist = (price - max(levels)) / atr + 0.2 if levels else base
    else:
        levels = [s.price for s in m15.swing_highs if s.price > price]
        dist = (min(levels) - price) / atr + 0.2 if levels else base
    return round(min(max(base, dist), max(base, 2.5)), 2)


def evaluate_technical(snapshot: MarketSnapshot, settings: RulesSettings) -> TechAssessment:
    """Pure function: score both directions and decide the quality of the best one."""
    m15, h1 = snapshot.m15_indicators, snapshot.h1_indicators
    price = (snapshot.tick.bid + snapshot.tick.ask) / 2.0
    bias = {"BULLISH": Sentiment.BULLISH, "BEARISH": Sentiment.BEARISH}.get(h1.trend_bias, Sentiment.NEUTRAL)

    if m15.atr_14 <= 0:
        return TechAssessment(Direction.NONE, 0, SetupQuality.LOW, ["ATR unavailable"], [], "", 0.0, 0.0, bias, 0, 0)

    buy = _score_side(Direction.BUY, price, m15, h1)
    sell = _score_side(Direction.SELL, price, m15, h1)
    return _finalize_assessment(buy, sell, price, m15, h1, settings)


def evaluate_option_sell(snapshot: MarketSnapshot, settings: RulesSettings) -> TechAssessment:
    """Option-selling technical assessment with volatility compression/spike veto."""
    m15, h1 = snapshot.m15_indicators, snapshot.h1_indicators
    price = (snapshot.tick.bid + snapshot.tick.ask) / 2.0
    bias = {"BULLISH": Sentiment.BULLISH, "BEARISH": Sentiment.BEARISH}.get(h1.trend_bias, Sentiment.NEUTRAL)

    if m15.atr_14 <= 0:
        return TechAssessment(Direction.NONE, 0, SetupQuality.LOW, ["ATR unavailable"], [], "", 0.0, 0.0, bias, 0, 0)

    vol_veto = ""
    if m15.atr_ratio < settings.min_atr_ratio:
        vol_veto = f"Low-ATR squeeze ({m15.atr_ratio:.2f} < {settings.min_atr_ratio:.2f})"
    elif m15.atr_ratio > settings.max_atr_ratio:
        vol_veto = f"Volatility spike ({m15.atr_ratio:.2f} > {settings.max_atr_ratio:.2f})"

    buy = _score_option_sell_side(Direction.BUY, price, m15, h1)
    sell = _score_option_sell_side(Direction.SELL, price, m15, h1)
    return _finalize_assessment(buy, sell, price, m15, h1, settings, vol_veto_reason=vol_veto)


def assessment_to_report(a: TechAssessment) -> TechnicalAnalystReport:
    return TechnicalAnalystReport(
        technical_bias=a.bias,
        setup_quality=a.quality,
        pattern_detected=", ".join(a.patterns) if a.patterns else "NONE",
        key_level_reaction=a.location or "No key-level interaction",
        suggested_direction=a.direction,
        suggested_stop_distance_atr=a.stop_atr,
        suggested_target_distance_atr=a.target_atr,
    )


class RuleTechnicalAnalyst:
    def __init__(self, settings: RulesSettings) -> None:
        self._settings = settings

    def analyze(self, snapshot: MarketSnapshot) -> tuple[TechnicalAnalystReport, AgentCallResult]:
        started = time.perf_counter()
        a = evaluate_technical(snapshot, self._settings)
        report = assessment_to_report(a)
        notes = [f"score BUY={a.buy_score} SELL={a.sell_score}", *a.reasons]
        return report, _result("technical_analyst", started, report, notes)


# --------------------------------------------------------------------------------------
# Agent 3 (rules): trade construction
# --------------------------------------------------------------------------------------
class RuleStrategyOfficer:
    """Builds entry/SL/TP from ATR and runs the same guardrails as the AI officer."""

    def __init__(self, settings: RulesSettings, sell_pro: bool = False) -> None:
        self._settings = settings
        self._sell_pro = sell_pro

    def decide(
        self,
        snapshot: MarketSnapshot,
        news_report: NewsAnalystReport,
        tech_report: TechnicalAnalystReport | None,
        risk_summary: dict[str, Any],
        learning_notes: list[LearningNote],
        decision_id: str,
    ) -> tuple[StrategyDecision, AgentCallResult]:
        started = time.perf_counter()
        a = evaluate_option_sell(snapshot, self._settings) if self._sell_pro else evaluate_technical(snapshot, self._settings)
        rule_tech = assessment_to_report(a)

        if a.direction == Direction.NONE or a.quality != SetupQuality.HIGH:
            reasons = [
                f"Rules: no HIGH-quality setup (BUY {a.buy_score} / SELL {a.sell_score}, need {self._settings.rules_min_score})"
            ]
            reasons += a.reasons[:2]
            decision = StrategyDecision(
                setup_found=False,
                direction=Direction.NONE,
                confidence_score=0,
                rationale=reasons,
                invalidation_reason="No rule-based setup",
                decision_id=decision_id,
            )
            return decision, _result("strategy_officer", started, decision, reasons)

        digits = snapshot.symbol_spec.digits
        atr = snapshot.m15_indicators.atr_14
        buy = a.direction == Direction.BUY
        entry = snapshot.tick.ask if buy else snapshot.tick.bid
        sign = 1 if buy else -1
        sl = round(entry - sign * a.stop_atr * atr, digits)
        tp = round(entry + sign * a.target_atr * atr, digits)
        entry = round(entry, digits)

        proposal = StrategyDecision(
            setup_found=True,
            direction=a.direction,
            entry=entry,
            stop_loss=sl,
            take_profit=tp,
            confidence_score=min(100, a.score),
            rationale=[f"Rules score {a.score}/100 for {a.direction.value}", *a.reasons][:5],
            invalidation_reason=f"Price closes beyond stop-loss {sl}",
            decision_id=decision_id,
        )
        decision = enforce_strategy_rules(
            decision=proposal,
            news_report=news_report,
            tech_report=rule_tech,
            min_rr=self._settings.min_reward_risk_ratio,
            decision_id=decision_id,
        )
        return decision, _result("strategy_officer", started, decision, decision.rationale)


# --------------------------------------------------------------------------------------
# Causal multi-timeframe candle adapter for Treemurti Algo (live & backtest)
# --------------------------------------------------------------------------------------
def _wilder_rsi(close: pd.Series, length: int) -> np.ndarray:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_g = gain.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()
    avg_l = loss.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()
    rs = avg_g / avg_l.replace(0.0, np.nan)
    val = 100.0 - (100.0 / (1.0 + rs))
    val = np.where((avg_l == 0) & (avg_g > 0), 100.0, np.where((avg_l == 0) & (avg_g == 0), 50.0, val))
    return pd.Series(val, index=close.index).fillna(50.0).to_numpy(dtype=float)


def _wilder_atr(df: pd.DataFrame, length: int) -> np.ndarray:
    high, low, close = df["high"], df["low"], df["close"]
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / length, adjust=False).mean().fillna(0.0).to_numpy(dtype=float)


def _infer_base_minutes(df: pd.DataFrame) -> int:
    if "time" not in df or len(df) < 2:
        return 5
    diffs = pd.to_datetime(df["time"]).diff().dropna().dt.total_seconds() / 60.0
    pos = diffs[diffs > 0]
    return max(1, int(round(float(pos.median())))) if not pos.empty else 5


def _to_ns(dt_values: Any) -> np.ndarray:
    return pd.DatetimeIndex(dt_values).as_unit("ns").asi8


def _resample_causal(df: pd.DataFrame, target_minutes: int, base_minutes: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Resample OHLCV to `target_minutes` and return (htf_df, close_timestamps_ns)."""
    n = len(df)
    if n == 0:
        return df.copy(), np.array([], dtype=np.int64)

    if "time" in df:
        times = pd.to_datetime(df["time"])
        if base_minutes >= target_minutes:
            out = df[["open", "high", "low", "close"]].copy()
            if "volume" in df:
                out["volume"] = df["volume"]
            close_ts = _to_ns(times + pd.Timedelta(minutes=base_minutes))
            return out.reset_index(drop=True), close_ts

        work = df[["open", "high", "low", "close"]].copy()
        work["volume"] = df["volume"] if "volume" in df else 0
        work.index = times
        rule = f"{target_minutes}min"
        agg = work.resample(rule, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
        )
        agg = agg.dropna(subset=["open", "high", "low", "close"])
        close_ts = _to_ns(agg.index + pd.Timedelta(minutes=target_minutes))
        return agg.reset_index(drop=True), close_ts

    step = max(1, target_minutes // max(1, base_minutes))
    groups = np.arange(n) // step
    work = df[["open", "high", "low", "close"]].copy()
    work["_g"] = groups
    agg = work.groupby("_g", sort=True).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    close_idx = (np.arange(len(agg)) + 1) * step - 1
    return agg.reset_index(drop=True), close_idx.astype(np.int64)


def _precompute_tf_summaries(tf_df: pd.DataFrame, cfg: RulesSettings) -> list[IndicatorSummary]:
    """Precompute causal IndicatorSummary per bar on a single timeframe DataFrame."""
    n = len(tf_df)
    if n == 0:
        return []

    o = tf_df["open"].to_numpy(dtype=float)
    h = tf_df["high"].to_numpy(dtype=float)
    l = tf_df["low"].to_numpy(dtype=float)
    c = tf_df["close"].to_numpy(dtype=float)
    close_s = tf_df["close"].astype(float)

    ema20 = close_s.ewm(span=20, adjust=False).mean().to_numpy(dtype=float)
    ema50 = close_s.ewm(span=cfg.ema_fast, adjust=False).mean().to_numpy(dtype=float)
    ema200 = close_s.ewm(span=cfg.ema_slow, adjust=False).mean().to_numpy(dtype=float)
    rsi = _wilder_rsi(close_s, cfg.rsi_length)
    atr = _wilder_atr(tf_df, cfg.atr_length)

    k = cfg.swing_lookback
    bo_n = cfg.breakout_lookback
    swing_highs: list[SwingLevel] = []
    swing_lows: list[SwingLevel] = []
    zones: list[SupplyDemandZone] = []
    summaries: list[IndicatorSummary] = []

    for i in range(n):
        p = i - k
        if p >= k:
            win_h = h[p - k : p + k + 1]
            win_l = l[p - k : p + k + 1]
            if h[p] == np.max(win_h) and h[p] > np.max(h[p + 1 : p + k + 1]):
                swing_highs.append(SwingLevel(price=float(h[p]), bar_index=p))
            if l[p] == np.min(win_l) and l[p] < np.min(l[p + 1 : p + k + 1]):
                swing_lows.append(SwingLevel(price=float(l[p]), bar_index=p))

        # Causal supply/demand zone detection on impulsive candles
        if i >= 1 and atr[i] > 0:
            body = c[i] - o[i]
            if body > 1.2 * atr[i]:
                base_idx = i - 1
                zones.append(SupplyDemandZone(kind="DEMAND", low=float(l[base_idx]), high=float(h[base_idx])))
            elif -body > 1.2 * atr[i]:
                base_idx = i - 1
                zones.append(SupplyDemandZone(kind="SUPPLY", low=float(l[base_idx]), high=float(h[base_idx])))
            if len(zones) > 10:
                zones = zones[-10:]

        # Trend bias from EMA20/EMA50 + recent swing structure
        bias = "NEUTRAL"
        if ema20[i] > ema50[i] and c[i] > ema20[i]:
            if len(swing_lows) < 2 or swing_lows[-1].price >= swing_lows[-2].price:
                bias = "BULLISH"
        elif ema20[i] < ema50[i] and c[i] < ema20[i]:
            if len(swing_highs) < 2 or swing_highs[-1].price <= swing_highs[-2].price:
                bias = "BEARISH"

        # Fib 38.2%-61.8% pullback from latest confirmed swing pair
        fib: FibLevels | None = None
        if swing_highs and swing_lows:
            last_hi, last_lo = swing_highs[-1], swing_lows[-1]
            span = last_hi.price - last_lo.price
            if span > 0:
                if last_hi.bar_index > last_lo.bar_index:
                    fib = FibLevels(
                        direction="UP",
                        level_382=float(last_hi.price - 0.382 * span),
                        level_618=float(last_hi.price - 0.618 * span),
                    )
                else:
                    fib = FibLevels(
                        direction="DOWN",
                        level_382=float(last_lo.price + 0.382 * span),
                        level_618=float(last_lo.price + 0.618 * span),
                    )

        # Candlestick + breakout + BOS triggers on bar i
        pat = CandlePatterns()
        rng = h[i] - l[i]
        body_abs = abs(c[i] - o[i])
        if i >= 1 and rng > 0:
            prev_bear = c[i - 1] < o[i - 1]
            prev_bull = c[i - 1] > o[i - 1]
            curr_bull = c[i] > o[i]
            curr_bear = c[i] < o[i]
            if prev_bear and curr_bull and o[i] <= c[i - 1] and c[i] >= o[i - 1] and body_abs > abs(c[i - 1] - o[i - 1]):
                pat.bullish_engulfing = True
            if prev_bull and curr_bear and o[i] >= c[i - 1] and c[i] <= o[i - 1] and body_abs > abs(c[i - 1] - o[i - 1]):
                pat.bearish_engulfing = True

            upper_wick = h[i] - max(o[i], c[i])
            lower_wick = min(o[i], c[i]) - l[i]
            if lower_wick >= 2.0 * max(body_abs, 1e-6) and upper_wick <= 0.35 * rng and c[i] >= l[i] + 0.6 * rng:
                pat.hammer_pin_bar = True
            if upper_wick >= 2.0 * max(body_abs, 1e-6) and lower_wick <= 0.35 * rng and c[i] <= h[i] - 0.6 * rng:
                pat.shooting_star = True

        if i >= bo_n:
            if c[i] > np.max(h[i - bo_n : i]):
                pat.breakout_up = True
            if c[i] < np.min(l[i - bo_n : i]):
                pat.breakout_down = True

        if i >= 1:
            if swing_highs and c[i] > swing_highs[-1].price and c[i - 1] <= swing_highs[-1].price:
                pat.structure_break = "BULLISH_BOS"
            elif swing_lows and c[i] < swing_lows[-1].price and c[i - 1] >= swing_lows[-1].price:
                pat.structure_break = "BEARISH_BOS"

        mean_atr = float(np.mean(atr[max(0, i - 19) : i + 1]))
        atr_ratio = float(atr[i] / mean_atr) if mean_atr > 0 else 1.0
        summaries.append(
            IndicatorSummary(
                ema_50=float(ema50[i]),
                ema_200=float(ema200[i]),
                rsi_14=float(rsi[i]),
                atr_14=float(atr[i]),
                trend_bias=bias,
                supply_demand_zones=list(zones[-5:]),
                fib_levels=fib,
                patterns=pat,
                swing_highs=list(swing_highs[-5:]),
                swing_lows=list(swing_lows[-5:]),
                atr_ratio=atr_ratio,
            )
        )
    return summaries


def rules_cfg_for_mode(mode: str, base_cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return effective rules_engine config for a strategy mode."""
    if mode == "rules_opt_sell":
        return {**DEFAULT_OPT_SELL_CFG, **(base_cfg or {})}
    cfg = dict(base_cfg or {})
    if mode in ("rules_3m_15m", "rules_3m_15m_buy"):
        cfg["entry_tf"] = 3
        cfg["trend_tf"] = 15
    return cfg


def rules_engine_signals(
    df: pd.DataFrame,
    rules_cfg: dict[str, Any] | None = None,
    news_context: NewsContext | None = None,
    sell_pro: bool = False,
) -> list[str]:
    """Return causal per-bar ('BULL'|'BEAR'|'NEUTRAL') signals using RuleStrategyOfficer."""
    signals, _ = evaluate_rules_series(df, rules_cfg=rules_cfg, news_context=news_context, sell_pro=sell_pro)
    return signals


def evaluate_rules_series(
    df: pd.DataFrame,
    rules_cfg: dict[str, Any] | None = None,
    news_context: NewsContext | None = None,
    sell_pro: bool = False,
) -> tuple[list[str], list[TechAssessment | None]]:
    """Evaluate the rule-based multi-TF strategy causally on every bar of `df`."""
    n = len(df)
    if n == 0:
        return [], []

    settings = RulesSettings.from_dict(rules_cfg)
    base_mins = _infer_base_minutes(df)
    m15_df, m15_close_ts = _resample_causal(df, settings.entry_tf, base_mins)
    h1_df, h1_close_ts = _resample_causal(df, settings.trend_tf, base_mins)

    m15_sums = _precompute_tf_summaries(m15_df, settings)
    h1_sums = _precompute_tf_summaries(h1_df, settings)
    if not m15_sums or not h1_sums:
        return ["NEUTRAL"] * n, [None] * n

    if "time" in df:
        base_close_ts = _to_ns(pd.to_datetime(df["time"]) + pd.Timedelta(minutes=base_mins))
    else:
        base_close_ts = np.arange(n, dtype=np.int64)

    news_analyst = RuleNewsAnalyst(settings)
    news_report, _ = news_analyst.analyze(news_context or NewsContext())
    officer = RuleStrategyOfficer(settings, sell_pro=sell_pro)

    closes = df["close"].to_numpy(dtype=float)
    signals: list[str] = []
    assessments: list[TechAssessment | None] = []

    for i in range(n):
        m_idx = int(np.searchsorted(m15_close_ts, base_close_ts[i], side="right")) - 1
        h_idx = int(np.searchsorted(h1_close_ts, base_close_ts[i], side="right")) - 1
        if m_idx < 0 or h_idx < 0:
            signals.append("NEUTRAL")
            assessments.append(None)
            continue

        px = float(closes[i])
        snap = MarketSnapshot(
            tick=TickQuote(bid=px, ask=px),
            m15_indicators=m15_sums[m_idx],
            h1_indicators=h1_sums[h_idx],
        )
        assessment = evaluate_option_sell(snap, settings) if sell_pro else evaluate_technical(snap, settings)
        decision, _ = officer.decide(snap, news_report, None, {}, [], f"bar-{i}")
        if decision.setup_found and decision.direction == Direction.BUY:
            signals.append("BULL")
        elif decision.setup_found and decision.direction == Direction.SELL:
            signals.append("BEAR")
        else:
            signals.append("NEUTRAL")
        assessments.append(assessment)

    return signals, assessments
