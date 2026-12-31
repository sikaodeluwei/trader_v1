"""Episodes 278–279. Closed-bar observations and a conditional replay decision."""

from dataclasses import asdict
from datetime import datetime, timedelta
from itertools import groupby
from statistics import mean, median

from trading.analysis.leg import leg_macd
from trading.analysis.leg_structure import phase_reading, scale_reading, swing_path
from trading.definitions.momentum import Overlap, score_momentum


def _move(frame, start, end, sign, *, explain=False):
    """Chapter 8.7 estimate and optional evidence for the reached decision stage."""
    bars = frame["bars"]
    indices = range(start + 1, end + 1)
    sizes = [bars[i]["high"] - bars[i]["low"] for i in indices]
    # A majority can never be strictly above the median of the move itself.
    first = max(frame["gaps"], default=0)
    typical = median(b["high"] - b["low"] for b in bars[first:start+1])
    aligned = large = 0
    counter = []
    coverage = []
    for i, size in zip(indices, sizes):
        bar = bars[i]
        body = sign * (bar["close"] - bar["open"])
        counter.append(body < 0)
        if body > size / 2:
            aligned += 1
            large += size > typical
        if i >= start + 2 and size:
            previous = bars[i-1]
            coverage.append(max(0, min(previous["high"], bar["high"]) -
                                max(previous["low"], bar["low"])) / size)
    overlap = mean(coverage) if coverage else None
    grade = Overlap.HEAVY_OR_UNCLEAR
    if overlap is not None:
        if overlap < .2:
            grade = Overlap.MINIMAL
        elif overlap < .5:
            grade = Overlap.LIGHT
    direction = "uptrend" if sign == 1 else "downtrend"
    zones = [z for z in frame["zones"] if z["direction"] == direction and
             z["kind"] == "FVG" and start + 2 <= z["index"] <= end]
    boxed = any(f["kind"] == "range" and f["start"] <= start and
                all(f["lower"] <= b["low"] and b["high"] <= f["upper"]
                    for b in bars[start:end+1]) for f in frame["formations"])
    pullbacks = sum(key for key, _ in groupby(counter))
    short = swing_path(frame, start, end, sign, "short")
    complex_count = sum(p["shape"] == "two-leg" for p in short["interruptions"]) or None
    score = score_momentum(bars=len(indices), large_trend_bars=large, aligned_trend_bars=aligned,
                           effective_pullbacks=pullbacks,
                           complex_pullbacks=complex_count, valid_unfilled=len(zones),
                           overlap=grade, in_range=boxed)
    high = sign == 1
    side = "high" if high else "low"
    defence = next((p for p in reversed(frame["medium"]) if start <= p["index"] <= end
                    and p["kind"] != side), None)
    # A later crossover can supply evidence about the move, but only if both
    # price extrema belong to it. A missing comparison proves nothing.
    comparisons = [m["comparison"] for m in frame["indicators"][start:]
                   if "comparison" in m and m["comparison"]["side"] == side
                   and start <= m["comparison"]["previous"]["price_bar"]
                   and m["comparison"]["current"]["price_bar"] <= end]
    last = frame["indicators"][end]
    move = dict(start=bars[start]["time"], end=bars[end]["time"], direction=direction,
                bars=len(indices), estimate=score.total, components=asdict(score),
                fvg=len(zones), overlap=overlap, boxed=boxed, typical_range=typical,
                defence=defence and defence["price"],
                weaker=comparisons[-1]["weaker"] if comparisons else None,
                dif=last["dif"], averages=[last[f"ema{period}"] for period in (21, 55, 144)])
    if explain:
        adjacent = sum(z["kind"] == "ADJACENT" and z["direction"] == direction
                       and start < z["index"] <= end for z in frame["zones"])
        macd = leg_macd(frame, start, end, sign)
        phase, phase_reason = phase_reading(frame, start, end, sign, macd)
        scale, scale_reason = scale_reading(frame, start, end, sign, macd["path"], short)
        move["evidence"] = dict(macd=macd, short=short, medium=swing_path(frame, start, end, sign, "medium"),
                                phase=phase, phase_reason=phase_reason, scale=scale, scale_reason=scale_reason,
                                momentum=dict(bars=len(indices), aligned=aligned, large=large,
                                              opposing_runs=pullbacks, complex_pullbacks=complex_count,
                                              fvg=len(zones), adjacent=adjacent, overlap=overlap,
                                              points=asdict(score)))
    return move


