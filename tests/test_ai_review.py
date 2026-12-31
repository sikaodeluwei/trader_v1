import json

import pytest

from trading.ai_review import export, load_reviews, matching_review, packet
from trading.analysis.replay import Replay, example_bars
from trading.history import run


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
