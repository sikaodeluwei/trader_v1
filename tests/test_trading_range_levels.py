"""Synthetic tests of Lesson 3 scale evidence on one explicitly selected chart."""

from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone

import pytest

from trading.definitions.trading_range_levels import (
    MACDSample,
    MACDSeries,
    QualifiedReturn,
    RangeScale,
    RangeScaleUnavailable,
    RangeScaleWindow,
    ReturnDirection,
    ZeroJudgment,
    ZeroRelationship,
    assess_range_scale,
)


ABOVE = ReturnDirection.FROM_ABOVE
BELOW = ReturnDirection.FROM_BELOW
SHORT = ZeroJudgment.SHORT_OF_ZERO
NEAR = ZeroJudgment.AT_OR_NEAR_ZERO
BEYOND = ZeroJudgment.BEYOND_ZERO


def at(minute):
    return datetime(2025, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=minute)


def window(start=2, end=6, known=8):
    return RangeScaleWindow("XAUUSD", "20m", at(start), at(end), at(known))


def sample(minute, value, available=None):
    return MACDSample(at(minute), value, at(minute if available is None else available))


def chart(*samples):
    return MACDSeries("XAUUSD", "20m", samples, "indicator export", "settings-v1")


def qualified(minute, direction, judgment=None, known=7):
    return QualifiedReturn(at(minute), direction, at(known), judgment, evidence_through=at(minute))


@pytest.mark.parametrize(("direction", "value", "judgment", "scale", "raw"), [
    (ABOVE, 3, SHORT, RangeScale.SMALLER, ZeroRelationship.ABOVE),
    (BELOW, -3, SHORT, RangeScale.SMALLER, ZeroRelationship.BELOW),
    (ABOVE, -3, BEYOND, RangeScale.LARGER, ZeroRelationship.BELOW),
    (BELOW, 3, BEYOND, RangeScale.LARGER, ZeroRelationship.ABOVE),
    (ABOVE, 0, None, RangeScale.CURRENT, ZeroRelationship.AT_ZERO),
    (BELOW, 0, NEAR, RangeScale.CURRENT, ZeroRelationship.AT_ZERO),
    (ABOVE, 0.01, NEAR, RangeScale.CURRENT, ZeroRelationship.ABOVE),
    (BELOW, 0.01, NEAR, RangeScale.CURRENT, ZeroRelationship.ABOVE),
    (ABOVE, -0.01, NEAR, RangeScale.CURRENT, ZeroRelationship.BELOW),
    (BELOW, -0.01, NEAR, RangeScale.CURRENT, ZeroRelationship.BELOW),
])
def test_applies_course_mapping_to_explicit_returns(direction, value, judgment, scale, raw):
    evidence = sample(4, value)
    annotation = qualified(4, direction, judgment)
    assessed = assess_range_scale(window(), chart(evidence), (annotation,), as_of=at(10))

    assert assessed.scale is scale
    assert assessed.unavailable_reason is None
    assert assessed.known_at == at(8)
    assert assessed.as_of == at(10)
    assert assessed.source == "indicator export"
    assert assessed.configuration == "settings-v1"
    assert assessed.samples == (evidence,)
    assert assessed.returns == (annotation,)
    assert assessed.controlling_returns == (annotation,)
    assert assessed.samples[0].zero_relationship is raw


def test_measures_raw_extrema_but_uses_deepest_relevant_return():
    source = chart(
        sample(2, 14), sample(3, 3), sample(4, 0), sample(5, -1),
        sample(5.5, -3), sample(6, -9),
    )
    returns = (
        qualified(3, ABOVE, SHORT), qualified(4, ABOVE),
        qualified(5, ABOVE, BEYOND), qualified(5.5, ABOVE, BEYOND),
    )

    assessed = assess_range_scale(window(), source, returns, as_of=at(8))

    assert assessed.scale is RangeScale.LARGER
    assert assessed.maximum == sample(2, 14)
    assert assessed.minimum == sample(6, -9)
    assert assessed.returns == returns
    assert assessed.controlling_returns == (returns[3],)