def _break_reading(bars, deepest, level, sign):
    """Price path since the correction extreme, using the level known now."""
    if level is None:
        return dict(state="unavailable", level=None)
    side = "high" if sign > 0 else "low"
    first = closed = None
    following = []
    returned = False
    for bar in bars[deepest+1:]:
        if first is None and sign * (bar[side] - level) > 0:
            first = bar["time"]
        beyond = sign * (bar["close"] - level) > 0
        if closed is None and beyond:
            closed = bar["time"]
        elif closed is not None:
            returned |= not beyond
            if len(following) < 3:
                following.append(beyond)
    if closed is None:
        state = "wick only" if first else "intact"
    elif not following:
        state = "closed beyond"
    elif sign * (bars[-1]["close"] - level) <= 0:
        state = "back inside"
    elif returned:
        state = "recovered"
    else:
        state = "held"
    return dict(level=level, state=state, first=first, closed=closed, following=following)


def _ending(five, pivot, deepest, sign, defence):
    """Keep the inner swing, medium defence and same-level reversal distinct."""
    side = "high" if sign > 0 else "low"
    inner = next((p["price"] for p in reversed(five["short"])
                  if pivot < p["index"] < deepest and p["kind"] == side), None)
    bars = five["bars"]
    medium = _break_reading(bars, deepest, defence, sign)
    short = _break_reading(bars, deepest, inner, sign)
    reversal = five["structure"]["short"].get("reversal")
    pattern = bool(inner is not None and reversal and reversal["status"] == "pattern"
                   and reversal["direction"] == ("bullish" if sign > 0 else "bearish")
                   and reversal["extreme"] == deepest)
    if medium["state"] == "held":
        evidence = "Medium break held"
    elif pattern:
        evidence = "Short reversal pattern"
    elif medium["state"] == "closed beyond":
        evidence = "Await follow-through"
    elif short["state"] in ("closed beyond", "held", "recovered"):
        evidence = "Internal break only"
    else:
        evidence = "End unresolved"
    return dict(medium=medium, short=short, pattern=pattern, evidence=evidence)


def _entry_quality(five, index, sign, target):
    """Episode 173 measurements at the entry close. Never grade by outcome."""
    signal = five["candle"][index]
    entry = five["candle"][-1]
    close = five["bars"][-1]["close"]
    side = "high" if sign > 0 else "low"
    # The most recent isolated point may already have broken. Older unbroken
    # levels still matter. Never carry a line across a gap.
    start = max(five["gaps"], default=0)
    crossed = {event["source"] for row in five["candle"][start:] for event in row["breaks"]}
    obstacle = min((p["price"] for p in five["isolated"] if p["kind"] == side
                    and p["index"] >= start and p["index"] not in crossed
                    and 0 < sign*(p["price"]-close) < sign*(target-close)),
                   key=lambda price: abs(price-close), default=None)
    body = entry["geometry"]["body_ratio"]
    warnings = []
    if body <= .5:
        warnings.append("Entry body at most half the range")
    if signal.get("overlap") == 1:
        warnings.append("Signal fully overlapped by previous two ranges")
    if obstacle is not None:
        warnings.append("Unbroken level before T1")
    return dict(body=body, signal_body=signal["geometry"]["body_ratio"],
                obstacle=obstacle, warnings=warnings)


