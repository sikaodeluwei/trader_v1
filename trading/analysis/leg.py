"""MACD evidence for a selected price leg. No fixed near-zero tolerance."""

from datetime import datetime, timedelta

from .technical import ema


def zero_path(samples, sign):
    """Follow DIF from the directional side back towards zero inside the leg.

    A crossing *into* that side starts a possible excursion. It is not a
    return. Show raw crossings even when the lines are tangled (304).
    """
    known = [(t, sign*d) for t, d in samples if d is not None]
    result = dict(samples=len(samples), known=len(known), crossings=0,
                  origin=samples[0][1] if samples else None, first=None,
                  peak=None, deepest=None, last=None)
    if not known:
        return dict(result, state="no DIF")
    result["last"] = known[-1][1]*sign
    previous_side = previous = peak = deepest = None
    for t, d in known:
        if d != 0:
            if previous_side is not None and (previous_side > 0) != (d > 0):
                result["crossings"] += 1
            previous_side = d
        if d > 0 and result["first"] is None:
            result["first"] = t
        if d > 0 and (previous is None or d > previous):
            peak = dict(time=t, dif=sign*d)
        elif peak and d < previous and (deepest is None or d < deepest):
            deepest = d
            result.update(peak=peak, deepest=dict(time=t, dif=sign*d))
        previous = d
    if deepest is not None:
        state = "crossed zero" if deepest < 0 else "touched zero" if deepest == 0 else "moved toward zero"
    elif result["first"] is None:
        state = "no directional DIF"
    else:
        state = "no return"
    return dict(result, state=state)


def _hourly(frame, start, end, sign):
    """Use only whole clock hours, including for warm-up. Never join half hours across a gap."""
    bars = frame["bars"]
    closes, indices = [], []
    first = max(frame["gaps"], default=0)
    for i in range(first+1, end+1):
        if bars[i]["time"][14:16] != "30":
            continue
        right = datetime.fromisoformat(bars[i]["time"])
        if right - datetime.fromisoformat(bars[i-1]["time"]) != timedelta(minutes=30):
            continue
        closes.append(bars[i]["close"])
        indices.append(i-1)
    fast, slow = ema(closes, 12), ema(closes, 26)
    return zero_path([(bars[i]["time"], None if b is None else a-b)
                      for i, a, b in zip(indices, fast, slow) if i >= start], sign)


def leg_macd(frame, start, end, sign):
    """Keep scale observations through the tip separate from later confirmation."""
    bars, values = frame["bars"], frame["indicators"]
    samples = [(bars[i]["time"], values[i]["dif"]) for i in range(start, end+1)]
    result = dict(path=zero_path(samples, sign), comparison=None, after_tip=None)
    if end < len(bars)-1:
        result["after_tip"] = dict(bars=len(bars)-end-1, dif=values[-1]["dif"], time=bars[-1]["time"])
    if frame.get("timeframe") == "30m":
        result["hourly"] = _hourly(frame, start, end, sign)

    # A price high can precede the DIF peak. Wait for the opposite
    # crossover, and distinguish a comparison of earlier pushes from one
    # that actually covers the selected extreme.
    side = "high" if sign > 0 else "low"
    for i in range(len(values)-1, start, -1):
        cmp = values[i].get("comparison")
        if not cmp or cmp["side"] != side:
            continue
        a, b = cmp["previous"], cmp["current"]
        if min(a["price_bar"], a["dif_bar"]) < start or b["price_bar"] > end:
            continue

        def point(w):
            return dict(price=w["price"], price_time=bars[w["price_bar"]]["time"],
                        dif=w["dif"], dif_time=bars[w["dif_bar"]]["time"],
                        peak=w["peak"], area=w["area"])

        result["comparison"] = dict(previous=point(a), current=point(b), weaker=cmp["weaker"],
                                    confirmed_on=bars[i]["time"], at_tip=b["price_bar"] == end,
                                    full_runs_inside=start <= a["start"] and b["end"] <= end)
        break
    return result
