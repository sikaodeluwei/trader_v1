"""Closed-bar decisions for Episodes 278–279. Prices and grades come from the charts."""

from trading.strategy import inspect_setup


QUESTIONS = {
    "parent_phase": ["Early or continuing", "Late"],
    "parent_scale": ["Larger", "Equal and accepted", "Too small"],
    "parent_break": ["Failed break", "Defence lost"],
    "correction_phase": ["Late or ending", "Still developing"],
    "correction_scale": ["Smaller", "Equal or larger"],
    "correction_end": ["Confirmed end", "Unconfirmed"],
    "form": ["Simple", "Complex"],
    "entry": ["First high/low", "Class one", "Second high/low", "Class three", "Invalid"],
    "signal_quality": ["Valid shape and overlap", "Reject signal"],
    "entry_strength": ["Effective trend bar", "Weak entry"],
    "location": ["Suitable on both charts", "Unsuitable"],
    "protection": ["Signal wick", "Parent defence"],
}


def _location(frame, close, target, sign):
    """Nearest live line on either side and open imbalances on this chart."""
    start = max(frame["gaps"], default=0)
    broken = {e["source"] for c in frame["candle"][start:] for e in c["breaks"]}
    live = [p for p in frame["isolated"] if p["index"] >= start and p["index"] not in broken]
    support = max((p["price"] for p in live if p["kind"] == "low" and p["price"] <= close),
                  default=None)
    resistance = min((p["price"] for p in live if p["kind"] == "high" and p["price"] >= close),
                     default=None)
    line = resistance if sign > 0 else support
    low, high = sorted((close, target))
    return dict(support=support, resistance=resistance,
                obstacle=line if line is not None and low <= line <= high and line != target else None,
                zones=[z for z in frame["zones"] if z["index"] >= start])


