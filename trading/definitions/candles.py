"""Candle data, geometry, archetypes, and trading-side interpretations.

OHLC values produce exact candle geometry. Mapping geometry and ordered
intrabar price movement to one of the 16 visual archetypes is intentionally
deferred until the fuzzy shapes have been calibrated.
"""

from dataclasses import dataclass
from enum import Enum
from math import isfinite


@dataclass
class Candle:
    """A single market candle represented by open, high, low, and close."""

    open: float
    high: float
    low: float
    close: float


def validate_ohlc(candle: Candle) -> None:
    """Reject missing prices and impossible wick bounds before comparisons."""
    if not all(isfinite(p) for p in (candle.open, candle.high, candle.low, candle.close)):
        raise ValueError("OHLC prices must be finite")
    if not (candle.low <= candle.open <= candle.high
            and candle.low <= candle.close <= candle.high):
        raise ValueError("OHLC body outside candle range")


@dataclass
class CandleGeometry:
    """Normalized measurements that describe a candle's shape."""

    body_ratio: float
    upper_wick_ratio: float
    lower_wick_ratio: float
    open_position: float
    close_position: float


@dataclass
class CandleControl:
    """Raw measurements of where price closed inside the candle range."""

    buyer_control: float
    seller_control: float
    buyer_control_ratio: float
    seller_control_ratio: float
    control_score: float


class CandleSide(Enum):
    """The direction of the candle body, also called its color."""

    BULLISH = "bullish"
    BEARISH = "bearish"
    DOJI = "doji"


class Advantage(Enum):
    """Which market side clearly prevailed within the candle archetype.

    Advantage is context for a future strategy, not a BUY or SELL signal.
    Strategies must combine it with information such as market structure,
    support and resistance, ranges, breakouts, and retests.
    """

    BUYER = "buyer"
    SELLER = "seller"
    NONE = "none"


class TrendStatus(Enum):
    """Whether a known candle archetype shows a clear side advantage."""

    TREND = "trend"
    NON_TREND = "non_trend"


class CandleType(Enum):
    """The 16 currently defined visual/fuzzy candle archetypes."""

    BULL_1 = "bull_1"
    BULL_2 = "bull_2"
    BULL_3 = "bull_3"
    BULL_4 = "bull_4"
    BULL_5 = "bull_5"
    BULL_6 = "bull_6"
    BULL_7 = "bull_7"
    BULL_8 = "bull_8"

    BEAR_1 = "bear_1"
    BEAR_2 = "bear_2"
    BEAR_3 = "bear_3"
    BEAR_4 = "bear_4"
    BEAR_5 = "bear_5"
    BEAR_6 = "bear_6"
    BEAR_7 = "bear_7"
    BEAR_8 = "bear_8"


@dataclass(frozen=True)
class CandleTypeInterpretation:
    """Course meaning attached to a known candle archetype."""

    candle_type: CandleType
    advantage: Advantage
    trend_status: TrendStatus


_ADVANTAGE_BY_CANDLE_TYPE: dict[CandleType, Advantage] = {
    CandleType.BULL_1: Advantage.BUYER,
    CandleType.BULL_2: Advantage.BUYER,
    CandleType.BULL_3: Advantage.BUYER,
    CandleType.BULL_4: Advantage.SELLER,
    CandleType.BULL_5: Advantage.BUYER,
    CandleType.BULL_6: Advantage.NONE,
    CandleType.BULL_7: Advantage.NONE,
    CandleType.BULL_8: Advantage.NONE,
    CandleType.BEAR_1: Advantage.SELLER,
    CandleType.BEAR_2: Advantage.SELLER,
    CandleType.BEAR_3: Advantage.SELLER,
    CandleType.BEAR_4: Advantage.SELLER,
    CandleType.BEAR_5: Advantage.BUYER,
    CandleType.BEAR_6: Advantage.NONE,
    CandleType.BEAR_7: Advantage.NONE,
    CandleType.BEAR_8: Advantage.NONE,
}


