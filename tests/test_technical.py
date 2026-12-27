from datetime import datetime, timezone
import json
from types import SimpleNamespace

import pytest

from trading.analysis.replay import Bar, Replay, STEP, example_bars
from trading.analysis.swing_review import defence_study
from trading.analysis.technical import compare_waves
from trading.data.ninjatrader import mnq_history
from trading.journal import Journal


def chart(*ohlc):
    start = datetime(2026, 1, 6, tzinfo=timezone.utc)
    bars = tuple(Bar(start + i * STEP, *row) for i, row in enumerate(ohlc))
    return Replay(bars, synthetic=True).snapshot(len(bars))["five"]


def test_defence_is_limited_to_the_selected_move_and_confirmed_prefix():
    bars = example_bars()
    replay = Replay(bars, synthetic=True)
    # Low 183 exists at this close but still lacks right-hand confirmation.
    early = replay.snapshot(184)["five"]
    assert defence_study(early, 120, "rise")["level"] is None
    assert defence_study(early, 184, "rise") is None
    later = replay.snapshot(210)["five"]
    assert defence_study(later, 100, "rise")["level"]["index"] == 183
    assert defence_study(later, 120, "fall")["level"]["index"] == 131
    assert defence_study(later, 184, "rise")["level"] is None
    interrupted = Replay(bars[:150] + bars[151:], synthetic=True).snapshot(210)["five"]
    assert defence_study(interrupted, 120, "rise") is None


@pytest.mark.parametrize("direction,kind,sign", [("rise", "low", -1), ("fall", "high", 1)])
def test_defence_distinguishes_touches_from_wick_and_close_crossings(direction, kind, sign):
    bar = {"close": 10}
    frame = dict(bars=[{}, bar], structure={"medium": {}}, gaps=[],
                 medium=[dict(index=0, kind=kind, price=10)])
    for offset, close, expected in [(-1, -1, "no_cross"), (0, -1, "touch"),
                                    (1, 0, "pierce"), (1, 1, "close_beyond")]:
        bar[kind], bar["close"] = 10 + sign * offset, 10 + sign * close
        assert defence_study(frame, 0, direction)["last_bar"] == expected


def test_engulf_is_a_body_test_and_extreme_cross_is_separate():
    readings = chart((10, 14, 7, 8), (8, 14, 6, 11), (11, 15, 8, 13),
                     (12, 16, 6, 10), (10, 10, 10, 10))["candle"]
    assert readings[1]["engulf"] == "bullish"
    assert not readings[1]["same_bar_break"]  # equality at 14
    assert readings[2]["after_engulf"] == dict(aligned=True, crossed=True, closed_beyond=False)
    assert "engulf" not in readings[3]  # outside wick range but smaller body
    assert "after_engulf" not in readings[3]
    assert readings[4]["overlap"] is None


def test_bearish_same_bar_and_overlapping_ranges_count_only_once():
    reading = chart((12, 14, 11, 13), (12, 15, 10, 14), (14, 16, 8, 9))["candle"][-1]
    assert reading["engulf"] == "bearish" and reading["same_bar_break"]
    assert reading["close_below"]
    assert reading["overlap"] == 5 / 8


def test_dual_break_has_no_invented_order_and_follows_original_levels():
    r = chart((10, 11, 9, 10), (12, 13, 11, 12), (9, 10, 8, 9),
              (10, 12, 9, 11), (11, 13, 8, 12), (12, 15, 7, 14),
              (14, 14, 10, 12), (12, 13, 6, 7), (7, 16, 6, 15), (15, 17, 14, 16))["candle"]
    assert "resistance" not in r[2]["prior_levels"]
    assert r[2]["confirmed"] == "resistance"
    assert r[3]["prior_levels"]["resistance"]["price"] == 13
    assert not r[4]["breaks"]
    assert {(b["role"], b["closed_beyond"]) for b in r[5]["breaks"]} == {
        ("resistance", True), ("support", False)}
    assert not r[5]["follow"]
    for i in range(6, 9):
        assert {e["price"] for e in r[i]["follow"] if e["bar"] == 5} == {8, 13}
    assert all(e["bar"] != 5 for e in r[9]["follow"])


@pytest.mark.parametrize("sign", [1, -1])
def test_first_crossings_keep_older_levels_and_independent_follow_through(sign):
    def bar(price):
        p = 20 + sign * price
        return p, p + .25, p - .25, p

    # Resistance at 10, 8 and 6 (or mirrored supports). A touch of 10
    # crosses both inner levels, then the next candle clears the outer one.
    rows = [bar(p) for p in (4, 10, 3, 8, 4, 6, 5, 10, 11, 7, 9, 12)]
    readings = chart(*rows)["candle"]
    assert {b["source"] for b in readings[7]["breaks"]} == {3, 5}
    assert [b["source"] for b in readings[8]["breaks"]] == [1]
    assert {(b["source"], b["beyond"]) for b in readings[9]["follow"]} == {
        (1, False), (3, False), (5, True)}
    assert [b["source"] for b in readings[11]["follow"]] == [1]
    assert chart(*rows[:8])["candle"] == readings[:8]