def evaluate(five, thirty, selection=None, answers=None, max_points=None):
    """Stop at the first incomplete stage. Never use a raw study verdict as input."""
    if answers is None:
        answers = {}
    if not isinstance(answers, dict) or any(
            k not in QUESTIONS or (v != "" and v not in QUESTIONS[k]) for k, v in answers.items()):
        raise ValueError("Invalid strategy assessment.")
    if max_points is not None and (type(max_points) not in (float, int)
                                   or not 0 < max_points < float("inf")):
        raise ValueError("Enter a positive finite risk limit in points.")
    result = dict(bias="watch", stage="30m parent", questions=[], steps={}, suggestions={})

    def stop(reason, status="wait"):
        if status in ("reset", "reassess", "skip"):
            result["bias"] = "watch"
        return dict(result, reason=reason, status=status)

    def ask(*names):
        result["questions"].extend(names)
        return any(not answers.get(k) for k in names)

    s = inspect_setup(five, thirty, selection, through="parent")
    if not s.get("parent") or s["status"] == "reset":
        return stop(s["reason"], s["status"])
    p = s["parent"]
    up = s["bias"] == "long"
    sign = 1 if up else -1
    breach = s["breach"]
    label = "低1" if up else "高1"
    result["steps"]["30m"] = dict(
        origin=p["start"], direction=p["direction"], phase=answers.get("parent_phase"),
        strength=p["estimate"], scale=answers.get("parent_scale"),
        defence=breach, counter_move=dict(label=label, time=s["counter"]), evidence=p["evidence"])
    if p["boxed"]:
        return stop("Parent remains inside a range candidate.", "reassess")
    if p["estimate"] <= 0:
        return stop("Parent strength unclassified.")
    if p["estimate"] < 5:
        return stop("Parent too weak.", "skip")
    if p["defence"] is None:
        return stop("No confirmed parent medium defence.")
    if breach["state"] != "intact":
        if breach["state"] not in ("wick only", "back inside"):
            return stop("Parent defence breached. Reassess direction.", "reassess")
        if ask("parent_break"):
            return stop("Judge the return inside the parent defence.", "review")
        if answers["parent_break"] == "Defence lost":
            return stop("Parent defence lost.", "reassess")
    if not s["counter"]:
        return stop("Waiting for a completed 30m " + label + ".")
    missing = ask("parent_phase", "parent_scale")
    hints = result["suggestions"]
    reading = p["evidence"]
    if reading["phase"]:
        hints["parent_phase"] = "Late" if reading["phase"] == "late" else "Early or continuing"
    if reading["scale"] in ("smaller", "larger"):
        hints["parent_scale"] = "Too small" if reading["scale"] == "smaller" else "Larger"
    if answers.get("parent_phase") == "Late":
        return stop("Parent too late.", "skip")
    if answers.get("parent_scale") == "Too small":
        return stop("Parent scale too small.", "skip")
    if missing:
        return stop("Judge parent phase and scale before inspecting 5m.", "review")

    result.update(bias=s["bias"], stage="5m correction")
    failed = breach["state"] != "intact"
    s = inspect_setup(five, thirty, selection, through="correction", failed_break=failed)
    c = s.get("correction")
    if not c:
        return stop(s["reason"], s["status"])
    ending = c["ending"]
    step = dict(origin=c["start"], direction=c["direction"], phase=answers.get("correction_phase"),
                strength=c["estimate"], scale=answers.get("correction_scale"),
                defence=ending["medium"], signal=None, evidence=c["evidence"])
    result["steps"]["5m"] = step
    if c["direction"] == p["direction"] or c["depth"] >= 1:
        return stop("No smaller opposing move inside this parent.", "reassess")
    if c["estimate"] <= 0:
        return stop("Correction strength unclassified.")
    if c["estimate"] >= 8:
        return stop("Strong correction. Reassess the parent.", "reassess")
    if c["defence"] is None:
        return stop("No confirmed correction medium defence.")
    strong = p["estimate"] >= 8
    confirmation = not strong or c["estimate"] >= 5
    evidence = ending["medium"]["state"] == "held" or ending["pattern"]
    # Episodes 278 and 279 show a potential class-one turn or outside
    # reversal before the correction's medium defence is lost. Only the
    # strong-parent route may submit this separate evidence for review.
    if strong and c.get("price_turn"):
        result["price_turn"] = c["price_turn"]
        evidence = True
    result.update(confirmation_required=confirmation, end_evidence=ending["evidence"])
    if confirmation and not evidence:
        return stop("Await a held medium break or matching reversal.")
    missing = ask("correction_phase", "correction_scale", "form")
    reading = c["evidence"]
    if reading["phase"] == "late" or ending["medium"]["state"] == "held" or ending["pattern"]:
        hints["correction_phase"] = "Late or ending"
    elif reading["phase"] == "continuing" and not evidence:
        hints["correction_phase"] = "Still developing"
    # The accepted parent is at least 30m. A larger-than-5m move
    # cannot be ranked against that parent from this chart alone.
    if reading["scale"] in ("smaller", "current"):
        hints["correction_scale"] = "Smaller"
    if reading["short"]["form"] and reading["medium"]["form"] in (None, reading["short"]["form"]):
        hints["form"] = reading["short"]["form"]
    if confirmation:
        missing |= ask("correction_end")
    if answers.get("correction_scale") == "Equal or larger":
        return stop("Correction too large. Reassess the parent.", "reassess")
    if answers.get("correction_phase") == "Still developing":
        return stop("Correction still developing.")
    if confirmation and answers.get("correction_end") == "Unconfirmed":
        return stop("Correction end unconfirmed.")
    if missing:
        return stop("Judge the correction before testing a signal.", "review")
    if strong != (answers["form"] == "Simple"):
        return stop("Mixed combination outside the illustrated routes.", "review")

    result.update(stage="5m entry", route="strong/simple" if strong else "intermediate/complex")
    s = inspect_setup(five, thirty, selection, failed_break=failed)
    step["signal"] = s.get("test")
    if s["status"] != "review":
        return stop(s["reason"], s["status"])
    plan = s["plan"].copy()
    close = plan["reference"]
    result["location"] = {key: _location(frame, close, plan["t1"], sign)
                          for key, frame in (("30m", thirty), ("5m", five))}
    result["quality"] = s["quality"]
    # A prior strict break can count even when that entry failed. Whether
    # it tested the same key area remains a chart judgment (Episode 173).
    bars = five["bars"]
    side = "high" if up else "low"
    result["prior_breaks"] = [b["time"] for i, b in enumerate(bars[:-1])
                              if s["turn"] < b["time"] and sign*(b[side]-bars[i-1][side]) > 0]
    missing = ask("entry", "signal_quality", "entry_strength", "location")
    for key, rejected in (("entry", "Invalid"), ("signal_quality", "Reject signal"),
                          ("entry_strength", "Weak entry"), ("location", "Unsuitable")):
        if answers.get(key) == rejected:
            return stop(rejected + ".", "skip")
    if missing:
        return stop("Check signal class, shape, entry strength and both charts.", "review")
    if answers["entry"] == "Second high/low" and not result["prior_breaks"]:
        return stop("No earlier break for a second attempt.")
    if strong != (answers["entry"] in ("First high/low", "Class one")):
        return stop("Signal class does not match this route.", "skip")

    result.update(stage="risk", setup=s["setup"], signal=s["test"]["time"])
    if ask("protection"):
        return stop("Choose a protective level.", "review")
    if answers["protection"] == "Parent defence":
        plan["stop"] = p["defence"]
    distance = sign * (close-plan["stop"])
    if distance <= 0:
        return stop("Protection is on the wrong side of the entry.", "skip")
    plan.update(protection=answers["protection"],
                reward_risk=sign*(plan["t1"]-close)/distance, risk_points=distance,
                max_points=max_points, quantity=0)
    result["plan"] = plan
    if max_points is None:
        return stop("Set a one-unit risk limit in points.", "review")
    if distance > max_points:
        return stop("One unit exceeds the planned risk limit.", "skip")
    plan["quantity"] = 1
    return stop("Eligible for one-unit replay at a qualifying next open.", "candidate")