def _trend_bounds(frame, selection):
    """Choose a move independently of zoom, then anchor it to actual wicks."""
    bars = frame["bars"]
    first = max(frame["gaps"], default=0)
    if selection is not None:
        if (not isinstance(selection, list) or len(selection) != 2
                or any(type(i) is not int for i in selection)
                or not first <= selection[0] < selection[1] < len(bars)
                or not frame["structure"]):
            raise ValueError("Select two completed 30m candles in the current continuous history.")
        indices = range(selection[0], selection[1]+1)
        low = min(indices, key=lambda i: bars[i]["low"])
        high = max(indices, key=lambda i: bars[i]["high"])
        if high == low:
            raise ValueError("Both extremes are on one 30m candle. Choose a clearer move.")
        sign = 1 if low < high else -1
        origin = min(low, high)
        side = "high" if sign == 1 else "low"
        tip = max(reversed(indices), key=lambda i: sign * bars[i][side])
        return origin, tip, sign

    # Direction is a local structure reading. Extend the leg through every
    # supporting swing without changing the Chapter 2 line or its pairing.
    if frame["state"] not in ("uptrend", "downtrend"):
        return None
    sign = 1 if frame["state"] == "uptrend" else -1
    kind = "low" if sign == 1 else "high"
    points = [p for p in frame["short"] if p["index"] >= first]
    left = len(points) - 2
    while left > 0:
        prior, later = points[left-1], points[left+1]
        if prior["kind"] != later["kind"] or sign*(later["price"] - prior["price"]) <= 0:
            break
        left -= 1
    start = next(p["index"] for p in points[left:] if p["kind"] == kind)
    end = next(p["index"] for p in reversed(points) if p["kind"] != kind)
    side = "high" if sign == 1 else "low"
    indices = range(start, end+1)
    origin = min(indices, key=lambda i: sign * bars[i][kind])
    tip = max(reversed(indices), key=lambda i: sign * bars[i][side])
    return (origin, tip, sign) if origin < tip else None


def parent_audit(frame, setup):
    """Explain the active trend. The former four-pivot estimate is diagnostic."""
    parent = setup.get("parent")
    if not parent:
        return None
    first = max(frame["gaps"], default=0)
    points = [p for p in frame["short"] if p["index"] >= first]
    sign = 1 if setup["bias"] == "long" else -1
    kind = "low" if sign == 1 else "high"
    bars = frame["bars"]
    origin = next(i for i in range(first, len(bars)) if bars[i]["time"] == parent["start"])
    tip = next(i for i in range(origin+1, len(bars)) if bars[i]["time"] == parent["end"])
    recent = None
    if "selection" not in setup:
        start = next(p["index"] for p in points[-4:] if p["kind"] == kind)
        end = next(p["index"] for p in reversed(points) if p["kind"] != kind)
        if (start, end) != (origin, tip):
            recent = _move(frame, start, end, sign)
    count = sum(p["kind"] == kind for p in points)
    if parent["defence"] is not None:
        status = "inside selection"
    elif any(p["kind"] == kind and first <= p["index"] < origin for p in frame["medium"]):
        status = "before selected move"
    elif count < 3:
        status = "too few same-kind swings"
    else:
        status = "no confirmed medium pivot"
    return dict(status=status, kind=kind, count=count, recent=recent,
                origin_price=bars[origin][kind], bars_at_tip=tip-first+1,
                passes_recent=meets_parent_checks({"parent": recent or parent}))


def _turn_at_extreme(five, pivot, deepest, sign):
    """A fresh price turn, or a retest of the correction wick after a pullback."""
    bars = five["bars"]
    direction = "bullish" if sign > 0 else "bearish"
    side = "low" if sign > 0 else "high"
    for test in five["candle"][-1].get("entries", ()):
        if (test.get("pattern") is None or test["direction"] != direction
                or test["status"] != "close_beyond"):
            continue
        extreme = test["extreme"]
        if extreme <= pivot or extreme < deepest:
            continue
        if extreme == deepest:
            return test, "at extreme"
        # For a second top/bottom the new wick must reach the old wick
        # area, with at least one bar completely clear of it in between.
        old = bars[deepest]
        edge = (min if sign > 0 else max)(old["open"], old["close"])
        if (sign*(bars[extreme][side]-edge) <= 0 and
                any(sign*(b[side]-edge) > 0 for b in bars[deepest+1:extreme])):
            return test, "wick retest"
    return None, None


