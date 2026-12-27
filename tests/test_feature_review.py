from datetime import datetime, timezone
import json

import pytest

from trading.analysis.replay import Bar, Replay, STEP
from trading.journal import Journal


def replay(rows, gap=None):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    bars = tuple(Bar(start + (i + int(gap is not None and i >= gap)) * STEP, *b)
                 for i, b in enumerate(rows))
    return Replay(bars, synthetic=True)


def prices(*seq):
    return [(v, v+.25, v-.25, v) for v in seq]


def mirror(rows, sign):
    if sign == 1:
        return rows
    return [(40-o, 40-l, 40-h, 40-c) for o, h, l, c in rows]


def test_box_requires_reactions_and_separates_touches_from_failed_excursions():
    rows = [(10, 11, 9, 10), (11, 13, 10, 11), (9, 10, 7, 9),
            (11, 14, 10, 11), (9, 10, 6, 9), (11, 14, 10, 11),
            (9, 10, 6, 9), (10, 11, 9, 10), (11, 15, 10, 14)]
    r = replay(rows)
    assert not r.snapshot(4)["five"]["formations"]
    assert r.snapshot(5)["five"]["formations"][0]["status"] == "potential"
    assert r.snapshot(6)["five"]["formations"][0]["status"] == "two_sided"
    box, = r.snapshot(8)["five"]["formations"]
    assert (box["lower"], box["upper"], box["status"]) == (7, 13, "four_rejections")
    assert [p["reaction"] for p in box["contacts"]] == [2, 3, 4, 5, 6, 7]
    assert not r.snapshot(9)["five"]["formations"]
    assert not replay(rows, gap=6).snapshot(8)["five"]["formations"]
    touches = replay(prices(10, 12, 8, 12, 8, 12, 8, 10))
    assert touches.snapshot(8)["five"]["formations"][0]["status"] == "two_sided"


@pytest.mark.parametrize("sign", [1, -1])
def test_channel_requires_a_response_on_both_copied_edges(sign):
    rows = mirror(prices(10, 8, 12, 9, 13, 11), sign)
    r = replay(rows)
    assert not r.snapshot(5)["five"]["formations"]
    fit, = r.snapshot(6)["five"]["formations"]
    assert fit["kind"] == ("rising_channel" if sign == 1 else "falling_channel")
    assert fit["slope"] == .5 * sign
    assert [c["index"] for c in fit["contacts"]] == [1, 2, 3, 4]
    through = mirror(prices(10, 8, 12, 9, 15, 14), sign)
    assert not replay(through).snapshot(6)["five"]["formations"]


@pytest.mark.parametrize("sign", [1, -1])
def test_inner_trend_can_be_a_complex_correction_until_parent_break(sign):
    rows = mirror(prices(10, 11, 8, 12, 9, 13, 10, 12, 9.5, 11, 8, 10), sign)
    r = replay(rows)
    def view(i):
        return r.snapshot(i)["five"]["structure"]["short"]
    assert view(7)["correction"]["form"] == "developing"
    assert view(8)["correction"]["form"] == "single"
    older = view(10)["enclosing"]["correction"]
    assert older["turns"] == [6, 8] and older["origin"] == 5
    assert older["distance"] == 4 and older["bars"] == 4
    assert "enclosing" not in view(11)
    assert "enclosing" not in view(12)
    assert view(10)["enclosing"]["correction"] == older


@pytest.mark.parametrize("sign", [1, -1])
def test_shift_alone_and_failed_retest_before_or_after_shift(sign):
    r = replay(mirror(prices(10, 8, 12, 9, 13, 8, 11, 9), sign))
    def reversal(r, i):
        return r.snapshot(i)["five"]["structure"]["short"]["reversal"]
    assert reversal(r, 6)["status"] == "incomplete"
    assert reversal(r, 7)["failed_retest"] is None
    event = reversal(r, 8)
    assert event["direction"] == ("bearish" if sign == 1 else "bullish")
    assert event["status"] == "pattern" and event["failed_retest"] == 6
    assert event["new_extreme"] == event["shift"] == 5
    other = replay(mirror(prices(10, 11, 8, 12, 9, 13, 10, 12, 8, 11), sign))
    event = reversal(other, 10)
    assert event["failed_retest"] == 7 and event["shift"] == 8
    assert event["return_through_prior"] == 6 and event["status"] == "pattern"


