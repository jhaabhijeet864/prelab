"""Integration tests for the submit/orchestration service (no Streamlit)."""

import hashlib
import re
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from preflab import service
from preflab.dataset import load_pairs
from preflab.paths import RunPaths
from preflab.schema import TIMESTAMP_PATTERN, Judgment

FIXTURE_PAIRS = Path(__file__).resolve().parents[1] / "data" / "pairs.jsonl"

DATA_03_FIELDS = {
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


def fixed_clock():
    return datetime(2026, 12, 12, 14, 30, 0, 123000, tzinfo=UTC)


@pytest.fixture
def paths(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copyfile(FIXTURE_PAIRS, data / "pairs.jsonl")
    return RunPaths.from_dir(data)


def _submit(paths, pair_id, slot="a", reason="A is more complete and precise."):
    return service.submit(paths, pair_id, slot, reason, fixed_clock, uuid.uuid4)


def _lines(paths):
    if not paths.judgments.exists():
        return []
    return [line for line in paths.judgments.read_text(encoding="utf-8").split("\n") if line]


def test_open_run_points_at_first_pair(paths):
    first = load_pairs(paths.pairs)[0]

    view = service.open_run(paths)

    assert view.status == "ready"
    assert view.pair_id == first.pair_id
    assert view.prompt == first.prompt
    assert view.judged == 0
    assert view.total == 3


def test_valid_submit_appends_one_complete_record(paths):
    view = service.open_run(paths)
    outcome = _submit(paths, view.pair_id, slot="b")

    assert outcome.ok
    lines = _lines(paths)
    assert len(lines) == 1

    record = Judgment.model_validate_json(lines[0])
    payload = record.model_dump(mode="json")
    assert set(payload) == DATA_03_FIELDS
    assert payload["pair_id"] == view.pair_id
    assert payload["seq"] == 1
    assert payload["display_order"] == ["a", "b"]
    assert payload["choice"] == "b"  # identity order: slot b -> canonical b
    assert payload["pairs_sha256"] == hashlib.sha256(paths.pairs.read_bytes()).hexdigest()
    assert payload["annotator_id"] == "local"
    assert re.match(TIMESTAMP_PATTERN, payload["timestamp"])
    assert payload["schema_version"] == 1


def test_valid_submit_is_a_single_canonical_line(paths):
    view = service.open_run(paths)
    _submit(paths, view.pair_id)

    raw = paths.judgments.read_bytes()
    assert raw.endswith(b"\n")
    assert raw.count(b"\n") == 1


def test_whitespace_reason_writes_nothing(paths):
    view = service.open_run(paths)
    outcome = _submit(paths, view.pair_id, reason="   ")

    assert outcome.code == "invalid_reason"
    assert not outcome.ok
    assert _lines(paths) == []


def test_second_submit_is_rejected_and_file_unchanged(paths):
    view = service.open_run(paths)
    _submit(paths, view.pair_id)
    before = paths.judgments.read_bytes()

    outcome = _submit(paths, view.pair_id)

    assert outcome.code == "already_judged"
    assert paths.judgments.read_bytes() == before


def test_open_run_advances_after_one_submit(paths):
    pairs = load_pairs(paths.pairs)
    first = service.open_run(paths)
    _submit(paths, first.pair_id)

    view = service.open_run(paths)

    assert view.status == "ready"
    assert view.pair_id == pairs[1].pair_id
    assert view.judged == 1


def test_open_run_reports_all_judged(paths):
    for pair in load_pairs(paths.pairs):
        _submit(paths, pair.pair_id)

    view = service.open_run(paths)

    assert view.status == "all_judged"
    assert view.all_judged is True
    assert view.complete is False  # fixture is 3 pairs; completion means >= 60
    assert view.release_ready is False
    assert view.judged == view.total == 3
