"""Strict JSONL loader for the pairs corpus.

The loader never rewrites or normalizes its input. Every failure is collected
and reported as ``file:line: field: message``.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from preflab.errors import DatasetValidationError, ValidationIssue
from preflab.schema import Pair

_UTF8_BOM = b"\xef\xbb\xbf"


def load_pairs(path: Path | str) -> list[Pair]:
    """Load and validate every record in a ``pairs.jsonl`` file."""
    target = Path(path)
    issues: list[ValidationIssue] = []
    location = str(target)
    raw = target.read_bytes()

    if raw.startswith(_UTF8_BOM):
        raise DatasetValidationError(
            location,
            [ValidationIssue(location, 1, "encoding", "file must be UTF-8 without a BOM")],
        )

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        line = raw[: exc.start].count(b"\n") + 1
        raise DatasetValidationError(
            location,
            [ValidationIssue(location, line, "encoding", "file is not valid UTF-8")],
        ) from exc

    if text == "":
        return []

    if not text.endswith("\n"):
        line = text.count("\n") + 1
        raise DatasetValidationError(
            location,
            [ValidationIssue(location, line, "file", "file must end with a single newline")],
        )

    lines = text.split("\n")
    lines.pop()  # drop the terminal empty segment

    records: list[Pair] = []
    seen_ids: dict[str, int] = {}

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            issues.append(
                ValidationIssue(location, line_number, "line", "blank line is not allowed")
            )
            continue

        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(
                ValidationIssue(location, line_number, "json", f"invalid JSON: {exc.msg}")
            )
            continue

        try:
            pair = Pair.model_validate(payload)
        except ValidationError as exc:
            for error in exc.errors(include_url=False, include_input=False):
                field = ".".join(str(part) for part in error["loc"]) or "record"
                issues.append(ValidationIssue(location, line_number, field, error["msg"]))
            continue

        if pair.pair_id in seen_ids:
            issues.append(
                ValidationIssue(
                    location,
                    line_number,
                    "pair_id",
                    f"duplicate pair_id (first seen on line {seen_ids[pair.pair_id]})",
                )
            )
            continue

        seen_ids[pair.pair_id] = line_number
        records.append(pair)

    if issues:
        raise DatasetValidationError(location, issues)

    return records
