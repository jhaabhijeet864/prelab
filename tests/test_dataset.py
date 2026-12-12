"""Loader contract tests for ``preflab.dataset.load_pairs``."""

import json

import pytest

from preflab.dataset import load_pairs
from preflab.errors import DatasetValidationError

PAIR = {
    "pair_id": "pair-001",
    "prompt": "A prompt",
    "response_a": "First response",
    "response_b": "Second response",
    "model_a": "model-a",
    "model_b": "model-b",
    "schema_version": 1,
}


def write_jsonl(tmp_path, lines, *, newline="\n"):
    path = tmp_path / "pairs.jsonl"
    content = newline.join(lines) + newline
    path.write_bytes(content.encode("utf-8"))
    return path


def line(**overrides):
    return json.dumps({**PAIR, **overrides}, ensure_ascii=False)


def test_loads_records_in_file_order(tmp_path):
    path = write_jsonl(
        tmp_path,
        [line(pair_id="pair-001"), line(pair_id="pair-002", prompt="Second prompt")],
    )

    pairs = load_pairs(path)

    assert [pair.pair_id for pair in pairs] == ["pair-001", "pair-002"]
    assert pairs[1].prompt == "Second prompt"


def test_empty_file_is_zero_pairs(tmp_path):
    path = tmp_path / "pairs.jsonl"
    path.write_bytes(b"")

    assert load_pairs(path) == []


def test_unicode_text_round_trips_unchanged(tmp_path):
    response = "「今天天气很好」😊 适合散步。"
    path = write_jsonl(tmp_path, [line(response_a=response)])

    assert load_pairs(path)[0].response_a == response


def test_bom_is_rejected_at_line_one(tmp_path):
    path = tmp_path / "pairs.jsonl"
    path.write_bytes(b"\xef\xbb\xbf" + line().encode("utf-8") + b"\n")

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    issue = excinfo.value.issues[0]
    assert (issue.line, issue.field) == (1, "encoding")
    assert "BOM" in issue.message


def test_bad_json_reports_its_line(tmp_path):
    path = write_jsonl(tmp_path, [line(), "{not json"])

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    issues = excinfo.value.issues
    assert len(issues) == 1
    assert (issues[0].line, issues[0].field) == (2, "json")
    assert issues[0].message.startswith("invalid JSON")


def test_duplicate_pair_id_reports_the_later_line(tmp_path):
    path = write_jsonl(tmp_path, [line(pair_id="dup"), line(pair_id="dup")])

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    issue = excinfo.value.issues[0]
    assert (issue.line, issue.field) == (2, "pair_id")
    assert "duplicate pair_id" in issue.message


def test_missing_response_reports_file_line_field_message(tmp_path):
    payload = {key: value for key, value in PAIR.items() if key != "response_b"}
    path = write_jsonl(tmp_path, [json.dumps(payload)])

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    message = str(excinfo.value)
    assert message.startswith(f"{path}:1: response_b: ")


def test_whitespace_only_response_is_rejected(tmp_path):
    path = write_jsonl(tmp_path, [line(response_a="   ")])

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    issue = excinfo.value.issues[0]
    assert (issue.line, issue.field) == (1, "response_a")
    assert "non-whitespace" in issue.message


def test_blank_interior_line_is_rejected(tmp_path):
    path = tmp_path / "pairs.jsonl"
    path.write_bytes((line() + "\n\n" + line(pair_id="pair-002") + "\n").encode("utf-8"))

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    issue = excinfo.value.issues[0]
    assert (issue.line, issue.field) == (2, "line")
    assert "blank" in issue.message


def test_missing_trailing_newline_is_rejected(tmp_path):
    path = tmp_path / "pairs.jsonl"
    path.write_bytes(line().encode("utf-8"))

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    issue = excinfo.value.issues[0]
    assert issue.field == "file"
    assert "newline" in issue.message


def test_all_failures_are_collected(tmp_path):
    path = write_jsonl(tmp_path, ["{bad json", json.dumps({"pair_id": "x"})])

    with pytest.raises(DatasetValidationError) as excinfo:
        load_pairs(path)

    assert len(excinfo.value.issues) > 1
    assert [issue.line for issue in excinfo.value.issues] == sorted(
        issue.line for issue in excinfo.value.issues
    )