def inspect_setup(five, thirty, selection=None, *, through="trigger", failed_break=False):
    """Measure only the requested stage. A full raw scan is for feature review."""
    result = {"status": "watch", "bias": None}

    def finish(reason, status="watch"):
        return dict(result, reason=reason, status=status)

    if selection is None and not thirty["structure"]:
        return finish("No current completed 30m context.")
    bounds = _trend_bounds(thirty, selection)
    if bounds is None:
        return finish("No directional 30m structure.")
    start, end, sign = bounds
    up = sign == 1
    trend = "uptrend" if up else "downtrend"
    side, other = ("high", "low") if up else ("low", "high")
    tip = thirty["bars"][end][side]
    origin = thirty["bars"][start][other]
    span = (tip - origin) * sign
    if span <= 0:
        return finish("Parent pivots do not define a directional move.")
    parent = _move(thirty, start, end, sign, explain=through == "parent")
    bars = five["bars"]
    # A reviewed closure can preserve the parent origin. Its turning wick
    # and the entire execution sequence must still be in this session.
    boundary = parent["end"] if thirty.get("closures") else parent["start"]
    if boundary < bars[max(five["gaps"], default=0)]["time"]:
        if selection is not None:
            raise ValueError("The selected trend precedes a gap in the 5m history.")
        return finish("A data gap separates the two charts.")
    minutes = 60 if thirty.get("timeframe") == "1h" else 30
    end_time = (datetime.fromisoformat(parent["end"]) + timedelta(minutes=minutes)).isoformat()
    pivot = next((i for i in range(len(bars)-1, -1, -1)
                  if parent["end"] <= bars[i]["time"] < end_time
                  and bars[i][side] == tip), None)
    if pivot is None:
        return finish("Parent extreme unavailable on the execution chart.")
    if selection is not None:
        result["selection"] = selection
    result.update(parent=parent, bias="long" if up else "short", target=tip,
                  setup=trend + "/" + parent["end"], turn=bars[pivot]["time"])
    after = bars[pivot+1:]
    if any((b[side]-tip)*sign > 0 for b in after):
        return finish("Fresh parent extreme ends this pullback.", "reset")
    if any((b[other]-origin)*sign < 0 for b in after):
        return finish("Parent origin crossed. Reassess direction.", "reset")
    if through == "parent":
        # First opposing break on a completed trend candle. An unfinished
        # half hour can invalidate the move but cannot confirm this step.
        chart = thirty["bars"]
        first = next((chart[i]["time"] for i in range(end+1, len(chart))
                      if sign*(chart[i][other]-chart[i-1][other]) < 0), None)
        result.update(counter=first, origin=origin,
                      breach=_break_reading(bars, pivot, parent["defence"], -sign))
        return finish("Parent measured.")
    if not after:
        return finish("Waiting for a counter-move after the parent extreme.")
    deepest = min(range(pivot+1, len(bars)), key=lambda i: sign*bars[i][other])
    price = bars[deepest][other]
    distance = sign * (tip - price)
    if distance <= 0 or not any(sign*(bars[i][other]-bars[i-1][other]) < 0
                                for i in range(pivot+1, deepest+1)):
        return finish("No opposing lower-chart swing yet.")
    correction = _move(five, pivot, deepest, -sign, explain=through == "correction")
    correction["depth"] = distance / span
    correction["turns"] = sum(pivot < p["index"] <= deepest and p["kind"] == other
                              for p in five["short"])
    defence = correction["defence"]
    correction["ending"] = _ending(five, pivot, deepest, sign, defence)
    correction["defence_crossed"] = correction["ending"]["medium"].get("first") is not None
    result["correction"] = correction
    if not failed_break and parent["defence"] is not None and sign*(price - parent["defence"]) < 0:
        return finish("Parent medium defence crossed. Break validity unresolved.", "reassess")
    if parent["boxed"]:
        return finish("Parent remains inside a range candidate.", "reassess")
    turn, location = _turn_at_extreme(five, pivot, deepest, sign)
    if turn:
        correction["price_turn"] = dict(pattern=turn["pattern"], location=location,
                                         time=bars[turn["extreme"]]["time"])
    if through == "correction":
        return finish("Correction measured.")
    direction = "bullish" if up else "bearish"
    entries = [e for e in five["candle"][-1].get("entries", ())
               if e["direction"] == direction and e["signal"] > pivot]
    if not entries:
        return finish("Waiting for a signal test in the parent direction.")
    # Prefer a completed next-bar test if both it and a new engulf qualify.
    entry = turn or next((e for e in entries if e["status"] == "close_beyond"), entries[0])
    index = entry["signal"]
    result["test"] = dict(time=bars[index]["time"], same_bar=entry["same_bar"],
                          trigger=entry["trigger"], outcome=entry["status"],
                          overlap=five["candle"][index].get("overlap"))
    if entry.get("pattern"):
        result["test"]["pattern"] = entry["pattern"]
    if entry["status"] != "close_beyond":
        return finish("No aligned close beyond the trigger.")
    if deepest > index:
        return finish("A new correction extreme followed the signal. Intrabar order unknown.",
                      "reassess")
    stop = bars[entry.get("extreme", index)][other]
    close = bars[-1]["close"]
    if sign*(close - stop) <= 0 or sign*(tip - close) <= 0:
        return finish("No room between the signal stop and T1.")
    if not entry["same_bar"] and sign*(bars[-1][other] - bars[index][other]) < 0:
        return finish("Both signal boundaries crossed on the entry bar.", "reassess")
    result["plan"] = dict(reference=close, stop=stop, t1=tip, t2=price+sign*span,
                          reward_risk=(tip-close)/(close-stop))
    result["screen"] = screen(parent, correction)
    result["quality"] = _entry_quality(five, index, sign, tip)
    result["review_focus"] = review_focus(result)
    return finish("Trigger observed. Check the two moves and entry quality.", "review")


