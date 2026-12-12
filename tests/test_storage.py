"""Tests for the low-level storage primitives."""

import hashlib
import json

import pytest

from preflab import storage
from preflab.errors import StoreError


def test_append_writes_exactly_one_lf_terminated_line(tmp_path):
    path = tmp_path / "judgments.jsonl"

    storage.append_line_fsync(path, '{"a":1}')

    raw = path.read_bytes()
    assert raw == b'{"a":1}\n'


def test_append_appends_growing_the_file(tmp_path):
    path = tmp_path / "judgments.jsonl"

    storage.append_line_fsync(path, "one")
    first = path.stat().st_size
    storage.append_line_fsync(path, "two")

    assert path.stat().st_size > first
    assert path.read_bytes() == b"one\ntwo\n"


def test_append_invokes_fsync(tmp_path, monkeypatch):
    path = tmp_path / "judgments.jsonl"
    calls = []

    def recorder(fd):
        calls.append(fd)

    monkeypatch.setattr(storage, "_fsync", recorder)

    storage.append_line_fsync(path, "line")

    assert len(calls) == 1
    assert calls[0] >= 0


def test_unicode_and_embedded_newline_round_trips(tmp_path):
    path = tmp_path / "judgments.jsonl"
    reason = '回答更完整, "quoted"\nsecond line 😊'

    storage.append_line_fsync(path, json.dumps({"reason": reason}, ensure_ascii=False))

    raw = path.read_bytes()
    assert raw.endswith(b"\n")
    # One physical line even though the decoded value contains a newline.
    assert raw.count(b"\n") == 1
    assert json.loads(raw.decode("utf-8"))["reason"] == reason


def test_sha256_matches_hashlib(tmp_path):
    path = tmp_path / "pairs.jsonl"
    path.write_bytes(b'{"pair_id":"x"}\n')

    assert storage.sha256_file(path) == hashlib.sha256(path.read_bytes()).hexdigest()


def test_symlinked_ledger_is_refused_and_target_unchanged(tmp_path):
    real = tmp_path / "judgments.jsonl"
    real.write_bytes(b"original\n")
    link = tmp_path / "link.jsonl"
    try:
        link.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not supported on this platform")

    with pytest.raises(StoreError):
        storage.append_line_fsync(link, '{"a":1}')

    assert real.read_bytes() == b"original\n"
