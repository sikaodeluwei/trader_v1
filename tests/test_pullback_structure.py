from dataclasses import FrozenInstanceError

import pytest

from trading.definitions.candles import Candle
from trading.definitions.market_structure import (
    MarketSegment,
    MarketState,
    StructurePoint,
    StructurePointKind,
)
from trading.definitions.pullback_structure import (
    BMSObservation,
    BMSResult,
    PullbackContext,
    PullbackStructureStatus,
    evaluate_bms,
)


def high(index: int, price: float) -> StructurePoint:
    return StructurePoint(index, StructurePointKind.HIGH, price)


def low(index: int, price: float) -> StructurePoint:
    return StructurePoint(index, StructurePointKind.LOW, price)


def uptrend_context(
    *,
    segment: MarketSegment = MarketSegment(0, 3),
    origin: StructurePoint = low(1, 90.0),
    previous: StructurePoint = high(3, 110.0),
    pullback: StructurePoint = low(4, 100.0),
) -> PullbackContext:
    return PullbackContext(segment, MarketState.UPTREND, origin, previous, pullback)


def downtrend_context(
    *,
    segment: MarketSegment = MarketSegment(0, 3),
    origin: StructurePoint = high(2, 110.0),
    previous: StructurePoint = low(3, 90.0),
    pullback: StructurePoint = high(4, 100.0),
) -> PullbackContext:
    return PullbackContext(segment, MarketState.DOWNTREND, origin, previous, pullback)


def test_downtrend_break_can_precede_a_later_origin_crossing_in_one_bar():
    candle = Candle(100, 112, 88, 100)
    obs = BMSObservation(5, candle, (100, 110, 89, 112, 88, 100))
    result = evaluate_bms(downtrend_context(), [obs])
    assert result == BMSResult(PullbackStructureStatus.BMS_CONFIRMED, low(3, 90), 5)


def test_pullback_status_values_are_stable() -> None:
    assert {status.value for status in PullbackStructureStatus} == {
        "pullback_only",
        "bms_confirmed",
        "not_a_pullback",
    }


def test_pullback_domain_records_preserve_supplied_values() -> None:
    context = uptrend_context()
    candle = Candle(100.0, 105.0, 95.0, 101.0)
    assert BMSObservation(5, candle) == BMSObservation(index=5, candle=candle)
    assert BMSResult(PullbackStructureStatus.PULLBACK_ONLY) == BMSResult(
        status=PullbackStructureStatus.PULLBACK_ONLY,
        broken_extreme=None,
        breakout_index=None,
    )
    assert context.previous_extreme == high(3, 110.0)


@pytest.mark.parametrize(
    "instance, attribute",
    [
        (uptrend_context(), "parent_state"),
        (BMSObservation(5, Candle(100.0, 105.0, 95.0, 101.0)), "index"),
        (BMSResult(PullbackStructureStatus.PULLBACK_ONLY), "status"),
    ],
)
def test_pullback_domain_records_are_frozen(instance: object, attribute: str) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(instance, attribute, None)


def test_context_rejects_non_directional_parent_state() -> None:
    with pytest.raises(ValueError, match="directional"):
        PullbackContext(
            MarketSegment(0, 3),
            MarketState.NON_TREND,
            low(1, 90.0),
            high(3, 110.0),
            low(4, 100.0),
        )


@pytest.mark.parametrize(
    "state, origin, previous, pullback",
    [
        (MarketState.UPTREND, high(1, 90.0), high(3, 110.0), low(4, 100.0)),
        (MarketState.UPTREND, low(1, 90.0), low(3, 110.0), low(4, 100.0)),
        (MarketState.UPTREND, low(1, 90.0), high(3, 110.0), high(4, 100.0)),
        (MarketState.DOWNTREND, low(1, 110.0), low(3, 90.0), high(4, 100.0)),
        (MarketState.DOWNTREND, high(1, 110.0), high(3, 90.0), high(4, 100.0)),
        (MarketState.DOWNTREND, high(1, 110.0), low(3, 90.0), low(4, 100.0)),
    ],
)
def test_context_rejects_wrong_directional_point_kinds(
    state: MarketState,
    origin: StructurePoint,
    previous: StructurePoint,
    pullback: StructurePoint,
) -> None:
    with pytest.raises(ValueError, match="point kinds"):
        PullbackContext(MarketSegment(0, 3), state, origin, previous, pullback)


@pytest.mark.parametrize(
    "segment, origin, previous",
    [
        (MarketSegment(1, 3), low(0, 90.0), high(3, 110.0)),
        (MarketSegment(0, 2), low(1, 90.0), high(3, 110.0)),
    ],
)
def test_context_rejects_parent_points_outside_segment(segment: MarketSegment, origin: StructurePoint, previous: StructurePoint) -> None:
    with pytest.raises(ValueError, match="outside parent segment"):
        uptrend_context(segment=segment, origin=origin, previous=previous)


