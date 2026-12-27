"""Lesson 3 scale assessment over an explicitly selected chart and MACD evidence."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from math import isfinite


class RangeScale(Enum):
    SMALLER = "smaller"
    CURRENT = "current"
    LARGER = "larger"


class RangeScaleUnavailable(Enum):
    WINDOW_NOT_KNOWN = "window_not_known"
    NO_SAMPLES = "no_samples"
    NO_QUALIFIED_RETURNS = "no_qualified_returns"
    RETURN_EVIDENCE_OUTSIDE_WINDOW = "return_evidence_outside_window"
    RETURN_SAMPLE_UNAVAILABLE = "return_sample_unavailable"
    RETURN_JUDGMENT_UNRESOLVED = "return_judgment_unresolved"
    INCONSISTENT_RETURN_EVIDENCE = "inconsistent_return_evidence"


class ReturnDirection(Enum):
    FROM_ABOVE = "from_above"
    FROM_BELOW = "from_below"


class ZeroRelationship(Enum):
    ABOVE = "above"
    AT_ZERO = "at_zero"
    BELOW = "below"


class ZeroJudgment(Enum):
    SHORT_OF_ZERO = "short_of_zero"
    AT_OR_NEAR_ZERO = "at_or_near_zero"
    BEYOND_ZERO = "beyond_zero"


def _utc(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")
    return value.astimezone(timezone.utc)


def _validate_chart(instrument: str, timeframe: str) -> None:
    if not instrument.strip() or not timeframe.strip():
        raise ValueError("instrument and timeframe must be non-empty")


@dataclass(frozen=True)
class RangeScaleWindow:
    """One finished, caller-selected range on a reference chart, with inclusive edges."""

    instrument: str
    timeframe: str
    start: datetime
    end: datetime
    boundaries_known_at: datetime

    def __post_init__(self) -> None:
        _validate_chart(self.instrument, self.timeframe)
        for name in ("start", "end", "boundaries_known_at"):
            object.__setattr__(self, name, _utc(getattr(self, name), name))
        if self.start > self.end:
            raise ValueError("range start cannot follow range end")
        if self.end > self.boundaries_known_at:
            raise ValueError("the finished range cannot be known before its end")

    def contains(self, timestamp: datetime) -> bool:
        return self.start <= timestamp <= self.end


@dataclass(frozen=True)
class MACDSample:
    """One raw MACD-line value at its chart evidence time and actual availability time."""

    timestamp: datetime
    value: float
    available_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "timestamp", _utc(self.timestamp, "sample timestamp"))
        object.__setattr__(self, "available_at", _utc(self.available_at, "sample availability"))
        if self.available_at < self.timestamp:
            raise ValueError("sample availability cannot precede its timestamp")
        if isinstance(self.value, bool) or not isfinite(self.value):
            raise ValueError("MACD value must be finite")

    @property
    def zero_relationship(self) -> ZeroRelationship:
        if self.value > 0:
            return ZeroRelationship.ABOVE
        if self.value < 0:
            return ZeroRelationship.BELOW
        return ZeroRelationship.AT_ZERO


@dataclass(frozen=True)
class MACDSeries:
    """One supplied MACD line, identified by chart and any known provenance."""

    instrument: str
    timeframe: str
    samples: tuple[MACDSample, ...]
    source: str | None = None
    configuration: str | None = None

    def __post_init__(self) -> None:
        _validate_chart(self.instrument, self.timeframe)
        object.__setattr__(self, "samples", tuple(self.samples))
        if any(left.timestamp >= right.timestamp for left, right in zip(self.samples, self.samples[1:])):
            raise ValueError("MACD sample timestamps must be strictly increasing")


@dataclass(frozen=True)
class QualifiedReturn:
    """Caller-qualified return on this series and window.

    Evidence through is the latest market-data instant used to qualify the
    return. Knowledge time includes any later delay in observing that evidence
    or making the judgment.
    """

    timestamp: datetime
    direction: ReturnDirection
    known_at: datetime
    judgment: ZeroJudgment | None = None
    evidence_through: datetime = field(kw_only=True)

    def __post_init__(self) -> None:
        object.__setattr__(self, "timestamp", _utc(self.timestamp, "return timestamp"))
        object.__setattr__(self, "known_at", _utc(self.known_at, "return knowledge time"))
        object.__setattr__(
            self, "evidence_through", _utc(self.evidence_through, "return evidence end"),
        )
        if not self.timestamp <= self.evidence_through <= self.known_at:
            raise ValueError("return evidence end must be between its timestamp and knowledge time")
        if not isinstance(self.direction, ReturnDirection):
            raise ValueError("return direction must be explicit")
        if self.judgment is not None and not isinstance(self.judgment, ZeroJudgment):
            raise ValueError("invalid zero-axis judgment")


@dataclass(frozen=True)
class RangeScaleAssessment:
    """Immutable snapshot of the considered samples and annotations at one cutoff."""

    window: RangeScaleWindow
    as_of: datetime
    source: str | None
    configuration: str | None
    samples: tuple[MACDSample, ...]
    returns: tuple[QualifiedReturn, ...]
    controlling_returns: tuple[QualifiedReturn, ...]
    scale: RangeScale | None
    unavailable_reason: RangeScaleUnavailable | None
    known_at: datetime | None

    @property
    def minimum(self) -> MACDSample | None:
        return min(self.samples, key=lambda sample: sample.value, default=None)

    @property
    def maximum(self) -> MACDSample | None:
        return max(self.samples, key=lambda sample: sample.value, default=None)


_SCALE_ORDER = (RangeScale.SMALLER, RangeScale.CURRENT, RangeScale.LARGER)


@dataclass(frozen=True)
class _MeasuredReturn:
    qualification: QualifiedReturn
    sample: MACDSample

    @property
    def distance_on_approach_side(self) -> float:
        # A negative value represents an overshoot, whichever side the return began on.
        if self.qualification.direction is ReturnDirection.FROM_ABOVE:
            return self.sample.value
        return -self.sample.value

    @property
    def judgment_is_consistent(self) -> bool:
        judgment = self.qualification.judgment
        distance = self.distance_on_approach_side
        if self.qualification.known_at < self.sample.available_at:
            return False
        if judgment is ZeroJudgment.SHORT_OF_ZERO:
            return distance > 0
        if judgment is ZeroJudgment.BEYOND_ZERO:
            return distance < 0
        return True

    @property
    def scale(self) -> RangeScale | None:
        judgment = self.qualification.judgment
        if judgment is ZeroJudgment.SHORT_OF_ZERO:
            return RangeScale.SMALLER
        if judgment is ZeroJudgment.BEYOND_ZERO:
            return RangeScale.LARGER
        if judgment is ZeroJudgment.AT_OR_NEAR_ZERO or self.sample.value == 0:
            return RangeScale.CURRENT
        return None


def _controlling_returns(
    samples: tuple[MACDSample, ...],
    returns: tuple[QualifiedReturn, ...],
    window_end: datetime,
) -> tuple[tuple[_MeasuredReturn, ...], RangeScaleUnavailable | None]:
    if not samples:
        return (), RangeScaleUnavailable.NO_SAMPLES
    if not returns:
        return (), RangeScaleUnavailable.NO_QUALIFIED_RETURNS
    if any(item.evidence_through > window_end for item in returns):
        return (), RangeScaleUnavailable.RETURN_EVIDENCE_OUTSIDE_WINDOW

    by_time = {sample.timestamp: sample for sample in samples}
    if any(item.timestamp not in by_time for item in returns):
        return (), RangeScaleUnavailable.RETURN_SAMPLE_UNAVAILABLE
    measured = tuple(_MeasuredReturn(item, by_time[item.timestamp]) for item in returns)
    if any(not item.judgment_is_consistent for item in measured):
        return (), RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE

    deepest = []
    for direction in ReturnDirection:
        same_direction = tuple(item for item in measured if item.qualification.direction is direction)
        if not same_direction:
            continue
        depth = min(item.distance_on_approach_side for item in same_direction)
        controlling = tuple(item for item in same_direction if item.distance_on_approach_side == depth)
        decisions = {item.scale for item in controlling}
        if None in decisions:
            return (), RangeScaleUnavailable.RETURN_JUDGMENT_UNRESOLVED
        if len(decisions) != 1:
            return (), RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE
        strongest = _SCALE_ORDER.index(controlling[0].scale)
        stronger = _SCALE_ORDER[strongest + 1:]
        if any(item.scale in stronger for item in same_direction):
            return (), RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE
        deepest.extend(controlling)

    # Across approach directions, compare the course categories and retain ties.
    for scale in reversed(_SCALE_ORDER):
        winners = tuple(item for item in deepest if item.scale is scale)
        if winners:
            return winners, None
    return (), RangeScaleUnavailable.RETURN_JUDGMENT_UNRESOLVED


def assess_range_scale(
    window: RangeScaleWindow,
    series: MACDSeries,
    returns: Iterable[QualifiedReturn],
    *,
    as_of: datetime,
) -> RangeScaleAssessment:
    """Evaluate explicitly qualified returns using only evidence known at the cutoff."""
    as_of = _utc(as_of, "assessment cutoff")
    if (window.instrument, window.timeframe) != (series.instrument, series.timeframe):
        raise ValueError("range and MACD series must have the same instrument and timeframe")

    if window.boundaries_known_at > as_of:
        return RangeScaleAssessment(
            window, as_of, series.source, series.configuration, (), (), (), None,
            RangeScaleUnavailable.WINDOW_NOT_KNOWN, None,
        )

    samples = tuple(
        item for item in series.samples
        if window.contains(item.timestamp) and item.available_at <= as_of
    )
    visible_returns = tuple(
        item for item in returns
        if window.contains(item.timestamp) and item.known_at <= as_of
    )
    if any(
        left.timestamp >= right.timestamp
        for left, right in zip(visible_returns, visible_returns[1:])
    ):
        raise ValueError("return evidence must be strictly chronological with one qualification per sample")

    winners, reason = _controlling_returns(samples, visible_returns, window.end)
    if reason is not None:
        return RangeScaleAssessment(
            window, as_of, series.source, series.configuration, samples, visible_returns, (),
            None, reason, None,
        )

    known_at = max(
        window.boundaries_known_at,
        max(item.available_at for item in samples),
        max(item.known_at for item in visible_returns),
    )
    controlling = tuple(sorted((item.qualification for item in winners), key=lambda item: item.timestamp))
    return RangeScaleAssessment(
        window, as_of, series.source, series.configuration, samples, visible_returns, controlling,
        winners[0].scale, None, known_at,
    )
