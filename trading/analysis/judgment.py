"""Separate rule results from open questions. No inferred grades or orders."""


def review_cases(frame):
    if not frame["structure"]:
        return []
    cases = []
    i = len(frame["bars"]) - 1
    fits = frame["formations"]
    if fits:
        question = ("Does the range reading hold despite the competing channel fit?" if len(fits) > 1
                    else "Do the measured contacts represent distinct, meaningful rejections?")
        cases.append(dict(index=i, topic="boundaries", question=question, evidence=fits))
    for level, reading in frame["structure"].items():
        correction = reading.get("correction")
        reversal = reading.get("reversal")
        if "enclosing" in reading:
            cases.append(dict(index=i, topic="enclosing", level=level,
                              question="Is the inner trend part of a larger correction?",
                              evidence=reading["enclosing"]))
        if reversal and reversal["status"] != "expired":
            cases.append(dict(index=i, topic="reversal", level=level,
                              question="Does the shift affect this trend or only an internal swing?",
                              evidence=reversal))
        if correction and correction["active"]:
            cases.append(dict(index=i, topic="pullback", level=level,
                              question="Is the chosen parent still intact at this scale?",
                              evidence=dict(leg=reading["leg"], correction=correction)))
    candle = frame["candle"][i]
    # A bar can reject both extremes. Never let one verdict cover both sides.
    for direction in ("bullish", "bearish"):
        signals = [s for s in candle.get("signals", ()) if s["direction"] == direction]
        entries = [e for e in candle.get("entries", ()) if e["direction"] == direction
                   and e["status"] in ("wick_only", "close_beyond", "delayed")]
        if not signals and not entries:
            continue
        first = min((e["signal"] for e in entries), default=i)
        source = frame["candle"][first]
        start = min((s["index"]-2 for s in source.get("signals", ())
                     if s.get("pattern") == "three-bar turn" and s["direction"] == direction),
                    default=first-1)
        evidence = dict(signals=signals, entries=entries,
                        bars=frame["bars"][start:i+1], geometry=candle["geometry"],
                        overlap=source.get("overlap"), levels=source["prior_levels"])
        if first != i:
            evidence["prior_signals"] = source["signals"]
        cases.append(dict(index=i, topic="signal", direction=direction,
                          question=f"Do location, overlap and strength support the {direction} attempt?",
                          evidence=evidence))
    return cases
