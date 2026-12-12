"""Display-order derivation and canonical slot resolution.

The A/B panels are display slots, not canonical identity. ``resolve_choice`` is
the single function that maps a clicked slot to the canonical label stored in a
judgment. Phase 1 is fixed A-first, so ``display_order_for`` always returns
``["a", "b"]``; Phase 2 will derive the order deterministically from
``(seed, pair_id)`` without changing this mapping function or the form.
"""

from __future__ import annotations

CHOICES = ("a", "b", "tie", "both_bad")
_PASS_THROUGH = ("tie", "both_bad")


def _validate_order(display_order: list[str] | tuple[str, ...]) -> list[str]:
    order = list(display_order)
    if len(order) != 2 or sorted(order) != ["a", "b"]:
        raise ValueError('display_order must be a permutation of ["a", "b"]')
    return order


def display_order_for(pair_id: str, seed: int) -> list[str]:
    """Return the display order for a pair (fixed A-first in Phase 1)."""
    # Phase 2 replaces the constant with a deterministic (seed, pair_id) draw.
    order = ["a", "b"]
    return _validate_order(order)


def resolve_choice(slot: str, display_order: list[str] | tuple[str, ...]) -> str:
    """Map a clicked display slot to the canonical ``a``/``b`` label."""
    order = _validate_order(display_order)
    if slot == "a":
        return order[0]
    if slot == "b":
        return order[1]
    if slot in _PASS_THROUGH:
        return slot
    raise ValueError(f"unknown slot: {slot!r}")