def get_geometry(candle: Candle) -> CandleGeometry:
    """Calculate normalized candle geometry directly from OHLC values.

    The ratios describe candle shape independently of its absolute price size,
    which allows equally shaped candles at different price scales to be
    compared. A zero-range candle has no measurable body or wicks; its open
    and close use the neutral midpoint because no position within the range
    exists.
    """

    total_range = candle.high - candle.low
    if total_range == 0:
        return CandleGeometry(
            body_ratio=0.0,
            upper_wick_ratio=0.0,
            lower_wick_ratio=0.0,
            open_position=0.5,
            close_position=0.5,
        )

    body = abs(candle.close - candle.open)
    upper_wick = candle.high - max(candle.open, candle.close)
    lower_wick = min(candle.open, candle.close) - candle.low

    return CandleGeometry(
        body_ratio=body / total_range,
        upper_wick_ratio=upper_wick / total_range,
        lower_wick_ratio=lower_wick / total_range,
        open_position=(candle.open - candle.low) / total_range,
        close_position=(candle.close - candle.low) / total_range,
    )


def get_control(candle: Candle) -> CandleControl:
    """Measure how much of the candle range is retained around the close.

    Buyer control is the range below the close and seller control is the range
    above it. These closing-position measurements are distinct from total
    intrabar buyer/seller movement. The score remains uninterpreted: this
    function applies no advantage classification or thresholds.
    """

    total_range = candle.high - candle.low
    if total_range == 0:
        return CandleControl(
            buyer_control=0.0,
            seller_control=0.0,
            buyer_control_ratio=0.5,
            seller_control_ratio=0.5,
            control_score=0.0,
        )

    buyer_control = candle.close - candle.low
    seller_control = candle.high - candle.close

    return CandleControl(
        buyer_control=buyer_control,
        seller_control=seller_control,
        buyer_control_ratio=buyer_control / total_range,
        seller_control_ratio=seller_control / total_range,
        control_score=(buyer_control - seller_control) / total_range,
    )


def get_side(candle: Candle) -> CandleSide:
    """Return bullish/阳线, bearish/阴线, or doji from open and close.

    Candle side (or color) does not automatically identify which market side
    had the advantage; wick rejection and the full archetype also matter.
    """

    if candle.close > candle.open:
        return CandleSide.BULLISH
    if candle.close < candle.open:
        return CandleSide.BEARISH
    return CandleSide.DOJI


def get_advantage(candle_type: CandleType) -> Advantage:
    """Return the defined market advantage for a candle archetype."""

    return _ADVANTAGE_BY_CANDLE_TYPE[candle_type]


def get_trend_status(candle_type: CandleType) -> TrendStatus:
    """Return trend status from the known archetype's side advantage."""

    if get_advantage(candle_type) is Advantage.NONE:
        return TrendStatus.NON_TREND
    return TrendStatus.TREND


def interpret_candle_type(
    candle_type: CandleType,
) -> CandleTypeInterpretation:
    """Return the complete course interpretation of a known archetype."""

    return CandleTypeInterpretation(
        candle_type=candle_type,
        advantage=get_advantage(candle_type),
        trend_status=get_trend_status(candle_type),
    )


def is_trend_candle(candle_type: CandleType) -> bool:
    """Return whether a known candle archetype has a clear advantage."""

    return get_trend_status(candle_type) is TrendStatus.TREND


def classify_candle(candle: Candle) -> CandleType:
    """Classify a candle once the visual/fuzzy archetypes are calibrated.

    Exact percentage cutoffs are deliberately not guessed here. A future
    calibrated or learned classifier may combine exact ``CandleGeometry``
    measurements with ordered intrabar price movement and map that evidence
    to a ``CandleType``.
    """

    raise NotImplementedError(
        "Candle classification is unavailable until the visual/fuzzy "
        "archetypes have been calibrated."
    )
