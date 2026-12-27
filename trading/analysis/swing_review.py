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


def swing_review(analysis, level: StructuralLevel, points):
    """Try the last four pivots and one earlier group if a counter-turn exists."""
    latest = _state(points[-4:])
    if latest is None:
        return dict(state="unavailable")
    result = dict(state=latest.value, edges=_edges(points[-4:]))
    for end in (len(points), len(points) - 1):
        if end < 4:
            break
        group = points[end-4:end]
        state = _state(group)
        if state not in (MarketState.UPTREND, MarketState.DOWNTREND):
            continue
        creator, extreme = group[-2:]
        kind = "high" if state is MarketState.UPTREND else "low"
        if extreme.kind.value != kind or creator.kind == extreme.kind:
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
            result["unresolved"] = sms.reason.value
            break
        leg = dict(direction=state.value, origin=creator.index, extreme=extreme.index,
                   creator_price=creator.price, price=extreme.price, status=sms.value.status.value,
                   event=sms.value.event_index)
        if bms and sms.value.event_index is not None and sms.value.event_index > turn.index:
            # Only call a continuation BMS when the counter-turn came first.
            if checks.bms.value and checks.bms.value.breakout_index == sms.value.event_index:
                leg["status"] = "bms_confirmed"
        result["leg"] = leg
        break
    return result
