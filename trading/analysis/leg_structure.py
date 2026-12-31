"""Chapter 6 readings inside one selected move, using only the supplied closed chart."""


def swing_path(frame, start, end, sign, level):
    """Keep the form of this whole move separate from interruptions within it.

    Count pushes on one canonical line. An interruption runs from a record
    pivot to the first strict extension of its wick. Both counter turns and
    the intervening bounce must precede that extension.
    """
    bars = frame["bars"]
    side, other = ("high", "low") if sign > 0 else ("low", "high")
    points = [p for p in frame[level] if start <= p["index"] <= end]
    tips = [p for p in points if p["kind"] == side and p["index"] > start]
    origins = [p for p in points if p["kind"] == other and p["index"] < end]
    anchored = bool(origins and origins[0]["index"] == start)
    confirmed = bool(tips and tips[-1]["index"] == end)
    interruptions = []
    record = sign * bars[start][side]
    cursor = start + 1
    pushes = 0
    for tip in tips:
        i = tip["index"]
        for j in range(cursor, i):
            record = max(record, sign * bars[j][side])
        cursor = i + 1
        if sign * tip["price"] <= record:
            continue
        record = sign * tip["price"]
        pushes += 1
        resume = next((j for j in range(i+1, end+1) if sign * bars[j][side] > record), None)
        if resume is None:
            continue
        retracements = [p for p in origins if i < p["index"] < resume]
        if not retracements:
            continue
        # A wick through the selected origin invalidates this interpretation.
        boundary = sign * bars[start][other]
        if any(sign * bars[j][other] <= boundary for j in range(i+1, resume+1)):
            continue
        if sign * bars[resume][other] < min(sign * p["price"] for p in retracements):
            # The extension candle also swept the pullback. Intrabar order is unknown.
            continue
        # The second counter-leg must extend the first. A congestion with
        # no new extreme is recorded separately and earns no deduction.
        deeper = any(sign * (b["price"] - a["price"]) < 0
                     and any(a["index"] < t["index"] < b["index"] for t in tips)
                     for a, b in zip(retracements, retracements[1:]))
        shape = "two-leg" if deeper else "sideways candidate" if len(retracements) > 1 else "single"
        interruptions.append(dict(start=bars[i]["time"], resume=bars[resume]["time"],
                                  turns=[bars[p["index"]]["time"] for p in retracements],
                                  shape=shape))
    form = None
    if anchored and confirmed:
        if pushes >= 2 and interruptions:
            form = "Complex"
        elif len(points) == 2 and pushes == 1:
            form = "Simple"
    return dict(form=form, pushes=pushes, interruptions=interruptions)


def phase_reading(frame, start, end, sign, macd):
    """A confirmed opposite crossover can judge the tip. Price progress is provisional."""
    pair = macd["comparison"]
    if pair and pair["at_tip"]:
        if "DIF" in pair["weaker"]:
            return "late", "DIF weakened at a fresh price extreme confirmed by the opposite crossover."
        if pair["weaker"]:
            return None, "Histogram weakness without weaker DIF. Check the matched swings."
        if sign * (pair["current"]["dif"] - pair["previous"]["dif"]) > 0:
            return "continuing", "The confirmed price and DIF extremes both advanced."
        return None, "DIF did not extend with price."
    side, other = ("high", "low") if sign > 0 else ("low", "high")
    if pair:
        earlier = pair["current"]
        dif = macd["path"]["last"]
        if (sign * (frame["bars"][end][side] - earlier["price"]) > 0
                and dif is not None and sign * (dif - earlier["dif"]) < 0):
            return None, "Price extended with weaker DIF at the extreme. Wait for a confirmed comparison."
    turns = [p for p in frame["short"] if start < p["index"] < end]
    if len(turns) >= 2 and turns[-2]["kind"] == side and turns[-1]["kind"] == other:
        prior, reaction = turns[-2:]
        bars = frame["bars"]
        now = macd["path"]["last"]
        then = frame["indicators"][reaction["index"]]["dif"]
        if (now is not None and then is not None and sign * now > 0 and sign * (now - then) > 0
                and sign * (bars[end][side] - prior["price"]) > 0
                and sign * (reaction["price"] - bars[start][other]) > 0):
            return "continuing", "Price extended after a short swing and DIF expanded on the last push. Provisional."
    return None, "No confirmed comparison at this extreme or clear renewed push."


def scale_reading(frame, start, end, sign, path, swings):
    """Chart-relative scale candidates. Never turn a near miss into a numerical rule."""
    if path["known"] != path["samples"] or path["first"] is None:
        return None, "DIF is incomplete or never reached the move’s side of zero."
    if path["state"] == "no return":
        first = next(i for i in range(start, end+1) if frame["bars"][i]["time"] == path["first"])
        counter = "low" if sign > 0 else "high"
        earlier = sum(start < p["index"] < first and p["kind"] == counter for p in frame["short"])
        if (sign * (path["last"] - frame["indicators"][first]["dif"]) <= 0
                or earlier > 1 or len(swings["interruptions"]) > 1):
            return None, "Late alignment or several price interruptions make the scale ambiguous."
        return "smaller", "A directional push expanded without a DIF return on this chart."
    if path["crossings"] > 1:
        return None, "Repeated zero crossings need a review of the corresponding price swings."
    low = path["deepest"]
    bars = frame["bars"]
    j = next(i for i in range(start, end+1) if bars[i]["time"] == low["time"])
    other = "low" if sign > 0 else "high"
    if not any(sign * (bars[i][other] - bars[i-1][other]) < 0 for i in range(start+1, j+1)
               if bars[i]["time"] > path["peak"]["time"]):
        return None, "No matching price retreat during the DIF return."
    if low["dif"] == 0:
        return "current", "DIF touched zero during the price retreat."
    if sign * low["dif"] < 0:
        dea = frame["indicators"][j].get("dea")
        aligned = any(sign * (frame["indicators"][i].get("dea") or 0) > 0 for i in range(start, j)
                      if bars[i]["time"] <= path["peak"]["time"])
        if aligned and dea is not None and sign * dea < 0:
            return "larger", "DIF and DEA both crossed back through zero during the retreat."
        return None, "No confirmed return of both lines. Check for a shallow overshoot."
    return None, "DIF turned toward zero. Judge proximity on the chart."
