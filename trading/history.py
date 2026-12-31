"""Offline replay of the course checklist and a separate, hypothetical T1 study."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
from shutil import copyfile

from trading.analysis.replay import Replay, STEP
from trading.ai_review import assisted, load_judgments
from trading.data.ninjatrader import mnq_history
from trading.data.ohlc_csv_loader import load_ohlc_market_window
from trading.strategy import diagnostic_screen, meets_parent_checks
from trading.workflow import QUESTIONS, evaluate


def decisions(replay, reviews=None, *, protection=None, max_points=None):
    """Recompute only the current uninterrupted sequence, never a future feature."""
    bars = replay.bars
    start = 0
    for end in range(1, len(bars)+1):
        if end < len(bars) and bars[end].timestamp - bars[end-1].timestamp == STEP:
            continue
        session = Replay(bars[start:end], synthetic=replay.source == "Synthetic",
                         instrument=replay.instrument)
        for i in range(1, end-start+1):
            snapshot = session.snapshot(i)
            note = assisted(snapshot, reviews or {}, start+i)
            if note and protection and note["workflow"]["stage"] == "risk":
                note["workflow"] = evaluate(snapshot["five"], snapshot["thirty"],
                                            answers=dict(note["answers"], protection=protection),
                                            max_points=max_points)
            yield dict(cursor=start+i, as_of=snapshot["as_of"], parent_audit=snapshot["parent_audit"],
                       workflow=snapshot["workflow"], assisted=note, **snapshot["strategy"])
        start = end


def _observe(position, bar, cursor):
    """One hypothetical unit. A gap through a stop is filled at the open."""
    sign = 1 if position["bias"] == "long" else -1
    stop, target = position["plan"]["stop"], position["plan"]["t1"]
    if "fill" not in position:
        if sign*(bar.open-stop) <= 0 or sign*(target-bar.open) <= 0:
            return "skipped_open"
        if "max_points" in position["plan"] and abs(bar.open-stop) > position["plan"]["max_points"]:
            return "skipped_risk"
        position.update(fill=bar.open, entry_cursor=cursor, entry_time=bar.timestamp.isoformat())
    if sign*(bar.open-stop) <= 0:
        outcome, price = "stop", bar.open
    elif sign*(bar.open-target) >= 0:
        outcome, price = "target", target
    else:
        hit_stop = bar.low <= stop if sign > 0 else bar.high >= stop
        hit_target = bar.high >= target if sign > 0 else bar.low <= target
        if hit_stop and hit_target:
            return "unknown_order"
        if not hit_stop and not hit_target:
            return None
        outcome, price = ("stop", stop) if hit_stop else ("target", target)
    position.update(exit_price=price, points=sign*(price-position["fill"]))
    return outcome


def retry_allowed(first, current, diagnostic=False):
    if diagnostic:
        return (all(r["parent"]["estimate"] >= 8 and r["correction"]["turns"] == 1
                    for r in (first, current)) and current["test"]["time"] >= first["observed_at"])
    return (first["route"] == current["route"] == "strong/simple"
            and current["signal"] >= first["observed_at"])


def study(bars, readings, log, *, diagnostic=False, parent_checks=False):
    """Stream every decision to log. Outcomes never feed the recognition engine."""
    position = None
    attempts = {}
    history = []

    def finish(outcome, i):
        position.update(outcome=outcome, end_cursor=i,
                        observed_at=(bars[i-1].timestamp+STEP).isoformat())
        history.append(position)
        if diagnostic or "fill" in position:
            attempts.setdefault(position["setup"], []).append(position)

    for row in readings:
        i = row["cursor"]
        bar = bars[i-1]
        if position:
            if bar.timestamp - bars[i-2].timestamp != STEP:
                finish("gap", i-1)
                position = None
            else:
                outcome = _observe(position, bar, i)
                if outcome:
                    finish(outcome, i)
                    position = None
        if diagnostic:
            eligible = row["status"] == "review" and (not parent_checks or meets_parent_checks(row))
            decision = row
        else:
            decision = (row.get("assisted") or row)["workflow"]
            eligible = decision["status"] == "candidate"
        if eligible:
            previous = attempts.get(decision["setup"], [])
            # One optional retry on a genuinely new signal after a stopped
            # strong/simple example. Never infer a retry from a later win.
            if position:
                action = "already_tracking"
            elif previous and not (
                len(previous) == 1 and previous[0]["outcome"] == "stop"
                and retry_allowed(previous[0], decision, diagnostic)
            ):
                action = "repeat"
            else:
                action = "retry" if previous else "first"
                position = dict(decision, cursor=i, attempt=action)
                if not diagnostic and row.get("assisted"):
                    position["judgment"] = {k: v for k, v in row["assisted"].items() if k != "workflow"}
                    position["as_of"] = row["as_of"]
                position.pop("study", None)
            row = dict(row, study=action)
        if log is not None:
            log(row)
    if position:
        finish("end_of_data", len(bars))
    return history


def _totals(history):
    resolved = [p["points"] for p in history if "points" in p]
    return dict(outcomes=Counter(p["outcome"] for p in history),
                tracked=len(history), filled=sum("fill" in p for p in history),
                resolved=len(resolved), gross_points=sum(resolved) if resolved else None)


def run(replay, directory, review_file=None, *, protection=None, max_points=None):
    if protection is not None or max_points is not None:
        if replay.instrument != "MES":
            raise ValueError("Strategy simulations require MES.")
        if (protection not in QUESTIONS["protection"] or type(max_points) not in (int, float)
                or not isfinite(max_points) or max_points <= 0 or not review_file):
            raise ValueError("Supply judgments, a protective level and a positive risk limit.")
    reviews = load_judgments(review_file, replay.dataset)
    directory.mkdir(parents=True, exist_ok=False)
    if review_file:
        copyfile(review_file, directory / "judgments.json")
    checked, reviewed = Counter(), Counter()
    counts, reasons, screens, provisional = Counter(), Counter(), Counter(), Counter()
    stages, verdicts, blockers = Counter(), Counter(), Counter()
    endings, warnings, focus = Counter(), Counter(), Counter()
    defences, missing, run_checks = Counter(), Counter(), Counter()
    with (directory / "decisions.jsonl").open("w", encoding="utf8") as stream:
        def record(row):
            decision = row["workflow"]
            stages[decision["stage"]] += 1
            verdicts[decision["status"]] += 1
            blockers[decision["reason"]] += 1
            if row.get("assisted"):
                reading = row["assisted"]["workflow"]
                checked[reading["stage"]] += 1
                reviewed[reading["reason"]] += 1
            counts[row["status"]] += 1
            reasons[row["reason"]] += 1
            if "screen" in row:
                screens[row["screen"]] += 1
                audit = row["parent_audit"]
                defences[audit["status"]] += 1
                if row["screen"] == "Missing parent defence":
                    missing[audit["status"]] += 1
                run_checks["pass" if meets_parent_checks(row) else "fail"] += 1
                endings[row["correction"]["ending"]["evidence"]] += 1
                warnings.update(row["quality"]["warnings"])
                focus[row["review_focus"]] += 1
                verdict, explanation = diagnostic_screen(row)
                provisional[verdict] += 1
                row = dict(row, provisional=verdict, explanation=explanation)
            print(json.dumps(row, ensure_ascii=False), file=stream)

        readings = decisions(replay, reviews, protection=protection, max_points=max_points)
        approved = study(replay.bars, readings, record)
    with (directory / "decisions.jsonl").open(encoding="utf8") as stream:
        history = study(replay.bars, map(json.loads, stream), None, diagnostic=True)
    with (directory / "decisions.jsonl").open(encoding="utf8") as stream:
        # Run independently. An earlier, excluded trigger must not occupy a slot.
        screened = study(replay.bars, map(json.loads, stream), None, diagnostic=True, parent_checks=True)
    summary = dict(trend_method="directional_run", dataset=replay.dataset, source=replay.source, instrument=replay.instrument,
                   from_bar=replay.bars[0].timestamp.isoformat(),
                   through=(replay.bars[-1].timestamp+STEP).isoformat(),
                   workflow=dict(stages=stages, decisions=verdicts, reasons=blockers,
                                 protection=protection, max_points=max_points, **_totals(approved)),
                   assisted=dict(stages=checked, reasons=reviewed),
                   bars=len(replay.bars), decisions=counts, reasons=reasons, screens=screens,
                   provisional=provisional, endings=endings, warnings=warnings, review_focus=focus,
                   defences=defences, missing_defences=missing, run_checks=run_checks,
                   study="Unreviewed mechanical triggers, one unit, next open, signal stop, T1",
                   costs_included=False, parent_checks=_totals(screened), **_totals(history))
    for name, content in (("strategy", approved), ("study", history), ("parent-checks", screened), ("summary", summary)):
        (directory / (name+".json")).write_text(json.dumps(content, indent=2, ensure_ascii=False),
                                               encoding="utf8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--mnq-history", type=Path)
    source.add_argument("--csv", type=Path, help="Five-minute MES history")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--judgments", type=Path)
    parser.add_argument("--protection", choices=QUESTIONS["protection"])
    parser.add_argument("--max-points", type=float)
    args = parser.parse_args()
    if args.mnq_history:
        replay = Replay(mnq_history(args.mnq_history), instrument="MNQ", synthetic=False)
    else:
        replay = Replay(load_ohlc_market_window(args.csv, instrument="MES", timeframe="5m").candles,
                        synthetic=False)
    out = args.out or Path.home()/".trader-v1"/"studies"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    print(out, flush=True)
    print(json.dumps(run(replay, out, args.judgments, protection=args.protection,
                         max_points=args.max_points), indent=2))
