"""Time-aligned observations for a single uninterrupted sequence of closed bars."""

from dataclasses import asdict, dataclass
from math import fsum

from trading.definitions.isolated_point_deformations import is_inside_bar
from trading.definitions.key_levels import key_level_from_isolated_point

from .offline import OfflineMarketAnalysis


def ema(values, period: int) -> list[float | None]:
    """Seed with a full arithmetic mean. Missing warm-up values stay missing."""
    if period < 1:
        raise ValueError("EMA period must be positive")
    if len(values) < period:
        return [None] * len(values)
    current = fsum(values[:period]) / period
    result = [None] * (period - 1) + [current]
    alpha = 2 / (period + 1)
    for value in values[period:]:
        current += alpha * (value - current)
        result.append(current)
    return result


@dataclass(frozen=True)
class Wave:
    start: int
    end: int
    price: float
    dif: float
    peak: float
    area: float
    price_bar: int
    dif_bar: int


def _wave(bars, values, start, end, sign):
    """Measure one finished run. The closing crossover belongs to the new run."""
    run = values[start:end]
    extreme = max if sign > 0 else min
    prices = [b.candle.high if sign > 0 else b.candle.low for b in bars[start:end]]
    price_at = extreme(range(len(run)), key=prices.__getitem__)
    dif_at = extreme(range(len(run)), key=lambda i: run[i]["dif"])
    return Wave(
        bars[start].index, bars[end - 1].index,
        prices[price_at], run[dif_at]["dif"],
        max(abs(v["hist"]) for v in run),
        fsum(abs(v["hist"]) for v in run),
        bars[start + price_at].index, bars[start + dif_at].index,
    )


def compare_waves(bars, values):
    """Compare successive complete same-sign runs at the first opposite cross.

    This is an engineering proxy for selecting legs. Do not label a reversal.
    A touch of the signal line without a change of side is not a cross.
    """
    previous = {}
    sign = 0
    start = None
    for i, value in enumerate(values):
        hist = value["hist"]
        if not hist:
            continue
        side = 1 if hist > 0 else -1
        if not sign:
            sign = side
            continue
        if side == sign:
            continue
        value["cross"] = "up" if side > 0 else "down"
        if start is not None:
            wave = _wave(bars, values, start, i, sign)
            prior = previous.get(sign)
            previous[sign] = wave
            if (prior and sign * (wave.price - prior.price) > 0
                    and sign * prior.dif > 0 and sign * wave.dif > 0):
                weaker = []
                if sign * (wave.dif - prior.dif) < 0:
                    weaker.append("DIF")
                if wave.peak < prior.peak:
                    weaker.append("peak")
                if wave.area < prior.area:
                    weaker.append("area")
                value["comparison"] = dict(previous=asdict(prior), current=asdict(wave),
                                           side="high" if sign > 0 else "low", weaker=weaker)
        sign, start = side, i


def indicators(bars):
    closes = [b.candle.close for b in bars]
    fast, slow = ema(closes, 12), ema(closes, 26)
    dif = [a - b if b is not None else None for a, b in zip(fast, slow)]
    dea = [None] * min(len(dif), 25) + ema(dif[25:], 9)
    averages = {f"ema{period}": ema(closes, period) for period in (21, 55, 144)}
    values = []
    for i, bar in enumerate(bars):
        hist = None if dea[i] is None else dif[i] - dea[i]
        values.append(dict(index=bar.index, dif=dif[i], dea=dea[i], hist=hist,
                           **{key: series[i] for key, series in averages.items()}))
    compare_waves(bars, values)
    return values


def _overlap(a, b, current):
    """Fraction of this range covered by the union of the preceding two ranges."""
    size = current.high - current.low
    if not size:
        return None

    def intersection(*others):
        return max(0, min(c.high for c in others) - max(c.low for c in others))

    return (intersection(a, current) + intersection(b, current)
            - intersection(a, b, current)) / size


def _entry(signal, row, current, prior, *, same_bar=False):
    """Episode 173. Record the test on the bar that supplied the evidence."""
    bullish = signal["direction"] == "bullish"
    trigger = prior.high if bullish else prior.low
    crossed = current.high > trigger if bullish else current.low < trigger
    close = current.close > trigger if bullish else current.close < trigger
    aligned = row["side"] == signal["direction"]
    if row["side"] == "doji" or (not crossed and row["inside"]):
        status = "delayed"
    elif not crossed:
        status = "no_break"
    elif not aligned:
        status = "wrong_body"
    else:
        status = "close_beyond" if close else "wick_only"
    test = dict(signal=signal["index"], direction=signal["direction"], trigger=trigger,
                same_bar=same_bar, status=status, crossed=crossed, closed_beyond=close)
    if (signal.get("pattern") == "three-bar turn" and not same_bar
            or signal.get("pattern") == "outside close" and same_bar):
        test.update(pattern=signal["pattern"], extreme=signal["extreme"])
    return test


