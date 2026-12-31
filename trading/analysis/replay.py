"""Closed-bar replay. Timestamps denote the start of a bar in UTC."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from math import sin
from random import Random

from trading.definitions.momentum import find_unfilled_zones
from trading.strategy import inspect_setup, parent_audit
from trading.workflow import evaluate
from .models import ClosedCandleObservation as Bar, OfflineMarketWindow, StructuralLevel
from .offline import analyze_market_window
from .segments import select_canonical_vertices
from .swing_review import swing_review
from .formations import formations
from .judgment import review_cases
from .technical import candle_evidence, indicators

STEP = timedelta(minutes=5)


def load_closures(path):
    """Explicit [first absent bar, reopening bar] UTC intervals for a single export."""
    if path is None:
        return ()
    rows = json.loads(path.read_text(encoding="utf8"))
    intervals = []
    for start, end in rows:
        a, b = datetime.fromisoformat(start), datetime.fromisoformat(end)
        if a.utcoffset() is None or b.utcoffset() is None or b <= a:
            raise ValueError("Expected ordered, timezone-aware closure boundaries.")
        intervals.append((a.astimezone(timezone.utc), b.astimezone(timezone.utc)))
    return intervals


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


def _frame(bars, timeframe, instrument, *, closures=()):
    interval = timedelta(minutes={"5m": 5, "15m": 15, "30m": 30, "1h": 60}[timeframe])
    gaps = [i for i in range(1, len(bars))
            if bars[i].timestamp - bars[i - 1].timestamp != interval
            and (bars[i-1].timestamp + interval, bars[i].timestamp) not in closures]
    result = dict(bars=[dict(time=b.timestamp.isoformat(), open=b.open, high=b.high,
                             low=b.low, close=b.close) for b in bars],
                  timeframe=timeframe, state="unavailable", gaps=gaps, isolated=[], short=[], medium=[], long=[],
                  candle=[], indicators=[], zones=[], structure={}, formations=[], review=[])
    if not bars:
        return result
    if closures:
        result["closures"] = [i for i in range(1, len(bars))
                              if (bars[i-1].timestamp+interval, bars[i].timestamp) in closures]
    # Keep earlier features visible, but never confirm a swing across missing bars.
    for start, end in zip([0, *gaps], [*gaps, len(bars)]):
        window = OfflineMarketWindow(instrument, timeframe, start, bars[start:end])
        _segment(result, window, current=end == len(bars))
    return result


def _segment(result, window, *, current):
    analysis = analyze_market_window(window)
    hierarchy = analysis.hierarchy
    result["candle"].extend(candle_evidence(analysis))
    result["indicators"].extend(indicators(analysis.candles))
    # A gap makes the status of any earlier open interval uncertain.
    result["zones"] = [
        dict(index=window.start_index + z.formed_at, kind=z.kind.name,
             direction=z.direction.value, lower=z.lower, upper=z.upper)
        for z in find_unfilled_zones([b.candle for b in analysis.candles])
    ]
    result["state"] = "unavailable"
    result["isolated"].extend(dict(**_mark(r.point), basis=r.basis.value)
                              for r in hierarchy.isolated.recognitions)
    for level in StructuralLevel:
        points = [v.point for v in select_canonical_vertices(hierarchy, level)]
        result[level.value].extend(_mark(p) for p in points)
        if current:
            result["structure"][level.value] = swing_review(analysis, level, points)
    if current:
        result["state"] = result["structure"]["short"]["state"]
        result["formations"] = formations(result["bars"], (r.point for r in hierarchy.isolated.recognitions))
        result["review"] = review_cases(result)


class Replay:
    def __init__(self, bars: tuple[Bar, ...], *, synthetic: bool, instrument="MES", closures=()):
        if instrument not in ("MES", "MNQ") or (instrument == "MNQ" and synthetic):
            raise ValueError("Expected MES replay or local MNQ history.")
        self.instrument = instrument
        self.source = "Synthetic" if synthetic else "Local CSV"
        if instrument == "MNQ":
            self.source = "MNQ history"
        self.bars = tuple(Bar(b.timestamp.astimezone(timezone.utc), b.open, b.high,
                              b.low, b.close) for b in bars)
        if not self.bars:
            raise ValueError("Supply at least one closed bar.")
        digest = sha256(self.source.encode())
        for i, b in enumerate(self.bars):
            ts = b.timestamp
            if ts.minute % 5 or ts.second or ts.microsecond or (i and ts <= self.bars[i-1].timestamp):
                raise ValueError("Expected increasing five-minute bar start times.")
            prices = b.open, b.high, b.low, b.close
            if any(price % 0.25 for price in prices):
                raise ValueError(f"{instrument} prices must be in quarter points.")
            digest.update(f"{ts.isoformat()} {prices}\n".encode())
        self.closures = frozenset(closures)
        if self.closures:
            gaps = {(a.timestamp+STEP, b.timestamp) for a, b in zip(self.bars, self.bars[1:])
                    if b.timestamp > a.timestamp + STEP}
            if not self.closures <= gaps:
                raise ValueError("Each closure must match an exact gap in the export.")
            for a, b in sorted(self.closures):
                digest.update(f"parent closure {a.isoformat()} {b.isoformat()}\n".encode())
        self.dataset = digest.hexdigest()

    def snapshot(self, cursor: int, trend=None):
        if type(cursor) is not int or not 1 <= cursor <= len(self.bars):
            raise ValueError("Choose an available bar.")
        prefix = self.bars[:cursor]
        thirty = _frame(parent_bars(prefix), "30m", self.instrument, closures=self.closures)
        return self._snapshot(cursor, prefix, thirty, trend)

    def scan(self):
        """Reuse only completed parent frames. Execution always resets across breaks."""
        parents = []
        thirty = _frame((), "30m", self.instrument)
        start = 0
        for i, bar in enumerate(self.bars):
            if i and bar.timestamp - self.bars[i-1].timestamp != STEP:
                start = i
            if bar.timestamp.minute in (25, 55) and i-start >= 5:
                parents.extend(parent_bars(self.bars[i-5:i+1]))
                thirty = _frame(parents, "30m", self.instrument, closures=self.closures)
            yield self._snapshot(i+1, self.bars[start:i+1], thirty, None)

    def _snapshot(self, cursor, prefix, thirty, trend):
        as_of = prefix[-1].timestamp + STEP
        if thirty["bars"] and as_of - datetime.fromisoformat(thirty["bars"][-1]["time"]) >= 12 * STEP:
            thirty = dict(thirty, state="unavailable", structure={}, formations=[], review=[])
        five = _frame(prefix, "5m", self.instrument)
        workflow = evaluate(five, thirty, trend)
        # Independent raw feature evidence keeps archived chart reviews reproducible.
        setup = inspect_setup(five, thirty, trend)
        return dict(cursor=cursor, total=len(self.bars), dataset=self.dataset,
                    source=self.source, as_of=as_of.isoformat(),
                    instrument=self.instrument, five=five, thirty=thirty,
                    workflow=workflow, strategy=setup, parent_audit=parent_audit(thirty, setup))
