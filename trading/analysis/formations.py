"""Local price formations with explicit, inspectable contact evidence."""

from itertools import groupby
from math import isclose


def _fit(bars, turns, slope):
    """Choose the outermost shared wick prices in slope-adjusted coordinates."""
    start = turns[0].index

    def offset(i):
        return slope * (i - start)

    upper = min(p.price - offset(p.index) for p in turns if p.kind.value == "high")
    lower = max(p.price - offset(p.index) for p in turns if p.kind.value == "low")
    if upper <= lower:
        return None
    contacts = []
    for p in turns:
        i = p.index
        b = bars[i]
        high = p.kind.value == "high"
        price = (upper if high else lower) + offset(i)
        if isclose(price, p.price, rel_tol=0, abs_tol=1e-9):
            price = p.price
        # A strict close away on the following bar is the reaction proxy.
        # A through-body line or a touch with no response cannot validate it.
        if high:
            if price < max(b["open"], b["close"]) or price > b["high"]:
                return None
        elif price > min(b["open"], b["close"]) or price < b["low"]:
            return None
        following = bars[i + 1]["close"] - offset(i + 1)
        if not lower < following < upper:
            return None
        contacts.append(dict(index=i, kind=p.kind.value, price=price, reaction=i+1,
                             pierced=p.price != price))

    for i in range(start, turns[-1].index+2):
        if not lower - 1e-9 <= bars[i]["close"] - offset(i) <= upper + 1e-9:
            return None
    kind = "range" if not slope else "rising_channel" if slope > 0 else "falling_channel"
    return dict(kind=kind, start=start, upper=upper, lower=lower, slope=slope,
                contacts=contacts, status="potential" if len(turns) == 3 else "two_sided",
                as_of=len(bars)-1)


def formations(bars, isolated):
    """Use alternating isolated reactions, including turns omitted from swing lines."""
    turns = []
    for kind, run in groupby(isolated, key=lambda p: p.kind.value):
        choose = max if kind == "high" else min
        turns.append(choose(run, key=lambda p: p.price))
    if len(turns) < 3:
        return []
    fits = []
    # Establish both edges before counting four separate failed excursions.
    # A fitted box alone cannot supply its own failed-attempt evidence.
    if len(turns) >= 6:
        box = _fit(bars, turns[-6:], 0)
        if box and all(c["pierced"] for c in box["contacts"][2:]):
            box["status"] = "four_rejections"
            fits.append(box)
    if len(turns) >= 4:
        group = turns[-4:]
        box = _fit(bars, group, 0)
        if box and not fits:
            fits.append(box)
        highs = [p for p in group if p.kind.value == "high"]
        lows = [p for p in group if p.kind.value == "low"]
        if highs[1].price > highs[0].price and lows[1].price > lows[0].price:
            anchors = lows
        elif highs[1].price < highs[0].price and lows[1].price < lows[0].price:
            anchors = highs
        else:
            anchors = None
        if anchors:
            a, b = anchors
            channel = _fit(bars, group, (b.price-a.price)/(b.index-a.index))
            if channel:
                fits.append(channel)
    if not fits:
        box = _fit(bars, turns[-3:], 0)
        if box:
            fits.append(box)
    # Choose the fit using the last reaction alone. A later outside close
    # retires it without falling back to a wider box on the same turns.
    active = []
    for fit in fits:
        since = fit["contacts"][-1]["reaction"] + 1
        if all(fit["lower"] - 1e-9 <= bars[i]["close"] - fit["slope"]*(i-fit["start"])
               <= fit["upper"] + 1e-9 for i in range(since, len(bars))):
            active.append(fit)
    return active
