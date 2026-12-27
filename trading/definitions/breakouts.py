"""Lesson 7.1 exercise for an explicitly identified boundary and break."""

from dataclasses import dataclass
from enum import Enum


class BreakAction(Enum):
    PIERCE = 1
    OUTSIDE_CLOSE = 2
    FOLLOW_THROUGH = 3


class BreakForm(Enum):
    BROAD = 0
    NARROW = 1
    ABRUPT = 2


class FollowThrough(Enum):
    HEAVY_OVERLAP = 0
    PULLBACK = 1
    CLEAN_EXTENSION = 2


@dataclass(frozen=True)
class BreakoutScore:
    action_points: int
    strength: int | None


def score_breakout(
    *,
    action: BreakAction,
    form: BreakForm,
    late_trend: bool,
    follow: FollowThrough | None = None,
) -> BreakoutScore:
    """Grade available evidence separately from the eventual outcome.

    Use False for a standalone range or horizontal level. Leave follow
    unset until the next one to three closed bars have been assessed.
    """
    if not isinstance(action, BreakAction) or not isinstance(form, BreakForm):
        raise ValueError("expected a breakout action and form")
    if not isinstance(late_trend, bool):
        raise ValueError("late_trend must be a boolean")
    if follow is None:
        if action is BreakAction.FOLLOW_THROUGH:
            raise ValueError("follow-through action requires later evidence")
        return BreakoutScore(action.value, None)
    if not isinstance(follow, FollowThrough):
        raise ValueError("invalid follow-through assessment")
    return BreakoutScore(action.value, form.value + follow.value - int(late_trend))