def test_context_requires_parent_segment_to_end_at_previous_extreme() -> None:
    with pytest.raises(ValueError, match="end at previous extreme"):
        uptrend_context(segment=MarketSegment(0, 4))


@pytest.mark.parametrize(
    "origin, previous, pullback",
    [
        (low(3, 90.0), high(3, 110.0), low(4, 100.0)),
        (low(1, 90.0), high(3, 110.0), low(3, 100.0)),
    ],
)
def test_context_rejects_invalid_chronology(origin: StructurePoint, previous: StructurePoint, pullback: StructurePoint) -> None:
    segment = MarketSegment(0, previous.index)
    with pytest.raises(ValueError, match="chronology"):
        uptrend_context(segment=segment, origin=origin, previous=previous, pullback=pullback)


@pytest.mark.parametrize(
    "context_factory",
    [
        lambda: uptrend_context(origin=low(1, 110.0)),
        lambda: uptrend_context(origin=low(1, 111.0)),
        lambda: downtrend_context(origin=high(2, 90.0)),
        lambda: downtrend_context(origin=high(2, 89.0)),
    ],
)
def test_context_rejects_incoherent_origin_and_extreme_prices(context_factory: object) -> None:
    with pytest.raises(ValueError, match="boundary prices"):
        context_factory()  # type: ignore[operator]


@pytest.mark.parametrize(
    ("context", "expected"),
    [
        (uptrend_context(), PullbackStructureStatus.PULLBACK_ONLY),
        (downtrend_context(), PullbackStructureStatus.PULLBACK_ONLY),
        (
            uptrend_context(pullback=low(4, 110.0)),
            PullbackStructureStatus.NOT_A_PULLBACK,
        ),
        (
            downtrend_context(pullback=high(4, 90.0)),
            PullbackStructureStatus.NOT_A_PULLBACK,
        ),
        (
            uptrend_context(pullback=low(4, 89.0)),
            PullbackStructureStatus.NOT_A_PULLBACK,
        ),
        (
            downtrend_context(pullback=high(4, 111.0)),
            PullbackStructureStatus.NOT_A_PULLBACK,
        ),
        (
            uptrend_context(pullback=low(4, 90.0)),
            PullbackStructureStatus.PULLBACK_ONLY,
        ),
        (
            downtrend_context(pullback=high(4, 110.0)),
            PullbackStructureStatus.PULLBACK_ONLY,
        ),
    ],
)
def test_empty_observations_return_context_level_pullback_outcome(
    context: PullbackContext,
    expected: PullbackStructureStatus,
) -> None:
    assert evaluate_bms(context, ()) == BMSResult(expected)


def observed(index: int, *, high_price: float, low_price: float) -> BMSObservation:
    midpoint = (high_price + low_price) / 2
    return BMSObservation(
        index,
        Candle(midpoint, high_price, low_price, midpoint),
    )


@pytest.mark.parametrize(
    ("context", "observation", "expected_extreme"),
    [
        (
            uptrend_context(),
            observed(5, high_price=111.0, low_price=95.0),
            high(3, 110.0),
        ),
        (
            downtrend_context(),
            observed(5, high_price=105.0, low_price=89.0),
            low(3, 90.0),
        ),
    ],
)
def test_immediate_strict_bms_break_is_confirmed(
    context: PullbackContext,
    observation: BMSObservation,
    expected_extreme: StructurePoint,
) -> None:
    assert evaluate_bms(context, [observation]) == BMSResult(
        PullbackStructureStatus.BMS_CONFIRMED,
        broken_extreme=expected_extreme,
        breakout_index=5,
    )


def test_multi_candle_scan_returns_first_later_bms() -> None:
    observations = [
        observed(5, high_price=109.0, low_price=95.0),
        observed(6, high_price=110.0, low_price=94.0),
        observed(7, high_price=111.0, low_price=96.0),
    ]

    assert evaluate_bms(uptrend_context(), observations) == BMSResult(
        PullbackStructureStatus.BMS_CONFIRMED,
        broken_extreme=high(3, 110.0),
        breakout_index=7,
    )


def test_first_bms_event_is_not_overwritten_by_later_origin_crossing() -> None:
    observations = [
        observed(5, high_price=111.0, low_price=96.0),
        observed(6, high_price=109.0, low_price=89.0),
    ]

    assert evaluate_bms(uptrend_context(), observations) == BMSResult(
        PullbackStructureStatus.BMS_CONFIRMED,
        broken_extreme=high(3, 110.0),
        breakout_index=5,
    )


def test_first_origin_event_is_not_overwritten_by_later_bms_crossing() -> None:
    observations = [
        observed(5, high_price=109.0, low_price=89.0),
        observed(6, high_price=111.0, low_price=95.0),
    ]

    assert evaluate_bms(uptrend_context(), observations) == BMSResult(
        PullbackStructureStatus.NOT_A_PULLBACK
    )


