"""Service-level resume and progress tests."""

import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from preflab import service
from preflab.dataset import load_pairs
from preflab.paths import RunPaths

FIXTURE_PAIRS = Path(__file__).resolve().parents[1] / "data" / "pairs.jsonl"


def fixed_clock():
    return datetime(2026, 12, 12, 14, 30, 0, 123000, tzinfo=UTC)


@pytest.fixture
def paths(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copyfile(FIXTURE_PAIRS, data / "pairs.jsonl")
    return RunPaths.from_dir(data)


def _submit(paths, pair_id):
    return service.submit(
        paths,
        pair_id,
        "a",
        "A is more complete and precise.",
        fixed_clock,
        uuid.uuid4,
    )


def test_open_run_fresh_state(paths):
    first = load_pairs(paths.pairs)[0]
    view = service.open_run(paths)

    assert view.status == "ready"
    assert view.pair_id == first.pair_id
    assert view.judged == 0
    assert view.total == 3
    assert view.pct == 0
    assert view.remaining == 3
    assert view.release_ready is False
    assert view.complete is False
    assert view.all_judged is False


def test_open_run_after_one_judgment(paths):
    pairs = load_pairs(paths.pairs)
    _submit(paths, pairs[0].pair_id)

    view = service.open_run(paths)

    assert view.status == "ready"
    assert view.pair_id == pairs[1].pair_id
    assert view.judged == 1
    assert view.total == 3
    assert view.pct == 33
    assert view.remaining == 2
    assert view.release_ready is False
    assert view.complete is False


def test_open_run_after_all_three_judgments(paths):
    for pair in load_pairs(paths.pairs):
        _submit(paths, pair.pair_id)

    view = service.open_run(paths)

    assert view.status == "all_judged"
    assert view.judged == 3
    assert view.total == 3
    assert view.pct == 100
    assert view.remaining == 0
    assert view.release_ready is False
    assert view.complete is False
    assert view.all_judged is True


def test_open_run_empty_corpus(paths):
    paths.pairs.write_bytes(b"")

    view = service.open_run(paths)

    assert view.status == "empty"


def test_open_run_malformed_corpus(paths):
    paths.pairs.write_bytes(b'{"pair_id": "broken"\n')

    view = service.open_run(paths)

    assert view.status == "validation_error"
    assert "pairs.jsonl:1: json: invalid JSON" in (view.errors or "")