def test_uses_current_over_shortfall_when_the_deepest_relevant_return_is_near():
    returns = (qualified(3, ABOVE, SHORT), qualified(4, ABOVE, NEAR))
    assessed = assess_range_scale(
        window(), chart(sample(3, 2), sample(4, 0.01)), returns, as_of=at(9),
    )

    assert assessed.scale is RangeScale.CURRENT
    assert assessed.controlling_returns == (returns[1],)


def test_retains_controlling_returns_from_both_directions_and_equal_depth_ties():
    returns = (
        qualified(2, BELOW, BEYOND), qualified(3, BELOW, BEYOND),
        qualified(4, BELOW, BEYOND), qualified(5, ABOVE, BEYOND),
    )
    assessed = assess_range_scale(
        window(), chart(sample(2, 1), sample(3, 2), sample(4, 2), sample(5, -3)),
        returns, as_of=at(9),
    )

    assert assessed.scale is RangeScale.LARGER
    assert assessed.controlling_returns == returns[1:]


def test_samples_at_both_endpoints_are_included_and_only_in_window_returns_count():
    samples = (sample(1, -100), sample(2, 4), sample(4, 2), sample(6, 0), sample(7, -100))
    returns = (
        qualified(1, ABOVE, BEYOND), qualified(2, ABOVE, SHORT),
        qualified(6, ABOVE), qualified(7, ABOVE, BEYOND),
    )
    assessed = assess_range_scale(window(), chart(*samples), returns, as_of=at(8))

    assert assessed.samples == samples[1:-1]
    assert assessed.minimum == samples[3]
    assert assessed.maximum == samples[1]
    assert assessed.returns == returns[1:-1]
    assert assessed.controlling_returns == (returns[2],)
    assert assessed.scale is RangeScale.CURRENT


def test_ignores_a_later_price_window_sample_and_an_in_window_sample_available_later():
    start = sample(2, 3)
    reached = qualified(4, ABOVE, BEYOND, known=12)
    initial = chart(start)
    returns = (qualified(2, ABOVE, SHORT),)
    before = assess_range_scale(window(), initial, returns, as_of=at(9))

    expanded_series = replace(initial, samples=(start, sample(4, -2, 11), sample(7, -1)))
    expanded_evidence = (*returns, reached, qualified(7, ABOVE, BEYOND))
    replay = assess_range_scale(window(), expanded_series, expanded_evidence, as_of=at(9))
    after = assess_range_scale(window(), expanded_series, expanded_evidence, as_of=at(13))

    assert replay == before
    assert after.known_at == at(12)
    assert after.scale is RangeScale.LARGER
    assert before.scale is RangeScale.SMALLER


def test_later_outside_window_data_cannot_reclassify_the_original_at_any_cutoff():
    original = window()
    samples = chart(sample(2, 2), sample(6, 1), sample(7, 0))
    returns = (qualified(6, ABOVE, SHORT), qualified(7, ABOVE, known=10))
    original_result = assess_range_scale(original, samples, returns, as_of=at(15))

    assert original_result.scale is RangeScale.SMALLER
    assert original_result.minimum == sample(6, 1)
    assert original_result.known_at == at(8)

    revised = window(end=7, known=11)
    unavailable = assess_range_scale(revised, samples, returns, as_of=at(10))
    new_result = assess_range_scale(revised, samples, returns, as_of=at(15))

    assert unavailable.unavailable_reason is RangeScaleUnavailable.WINDOW_NOT_KNOWN
    assert unavailable.samples == ()
    assert unavailable.returns == ()
    assert new_result.scale is RangeScale.CURRENT
    assert new_result.known_at == at(11)
    assert original_result.window.end == at(6)
    with pytest.raises(FrozenInstanceError):
        original_result.scale = RangeScale.LARGER


def test_measurement_availability_includes_noncontrolling_diagnostics():
    series = chart(sample(2, 1), sample(6, 12, 10))
    returns = (qualified(2, ABOVE, SHORT),)
    result = assess_range_scale(window(), series, returns, as_of=at(11))

    assert result.scale is RangeScale.SMALLER
    assert result.maximum.timestamp == at(6)
    assert result.known_at == at(10)


