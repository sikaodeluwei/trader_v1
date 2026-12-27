from datetime import datetime, timezone
import json

import pytest

from trading.analysis.replay import Bar, Replay, STEP, example_bars
from trading.journal import Journal


def bars(*prices):
    start = datetime(2026, 1, 6, tzinfo=timezone.utc)
    return tuple(Bar(start + i * STEP, p, p + .25, p - .25, p)
                 for i, p in enumerate(prices))


def test_wait_for_confirmation_and_complete_aligned_parent():
    replay = Replay(bars(100, 102, 101, 100, 98, 99, 110), synthetic=True)
    assert replay.snapshot(2)["five"]["isolated"] == []
    assert replay.snapshot(3)["five"]["isolated"] == [
        dict(index=1, price=102.25, kind="high", basis="strict")
    ]
    assert replay.snapshot(5)["thirty"]["bars"] == []
    assert replay.snapshot(6)["thirty"]["bars"] == [
        dict(time="2026-01-06T00:00:00+00:00", open=100, high=102.25, low=97.75, close=99)
    ]
    assert replay.snapshot(6)["thirty"] == replay.snapshot(7)["thirty"]


def test_gaps_keep_prior_marks_without_supplying_missing_confirmation():
    original = bars(100, 101, 100, 102, 103, 99, 100, 102, 101, 100, 100, 100)
    snapshot = Replay(original[:4] + original[5:], synthetic=False).snapshot(11)
    assert snapshot["five"]["gaps"] == [4]
    marks = snapshot["five"]["isolated"]
    assert [p["index"] for p in marks if p["kind"] == "high"] == [1, 6]
    assert [b["time"] for b in snapshot["thirty"]["bars"]] == ["2026-01-06T00:30:00+00:00"]


def test_analysis_keeps_old_swings_and_ignores_future_prices():
    source = example_bars()
    prefix = Replay(source[:260], synthetic=True).snapshot(260)
    full = Replay(source, synthetic=True).snapshot(260)
    assert full["five"] == prefix["five"]
    assert full["thirty"] == prefix["thirty"]
    assert full["five"]["isolated"][0]["index"] < 10


def test_persist_all_outcomes_at_replay_closes_and_protect_finished_trades(tmp_path):
    path = tmp_path / "journal.sqlite3"
    replay = Replay(bars(100, 102, 102, 101), synthetic=True)
    journal = Journal(path)
    for i, side in enumerate(["long", "short", "long"], start=1):
        entry = dict(action=side, reason="Test swing", dataset=replay.dataset, price=999)
        journal.record(replay.snapshot(i), entry)
        journal = Journal(path)
        active = journal.history()["trades"][0]
        assert active["exit"] is None
        with pytest.raises(ValueError, match="already open"):
            journal.record(replay.snapshot(i), entry)
        close = dict(action="close", id=active["id"], reason="Exit", dataset=replay.dataset)
        with pytest.raises(ValueError, match="later bar"):
            journal.record(replay.snapshot(i), close)
        journal.record(replay.snapshot(i + 1), close)
        with pytest.raises(ValueError, match="open trade"):
            journal.record(replay.snapshot(i + 1), close)
    trades = Journal(path).history()["trades"]
    assert [t["points"] for t in trades] == [-1, 0, 2]
    assert [t["entry"] for t in trades] == [102, 102, 100]
    assert json.loads(trades[-1]["entry_context"])["thirty"]["state"] == "unavailable"
    with pytest.raises(ValueError, match="No later bar"):
        journal.record(replay.snapshot(4), entry)


def test_short_sign_and_review_evidence_are_scoped_to_source_and_cursor(tmp_path):
    replay = Replay(bars(99, 102, 101), synthetic=True)
    other = Replay(replay.bars, synthetic=False)
    journal = Journal(tmp_path / "journal.sqlite3")
    entry = dict(action="short", reason="Test", dataset=replay.dataset)
    journal.record(replay.snapshot(2), entry)
    close = dict(action="close", id=1, reason="Test", dataset=other.dataset)
    with pytest.raises(ValueError, match="open trade"):
        journal.record(other.snapshot(3), close)
    journal.record(replay.snapshot(3), dict(close, dataset=replay.dataset))
    assert journal.history()["trades"][0]["points"] == 1
    review = dict(action="review", frame="five", layer="isolated", issue="Incorrect",
                  index=1, reason="Review high", dataset=replay.dataset)
    journal.record(replay.snapshot(3), review)
    item = journal.history()["reviews"][0]
    assert json.loads(item["detected"])[0]["kind"] == "high"
    assert item["bar_time"] != item["observed_at"]
    with pytest.raises(ValueError, match="visible candle"):
        journal.record(replay.snapshot(1), review)
