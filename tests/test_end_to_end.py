"""Service-level end-to-end lifecycle test (no Streamlit)."""

import hashlib
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from preflab import service
from preflab.dataset import load_pairs
from preflab.paths import RunPaths
from preflab.schema import Judgment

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


def _submit(paths, pair_id, *, slot="a", reason="A is more complete and precise."):
    return service.submit(paths, pair_id, slot, reason, fixed_clock, uuid.uuid4)


def _lines(paths):
    if not paths.judgments.exists():
        return []
    return [line for line in paths.judgments.read_text(encoding="utf-8").split("\n") if line]


def test_full_lifecycle_open_submit_resume_and_complete(paths):
    pairs = load_pairs(paths.pairs)
    assert len(pairs) == 3
    expected_hash = hashlib.sha256(paths.pairs.read_bytes()).hexdigest()

    view = service.open_run(paths)
    assert view.status == "ready"
    assert view.pair_id == pairs[0].pair_id

    outcome = _submit(paths, pairs[0].pair_id, slot="a")
    assert outcome.ok

    view = service.open_run(paths)
    assert view.status == "ready"
    assert view.pair_id == pairs[1].pair_id
    assert view.judged == 1
    assert view.total == 3
    assert view.pct == 33
    assert view.remaining == 2

    assert _submit(paths, pairs[1].pair_id, slot="b").ok
    assert _submit(paths, pairs[2].pair_id, slot="a").ok

    view = service.open_run(paths)
    assert view.status == "all_judged"
    assert view.judged == 3
    assert view.total == 3

    lines = _lines(paths)
    assert len(lines) == 3
    seen_ids = set()
    for index, line in enumerate(lines, start=1):
        record = Judgment.model_validate_json(line)
        payload = record.model_dump(mode="json")
        assert set(payload) == DATA_03_FIELDS
        assert payload["seq"] == index
        assert payload["display_order"] == ["a", "b"]
        assert payload["pairs_sha256"] == expected_hash
        assert payload["choice"] in {"a", "b", "tie", "both_bad"}
        seen_ids.add(payload["judgment_id"])
    assert len(seen_ids) == 3
    assert [Judgment.model_validate_json(line).choice for line in lines] == ["a", "b", "a"]


def test_invalid_reason_and_duplicate_leave_ledger_byte_identical(paths):
    pairs = load_pairs(paths.pairs)
    _submit(paths, pairs[0].pair_id, slot="a")
    before = paths.judgments.read_bytes()

    invalid = _submit(paths, pairs[1].pair_id, reason="   ")
    assert not invalid.ok
    assert invalid.code == "invalid_reason"
    assert paths.judgments.read_bytes() == before

    duplicate = _submit(paths, pairs[0].pair_id, slot="b")
    assert not duplicate.ok
    assert duplicate.code == "already_judged"
    assert paths.judgments.read_bytes() == before
