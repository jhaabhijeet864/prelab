"""AppTest coverage for empty, validation-error, and all-judged states."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from preflab.dataset import load_pairs
from preflab.storage import sha256_file

REPO_ROOT = Path(__file__).resolve().parents[1]


def _markdown_values(at):
    return [block.value for block in at.markdown]


def _seed_judgments(data_dir, pairs):
    judgments_path = data_dir / "judgments.jsonl"
    pairs_sha = sha256_file(data_dir / "pairs.jsonl")
    lines = []
    for seq, pair in enumerate(pairs, start=1):
        record = {
            "judgment_id": str(uuid.UUID(int=seq)),
            "pair_id": pair.pair_id,
            "seq": seq,
            "choice": "a",
            "display_order": ["a", "b"],
            "reason": "A is more complete and precise.",
            "annotator_id": "local",
            "pairs_sha256": pairs_sha,
            "timestamp": datetime(2026, 12, 12, 14, 30, 0, 123000, tzinfo=UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "schema_version": 1,
        }
        lines.append(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    judgments_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def test_empty_corpus_state(app_test, data_dir):
    (data_dir / "pairs.jsonl").write_bytes(b"")

    at = app_test().run()

    assert not at.exception
    values = _markdown_values(at)
    assert any("No pairs to judge" in value for value in values)
    assert any(
        "The corpus is empty or already fully judged. Check pairs.jsonl and restart the app."
        in value
        for value in values
    )
    assert len(at.button) == 0
    assert len(at.text_area) == 0


def test_validation_error_state(app_test, data_dir):
    (data_dir / "pairs.jsonl").write_bytes(b'{"pair_id": "broken"\n')

    at = app_test().run()

    assert not at.exception
    values = _markdown_values(at)
    assert any("The corpus could not be loaded" in value for value in values)
    assert any("Fix these rows in pairs.jsonl, then restart the app." in value for value in values)
    assert any("pairs.jsonl:1: json: invalid JSON" in error.value for error in at.error)
    assert len(at.button) == 0
    assert len(at.text_area) == 0


def test_all_judged_state(app_test, data_dir):
    pairs = load_pairs(REPO_ROOT / "data" / "pairs.jsonl")
    _seed_judgments(data_dir, pairs)

    at = app_test().run()

    assert not at.exception
    values = _markdown_values(at)
    assert any("All pairs judged" in value for value in values)
    assert any(
        "Judged 3 of 3. Export and full summary arrive in a later phase." in value
        for value in values
    )
    assert len(at.button) == 0
    assert len(at.text_area) == 0
