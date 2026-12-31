"""Gold chart readings, not a broker export or independent test set.

Header prices have decimals. Whole numbers on 278 approximate visible
wick/body relationships. Relative bar times avoid guessing clock labels.
"""
from datetime import datetime, timedelta, timezone
from dataclasses import replace
import json

import pytest

from trading.analysis.replay import Bar, Replay, STEP, _frame, example_bars, load_closures
from trading.strategy import _turn_at_extreme
from trading.workflow import QUESTIONS, evaluate


def chart(rows, minutes=15):
    start = datetime(2000, 1, 1, tzinfo=timezone.utc)
    bars = tuple(Bar(start+timedelta(minutes=i*minutes), *v) for i, v in enumerate(rows))
    return _frame(bars, f"{minutes}m", "XAUUSD")


# 278 at 16:50–17:06. The marked three-bar turn is followed by a red close.
FIRST = [(4650, 4672, 4648, 4670), (4670, 4677, 4662, 4666),
         (4666, 4669, 4645, 4646.53), (4646.53, 4650.20, 4635.62, 4636.06)]


@pytest.mark.parametrize("mirror", [False, True])
def test_278_turn_needs_its_own_next_bar_and_keeps_middle_wick(mirror):
    rows = FIRST if not mirror else [(10000-o, 10000-l, 10000-h, 10000-c) for o,h,l,c in FIRST]
    sign = 1 if mirror else -1
    before = chart(rows[:3])
    assert not any(t.get("pattern") == "three-bar turn" for t in before["candle"][-1].get("entries", []))
    f = chart(rows)
    test, location = _turn_at_extreme(f, 0, 1, sign)
    assert location == "at extreme" and test["pattern"] == "three-bar turn"
    assert (test["extreme"], test["signal"], test["same_bar"]) == (1, 2, False)
    assert test["trigger"] == (5355 if mirror else 4645)
    assert _turn_at_extreme(chart(rows + [rows[-1]]), 0, 1, sign) == (None, None)


def test_278_second_top_requires_an_intervening_pullback_and_a_fresh_break():
    # 20:09–20:27. Summarise the earlier peak and separation. Test the
    # actual final four-candle sequence without assuming a divergence.
    rows = [(4716, 4731, 4712, 4730), (4730, 4736, 4729, 4733),
            (4690, 4692, 4661, 4665), (4706.26, 4717.64, 4701.83, 4716.32),
            (4716.32, 4734.87, 4715.60, 4722.66), (4722.66, 4723, 4700, 4707.22),
            (4707.22, 4708.13, 4684.54, 4693.75)]
    test, location = _turn_at_extreme(chart(rows), 0, 1, -1)
    assert location == "wick retest" and test["extreme"] == 4
    assert _turn_at_extreme(chart(rows[:-1]), 0, 1, -1) == (None, None)
    rows[1] = (4740, 4750, 4739, 4741)
    assert _turn_at_extreme(chart(rows), 0, 1, -1) == (None, None)


def test_279_same_colour_outside_close_is_distinct_from_a_body_engulf():
    # Headers at 11:48 and 11:49. Neither bar needs to change colour.
    bars = [(3343.34, 3343.86, 3342.21, 3343.32),
            (3343.32, 3345.32, 3341.32, 3341.46)]
    f = chart(bars, 5)
    assert "engulf" not in f["candle"][-1]
    test, location = _turn_at_extreme(f, 0, 1, -1)
    assert location == "at extreme" and test["same_bar"]
    assert test["pattern"] == "outside close" and test["trigger"] == 3342.21
    for row in [(3343.32, 3345.32, 3341.32, 3342.21), (3343.32, 3343.86, 3341.32, 3341.46)]:
        assert _turn_at_extreme(chart([bars[0], row], 5), 0, 1, -1) == (None, None)


def test_strong_parent_can_review_a_price_turn_but_cannot_skip_end_judgment():
    # Synthetic integration check. Make two counter-bodies flat to leave
    # three pullbacks, then close outside the preceding range at a new low.
    bars = list(example_bars()[:151])
    for i in (132, 135):
        bars[i] = replace(bars[i], open=bars[i].close)
    bars[-1] = replace(bars[-1], open=6017, low=6015.75, high=6022, close=6021)
    snap = Replay(tuple(bars), synthetic=True).snapshot(151)
    assert snap["strategy"]["parent"]["estimate"] == 8
    correction = snap["strategy"]["correction"]
    assert correction["estimate"] == 5 and correction["ending"]["evidence"] == "End unresolved"
    assert snap["strategy"]["review_focus"] == "Review price turn"

    def decide(end):
        answers = {k: v[0] for k, v in QUESTIONS.items()}
        answers["correction_end"] = end
        return evaluate(snap["five"], snap["thirty"], answers=answers, max_points=6)

    pending = decide("")
    assert pending["price_turn"]["pattern"] == "outside close"
    assert pending["stage"] == "5m correction" and "plan" not in pending
    assert decide("Unconfirmed")["status"] == "wait"
    assert decide("Confirmed end")["plan"]["stop"] == 6015.75


def test_reviewed_closure_preserves_parent_only_and_scan_matches_prefix(tmp_path):
    bars = example_bars()
    resumed = bars[:108] + tuple(replace(b, timestamp=b.timestamp+timedelta(hours=1)) for b in bars[108:])
    a, b = resumed[107].timestamp+STEP, resumed[108].timestamp
    file = tmp_path / "breaks.json"
    file.write_text(json.dumps([[a.isoformat(), b.isoformat()]]))
    closures = load_closures(file)
    replay = Replay(resumed, synthetic=True, closures=closures)
    default = Replay(resumed, synthetic=True)
    assert replay.dataset != default.dataset
    assert default.snapshot(151)["thirty"]["gaps"] == [18]
    current = replay.snapshot(151)
    assert current["thirty"]["closures"] == [18] and not current["thirty"]["gaps"]
    assert current["five"]["gaps"] == [108] and "entries" not in current["five"]["candle"][108]
    assert current["strategy"]["parent"]["start"] == bars[84].timestamp.isoformat()
    assert current["strategy"]["turn"] == resumed[131].timestamp.isoformat()
    assert replay.snapshot(109)["thirty"]["state"] == "unavailable"
    for snap in replay.scan():
        i = snap["cursor"]
        if i in (109, 114, 151):
            prefix = Replay(resumed[:i], synthetic=True, closures=closures).snapshot(i)
            assert (snap["workflow"], snap["strategy"]) == (prefix["workflow"], prefix["strategy"])
        if i == 151:
            break
    with pytest.raises(ValueError, match="exact gap"):
        Replay(resumed, synthetic=True, closures=[(a,b+STEP)])
    missing = Replay(resumed[:144]+resumed[145:], synthetic=True, closures=closures).snapshot(156)
    assert missing["thirty"]["gaps"] == [24]
    assert "parent" not in missing["strategy"]