@pytest.mark.parametrize(("samples", "returns", "reason"), [
    ((), (), RangeScaleUnavailable.NO_SAMPLES),
    ((sample(3, 1), sample(4, -1), sample(5, 1)), (),
     RangeScaleUnavailable.NO_QUALIFIED_RETURNS),
    ((sample(2, 1),), (qualified(3, ABOVE, SHORT),),
     RangeScaleUnavailable.RETURN_SAMPLE_UNAVAILABLE),
    ((sample(3, 0.01),), (qualified(3, ABOVE),),
     RangeScaleUnavailable.RETURN_JUDGMENT_UNRESOLVED),
    ((sample(3, -0.01),), (qualified(3, ABOVE),),
     RangeScaleUnavailable.RETURN_JUDGMENT_UNRESOLVED),
    ((sample(3, 2), sample(4, 1)), (qualified(3, ABOVE, SHORT), qualified(4, ABOVE)),
     RangeScaleUnavailable.RETURN_JUDGMENT_UNRESOLVED),
    ((sample(3, 2),), (qualified(3, ABOVE, BEYOND),),
     RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE),
    ((sample(3, 0),), (qualified(3, BELOW, SHORT),),
     RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE),
    ((sample(3, -2, 8),), (qualified(3, ABOVE, BEYOND, known=7),),
     RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE),
])
def test_reports_unavailable_or_ambiguous_evidence(samples, returns, reason):
    assessed = assess_range_scale(window(), chart(*samples), returns, as_of=at(9))

    assert assessed.scale is None
    assert assessed.unavailable_reason is reason
    assert assessed.known_at is None
    assert assessed.samples == samples
    assert assessed.returns == returns
    assert assessed.controlling_returns == ()


def test_excludes_return_qualification_that_was_not_known_at_cutoff():
    series = chart(sample(4, -2))
    returns = (qualified(4, ABOVE, BEYOND, known=10),)

    before = assess_range_scale(window(), series, returns, as_of=at(9))
    after = assess_range_scale(window(), series, returns, as_of=at(10))

    assert before.returns == ()
    assert before.unavailable_reason is RangeScaleUnavailable.NO_QUALIFIED_RETURNS
    assert after.scale is RangeScale.LARGER
    assert after.known_at == at(10)


def test_matches_timezones_by_instant():
    offset = timezone(timedelta(hours=8))
    evidence = replace(sample(6, 0), timestamp=at(6).astimezone(offset))
    assessed = assess_range_scale(
        window(), chart(evidence), (qualified(6, ABOVE),), as_of=at(8).astimezone(offset),
    )

    assert assessed.samples == (sample(6, 0),)
    assert assessed.scale is RangeScale.CURRENT
    assert assessed.as_of == at(8)


def test_copies_samples_and_preserves_unknown_provenance():
    samples = [sample(4, 0)]
    series = MACDSeries("XAUUSD", "20m", samples)
    samples.clear()
    assessed = assess_range_scale(window(), series, (qualified(4, ABOVE),), as_of=at(9))

    assert assessed.scale is RangeScale.CURRENT
    assert assessed.source is None
    assert assessed.configuration is None


@pytest.mark.parametrize("mismatch", [{"instrument": "BTCUSD"}, {"timeframe": "1h"}])
def test_rejects_series_from_another_instrument_or_timeframe(mismatch):
    with pytest.raises(ValueError, match="instrument and timeframe"):
        assess_range_scale(window(), replace(chart(), **mismatch), (), as_of=at(9))


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), float("-inf")])
def test_rejects_nonfinite_samples(invalid):
    with pytest.raises(ValueError, match="finite"):
        sample(3, invalid)


@pytest.mark.parametrize("invalid_operation", [
    lambda: MACDSample(at(3).replace(tzinfo=None), 1, at(3)),
    lambda: MACDSample(at(3), 1, at(3).replace(tzinfo=None)),
    lambda: MACDSample(at(3), 1, at(2)),
    lambda: qualified(3, ABOVE, SHORT, known=2),
    lambda: replace(window(), boundaries_known_at=at(5)),
    lambda: replace(window(), end=at(1)),
    lambda: replace(window(), start=at(2).replace(tzinfo=None)),
    lambda: assess_range_scale(window(), chart(), (), as_of=at(9).replace(tzinfo=None)),
    lambda: chart(sample(3, 1), sample(3, 2)),
    lambda: chart(sample(4, 1), sample(3, 2)),
])
def test_rejects_invalid_or_backdated_timestamps(invalid_operation):
    with pytest.raises(ValueError):
        invalid_operation()


