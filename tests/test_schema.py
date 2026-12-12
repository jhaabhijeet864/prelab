"""Contract tests for schema v1 records."""

import json
import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from preflab.schema import (
    SCHEMA_VERSION,
    Judgment,
    Pair,
    judgment_to_json_line,
    utc_now_iso,
)

PAIR = {
    "pair_id": "pair-001",
    "prompt": "A prompt",
    "response_a": "First response",
    "response_b": "Second response",
    "model_a": "model-a",
    "model_b": "model-b",
}

JUDGMENT = {
    "pair_id": "pair-001",
    "seq": 1,
    "choice": "a",
    "display_order": ["a", "b"],
    "reason": "A is more complete.",
    "pairs_sha256": "a" * 64,
    "timestamp": "2026-12-12T14:30:00.123Z",
}


def test_pair_field_names_are_fixed():
    assert set(Pair.model_fields) == {
        "pair_id",
        "prompt",
        "response_a",
        "response_b",
        "model_a",
        "model_b",
        "category",
        "source",
        "schema_version",
    }


def test_judgment_field_names_are_fixed():
    assert set(Judgment.model_fields) == {
        "judgment_id",
        "pair_id",
        "seq",
        "choice",
        "display_order",
        "reason",
        "annotator_id",
        "pairs_sha256",
        "timestamp",
        "schema_version",
    }


def test_schema_version_is_one():
    assert SCHEMA_VERSION == 1
    assert Pair(**PAIR).schema_version == 1
    assert Judgment(**JUDGMENT).schema_version == 1


def test_extra_fields_are_forbidden():
    with pytest.raises(ValidationError) as excinfo:
        Pair(**PAIR, unexpected="value")

    assert excinfo.value.errors()[0]["type"] == "extra_forbidden"


def test_models_are_frozen():
    pair = Pair(**PAIR)

    with pytest.raises(ValidationError):
        pair.prompt = "changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    "display_order",
    [["a"], ["a", "a"], ["a", "b", "a"], ["b", "b"], ["a", "c"]],
)
def test_display_order_must_be_a_permutation(display_order):
    with pytest.raises(ValidationError):
        Judgment(**{**JUDGMENT, "display_order": display_order})


def test_display_order_accepts_either_permutation():
    assert Judgment(**{**JUDGMENT, "display_order": ["a", "b"]}).display_order == ["a", "b"]
    assert Judgment(**{**JUDGMENT, "display_order": ["b", "a"]}).display_order == ["b", "a"]


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-12T14:30:00Z",
        "2026-12-12T14:30:00.123+00:00",
        "2026-12-12T14:30:00.123",
        "2026-12-12 14:30:00.123Z",
    ],
)
def test_timestamp_must_use_fixed_millisecond_utc_format(timestamp):
    with pytest.raises(ValidationError):
        Judgment(**{**JUDGMENT, "timestamp": timestamp})


def test_timestamp_parses_as_utc():
    record = Judgment(**JUDGMENT)

    assert record.timestamp == "2026-12-12T14:30:00.123Z"


@pytest.mark.parametrize(
    "value",
    [
        "not-a-timestamp",
        "2026-12-12T14:30:00.123+02:00",
    ],
)
def test_timestamp_rejects_non_utc_offsets(value):
    with pytest.raises(ValidationError):
        Judgment(**{**JUDGMENT, "timestamp": value})


def test_reason_must_not_be_blank():
    with pytest.raises(ValidationError):
        Judgment(**{**JUDGMENT, "reason": "   "})


@pytest.mark.parametrize("field", ["prompt", "response_a", "response_b"])
def test_pair_text_must_contain_non_whitespace(field):
    with pytest.raises(ValidationError):
        Pair(**{**PAIR, field: "  \n "})


def test_pairs_sha256_must_be_64_lowercase_hex():
    with pytest.raises(ValidationError):
        Judgment(**{**JUDGMENT, "pairs_sha256": "A" * 64})

    with pytest.raises(ValidationError):
        Judgment(**{**JUDGMENT, "pairs_sha256": "a" * 63})


def test_judgment_id_defaults_to_uuid4_and_serializes_as_string():
    record = Judgment(**JUDGMENT)
    line = judgment_to_json_line(record)
    payload = json.loads(line)

    assert isinstance(record.judgment_id, uuid.UUID)
    assert len(payload["judgment_id"]) == 36
    assert uuid.UUID(payload["judgment_id"]) == record.judgment_id


def test_judgment_line_is_canonical_and_compact():
    record = Judgment(**{**JUDGMENT, "reason": "回答更完整清楚。"})
    line = judgment_to_json_line(record)

    assert "\n" not in line
    assert "回答更完整" in line
    assert ": " not in line
    assert ", " not in line
    assert line.startswith('{"annotator_id":')


def test_utc_now_iso_uses_fixed_milliseconds():
    fixed = datetime(2026, 12, 12, 14, 30, 0, 123456, tzinfo=UTC)

    assert utc_now_iso(lambda: fixed) == "2026-12-12T14:30:00.123Z"


def test_utc_now_iso_normalizes_offset_to_utc():
    fixed = datetime(2026, 12, 12, 16, 30, 0, 123456, tzinfo=timezone(timedelta(hours=2)))

    assert utc_now_iso(lambda: fixed) == "2026-12-12T14:30:00.123Z"


def test_utc_now_iso_rejects_naive_clock():
    with pytest.raises(ValueError):
        utc_now_iso(lambda: datetime(2026, 12, 12, 14, 30, 0))
