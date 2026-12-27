"""Local, explicitly provisional readings of the most recent structural turns."""

from trading.definitions.market_structure import MarketSegment, MarketState, classify_market_state
from .models import (BMSAnalysisRequest, SMSAnalysisRequest, SegmentAnalysisRequest,
                     StructuralLevel)
from .segments import evaluate_selected_segment


def defence_study(frame, origin: int, direction: str):
    """Episode 252, method 1. One selected move, as of the current chart close.

    Use the project's confirmed medium line. A crossing alone cannot settle
    whether the move has lost its defence.
    """
    bars = frame["bars"]
    if direction not in ("rise", "fall") or type(origin) is not int or origin < 0:
        raise ValueError("Select a move origin and direction.")
    if origin >= len(bars) or origin < max(frame["gaps"], default=0) or not frame["structure"]:
        return None
    rising = direction == "rise"
    kind = "low" if rising else "high"
    level = next((p for p in reversed(frame["medium"])
                  if p["kind"] == kind and p["index"] >= origin), None)
    study = dict(origin=origin, direction=direction, method="project_medium", level=level)
    if level is None:
        return study
    last, price = bars[-1], level["price"]
    extreme = last[kind]
    beyond = last["close"] < price if rising else last["close"] > price
    crossed = extreme < price if rising else extreme > price
    study["last_bar"] = ("close_beyond" if beyond else "pierce" if crossed
                         else "touch" if extreme == price else "no_cross")
    return study


def _state(points):
    if len(points) != 4 or sum(p.kind.value == "high" for p in points) != 2:
        return None
    return classify_market_state(MarketSegment(points[0].index, points[-1].index), points)


def _edges(points):
    """Describe four contacts without assuming failed tests or a valid channel."""
    highs = [p for p in points if p.kind.value == "high"]
    lows = [p for p in points if p.kind.value == "low"]
    upper = (highs[1].price - highs[0].price) / (highs[1].index - highs[0].index)
    lower = (lows[1].price - lows[0].price) / (lows[1].index - lows[0].index)
    if upper == lower:
        shape = "horizontal" if upper == 0 else "parallel"
    else:
        shape = "converging" if upper < lower else "expanding"
    return dict(shape=shape, upper=upper, lower=lower, start=points[0].index)


def _correction(window, creator, tip, turns, event):
    """Measure only the part before the first boundary event."""
    end = event if event is not None else window.start_index + len(window.candles)
    rising = tip.kind.value == "high"
    size = (tip.price - creator.price) * (1 if rising else -1)
    if size <= 0 or end <= tip.index + 1:
        return None
    bars = window.candles[tip.index+1-window.start_index:end-window.start_index]
    distance = (tip.price - min(b.low for b in bars) if rising
                else max(b.high for b in bars) - tip.price)
    if distance <= 0:
        return None
    legs = [p.index for p in turns if p.index < end and p.kind == creator.kind]
    return dict(origin=tip.index, bars=len(bars), distance=distance, depth=distance/size,
                turns=legs, active=event is None,
                form="multiple" if len(legs) > 1 else "single" if legs else "developing")


def _reversal(window, group, turns, event):
    """Chapter 9.1. A shift, failed retest and new opposing pivot on one level."""
    prior, creator, tip = group[-3:]
    rise = tip.kind.value == "high"
    sign = 1 if rise else -1
    # Stop at the first renewed extension. Later pivots belong to a new thesis.
    end = window.start_index + len(window.candles)
    cutoff = end
    returned = None
    for i in range(tip.index + 1, cutoff):
        bar = window.candles[i-window.start_index]
        extended = bar.high > tip.price if rise else bar.low < tip.price
        if extended:
            cutoff = i
            break
        if returned is None and (bar.low < prior.price if rise else bar.high > prior.price):
            returned = i
    failed = next((p.index for p in turns if p.index < cutoff and p.kind == tip.kind
                   and sign*(p.price-tip.price) < 0), None)
    opposite = next((p.index for p in turns if p.index < cutoff and p.kind == creator.kind
                     and sign*(p.price-creator.price) < 0), None)
    complete = failed is not None and opposite is not None
    return dict(direction="bearish" if rise else "bullish", extreme=tip.index,
                shift=event, failed_retest=failed, new_extreme=opposite,
                return_through_prior=returned, prior=prior.index,
                status="expired" if cutoff < end else "pattern" if complete else "incomplete")


def swing_review(analysis, level: StructuralLevel, points):
    """Keep one current move and the latest nearby shift on the selected level."""
    latest = _state(points[-4:])
    if latest is None:
        return dict(state="unavailable")
    result = dict(state=latest.value, edges=_edges(points[-4:]))
    # Extend the envelope backwards once as we test older parent legs.
    window = analysis.window
    cursor = len(window.candles)
    floor, ceiling = float("inf"), float("-inf")
    for end in range(len(points), 3, -1):
        if "enclosing" in result and len(points) - end > 3:
            break
        group = points[end-4:end]
        state = _state(group)
        if state not in (MarketState.UPTREND, MarketState.DOWNTREND):
            continue
        creator, extreme = group[-2:]
        kind = "high" if state is MarketState.UPTREND else "low"
        if extreme.kind.value != kind or creator.kind == extreme.kind:
            continue
        if "leg" in result and len(points) - end >= 3 and "enclosing" not in result:
            # A countertrend can form inside the original boundaries. Preserve
            # both readings, including intrabar invalidation between vertices.
            while cursor > extreme.index + 1 - window.start_index:
                cursor -= 1
                bar = window.candles[cursor]
                floor, ceiling = min(floor, bar.low), max(ceiling, bar.high)
            low, high = sorted((creator.price, extreme.price))
            if floor >= low and ceiling <= high:
                inside = _correction(analysis.window, creator, extreme, points[end:], None)
                if inside and inside["form"] == "multiple":
                    result["enclosing"] = dict(direction=state.value, creator=creator.index,
                                               correction=inside)
        if "leg" in result and ("reversal" in result or len(points) - end > 3):
            continue
        # The immediately preceding opposite pivot is a hypothesis about the
        # creator. It is not used to promote a medium or long point.
        turn = points[end] if end < len(points) else None
        bms = None
        if turn is not None and turn.kind == creator.kind:
            bms = BMSAnalysisRequest(creator.index, extreme.index, turn.index)
        request = SegmentAnalysisRequest(
            MarketSegment(group[0].index, extreme.index), level, bms=bms,
            sms=SMSAnalysisRequest(extreme.index, creator.index))
        checks = evaluate_selected_segment(analysis.window, analysis.hierarchy, request)
        sms = checks.sms
        if sms.value is None:
            if "leg" not in result:
                result["unresolved"] = sms.reason.value
                break
            continue
        leg = dict(direction=state.value, origin=creator.index, extreme=extreme.index,
                   creator_price=creator.price, price=extreme.price, status=sms.value.status.value,
                   event=sms.value.event_index)
        if bms and sms.value.event_index is not None and sms.value.event_index > turn.index:
            # Only call a continuation BMS when the counter-turn came first.
            if checks.bms.value and checks.bms.value.breakout_index == sms.value.event_index:
                leg["status"] = "bms_confirmed"
        if "leg" not in result:
            result["leg"] = leg
            result["correction"] = _correction(window, creator, extreme, points[end:], leg["event"])
        if leg["status"] == "sms_confirmed":
            result["reversal"] = _reversal(analysis.window, group, points[end:], leg["event"])
    return result