def _signals(readings, row, prior, current, left):
    # Keep rejection geometry separate from a discretionary pin-bar label.
    # An outside bar can reject both edges. Preserve conflicting readings.
    signals = []
    for direction, rejected in (
        ("bullish", row["low_break"] and current.close > prior.low),
        ("bearish", row["high_break"] and current.close < prior.high),
    ):
        engulf = row.get("engulf") == direction
        # Episode 279: an outside close can follow a tiny same-colour body.
        # Keep this distinct from the opposite-body engulf definition.
        up = direction == "bullish"
        outside = (row["high_break"] and row["low_break"] and row["side"] == direction
                   and row["close_above" if up else "close_below"])
        # Episode 278: the third bar completes a three-bar turn. Only the
        # following candle can test it. The middle wick protects the pattern.
        turn = False
        if left is not None and row["side"] == direction:
            midpoint = (left.open + left.close) / 2
            if up:
                turn = (left.close < left.open and prior.low < min(left.low, current.low)
                        and prior.high < min(left.high, current.high)
                        and current.close > max(prior.high, midpoint))
            else:
                turn = (left.close > left.open and prior.high > max(left.high, current.high)
                        and prior.low > max(left.low, current.low)
                        and current.close < min(prior.low, midpoint))
        if rejected or engulf or turn or outside:
            signal = dict(index=row["index"], direction=direction, rejection=rejected, engulf=engulf)
            if turn:
                signal.update(pattern="three-bar turn", extreme=row["index"]-1)
            elif outside:
                signal.update(pattern="outside close", extreme=row["index"])
            signals.append(signal)
    if signals:
        row["signals"] = signals
    entries = [_entry(s, row, current, prior) for s in readings[-1].get("signals", ())]
    for s in signals:
        if s.get("pattern") == "outside close" or (s["engulf"] and row["same_bar_break"]):
            entries.append(_entry(s, row, current, prior, same_bar=True))
    if entries:
        row["entries"] = entries


def candle_evidence(analysis: OfflineMarketAnalysis):
    """Measure Episode 173 prerequisites without inventing signal validity."""
    bars = analysis.candles
    confirmations = {r.point.index + 1: key_level_from_isolated_point(r.point)
                     for r in analysis.hierarchy.isolated.recognitions}
    readings = []
    levels = {}
    # A newly confirmed resistance cannot be higher than an unbroken one.
    # The reverse holds for support. Each source enters and leaves once.
    unbroken = {"resistance": [], "support": []}
    watching = []
    for i, bar in enumerate(bars):
        current = bar.candle
        row = dict(index=bar.index, side=bar.side.value, geometry=asdict(bar.geometry),
                   prior_levels=levels.copy())
        # Preserve the original line through the next three bars, even if a new
        # isolated point replaces it. These observations never grade strength.
        row["follow"] = [
            dict(event, bars_since=bar.index - event["bar"],
                 beyond=(current.close > event["price"] if event["role"] == "resistance"
                         else current.close < event["price"]))
            for event in watching
        ]
        watching = [event for event in watching if bar.index - event["bar"] < 3]
        row["breaks"] = []
        for role, stack in unbroken.items():
            upper = role == "resistance"
            while stack:
                level = stack[-1]
                line = level.price
                crossed = current.high > line if upper else current.low < line
                if not crossed:
                    break
                stack.pop()
                event = dict(bar=bar.index, role=role, price=line, source=level.source_index,
                             closed_beyond=current.close > line if upper else current.close < line)
                row["breaks"].append(event)
                watching.append(event)
                if levels[role]["index"] == level.source_index:
                    levels[role] = dict(levels[role], broken=bar.index)
        if bar.index in confirmations:
            level = confirmations[bar.index]
            unbroken[level.kind.value].append(level)
            levels[level.kind.value] = dict(price=level.price, index=level.source_index,
                                            confirmed=bar.index)
            row["confirmed"] = level.kind.value
        if i:
            prior = bars[i - 1].candle
            row.update(inside=is_inside_bar(prior, current), high_break=current.high > prior.high,
                       low_break=current.low < prior.low, close_above=current.close > prior.high,
                       close_below=current.close < prior.low)
            # Opposing non-doji bodies. Allow a shared edge but require expansion.
            up = (prior.close < prior.open and current.open <= prior.close
                  and current.close >= prior.open
                  and (current.open < prior.close or current.close > prior.open))
            down = (prior.close > prior.open and current.open >= prior.close
                    and current.close <= prior.open
                    and (current.open > prior.close or current.close < prior.open))
            if up or down:
                row["engulf"] = "bullish" if up else "bearish"
                row["same_bar_break"] = row["high_break" if up else "low_break"]
            _signals(readings, row, prior, current, bars[i-2].candle if i >= 2 else None)
            if "engulf" in readings[-1]:
                bullish = readings[-1]["engulf"] == "bullish"
                row["after_engulf"] = dict(
                    aligned=bar.side.value == readings[-1]["engulf"],
                    crossed=row["high_break" if bullish else "low_break"],
                    closed_beyond=row["close_above" if bullish else "close_below"])
        if i >= 2:
            row["overlap"] = _overlap(bars[i - 2].candle, prior, current)
        readings.append(row)
    return readings