def review_focus(setup):
    """Route the next question without substituting evidence for the reviewer."""
    if not meets_parent_checks(setup):
        return "Check parent"
    correction = setup["correction"]
    if correction["estimate"] <= 0 or correction["estimate"] >= 8:
        return "Reassess correction"
    if setup["parent"]["estimate"] < 8 or correction["estimate"] >= 5:
        ending = correction["ending"]
        if not ending["pattern"] and ending["medium"]["state"] != "held":
            if setup["parent"]["estimate"] >= 8 and correction.get("price_turn"):
                return "Review price turn"
            return "Await end evidence"
    if setup["quality"]["warnings"]:
        return "Check entry quality"
    return "Review phase, scale and signal"


def meets_parent_checks(setup):
    parent = setup["parent"]
    return parent["estimate"] >= 5 and parent["defence"] is not None


def screen(parent, correction):
    """Provisional routing only. An estimate cannot certify a course grade."""
    if parent["estimate"] <= 0:
        return "Parent score unclassified"
    if parent["estimate"] < 5:
        return "Weak parent estimate"
    if parent["defence"] is None:
        return "Missing parent defence"
    if correction["estimate"] <= 0:
        return "Correction score unclassified"
    if correction["estimate"] >= 8:
        return "Strong correction estimate"
    if parent["weaker"] and "DIF" in parent["weaker"]:
        return "Potentially late parent"
    if parent["estimate"] < 8 or correction["estimate"] >= 5:
        return "End confirmation required"
    return "Review phase, scale and signal"


def diagnostic_screen(setup):
    """Legacy score-only grouping for archived raw-trigger comparisons."""
    if 1 <= setup["parent"]["estimate"] <= 4:
        return "Pass", "Parent too weak"
    if setup["correction"]["estimate"] >= 8:
        return "Reassess", "Opposing momentum is strong"
    return "Unclear", "Incomplete assessment"
