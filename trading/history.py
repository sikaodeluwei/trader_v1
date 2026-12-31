"""Offline replay of the course checklist and a separate, hypothetical T1 study."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from trading.analysis.replay import Replay, STEP
from trading.data.ninjatrader import mnq_history
from trading.data.ohlc_csv_loader import load_ohlc_market_window
from trading.strategy import assess, meets_parent_checks, provisional_answers


def decisions(replay):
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
            yield dict(cursor=start+i, as_of=snapshot["as_of"], parent_audit=snapshot["parent_audit"],
                       **snapshot["strategy"])
        start = end


def _observe(position, bar, cursor):
    """One hypothetical unit. A gap through a stop is filled at the open."""
    sign = 1 if position["bias"] == "long" else -1
    stop, target = position["plan"]["stop"], position["plan"]["t1"]
    if "fill" not in position:
        if sign*(bar.open-stop) <= 0 or sign*(target-bar.open) <= 0:
            return "skipped_open"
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


def study(bars, readings, log, *, parent_checks=False):
    """Stream every decision to log. Outcomes never feed the recognition engine."""
    position = None
    attempts = {}
    history = []

    def finish(outcome, i):
        position.update(outcome=outcome, end_cursor=i,
                        observed_at=(bars[i-1].timestamp+STEP).isoformat())
        history.append(position)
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
        if row["status"] == "review" and (not parent_checks or meets_parent_checks(row)):
            previous = attempts.get(row["setup"], [])
            # One optional retry on a genuinely new signal after a stopped
            # strong/simple example. Never infer a retry from a later win.
            if position:
                action = "already_tracking"
            elif previous and not (
                len(previous) == 1 and previous[0]["outcome"] == "stop"
                and previous[0]["parent"]["estimate"] >= 8
                and previous[0]["correction"]["turns"] == 1
                and row["parent"]["estimate"] >= 8 and row["correction"]["turns"] == 1
                and row["test"]["time"] >= previous[0]["observed_at"]
            ):
                action = "repeat"
            else:
                action = "retry" if previous else "first"
                position = dict(row, attempt=action)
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


def run(replay, directory):
    directory.mkdir(parents=True, exist_ok=False)
    counts, reasons, screens, provisional = Counter(), Counter(), Counter(), Counter()
    endings, warnings, focus = Counter(), Counter(), Counter()
    defences, missing, run_checks = Counter(), Counter(), Counter()
    with (directory / "decisions.jsonl").open("w", encoding="utf8") as stream:
        def record(row):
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
                verdict, explanation = assess(row, provisional_answers(row))
                provisional[verdict] += 1
                row = dict(row, provisional=verdict, explanation=explanation)
            print(json.dumps(row, ensure_ascii=False), file=stream)

        history = study(replay.bars, decisions(replay), record)
    with (directory / "decisions.jsonl").open(encoding="utf8") as stream:
        # Run independently. An earlier, excluded trigger must not occupy a slot.
        screened = study(replay.bars, map(json.loads, stream), None, parent_checks=True)
    summary = dict(trend_method="directional_run", dataset=replay.dataset, source=replay.source, instrument=replay.instrument,
                   from_bar=replay.bars[0].timestamp.isoformat(),
                   through=(replay.bars[-1].timestamp+STEP).isoformat(),
                   bars=len(replay.bars), decisions=counts, reasons=reasons, screens=screens,
                   provisional=provisional, endings=endings, warnings=warnings, review_focus=focus,
                   defences=defences, missing_defences=missing, run_checks=run_checks,
                   study="Unreviewed mechanical triggers, one unit, next open, signal stop, T1",
                   costs_included=False, parent_checks=_totals(screened), **_totals(history))
    for name, content in (("study", history), ("parent-checks", screened), ("summary", summary)):
        (directory / (name+".json")).write_text(json.dumps(content, indent=2, ensure_ascii=False),
                                               encoding="utf8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--mnq-history", type=Path)
    source.add_argument("--csv", type=Path, help="Five-minute MES history")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.mnq_history:
        replay = Replay(mnq_history(args.mnq_history), instrument="MNQ", synthetic=False)
    else:
        replay = Replay(load_ohlc_market_window(args.csv, instrument="MES", timeframe="5m").candles,
                        synthetic=False)
    out = args.out or Path.home()/".trader-v1"/"studies"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    print(out, flush=True)
    print(json.dumps(run(replay, out), indent=2))