@pytest.mark.parametrize("sign", [1, -1])
def test_same_bar_and_next_bar_tests_are_separate_and_causal(sign):
    rows = mirror([(11, 12, 9, 10), (10, 14, 8, 13), (13, 15, 12, 13.5)], sign)
    r = replay(rows)
    signal = r.snapshot(2)["five"]["candle"][-1]
    assert signal["signals"][0]["engulf"] and signal["signals"][0]["rejection"]
    assert signal["entries"][0]["same_bar"]
    assert signal["entries"][0]["status"] == "close_beyond"
    after = r.snapshot(3)["five"]["candle"]
    assert after[1] == signal
    test = after[-1]["entries"][0]
    assert test["status"] == "wick_only" and test["signal"] == 1
    assert not test["same_bar"] and not test["closed_beyond"]
    assert "entries" not in replay(rows, gap=2).snapshot(3)["five"]["candle"][-1]


@pytest.mark.parametrize("next_bar,status", [
    ((10, 10.5, 9, 10), "delayed"),
    ((10, 11, 8, 10.5), "no_break"),
    ((11, 12, 10, 10), "wrong_body"),
    ((10, 12, 10, 11.5), "close_beyond"),
])
def test_entry_never_skips_to_a_later_break(next_bar, status):
    rows = [(10, 11, 9, 10), (10, 11, 8.5, 10), next_bar, (10, 13, 9, 12)]
    c = replay(rows).snapshot(4)["five"]["candle"]
    assert c[2]["entries"][0]["status"] == status
    assert all(e["signal"] != 1 for e in c[3].get("entries", []))


def test_outside_rejection_has_independent_questions_and_no_assumed_order():
    f = replay([(10, 11, 9, 10), (10, 12, 8, 10)]).snapshot(2)["five"]
    assert {case["direction"] for case in f["review"]} == {"bullish", "bearish"}
    assert all(not case["evidence"]["entries"] for case in f["review"])
    assert "entries" not in f["candle"][-1]


def test_stale_parent_has_no_current_review_or_shape():
    rows = [row for row in prices(10, 8, 12, 9, 13, 11) for _ in range(6)]
    rows += prices(10, 9, 8, 7, 6, 5)
    r = replay(rows, gap=36)
    assert r.snapshot(36)["thirty"]["formations"]
    stale = r.snapshot(42)["thirty"]
    assert not stale["formations"] and not stale["review"] and not stale["structure"]


def test_judgment_logs_engine_evidence_and_cannot_override_rules(tmp_path):
    r = replay([(10, 11, 9, 10), (10, 11, 8, 10), (10, 12, 9, 11.5)])
    snap = r.snapshot(3)
    db = Journal(tmp_path / "review.db")
    payload = dict(dataset=r.dataset, action="review", frame="five", index=2,
                   layer="review", topic="signal", direction="bullish", issue="Unclear", reason="Location unclear",
                   evidence={"approved": True})
    db.record(snap, payload)
    entry, = db.history()["reviews"]
    saved, = json.loads(entry["detected"])
    assert saved["evidence"]["entries"][0]["trigger"] == 11
    assert "approved" not in saved["evidence"] and db.history()["trades"] == []
    assert snap == r.snapshot(3)
    for change in (dict(index=1), dict(topic="reversal"), dict(issue="Trade"), dict(direction="bearish")):
        with pytest.raises(ValueError):
            db.record(snap, payload | change)
