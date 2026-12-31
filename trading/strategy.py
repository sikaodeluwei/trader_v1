"""Episodes 278–279. Closed-bar observations and a conditional replay decision."""

from dataclasses import asdict
from datetime import datetime, timedelta
from itertools import groupby
from statistics import mean, median

from trading.definitions.momentum import Overlap, score_momentum


def _move(frame, start, end, sign):
    """Descriptive Chapter 8.7 estimate. The reviewer supplies the final grade."""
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
    score = score_momentum(bars=len(indices), large_trend_bars=large, aligned_trend_bars=aligned,
                           effective_pullbacks=sum(key for key, _ in groupby(counter)),
                           complex_pullbacks=None, valid_unfilled=len(zones),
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
    return dict(start=bars[start]["time"], end=bars[end]["time"], direction=direction,
                bars=len(indices), estimate=score.total, components=asdict(score),
                fvg=len(zones), overlap=overlap, boxed=boxed, typical_range=typical,
                defence=defence and defence["price"],
                weaker=comparisons[-1]["weaker"] if comparisons else None,
                dif=last["dif"], averages=[last[f"ema{period}"] for period in (21, 55, 144)])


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


def parent_audit(frame, setup):
    """Compare the four-pivot origin with the uninterrupted directional run.

    Walk the existing short line backwards without restarting Chapter 2 pairing.
    The alternative is evidence for review only. Keep the same tip and cursor.
    """
    parent = setup.get("parent")
    if not parent:
        return None
    first = max(frame["gaps"], default=0)
    points = [p for p in frame["short"] if p["index"] >= first]
    sign = 1 if setup["bias"] == "long" else -1
    kind = "low" if sign == 1 else "high"
    tip = next(p["index"] for p in reversed(points) if p["kind"] != kind)
    left = len(points) - 4
    while left > 0:
        prior, later = points[left-1], points[left+1]
        if prior["kind"] != later["kind"] or sign*(later["price"] - prior["price"]) <= 0:
            break
        left -= 1
    origin = next(p["index"] for p in points[left:] if p["kind"] == kind)
    wider = None
    if frame["bars"][origin]["time"] < parent["start"]:
        wider = _move(frame, origin, tip, sign)
    count = sum(p["kind"] == kind for p in points)
    if parent["defence"] is not None:
        status = "inside selection"
    elif wider and wider["defence"] is not None:
        status = "earlier in same run"
    elif any(p["kind"] == kind and first <= p["index"] < origin for p in frame["medium"]):
        status = "before directional run"
    elif count < 3:
        status = "too few same-kind swings"
    else:
        status = "no confirmed medium pivot"
    return dict(status=status, kind=kind, count=count, wider=wider,
                bars_at_tip=tip-first+1,
                passes_with_run=meets_parent_checks({"parent": wider or parent}))


def inspect_setup(five, thirty):
    """Select a provisional parent and isolate its own correction on the lower chart."""
    result = {"status": "watch", "bias": None}

    def finish(reason, status="watch"):
        return dict(result, reason=reason, status=status)

    if not thirty["structure"]:
        return finish("No current completed 30m context.")
    trend = thirty["state"]
    if trend not in ("uptrend", "downtrend"):
        return finish("No directional 30m structure.")
    up = trend == "uptrend"
    sign = 1 if up else -1
    side, other = ("high", "low") if up else ("low", "high")
    points = thirty["short"][-4:]
    tip = next(p for p in reversed(points) if p["kind"] == side)
    origin = next(p for p in points if p["kind"] == other)
    span = (tip["price"] - origin["price"]) * sign
    if span <= 0:
        return finish("Parent pivots do not define a directional move.")
    parent = _move(thirty, origin["index"], tip["index"], sign)
    bars = five["bars"]
    # A partial new session must not borrow the previous session's parent.
    if parent["start"] < bars[max(five["gaps"], default=0)]["time"]:
        return finish("A data gap separates the two charts.")
    end_time = (datetime.fromisoformat(parent["end"]) + timedelta(minutes=30)).isoformat()
    pivot = next((i for i in range(len(bars)-1, -1, -1)
                  if parent["end"] <= bars[i]["time"] < end_time
                  and bars[i][side] == tip["price"]), None)
    if pivot is None:
        return finish("Parent extreme unavailable on the execution chart.")
    result.update(parent=parent, bias="long" if up else "short", target=tip["price"],
                  setup=trend + "/" + parent["end"], turn=bars[pivot]["time"])
    after = bars[pivot+1:]
    if any((b[side]-tip["price"])*sign > 0 for b in after):
        return finish("Fresh parent extreme ends this pullback.", "reset")
    if any((b[other]-origin["price"])*sign < 0 for b in after):
        return finish("Parent origin crossed. Reassess direction.", "reset")
    if not after:
        return finish("Waiting for a counter-move after the parent extreme.")
    deepest = min(range(pivot+1, len(bars)), key=lambda i: sign*bars[i][other])
    price = bars[deepest][other]
    distance = sign * (tip["price"] - price)
    if distance <= 0 or not any(sign*(bars[i][other]-bars[i-1][other]) < 0
                                for i in range(pivot+1, deepest+1)):
        return finish("No opposing lower-chart swing yet.")
    correction = _move(five, pivot, deepest, -sign)
    correction["depth"] = distance / span
    correction["turns"] = sum(pivot < p["index"] <= deepest and p["kind"] == other
                              for p in five["short"])
    defence = correction["defence"]
    correction["ending"] = _ending(five, pivot, deepest, sign, defence)
    correction["defence_crossed"] = correction["ending"]["medium"].get("first") is not None
    result["correction"] = correction
    if parent["defence"] is not None and sign*(price - parent["defence"]) < 0:
        return finish("Parent medium defence crossed. Break validity unresolved.", "reassess")
    if parent["boxed"]:
        return finish("Parent remains inside a range candidate.", "reassess")
    direction = "bullish" if up else "bearish"
    entries = [e for e in five["candle"][-1].get("entries", ())
               if e["direction"] == direction and e["signal"] > pivot]
    if not entries:
        return finish("Waiting for a signal test in the parent direction.")
    # Prefer a completed next-bar test if both it and a new engulf qualify.
    entry = next((e for e in entries if e["status"] == "close_beyond"), entries[0])
    index = entry["signal"]
    result["test"] = dict(time=bars[index]["time"], same_bar=entry["same_bar"],
                          trigger=entry["trigger"], outcome=entry["status"],
                          overlap=five["candle"][index].get("overlap"))
    if entry["status"] != "close_beyond":
        return finish("No aligned close beyond the trigger.")
    if deepest > index:
        return finish("A new correction extreme followed the signal. Intrabar order unknown.",
                      "reassess")
    stop = bars[index][other]
    close = bars[-1]["close"]
    if sign*(close - stop) <= 0 or sign*(tip["price"] - close) <= 0:
        return finish("No room between the signal stop and T1.")
    if not entry["same_bar"] and sign*(bars[-1][other] - stop) < 0:
        return finish("Both signal boundaries crossed on the entry bar.", "reassess")
    result["plan"] = dict(reference=close, stop=stop, t1=tip["price"], t2=price+sign*span,
                          reward_risk=(tip["price"]-close)/(close-stop))
    result["screen"] = screen(parent, correction)
    result["quality"] = _entry_quality(five, index, sign, tip["price"])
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


# Values are assessments, never fields the client may use to replace engine prices.
QUESTIONS = {
    "parent_strength": ["1–4", "5–7", "8–10"],
    "correction_strength": ["1–4", "5–7", "8–10"],
    "parent_phase": ["Early or continuing", "Late"],
    "parent_scale": ["Larger", "Equal and accepted", "Too small"],
    "correction_scale": ["Smaller", "Equal or larger"],
    "parent_defence": ["Intact", "Lost"],
    "correction_end": ["Late and ending", "Confirmed end", "Still developing"],
    "form": ["Simple", "Complex"],
    "entry": ["First or class one", "Second or class three", "Invalid"],
    "location": ["Suitable", "Unsuitable"],
}


def provisional_answers(setup):
    """Only the two measured estimates. Do not infer discretionary labels."""
    answers = dict.fromkeys(QUESTIONS, "")
    for move in ("parent", "correction"):
        score = setup[move]["estimate"]
        if score > 0:
            answers[move+"_strength"] = "1–4" if score < 5 else "5–7" if score < 8 else "8–10"
    return answers


def assess(setup, answers):
    """Apply the illustrated routes. Mixed combinations remain undecided."""
    if setup["status"] != "review" or not isinstance(answers, dict):
        raise ValueError("Select a strategy review at the current close.")
    if set(answers) != set(QUESTIONS) or any(
            value != "" and value not in QUESTIONS[key] for key, value in answers.items()):
        raise ValueError("Invalid strategy assessment.")
    exclusions = {"parent_strength": ("1–4", "Parent too weak"),
                  "parent_phase": ("Late", "Parent too late"),
                  "parent_scale": ("Too small", "Parent scale too small"),
                  "correction_scale": ("Equal or larger", "Correction too large"),
                  "parent_defence": ("Lost", "Parent defence lost"),
                  "correction_end": ("Still developing", "Correction still developing"),
                  "entry": ("Invalid", "Entry invalid"),
                  "location": ("Unsuitable", "Location unsuitable")}
    for field, (value, reason) in exclusions.items():
        if answers[field] == value:
            return "Pass", reason
    if answers["correction_strength"] == "8–10":
        return "Reassess", "Opposing momentum is strong"
    if not all(answers.values()):
        return "Unclear", "Incomplete assessment"
    if setup["parent"]["defence"] is None:
        return "Unclear", "No confirmed parent medium defence"
    strong = answers["parent_strength"] == "8–10"
    if not strong or answers["correction_strength"] == "5–7":
        if answers["correction_end"] != "Confirmed end":
            return "Wait", "Confirmation required"
    if strong and answers["form"] == "Simple" and answers["entry"] == "First or class one":
        return "Candidate", "Strong parent and simple correction"
    if not strong and answers["form"] == "Complex" and answers["entry"] == "Second or class three":
        return "Candidate", "Intermediate parent with confirmation (project interpretation)"
    return "Unclear", "Mixed combination outside the illustrated routes"
