"""Closed-bar MES replay. Timestamps denote the start of a bar in UTC."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from math import sin
from random import Random

from trading.definitions.market_structure import MarketSegment, classify_market_state
from .models import ClosedCandleObservation as Bar, OfflineMarketWindow, StructuralLevel
from .offline import analyze_market_window
from .segments import select_canonical_vertices

STEP = timedelta(minutes=5)


def example_bars() -> tuple[Bar, ...]:
    """Invented, repeatable prices in quarter-point increments for UI practice."""
    rng = Random(279)
    start = datetime(2026, 1, 6, tzinfo=timezone.utc)
    bars = []
    price = 24000
    for i in range(264):
        drift = 0.48 * i + 34 * sin(i / 17) + 15 * sin(i / 5) + 8 * sin(i / 2)
        close = 24000 + round(drift) + rng.randint(-6, 6)
        high = max(price, close) + rng.randint(1, 7)
        low = min(price, close) - rng.randint(1, 7)
        bars.append(Bar(start + i * STEP, price / 4, high / 4, low / 4, close / 4))
        price = close
    return tuple(bars)


def parent_bars(bars: tuple[Bar, ...]) -> tuple[Bar, ...]:
    parents = []
    for i, first in enumerate(bars):
        if first.timestamp.minute % 30 or i + 6 > len(bars):
            continue
        group = bars[i:i + 6]
        if any(b.timestamp != first.timestamp + j * STEP for j, b in enumerate(group)):
            continue
        parents.append(Bar(first.timestamp, first.open, max(b.high for b in group),
                           min(b.low for b in group), group[-1].close))
    return tuple(parents)


def _mark(point):
    return dict(index=point.index, kind=point.kind.value, price=point.price)


def _frame(bars, timeframe):
    interval = STEP if timeframe == "5m" else 6 * STEP
    gaps = [i for i in range(1, len(bars))
            if bars[i].timestamp - bars[i - 1].timestamp != interval]
    result = dict(bars=[dict(time=b.timestamp.isoformat(), open=b.open, high=b.high,
                             low=b.low, close=b.close) for b in bars],
                  state="unavailable", gaps=gaps, isolated=[], short=[], medium=[], long=[])
    if not bars:
        return result
    # Keep earlier features visible, but never confirm a swing across missing bars.
    for start, end in zip([0, *gaps], [*gaps, len(bars)]):
        window = OfflineMarketWindow("MES", timeframe, start, bars[start:end])
        _segment(result, window)
    return result


def _segment(result, window):
    hierarchy = analyze_market_window(window).hierarchy
    result["state"] = "unavailable"
    result["isolated"].extend(dict(**_mark(r.point), basis=r.basis.value)
                              for r in hierarchy.isolated.recognitions)
    for level in StructuralLevel:
        points = [v.point for v in select_canonical_vertices(hierarchy, level)]
        result[level.value].extend(_mark(p) for p in points)
        # Descriptive chart selection only. No parent leg or entry is inferred.
        if level is StructuralLevel.SHORT:
            recent = points[-4:]
            if len(recent) == 4 and sum(p.kind.value == "high" for p in recent) == 2:
                segment = MarketSegment(recent[0].index, recent[-1].index)
                result["state"] = classify_market_state(segment, recent).value


class Replay:
    def __init__(self, bars: tuple[Bar, ...], *, synthetic: bool):
        self.source = "Synthetic" if synthetic else "Local CSV"
        self.bars = tuple(Bar(b.timestamp.astimezone(timezone.utc), b.open, b.high,
                              b.low, b.close) for b in bars)
        if not self.bars:
            raise ValueError("Supply at least one closed MES bar.")
        digest = sha256(self.source.encode())
        for i, b in enumerate(self.bars):
            ts = b.timestamp
            if ts.minute % 5 or ts.second or ts.microsecond or (i and ts <= self.bars[i-1].timestamp):
                raise ValueError("Expected increasing five-minute bar start times.")
            prices = b.open, b.high, b.low, b.close
            if any(price % 0.25 for price in prices):
                raise ValueError("MES prices must be in quarter points.")
            digest.update(f"{ts.isoformat()} {prices}\n".encode())
        self.dataset = digest.hexdigest()

    def snapshot(self, cursor: int):
        if type(cursor) is not int or not 1 <= cursor <= len(self.bars):
            raise ValueError("Choose an available bar.")
        prefix = self.bars[:cursor]
        as_of = prefix[-1].timestamp + STEP
        parents = parent_bars(prefix)
        thirty = _frame(parents, "30m")
        if parents and as_of - parents[-1].timestamp >= 12 * STEP:
            thirty["state"] = "unavailable"
        return dict(cursor=cursor, total=len(self.bars), dataset=self.dataset,
                    source=self.source, as_of=as_of.isoformat(),
                    five=_frame(prefix, "5m"), thirty=thirty)
