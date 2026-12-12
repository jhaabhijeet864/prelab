"""Schema v1 records for pairs and judgments.

Pydantic models are the single definition of the data contract. They never
read or write files; serialization helpers return canonical bytes-safe strings.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SCHEMA_VERSION = 1

PAIR_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"
SHA256_PATTERN = r"^[0-9a-f]{64}$"
TIMESTAMP_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"

_TIMESTAMP_RE = re.compile(TIMESTAMP_PATTERN)


class StrictModel(BaseModel):
    """Shared configuration for persisted records."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=False,
        validate_default=True,
    )


def _require_meaningful(value: str) -> str:
    if not value.strip():
        raise ValueError("must contain at least one non-whitespace character")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("contains unpaired surrogate characters") from exc
    return value


class Pair(StrictModel):
    """One prompt and two candidate responses."""

    pair_id: str = Field(pattern=PAIR_ID_PATTERN)
    prompt: str = Field(min_length=1)
    response_a: str
    response_b: str
    model_a: str = Field(min_length=1)
    model_b: str = Field(min_length=1)
    category: str | None = None
    source: str | None = None
    schema_version: Literal[1] = SCHEMA_VERSION

    @field_validator("prompt", "response_a", "response_b")
    @classmethod
    def _meaningful_text(cls, value: str) -> str:
        return _require_meaningful(value)


class Judgment(StrictModel):
    """One recorded preference over a pair."""

    judgment_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    pair_id: str = Field(pattern=PAIR_ID_PATTERN)
    seq: int = Field(ge=1)
    choice: Literal["a", "b", "tie", "both_bad"]
    display_order: list[Literal["a", "b"]]
    reason: str
    annotator_id: str = "local"
    pairs_sha256: str = Field(pattern=SHA256_PATTERN)
    timestamp: str = Field(pattern=TIMESTAMP_PATTERN)
    schema_version: Literal[1] = SCHEMA_VERSION

    @field_validator("display_order")
    @classmethod
    def _display_order_is_permutation(cls, value: list[str]) -> list[str]:
        if len(value) != 2 or sorted(value) != ["a", "b"]:
            raise ValueError('must be exactly ["a", "b"] or ["b", "a"]')
        return value

    @field_validator("reason")
    @classmethod
    def _reason_is_meaningful(cls, value: str) -> str:
        return _require_meaningful(value)

    @field_validator("timestamp")
    @classmethod
    def _timestamp_is_utc_iso(cls, value: str) -> str:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
            raise ValueError("must be a UTC ISO-8601 timestamp")
        return value


def utc_now_iso(clock: Callable[[], datetime] | None = None) -> str:
    """Format a UTC timestamp with fixed milliseconds and a ``Z`` suffix."""
    moment = clock() if clock is not None else datetime.now(UTC)
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("clock must return a timezone-aware datetime")
    return moment.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def judgment_to_json_line(record: Judgment) -> str:
    """Serialize a judgment as one canonical JSON line (no trailing newline)."""
    payload = record.model_dump(mode="json")
    return json.dumps(
        payload,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )
