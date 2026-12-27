"""Exercises for conditional assessments, using synthetic closed bars."""

import pytest

from trading.definitions.candles import Advantage, Candle
from trading.definitions.market_structure import MarketState
from trading.definitions.double_doji import confirms_double_doji
from trading.definitions.breakouts import (
    BreakAction, BreakForm, FollowThrough, score_breakout,
)
from trading.definitions.momentum import (
    GapKind, Overlap, find_unfilled_zones, score_momentum,
)


def bar(low, high):
    return Candle(low, high, low, high)


def dd(**changes):
    evidence = dict(
        trend=MarketState.UPTREND, simple_pullback=True, near_ema20=True,
        cluster=[Candle(8, 10, 7, 8), Candle(8, 9, 6, 8.1)],
        breakout=bar(8, 11), breakout_advantage=Advantage.BUYER,
    )
    return confirms_double_doji(**(evidence | changes))


def test_dd_uses_the_entire_cluster_and_explicit_visual_evidence():
    assert dd()
    assert not dd(breakout=bar(8, 10))  # Above last high, only touches first.
    assert not dd(breakout_advantage=Advantage.NONE)
    assert not dd(trend=MarketState.NON_TREND)
    assert not dd(near_ema20=False)
    assert not dd(simple_pullback=False)
    with pytest.raises(ValueError):
        dd(near_ema20="unknown")
    assert dd(trend=MarketState.DOWNTREND, breakout=Candle(8, 8, 5, 5),
              breakout_advantage=Advantage.SELLER)
    assert not dd(trend=MarketState.DOWNTREND, breakout=Candle(8, 8, 6, 6),
                  breakout_advantage=Advantage.SELLER)


@pytest.mark.parametrize("size, accepted", [(1, False), (5, True), (6, False)])
def test_dd_practical_checklist(size, accepted):
    assert dd(cluster=[Candle(8, 9, 7, 8)] * size) is accepted


def test_follow_through_is_unknown_at_the_crossing_and_strength_is_separate():
    args = dict(form=BreakForm.ABRUPT, late_trend=False)
    initial = score_breakout(action=BreakAction.PIERCE, **args)
    assert initial.action_points == 1 and initial.strength is None
    later = score_breakout(action=BreakAction.FOLLOW_THROUGH,
                           follow=FollowThrough.CLEAN_EXTENSION, **args)
    assert (later.action_points, later.strength) == (3, 4)
    with pytest.raises(ValueError):
        score_breakout(action=BreakAction.FOLLOW_THROUGH, **args)


def test_late_penalty_is_not_floored_and_a_pullback_has_intermediate_credit():
    weak = score_breakout(action=BreakAction.OUTSIDE_CLOSE, late_trend=True,
                          form=BreakForm.BROAD, follow=FollowThrough.HEAVY_OVERLAP)
    assert (weak.action_points, weak.strength) == (2, -1)
    moderate = score_breakout(action=BreakAction.OUTSIDE_CLOSE, late_trend=False,
                              form=BreakForm.NARROW, follow=FollowThrough.PULLBACK)
    assert moderate.strength == 2


def test_lesson_7_1_annotated_example_at_16m25():
    score = score_breakout(action=BreakAction.PIERCE, late_trend=False,
                           form=BreakForm.NARROW, follow=FollowThrough.PULLBACK)
    assert (score.strength, score.action_points) == (2, 1)


def test_three_bar_fvg_survives_partial_fill_only_through_selected_end():
    candles = [bar(1, 3), bar(2, 7), bar(6, 8), bar(4, 7), bar(3, 6)]
    assert not find_unfilled_zones(candles[:2])
    zone, = find_unfilled_zones(candles[:3])
    assert (zone.kind, zone.formed_at, zone.lower, zone.upper) == (GapKind.FVG, 2, 3, 6)
    assert zone.direction is MarketState.UPTREND
    assert find_unfilled_zones(candles[:4]) == (zone,)
    assert not find_unfilled_zones(candles)


def test_down_gap_and_fvg_are_different_observations_and_touch_is_no_gap():
    candles = [bar(8, 10), bar(4, 6), bar(3, 5)]
    gap, fvg = find_unfilled_zones(candles)
    assert (gap.kind, gap.lower, gap.upper) == (GapKind.ADJACENT, 6, 8)
    assert (fvg.kind, fvg.lower, fvg.upper) == (GapKind.FVG, 5, 8)
    assert gap.direction is fvg.direction is MarketState.DOWNTREND
    assert not find_unfilled_zones(candles + [bar(5, 8)])
    assert not find_unfilled_zones([bar(1, 3), bar(3, 6), bar(3, 7)])


def test_missing_or_invalid_price_cannot_leave_a_spurious_open_gap():
    with pytest.raises(ValueError):
        find_unfilled_zones([bar(1, 3), bar(5, 7), bar(float("nan"), 6)])


def momentum(**changes):
    evidence = dict(
        bars=10, large_trend_bars=6, aligned_trend_bars=6, effective_pullbacks=3,
        complex_pullbacks=1, valid_unfilled=2, overlap=Overlap.MINIMAL, in_range=False,
    )
    return score_momentum(**(evidence | changes))


def test_momentum_checklist_maximum_and_inclusive_complex_penalty():
    # 8.7 exercise 4 at 17:11. Synthetic counts realize the displayed grades.
    grade = momentum()
    assert (grade.trend, grade.imbalance, grade.overlap, grade.background) == (3, 4, 3, 0)
    assert grade.total == 10
    assert momentum(overlap=Overlap.LIGHT).total == 9
    mixed = momentum(large_trend_bars=5, complex_pullbacks=2, valid_unfilled=1,
                     overlap=Overlap.LIGHT, in_range=True)
    assert (mixed.trend, mixed.imbalance, mixed.overlap, mixed.background) == (1, 2, 2, -2)
    assert mixed.total == 3
    assert momentum(effective_pullbacks=4, valid_unfilled=5).total == 9


def test_unclear_items_do_not_earn_credit_and_invalid_counts_are_rejected():
    assert momentum(large_trend_bars=None, aligned_trend_bars=None,
                    effective_pullbacks=None, complex_pullbacks=None, valid_unfilled=0,
                    overlap=Overlap.HEAVY_OR_UNCLEAR, in_range=None).total == 0
    for invalid in (dict(bars=0), dict(aligned_trend_bars=11), dict(valid_unfilled=-1)):
        with pytest.raises(ValueError):
            momentum(**invalid)
