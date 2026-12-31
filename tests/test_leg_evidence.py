from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from trading.analysis.leg import leg_macd, zero_path
from trading.analysis.replay import Replay, example_bars
from trading.analysis.technical import compare_waves
from trading.strategy import _move


@pytest.mark.parametrize("sign", [1, -1])
def test_zero_return_requires_a_directional_excursion(sign):
    def path(*values):
        return zero_path([(i, None if v is None else sign*v) for i, v in enumerate(values)], sign)

    assert path(None, None)["state"] == "no DIF"
    assert path(None, -2, -1)["state"] == "no directional DIF"
    first = path(-1, 0, 3, 6)
    assert first["state"] == "no return" and first["crossings"] == 1
    pullback = path(10, 6, 8, 5)
    assert pullback["peak"]["dif"] == sign*8 and pullback["deepest"]["dif"] == sign*5
    touch = path(3, 0, 2)
    assert touch["state"] == "touched zero" and touch["crossings"] == 0
    tangled = path(3, 0, -1, -2, 4, 1)
    assert tangled["state"] == "crossed zero" and tangled["crossings"] == 2
    assert tangled["deepest"] == dict(time=3, dif=-2*sign)


def test_hourly_comparison_uses_only_contained_hours_and_prior_warmup():
    origin = datetime(2026, 1, 1, tzinfo=timezone.utc)
    bars = [dict(time=(origin+timedelta(minutes=30*i)).isoformat(), close=i) for i in range(56)]
    f = dict(bars=bars, indicators=[dict(dif=1)]*56, gaps=[], timeframe="30m")
    hourly = leg_macd(f, 49, 54, 1)["hourly"]
    assert hourly["samples"] == hourly["known"] == 2
    assert hourly["first"] == bars[50]["time"]
    assert hourly["last"] == pytest.approx(14)
    # A gap resets warm-up. A missing first half cannot be paired across a closure either.
    f["gaps"] = [40]
    assert leg_macd(f, 49, 54, 1)["hourly"]["state"] == "no DIF"
    f.update(gaps=[], bars=bars[:52]+bars[53:], indicators=f["indicators"][:-1])
    assert leg_macd(f, 49, 53, 1)["hourly"]["samples"] == 1


def test_price_can_lead_dif_but_comparison_waits_for_opposite_cross():
    highs = [1, 4, 5, 3, 7, 6, 4]
    bars = [SimpleNamespace(index=i, candle=SimpleNamespace(high=v, low=v-1))
            for i, v in enumerate(highs)]
    values = [dict(hist=h, dif=d) for h, d in zip([-1, 2, 1, -1, 1, 1, -1], [0, 5, 4, 2, 2, 3, 1])]
    compare_waves(bars, values)

    def through(count, start=1):
        frame = dict(bars=[dict(time=str(i)) for i in range(count)], indicators=values[:count])
        return leg_macd(frame, start, 4, 1)

    before, after = through(6), through(7)
    assert before["comparison"] is None and before["path"] == after["path"]
    assert after["path"]["last"] == 2 and after["after_tip"]["dif"] == 1
    pair = after["comparison"]
    assert pair["at_tip"] and not pair["full_runs_inside"]
    assert pair["confirmed_on"] == "6" and pair["current"]["dif_time"] == "5"
    assert pair["current"]["price_time"] == "4" and pair["weaker"] == ["DIF", "peak", "area"]
    assert through(7, 2)["comparison"] is None  # earlier DIF peak preceded the selection


def test_explaining_unclassified_momentum_preserves_the_measurement():
    f = Replay(example_bars(), synthetic=True).snapshot(20)["five"]
    for i, b in enumerate(f["bars"][:10]):
        b.update(high=11, low=9, open=11 if i%2 else 9, close=9 if i%2 else 11)
    f.update(formations=[], zones=[dict(kind="ADJACENT", direction="uptrend", index=5)])
    move = _move(f, 0, 9, 1, explain=True)
    score = move.pop("evidence")["momentum"]
    assert move == _move(f, 0, 9, 1)
    assert score["aligned"] == 4 and score["opposing_runs"] == 5
    assert score["complex_pullbacks"] is None and score["overlap"] == 1
    assert score["adjacent"] == 1 and score["fvg"] == 0
    assert sum(score["points"].values()) == move["estimate"] == 0