@pytest.mark.parametrize(
    "observations",
    [
        [observed(6, high_price=109.0, low_price=95.0)],
        [
            observed(5, high_price=109.0, low_price=95.0),
            observed(5, high_price=109.0, low_price=95.0),
        ],
        [
            observed(5, high_price=109.0, low_price=95.0),
            observed(4, high_price=109.0, low_price=95.0),
        ],
        [
            observed(5, high_price=109.0, low_price=95.0),
            observed(7, high_price=111.0, low_price=95.0),
        ],
    ],
)
def test_observation_indexes_must_be_complete_dense_chronology(
    observations: list[BMSObservation],
) -> None:
    with pytest.raises(ValueError, match="complete dense chronology"):
        evaluate_bms(uptrend_context(), observations)


def test_same_index_observation_is_ohlc_indeterminate() -> None:
    with pytest.raises(ValueError, match="same-candle pullback/BMS order"):
        evaluate_bms(
            uptrend_context(),
            [observed(4, high_price=111.0, low_price=95.0)],
        )


@pytest.mark.parametrize(
    ("context", "observation"),
    [
        (
            uptrend_context(),
            observed(5, high_price=111.0, low_price=89.0),
        ),
        (
            downtrend_context(),
            observed(5, high_price=111.0, low_price=89.0),
        ),
    ],
)
def test_dual_boundary_ohlc_candle_is_rejected_as_ambiguous(
    context: PullbackContext,
    observation: BMSObservation,
) -> None:
    with pytest.raises(
        ValueError,
        match="OHLC cannot determine the intrabar boundary order",
    ):
        evaluate_bms(context, [observation])


def test_exact_bms_level_touch_is_not_a_break() -> None:
    result = evaluate_bms(
        uptrend_context(),
        [observed(5, high_price=110.0, low_price=95.0)],
    )

    assert result == BMSResult(PullbackStructureStatus.PULLBACK_ONLY)


def test_exact_origin_touch_does_not_prevent_later_wick_bms() -> None:
    result = evaluate_bms(
        uptrend_context(),
        [observed(5, high_price=111.0, low_price=90.0)],
    )

    assert result == BMSResult(
        PullbackStructureStatus.BMS_CONFIRMED,
        broken_extreme=high(3, 110.0),
        breakout_index=5,
    )


@pytest.mark.parametrize(
    "candle",
    [
        Candle(100.0, 111.0, 95.0, 101.0),
        Candle(105.0, 111.0, 95.0, 100.0),
        Candle(100.0, 111.0, 95.0, 100.0),
    ],
)
def test_wick_bms_is_independent_of_close_body_and_color(candle: Candle) -> None:
    context = uptrend_context()
    result = evaluate_bms(context, [BMSObservation(5, candle)])

    assert result.status is PullbackStructureStatus.BMS_CONFIRMED
    assert result.broken_extreme is context.previous_extreme
    assert result.breakout_index == 5


def test_downtrend_equality_and_wick_rules_mirror_uptrend() -> None:
    touch = observed(5, high_price=105.0, low_price=90.0)
    wick_break = observed(5, high_price=110.0, low_price=89.0)

    assert evaluate_bms(downtrend_context(), [touch]).status is (
        PullbackStructureStatus.PULLBACK_ONLY
    )
    assert evaluate_bms(downtrend_context(), [wick_break]) == BMSResult(
        PullbackStructureStatus.BMS_CONFIRMED,
        broken_extreme=low(3, 90.0),
        breakout_index=5,
    )


def test_bms_result_requires_break_details_only_for_confirmed_status() -> None:
    with pytest.raises(ValueError, match="confirmed BMS requires"):
        BMSResult(PullbackStructureStatus.BMS_CONFIRMED)

    with pytest.raises(ValueError, match="non-BMS result cannot contain"):
        BMSResult(
            PullbackStructureStatus.PULLBACK_ONLY,
            broken_extreme=high(3, 110.0),
            breakout_index=5,
        )


def test_repeated_explicit_contexts_are_evaluated_independently() -> None:
    first = uptrend_context()
    second = uptrend_context(
        segment=MarketSegment(5, 8),
        origin=low(6, 105.0),
        previous=high(8, 120.0),
        pullback=low(9, 115.0),
    )

    first_result = evaluate_bms(
        first,
        [observed(5, high_price=111.0, low_price=96.0)],
    )
    second_result = evaluate_bms(
        second,
        [observed(10, high_price=121.0, low_price=116.0)],
    )

    assert first_result.breakout_index == 5
    assert second_result.breakout_index == 10


def test_nested_explicit_contexts_need_no_hierarchy_fields() -> None:
    outer = uptrend_context(pullback=low(8, 99.0))
    inner = downtrend_context(
        segment=MarketSegment(4, 7),
        origin=high(6, 106.0),
        previous=low(7, 100.0),
        pullback=high(8, 103.0),
    )
    shared_observation = observed(9, high_price=105.0, low_price=99.0)

    assert evaluate_bms(outer, [shared_observation]).status is (
        PullbackStructureStatus.PULLBACK_ONLY
    )
    assert evaluate_bms(inner, [shared_observation]).status is (
        PullbackStructureStatus.BMS_CONFIRMED
    )