def test_macd_mean_seed_linear_prices_and_independent_restart():
    # A ramp of one point per bar has a 7-point difference in SMA seed lags.
    rows = [(i, i + 1, i - 1, i) for i in range(1, 146)]
    points = chart(*rows)["indicators"]
    assert points[24]["dif"] is None
    assert points[25]["dif"] == 7
    assert points[32]["dea"] is None
    assert points[33]["dea"] == 7 and points[33]["hist"] == 0
    assert points[142]["ema144"] is None and points[144]["ema144"] == 73.5
    assert not any("cross" in m for m in points)
    bars = example_bars()
    frame = Replay(bars[:150] + bars[151:], synthetic=True).snapshot(190)["five"]
    assert frame["indicators"][150]["dif"] is None
    assert frame["indicators"][150]["ema21"] is None
    assert frame["candle"][150]["prior_levels"] == {}
    assert "engulf" not in frame["candle"][150]
    assert all(z["index"] >= 150 for z in frame["zones"])


@pytest.mark.parametrize("sign", [1, -1])
def test_compare_completed_runs_only_after_opposite_cross(sign):
    # First run has no left boundary. Touching DEA in run two must not split it.
    hist = [-1, 3, 0, 2, -1, 1, 1, -1]
    prices = [10, 12, 11, 10, 9, 12, 13, 10]
    bars = [SimpleNamespace(index=i, candle=SimpleNamespace(high=v * sign, low=v * sign))
            for i, v in enumerate(prices)]
    values = [dict(hist=v * sign, dif=d * sign)
              for v, d in zip(hist, [1, 5, 3, 4, 2, 6, 4, 2])]
    compare_waves(bars, values)
    assert [i for i, p in enumerate(values) if "cross" in p] == [1, 4, 5, 7]
    assert not any("comparison" in p for p in values[:-1])
    result = values[-1]["comparison"]
    assert result["weaker"] == ["peak", "area"]
    assert result["previous"]["area"] == 5
    assert result["previous"]["price_bar"] == 1
    assert result["previous"]["dif_bar"] == 1
    assert result["current"]["price"] == 13 * sign
    assert result["current"]["price_bar"] == 6
    assert result["current"]["dif_bar"] == 5


def test_mnq_file_uses_utc_close_and_cannot_create_mes_trades(tmp_path):
    path = tmp_path / "history.txt"
    path.write_text("".join(f"20260106 00{i:02}00;100;{100+i};99;101;8\n"
                            for i in range(1, 16) if i != 8))
    replay = Replay(mnq_history(path), instrument="MNQ", synthetic=False)
    assert [b.timestamp.minute for b in replay.bars] == [0, 10]
    assert replay.bars[0].high == 105
    journal = Journal(tmp_path / "tmp.db")
    snap = replay.snapshot(1)
    payload = dict(action="long", dataset=replay.dataset, reason="test")
    with pytest.raises(ValueError, match="reviews only"):
        journal.record(snap, payload)
    journal.record(snap, dict(payload, action="review", frame="five", index=0,
                              issue="Incorrect", layer="candle"))
    log = journal.history()
    assert log["trades"] == []
    assert log["reviews"][0]["source"] == "MNQ history"
    assert json.loads(log["reviews"][0]["detected"])[0]["geometry"]["body_ratio"] == 1 / 6


@pytest.mark.parametrize("sign", [1, -1])
def test_candidate_leg_requires_direction_and_resolves_only_known_crossings(sign):
    def bar(p):
        price = 20 + sign * p
        return price, price + .25, price - .25, price

    trend = [bar(p) for p in (10, 8, 12, 9, 13, 10)]
    before = chart(*trend)["structure"]
    assert before["medium"]["state"] == "unavailable"
    assert before["short"]["edges"]["shape"] == "parallel"
    assert before["short"]["leg"]["status"] == "pullback_only"
    assert chart(*trend, bar(7))["structure"]["short"]["leg"]["status"] == "sms_confirmed"
    touch = chart(*trend, bar(11), bar(13))["structure"]["short"]["leg"]
    assert touch["event"] is None
    continuation = chart(*trend, bar(11), bar(14))["structure"]["short"]["leg"]
    assert continuation["status"] == "bms_confirmed" and continuation["event"] == 7
    dual = chart(*trend, bar(11), (20, 36, 4, 21))["structure"]["short"]
    assert dual["unresolved"] == "ohlc_intrabar_order_ambiguous"
    assert "leg" not in dual
