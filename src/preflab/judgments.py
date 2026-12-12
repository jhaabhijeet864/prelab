"""Read and append the judgment ledger.

Every mutation runs under a single process-wide ``RLock`` so two Streamlit
session threads cannot append the same pair twice. The ledger is validated on
every read; a malformed complete line is a hard error, never a silent skip.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from threading import RLock
from uuid import UUID

from pydantic import ValidationError

from preflab import schema, storage
from preflab.errors import StoreError, ValidationIssue
from preflab.paths import RunPaths

_UTF8_BOM = b"\xef\xbb\xbf"

# Serializes re-read, duplicate check, seq assignment, and append.
_LEDGER_LOCK = RLock()


class DuplicateJudgmentError(StoreError):
    """Raised when a pair already has a judgment in the ledger."""


def _fail(path: Path, line: int, field: str, message: str) -> None:
    raise StoreError(ValidationIssue(str(path), line, field, message).format())


def read_judgments(path: Path | str) -> list[schema.Judgment]:
    """Load and validate every record in a ``judgments.jsonl`` file."""
    target = Path(path)
    if not target.exists():
        return []

    raw = target.read_bytes()
    if not raw:
        return []

    if raw.startswith(_UTF8_BOM):
        _fail(target, 1, "encoding", "file must be UTF-8 without a BOM")

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        line = raw[: exc.start].count(b"\n") + 1
        _fail(target, line, "encoding", "file is not valid UTF-8")

    if not text.endswith("\n"):
        _fail(target, text.count("\n") + 1, "file", "file must end with a single newline")

    lines = text.split("\n")
    lines.pop()  # drop the terminal empty segment

    records: list[schema.Judgment] = []
    seen_ids: dict[UUID, int] = {}
    seen_pairs: dict[str, int] = {}
    last_seq = 0

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            _fail(target, line_number, "line", "blank line is not allowed")

        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            _fail(target, line_number, "json", f"invalid JSON: {exc.msg}")

        try:
            record = schema.Judgment.model_validate(payload)
        except ValidationError as exc:
            error = exc.errors(include_url=False, include_input=False)[0]
            field = ".".join(str(part) for part in error["loc"]) or "record"
            _fail(target, line_number, field, error["msg"])

        if record.judgment_id in seen_ids:
            _fail(target, line_number, "judgment_id", "duplicate judgment_id")
        if record.pair_id in seen_pairs:
            _fail(
                target,
                line_number,
                "pair_id",
                f"duplicate pair_id (first seen on line {seen_pairs[record.pair_id]})",
            )
        if record.seq <= last_seq:
            _fail(target, line_number, "seq", "seq must strictly increase in file order")

        seen_ids[record.judgment_id] = line_number
        seen_pairs[record.pair_id] = line_number
        last_seq = record.seq
        records.append(record)

    return records


def create_and_append(
    paths: RunPaths,
    pair_id: str,
    *,
    choice: str,
    display_order: list[str],
    reason: str,
    pairs_sha256: str,
    clock: Callable | None,
    id_factory: Callable[[], UUID],
    annotator_id: str = "local",
) -> schema.Judgment:
    """Build one schema-v1 record and append it durably under the lock."""
    with _LEDGER_LOCK:
        existing = read_judgments(paths.judgments)
        if any(record.pair_id == pair_id for record in existing):
            raise DuplicateJudgmentError(f"pair {pair_id} already has a judgment")

        seq = max((record.seq for record in existing), default=0) + 1
        record = schema.Judgment(
            judgment_id=id_factory(),
            pair_id=pair_id,
            seq=seq,
            choice=choice,
            display_order=display_order,
            reason=reason,
            annotator_id=annotator_id,
            pairs_sha256=pairs_sha256,
            timestamp=schema.utc_now_iso(clock),
        )
        line = schema.judgment_to_json_line(record)
        storage.append_line_fsync(paths.judgments, line, data_dir=paths.data_dir)
        return record
