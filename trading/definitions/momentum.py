"""Chapter 8 price geometry and the separate annotated momentum exercise."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from math import inf

from .candles import Candle, validate_ohlc
from .market_structure import MarketState


class GapKind(Enum):
    ADJACENT = 1
    FVG = 2


@dataclass(frozen=True)
class PriceZone:
    """Original limits, even after a partial fill. Index is window-relative."""

    kind: GapKind
    formed_at: int
    direction: MarketState
    lower: float
    upper: float


def find_unfilled_zones(candles: Sequence[Candle]) -> tuple[PriceZone, ...]:
    """Return geometrical candidates still open at the supplied window end.

    Supply consecutive closed bars in chronological order up to the decision
    time. A later wick reaching the far boundary counts as a full fill.
    Displacement, location and relevance are separate judgments.
    """
    for candle in candles:
        validate_ohlc(candle)

    zones = []
    # At each formation bar, the extrema cover only the later bars.
    later_low, later_high = inf, -inf
    for end in range(len(candles) - 1, 0, -1):
        last = candles[end]
        for kind in (GapKind.FVG, GapKind.ADJACENT):
            if end < kind.value:
                continue
            first = candles[end - kind.value]
            if last.low > first.high and later_low > first.high:
                zones.append(PriceZone(kind, end, MarketState.UPTREND, first.high, last.low))
            elif last.high < first.low and later_high < first.low:
                zones.append(PriceZone(kind, end, MarketState.DOWNTREND, last.high, first.low))
        later_low = min(later_low, last.low)
        later_high = max(later_high, last.high)
    return tuple(reversed(zones))


class Overlap(Enum):
    HEAVY_OR_UNCLEAR = 0
    LIGHT = 2
    MINIMAL = 3


@dataclass(frozen=True)
class MomentumScore:
    trend: int
    imbalance: int
    overlap: int
    background: int

    @property
    def total(self) -> int:
        return self.trend + self.imbalance + self.overlap + self.background


def score_momentum(
    *,
    bars: int,
    large_trend_bars: int | None,
    aligned_trend_bars: int | None,
    effective_pullbacks: int | None,
    complex_pullbacks: int | None,
    valid_unfilled: int,
    overlap: Overlap,
    in_range: bool | None,
) -> MomentumScore:
    """Apply 8.7 to one selected move. None denotes a judgment marked unclear.

    Supply one count of effective, still-open imbalances from the selected
    family. Never add raw FVG and adjacent-gap counts. For the usual 8.6
    workflow, check the background before deciding whether to score at all.
    """
    if type(bars) is not int or bars <= 0:
        raise ValueError("bars must be a positive integer")
    for count in (large_trend_bars, aligned_trend_bars, effective_pullbacks, complex_pullbacks):
        if count is not None and (type(count) is not int or not 0 <= count <= bars):
            raise ValueError("annotation count outside the selected move")
    if type(valid_unfilled) is not int or not 0 <= valid_unfilled < bars:
        raise ValueError("invalid number of unfilled zones")
    if not isinstance(overlap, Overlap) or (in_range is not None and type(in_range) is not bool):
        raise ValueError("invalid overlap or background")

    trend = sum(count is not None and 2 * count > bars
                for count in (large_trend_bars, aligned_trend_bars))
    if effective_pullbacks is not None and effective_pullbacks <= 3:
        trend += 1
    if complex_pullbacks is not None and complex_pullbacks >= 2:
        trend -= 1
    return MomentumScore(trend, min(4, 2 * valid_unfilled), overlap.value, -2 if in_range else 0)