def test_rejects_duplicate_visible_qualifications_for_one_sample():
    returns = (qualified(4, ABOVE, SHORT), qualified(4, ABOVE, NEAR))

    with pytest.raises(ValueError, match="one qualification"):
        assess_range_scale(window(), chart(sample(4, 1)), returns, as_of=at(9))



def test_rejects_out_of_order_visible_return_evidence():
    returns = (qualified(5, ABOVE, BEYOND), qualified(4, ABOVE, SHORT))

    with pytest.raises(ValueError, match="strictly chronological"):
        assess_range_scale(window(), chart(sample(4, 1), sample(5, -1)), returns, as_of=at(9))


def test_judgment_on_a_shallower_return_is_unnecessary_if_deepest_is_clear():
    returns = (qualified(3, ABOVE), qualified(4, ABOVE, BEYOND))
    assessed = assess_range_scale(
        window(), chart(sample(3, 1), sample(4, -1)), returns, as_of=at(9),
    )

    assert assessed.scale is RangeScale.LARGER
    assert assessed.controlling_returns == (returns[1],)


def test_shallower_stronger_judgment_conflicts_with_the_deepest_return():
    returns = (qualified(3, ABOVE, BEYOND), qualified(4, ABOVE, NEAR))
    assessed = assess_range_scale(
        window(), chart(sample(3, -1), sample(4, -2)), returns, as_of=at(9),
    )

    assert assessed.scale is None
    assert assessed.unavailable_reason is RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE


def test_tied_depth_with_conflicting_judgments_is_unavailable():
    returns = (qualified(3, BELOW, BEYOND), qualified(4, BELOW, NEAR))
    assessed = assess_range_scale(
        window(), chart(sample(3, 1), sample(4, 1)), returns, as_of=at(9),
    )

    assert assessed.scale is None
    assert assessed.unavailable_reason is RangeScaleUnavailable.INCONSISTENT_RETURN_EVIDENCE


def test_rejects_relevance_based_on_indicator_movement_after_the_right_boundary():
    series = chart(sample(4, 0), sample(7, -3))
    return_in_window = qualified(4, ABOVE, known=10)
    retrospective = replace(return_in_window, evidence_through=at(7))

    prior = assess_range_scale(window(), series, (retrospective,), as_of=at(9))
    assessed = assess_range_scale(window(), series, (retrospective,), as_of=at(11))

    assert prior.unavailable_reason is RangeScaleUnavailable.NO_QUALIFIED_RETURNS
    assert assessed.scale is None
    assert assessed.unavailable_reason is RangeScaleUnavailable.RETURN_EVIDENCE_OUTSIDE_WINDOW
    assert assessed.samples == (sample(4, 0),)


def test_delayed_qualification_can_use_movement_through_the_inclusive_right_boundary():
    series = chart(sample(4, 0), sample(6, 1))
    annotation = replace(qualified(4, ABOVE, known=10), evidence_through=at(6))

    assessed = assess_range_scale(window(), series, (annotation,), as_of=at(11))

    assert assessed.scale is RangeScale.CURRENT
    assert assessed.known_at == at(10)
    assert assessed.controlling_returns == (annotation,)


@pytest.mark.parametrize("minute", [3, 11])
def test_return_evidence_end_cannot_precede_return_or_follow_knowledge(minute):
    with pytest.raises(ValueError, match="evidence end"):
        replace(qualified(4, ABOVE, known=10), evidence_through=at(minute))


def test_clear_overshoot_controls_over_near_zero_in_the_opposite_direction():
    returns = (qualified(3, BELOW, NEAR), qualified(4, ABOVE, BEYOND))
    assessed = assess_range_scale(
        window(), chart(sample(3, 0.01), sample(4, -2)), returns, as_of=at(9),
    )

    assert assessed.scale is RangeScale.LARGER
    assert assessed.controlling_returns == (returns[1],)
