"""Lesson 6.3 checklist on a caller-selected trend, correction and closed bars."""

from collections.abc import Sequence

from .candles import Advantage, Candle, validate_ohlc
from .market_structure import MarketState


def confirms_double_doji(
    *,
    trend: MarketState,
    simple_pullback: bool,
    near_ema20: bool,
    cluster: Sequence[Candle],
    breakout: Candle,
    breakout_advantage: Advantage,
) -> bool:
    """Check an annotated DD, without inferring a trade or an EMA tolerance.

    Supply the whole consecutive group of qualified dojis/variants with
    comparable extremes, then the completed candidate bar. The caller judges
    the clear trend, clean correction, proximity and breakout advantage.
    """
    if not isinstance(trend, MarketState) or not isinstance(breakout_advantage, Advantage):
        raise ValueError("expected a market state and breakout advantage")
    if not isinstance(simple_pullback, bool) or not isinstance(near_ema20, bool):
        raise ValueError("pullback and EMA assessments must be explicit booleans")
    for candle in cluster:
        validate_ohlc(candle)
    validate_ohlc(breakout)
    if not (simple_pullback and near_ema20 and 2 <= len(cluster) <= 5):
        return False
    if trend is MarketState.UPTREND:
        return (breakout_advantage is Advantage.BUYER
                and breakout.high > max(bar.high for bar in cluster))
    if trend is MarketState.DOWNTREND:
        return (breakout_advantage is Advantage.SELLER
                and breakout.low < min(bar.low for bar in cluster))
    return False
