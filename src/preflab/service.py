"""Use-case orchestration for opening a run and submitting a judgment.

The service returns view-model and outcome objects and never imports Streamlit,
so the entire flow is testable in plain Python. Expected failures are mapped to
outcome codes rather than raised, keeping the adapter dumb.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import UUID

from preflab import judgments, presentation, storage
from preflab.dataset import load_pairs
from preflab.errors import DatasetValidationError, StoreError
from preflab.paths import RunPaths

RELEASE_THRESHOLD = 50
COMPLETION_TOTAL = 60

ADVANCING_NOTICE = "Judgment saved. Loading the next pair…"
BLOCKED_NOTICE = "This pair was already judged. Showing the next unjudged pair."
EMPTY_REASON_MESSAGE = "Enter a reason before submitting."
STORE_ERROR_MESSAGE = "Could not save the judgment. Your input is preserved; try again."
UNKNOWN_CHOICE_MESSAGE = "Unrecognized choice."


@dataclass(frozen=True)
class AppView:
    """The render state derived from the files on every script run."""

    status: str  # ready | empty | all_judged | validation_error
    pair_id: str | None = None
    prompt: str | None = None
    response_a: str | None = None
    response_b: str | None = None
    display_order: list[str] = field(default_factory=list)
    judged: int = 0
    total: int = 0
    pct: int = 0
    remaining: int = 0
    release_ready: bool = False
    complete: bool = False
    all_judged: bool = False
    errors: str | None = None


@dataclass(frozen=True)
class SubmitOutcome:
    """Result of one submit attempt."""

    ok: bool
    code: str  # ok | invalid_reason | already_judged | store_error
    message: str


def _progress(judged: int, total: int) -> dict[str, object]:
    pct = math.floor(judged / total * 100) if total else 0
    return {
        "judged": judged,
        "total": total,
        "pct": pct,
        "remaining": max(total - judged, 0),
        "release_ready": judged >= RELEASE_THRESHOLD,
        "complete": judged >= COMPLETION_TOTAL,
        "all_judged": total > 0 and judged == total,
    }


def open_run(paths: RunPaths, seed: int = 0) -> AppView:
    """Load pairs and the ledger, then describe the first unjudged pair."""
    try:
        pairs = load_pairs(paths.pairs)
        records = judgments.read_judgments(paths.judgments)
    except DatasetValidationError as exc:
        return AppView(status="validation_error", errors=exc.format_errors())
    except StoreError as exc:
        return AppView(status="validation_error", errors=str(exc))

    judged_ids = {record.pair_id for record in records}
    judged = len(judged_ids)

    if not pairs:
        return AppView(status="empty", judged=judged, total=0)

    total = len(pairs)
    progress = _progress(judged, total)

    for pair in pairs:
        if pair.pair_id not in judged_ids:
            return AppView(
                status="ready",
                pair_id=pair.pair_id,
                prompt=pair.prompt,
                response_a=pair.response_a,
                response_b=pair.response_b,
                display_order=presentation.display_order_for(pair.pair_id, seed),
                **progress,
            )

    return AppView(
        status="all_judged",
        **progress,
    )


def submit(
    paths: RunPaths,
    pair_id: str,
    slot: str,
    reason: str,
    clock: Callable | None,
    id_factory: Callable[[], UUID],
) -> SubmitOutcome:
    """Validate, resolve, and durably append one judgment."""
    trimmed = reason.strip()
    if not trimmed:
        return SubmitOutcome(False, "invalid_reason", EMPTY_REASON_MESSAGE)

    if slot not in presentation.CHOICES:
        return SubmitOutcome(False, "store_error", UNKNOWN_CHOICE_MESSAGE)

    try:
        pairs = load_pairs(paths.pairs)
    except DatasetValidationError:
        return SubmitOutcome(False, "store_error", STORE_ERROR_MESSAGE)

    pair = next((candidate for candidate in pairs if candidate.pair_id == pair_id), None)
    if pair is None:
        return SubmitOutcome(False, "store_error", STORE_ERROR_MESSAGE)

    order = presentation.display_order_for(pair.pair_id, seed=0)
    try:
        pairs_sha256 = storage.sha256_file(paths.pairs)
        choice = presentation.resolve_choice(slot, order)
    except (OSError, ValueError):
        return SubmitOutcome(False, "store_error", STORE_ERROR_MESSAGE)

    try:
        judgments.create_and_append(
            paths,
            pair.pair_id,
            choice=choice,
            display_order=order,
            reason=trimmed,
            pairs_sha256=pairs_sha256,
            clock=clock,
            id_factory=id_factory,
        )
    except judgments.DuplicateJudgmentError:
        return SubmitOutcome(False, "already_judged", BLOCKED_NOTICE)
    except StoreError:
        return SubmitOutcome(False, "store_error", STORE_ERROR_MESSAGE)

    return SubmitOutcome(True, "ok", ADVANCING_NOTICE)
