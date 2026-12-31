"""Prepare closed-bar questions and validate optional offline AI observations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from trading.analysis.replay import Replay, load_closures
from trading.data.ninjatrader import mnq_history
from trading.data.ohlc_csv_loader import load_ohlc_market_window
from trading.workflow import QUESTIONS, evaluate


def judgment_packet(snapshot, answers=None):
    """Expose only reached stages. The identity always includes both closed charts."""
    f, t = snapshot["five"], snapshot["thirty"]
    decision = evaluate(f, t, answers=answers) if answers else snapshot["workflow"]
    bars = [chart["bars"][max(chart["gaps"], default=0):] for chart in (t, f)]
    identity = [snapshot["instrument"], snapshot["strategy"].get("parent"), *bars]
    key = sha256(json.dumps(identity, sort_keys=True, allow_nan=False).encode()).hexdigest()
    evidence = dict(parent=snapshot["strategy"].get("parent"), thirty=bars[0], decision=decision)
    if "5m" in decision["steps"]:
        evidence.update(five=bars[1], correction=snapshot["strategy"]["correction"])
    choices = {k: QUESTIONS[k] for k in decision["questions"]
               if k != "protection" and not (answers or {}).get(k)}
    return dict(cursor=snapshot["cursor"], key=key, as_of=snapshot["as_of"],
                prompt="Assess only the open judgments for this close. Omit uncertain fields. "
                       "Separate phase, chart scale and strength. Compare only aligned moves. "
                       "Suggestions are provisional. Distinguish the phase at the extreme from a later turn. "
                       "Check short and medium swings separately. The 1h path uses whole hours. "
                       "Missing DIF or an unconfirmed comparison "
                       "does not settle scale or phase. There is no fixed near-zero cutoff. "
                       "Give chart reasons. Never prescribe a trade or change a measurement.",
                evidence=evidence, answers=answers or {}, choices=choices)


def load_judgments(path, dataset):
    if not path:
        return {}
    bundle = json.loads(path.read_text(encoding="utf8"))
    if bundle["dataset"] != dataset:
        raise ValueError("Judgments belong to a different replay.")
    result = {}
    for item in bundle["reviews"]:
        answers = item["answers"]
        if (not isinstance(answers, dict)
                or any(k == "protection" or k not in QUESTIONS or v not in QUESTIONS[k]
                       for k, v in answers.items())):
            raise ValueError("Invalid discretionary answers.")
        i = item["cursor"]
        if type(i) is not int or i < 1 or i in result:
            raise ValueError("Invalid or duplicate judgment cursor.")
        result[i] = dict(key=_text(item["key"], 64), answers=answers,
                         reason=_text(item["reason"]), reviewer=_text(bundle["reviewer"]),
                         disclosure=_text(bundle["disclosure"]))
    return result


def assisted(snapshot, reviews, cursor):
    note = reviews.get(cursor)
    if not note or "selection" in snapshot["strategy"] or not snapshot["workflow"]["questions"]:
        return None
    question = judgment_packet(snapshot, note["answers"])
    decision = question["evidence"]["decision"]
    if note["key"] == question["key"] and set(note["answers"]) <= set(decision["questions"]):
        return dict(note, workflow=decision)
    return None


END = ("developing", "possible turn", "unclear")
ENTRY = ("supportive", "mixed", "weak", "unclear")
PROMPT = (
    "Review this close only. In Episodes 278–279 the 5m move opposes the 30m parent. "
    "Is the correction still developing or showing a possible turn? A wick, an inner "
    "break or MACD alone cannot confirm an end. Separately judge the entry candle "
    "against signal overlap and room to the next obstacle (Episode 173). "
    "Use unclear when needed. Give a concrete observation and the remaining uncertainty. "
    "Do not assign a trade verdict or change any prices."
)


def packet(snapshot):
    setup = snapshot["strategy"]
    if setup["status"] != "review":
        raise ValueError("Select a trigger for AI review.")
    evidence = dict(instrument=snapshot["instrument"], as_of=snapshot["as_of"], setup=setup)
    for name in ("thirty", "five"):
        frame = snapshot[name]
        bars = frame["bars"]
        start = max(frame["gaps"], default=0)
        if name == "five":
            # Include the entire correction plus at least 60 bars where available.
            turn = next(i for i in range(start, len(bars)) if bars[i]["time"] == setup["turn"])
            start = max(start, min(turn, len(bars)-60))
        evidence[name] = bars[start:]
    encoded = json.dumps(evidence, sort_keys=True, allow_nan=False).encode()
    return dict(key=sha256(encoded).hexdigest(), cursor=snapshot["cursor"], prompt=PROMPT,
                choices=dict(correction_end=END, entry_quality=ENTRY), evidence=evidence)


def _text(value, limit=500):
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise ValueError("Missing or invalid AI review text.")
    return value.strip()


def load_reviews(directory, dataset):
    """An optional, private sidecar. It cannot supply prices or assessment answers."""
    path = directory / "ai-reviews.json"
    if not path.exists():
        return {}
    bundle = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(bundle, dict) or bundle.get("dataset") != dataset:
        raise ValueError("AI reviews belong to a different replay.")
    reviewer = _text(bundle.get("reviewer"), 100)
    disclosure = _text(bundle.get("disclosure"))
    if not isinstance(bundle.get("reviews"), list):
        raise ValueError("Expected an AI review list.")
    results = {}
    fields = {"cursor", "key", "correction_end", "entry_quality", "reason", "uncertainty"}
    for item in bundle["reviews"]:
        if not isinstance(item, dict) or set(item) != fields:
            raise ValueError("Unexpected AI review fields.")
        i = item["cursor"]
        if (type(i) is not int or i < 1 or i in results
                or item["correction_end"] not in END or item["entry_quality"] not in ENTRY):
            raise ValueError("Invalid or duplicate AI observation.")
        results[i] = dict(item, reviewer=reviewer, disclosure=disclosure,
                          key=_text(item["key"], 64), reason=_text(item["reason"]),
                          uncertainty=_text(item["uncertainty"]))
    return results


def matching_review(snapshot, reviews):
    item = reviews.get(snapshot["cursor"])
    if item and snapshot["strategy"]["status"] == "review" and item["key"] == packet(snapshot)["key"]:
        return item
    return None


def export(replay, directory, output, *, workflow=False):
    summary = json.loads((directory / "summary.json").read_text(encoding="utf8"))
    if summary["dataset"] != replay.dataset:
        raise ValueError("Study belongs to a different replay.")
    resolved = set()
    notes = directory / "assessments.json"
    if notes.exists():
        previous = json.loads(notes.read_text(encoding="utf8"))
        if previous["dataset"] != replay.dataset:
            raise ValueError("Assessments belong to a different replay.")
        resolved = {r["cursor"] for r in previous["reviews"] if r["verdict"] != "Unclear"}
    count = 0
    with (directory / "decisions.jsonl").open(encoding="utf8") as stream, output.open("x", encoding="utf8") as out:
        for row in map(json.loads, stream):
            if workflow:
                if row["workflow"]["status"] != "review":
                    continue
                snap = replay.snapshot(row["cursor"])
                question = judgment_packet(snap, (row.get("assisted") or {}).get("answers"))
                if question["choices"] and question["evidence"]["decision"]["status"] == "review":
                    print(json.dumps(question, ensure_ascii=False), file=out)
                    count += 1
                continue
            if row.get("provisional") != "Unclear" or row["cursor"] in resolved:
                continue
            # Never pass the history row, prior notes or the simulated results to a model.
            question = packet(replay.snapshot(row["cursor"]))
            print(json.dumps(question, ensure_ascii=False), file=out)
            count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--mnq-history", type=Path)
    source.add_argument("--csv", type=Path)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--closures", type=Path)
    parser.add_argument("--workflow", action="store_true", help="Export reached judgment questions")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.mnq_history:
        replay = Replay(mnq_history(args.mnq_history), instrument="MNQ", synthetic=False,
                        closures=load_closures(args.closures))
    else:
        replay = Replay(load_ohlc_market_window(args.csv, instrument="MES", timeframe="5m").candles,
                        synthetic=False, closures=load_closures(args.closures))
    print(export(replay, args.study, args.out, workflow=args.workflow), "review packets written")
