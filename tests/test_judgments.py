"""Tests for ledger validation, duplicate guard, seq, and durability."""

import threading
import uuid
from datetime import UTC, datetime

import pytest

from preflab import judgments, schema
from preflab.errors import StoreError
from preflab.paths import RunPaths

FIXED = datetime(2026, 12, 12, 14, 30, 0, 123000, tzinfo=UTC)
PAIRS_SHA = "a" * 64


def fixed_clock():
    return FIXED


@pytest.fixture
def make_paths(tmp_path) -> RunPaths:
    (tmp_path / "data").mkdir(exist_ok=True)
    return RunPaths.from_dir(tmp_path / "data")


def append(paths, pair_id, *, id_factory=uuid.uuid4):
    return judgments.create_and_append(
        paths,
        pair_id,
        choice="a",
        display_order=["a", "b"],
        reason="A is more complete.",
        pairs_sha256=PAIRS_SHA,
        clock=fixed_clock,
        id_factory=id_factory,
    )


def test_seq_starts_at_one_and_increments(make_paths, tmp_path):
    first = append(make_paths, "pair-001")
    second = append(make_paths, "pair-002")

    assert first.seq == 1
    assert second.seq == 2


def test_duplicate_pair_is_rejected_without_changing_file(make_paths):
    append(make_paths, "pair-001")
    before = make_paths.judgments.read_bytes()

    with pytest.raises(judgments.DuplicateJudgmentError):
        append(make_paths, "pair-001")

    assert make_paths.judgments.read_bytes() == before


def test_duplicate_judgment_id_is_a_hard_error_with_line(make_paths):
    paths = make_paths
    repeated = uuid.uuid4()
    first = schema.Judgment(
        judgment_id=repeated,
        pair_id="pair-001",
        seq=1,
        choice="a",
        display_order=["a", "b"],
        reason="first",
        pairs_sha256=PAIRS_SHA,
        timestamp="2026-12-12T14:30:00.123Z",
    )
    second = schema.Judgment(
        judgment_id=repeated,
        pair_id="pair-002",
        seq=2,
        choice="b",
        display_order=["a", "b"],
        reason="second",
        pairs_sha256=PAIRS_SHA,
        timestamp="2026-12-12T14:30:01.123Z",
    )
    paths.judgments.write_text(
        schema.judgment_to_json_line(first) + "\n" + schema.judgment_to_json_line(second) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    with pytest.raises(StoreError) as excinfo:
        judgments.read_judgments(paths.judgments)

    message = str(excinfo.value)
    assert ":2: judgment_id:" in message


def test_malformed_complete_line_is_a_hard_error(make_paths):
    paths = make_paths
    paths.judgments.write_text('{"pair_id": "broken"}\n', encoding="utf-8", newline="\n")

    with pytest.raises(StoreError) as excinfo:
        judgments.read_judgments(paths.judgments)

    message = str(excinfo.value)
    assert ":1:" in message


def test_empty_file_reads_as_zero_judgments(make_paths):
    paths = make_paths
    paths.judgments.write_bytes(b"")

    assert judgments.read_judgments(paths.judgments) == []


def test_missing_file_reads_as_zero_judgments(make_paths):
    paths = make_paths

    assert judgments.read_judgments(paths.judgments) == []


def test_two_threads_same_pair_produce_exactly_one_record(make_paths):
    barrier = threading.Barrier(2)
    outcomes = []

    def worker():
        barrier.wait()
        try:
            append(make_paths, "pair-001")
            outcomes.append("ok")
        except judgments.DuplicateJudgmentError:
            outcomes.append("duplicate")

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(outcomes) == ["duplicate", "ok"]
    records = judgments.read_judgments(make_paths.judgments)
    assert len(records) == 1
    assert records[0].pair_id == "pair-001"
