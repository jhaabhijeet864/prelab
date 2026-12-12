"""Tests for the display-order / canonical-choice mapping."""

import pytest

from preflab import presentation


def test_display_order_is_fixed_a_first_in_phase_one():
    assert presentation.display_order_for("pair-001", seed=42) == ["a", "b"]
    assert presentation.display_order_for("pair-001", seed=999) == ["a", "b"]


@pytest.mark.parametrize(
    ("order", "slot", "expected"),
    [
        (["a", "b"], "a", "a"),
        (["a", "b"], "b", "b"),
        (["b", "a"], "a", "b"),
        (["b", "a"], "b", "a"),
        (["a", "b"], "tie", "tie"),
        (["b", "a"], "tie", "tie"),
        (["a", "b"], "both_bad", "both_bad"),
        (["b", "a"], "both_bad", "both_bad"),
    ],
)
def test_resolve_choice_truth_table(order, slot, expected):
    assert presentation.resolve_choice(slot, order) == expected


def test_unknown_slot_raises():
    with pytest.raises(ValueError):
        presentation.resolve_choice("c", ["a", "b"])


def test_invalid_order_raises():
    with pytest.raises(ValueError):
        presentation.resolve_choice("a", ["a", "a"])
