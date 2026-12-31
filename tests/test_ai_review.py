import json

import pytest

from trading.ai_review import (assisted, export, judgment_packet, load_judgments,
                               load_reviews, matching_review, packet)
from trading.analysis.replay import Replay, example_bars
from trading.history import run
from trading.web import _report
from trading.workflow import QUESTIONS


def test_reviewed_batch_uses_only_matching_judgments_and_explicit_mes_risk(tmp_path):
    replay = Replay(example_bars()[:172], synthetic=True)
    q = judgment_packet(replay.snapshot(151))
    answers = {k: v[0] for k, v in QUESTIONS.items()
               if k not in ("parent_break", "correction_end", "protection")}
    item = dict(cursor=151, answers=answers, key=q["key"], reason="Synthetic example")
    path = tmp_path / "notes.json"
    path.write_text(json.dumps(dict(dataset=replay.dataset, reviewer="Test",
                                    disclosure="Artificial answers", reviews=[item])))
    run(replay, tmp_path / "accepted", path, protection="Signal wick", max_points=3)
    case, = json.loads((tmp_path / "accepted" / "strategy.json").read_text(encoding="utf8"))
    assert case["cursor"] == 151 and case["outcome"] == "stop" and case["points"] == -2.25
    assert case["judgment"]["key"] == item["key"]
    blocked = run(replay, tmp_path / "refused", path, protection="Signal wick", max_points=2)
    assert blocked["workflow"]["tracked"] == 0
    assert blocked["assisted"]["reasons"] == {"One unit exceeds the planned risk limit.": 1}
    report = _report(replay, tmp_path / "refused")
    assert 151 in report["pending"] and 151 not in report["unresolved"]
    assert set(report["unresolved"]) == set(report["pending"]) - {151}
    with pytest.raises(ValueError, match="MES"):
        run(Replay(replay.bars, synthetic=False, instrument="MNQ"), tmp_path / "mnq", path,
            protection="Signal wick", max_points=3)


def test_workflow_questions_stop_at_the_reached_chart_and_match_exact_close(tmp_path):
    r = Replay(example_bars(), synthetic=True)
    snap = r.snapshot(151)
    q = judgment_packet(snap)
    assert set(q["choices"]) == {"parent_scale", "parent_phase"}
    assert "five" not in q["evidence"] and "plan" not in json.dumps(q)
    assert q == judgment_packet(Replay(r.bars[:151], synthetic=True).snapshot(151))
    assert "hourly" in q["evidence"]["decision"]["steps"]["30m"]["evidence"]["macd"]
    answers = dict(parent_phase="Early or continuing", parent_scale="Larger")
    item = dict(cursor=151, answers=answers, key=q["key"], reason="Example parent")
    bundle = dict(dataset=r.dataset, reviewer="Example", disclosure="Test", reviews=[item])
    path = tmp_path / "judgments.json"
    path.write_text(json.dumps(bundle))
    notes = load_judgments(path, r.dataset)
    w = assisted(snap, notes, 151)["workflow"]
    assert w["stage"] == "5m correction" and "plan" not in w
    assert w["suggestions"]["form"] == "Complex"
    assert "form" in judgment_packet(snap, answers)["choices"]
    assert w["status"] == "review" and w["steps"]["5m"]["phase"] is None
    assert w == judgment_packet(Replay(r.bars[:151], synthetic=True).snapshot(151), answers)["evidence"]["decision"]
    assert "hourly" not in w["steps"]["5m"]["evidence"]["macd"]
    assert w["steps"]["5m"]["evidence"]["momentum"]["points"] == snap["strategy"]["correction"]["components"]
    assert assisted(r.snapshot(152), notes, 151) is None
    assert assisted(r.snapshot(151, [13, 21]), notes, 151) is None
    assert "five" in judgment_packet(snap, answers)["evidence"]
    answers["protection"] = "Signal wick"
    path.write_text(json.dumps(bundle))
    with pytest.raises(ValueError, match="discretionary"):
        load_judgments(path, r.dataset)


def test_questions_ignore_future_bars_outcomes_and_notes(tmp_path):
    bars = example_bars()
    replay = Replay(bars, synthetic=True)
    question = packet(replay.snapshot(140))
    assert question == packet(Replay(bars[:140], synthetic=True).snapshot(140))
    assert question["evidence"]["five"][-1]["time"] == bars[139].timestamp.isoformat()
    assert question["evidence"]["thirty"][-1]["time"] == bars[132].timestamp.isoformat()
    directory = tmp_path / "study"
    run(replay, directory)
    (directory / "assessments.json").write_text(json.dumps(dict(dataset=replay.dataset, reviews=[
        dict(cursor=140, verdict="Unclear", note="future result"),
        dict(cursor=151, verdict="Pass")])))
    output = tmp_path / "packets.jsonl"
    count = export(replay, directory, output)
    questions = {q["cursor"]: q for q in map(json.loads, output.read_text(encoding="utf8").splitlines())}
    assert count == len(questions)
    assert questions[140] == json.loads(json.dumps(question))
    assert 151 not in questions
    text = output.read_text(encoding="utf8")
    for field in ('"exit_price"', '"points"', '"study"', '"dataset"', '"total"', 'future result'):
        assert field not in text
    with pytest.raises(FileExistsError):
        export(replay, directory, output)
    with pytest.raises(ValueError, match="trigger"):
        packet(replay.snapshot(3))


def test_reviews_are_separate_and_require_matching_dataset_cursor_and_evidence(tmp_path):
    replay = Replay(example_bars(), synthetic=True)
    snap = replay.snapshot(140)
    item = dict(cursor=140, key=packet(snap)["key"], correction_end="possible turn",
                entry_quality="mixed", reason="A higher low.", uncertainty="Level still intact.")
    bundle = dict(dataset=replay.dataset, reviewer="Example", disclosure="Test", reviews=[item])
    path = tmp_path / "ai-reviews.json"
    assert load_reviews(tmp_path, replay.dataset) == {}
    path.write_text(json.dumps(bundle))
    reviews = load_reviews(tmp_path, replay.dataset)
    assert matching_review(snap, reviews)["reason"] == item["reason"]
    assert matching_review(replay.snapshot(151), reviews) is None
    snap["strategy"]["plan"]["stop"] += .25
    assert matching_review(snap, reviews) is None
    with pytest.raises(ValueError, match="different replay"):
        load_reviews(tmp_path, "unrelated")
    for invalid in ([item, item], [dict(item, stop=0)], [dict(item, entry_quality="buy")],
                    [dict(item, uncertainty=" ")]):
        path.write_text(json.dumps(dict(bundle, reviews=invalid)))
        with pytest.raises(ValueError):
            load_reviews(tmp_path, replay.dataset)
