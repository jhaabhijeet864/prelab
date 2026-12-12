"""Error types shared by the Preference Lab core."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


class PreflabError(Exception):
    """Base class for all Preference Lab errors."""


@dataclass(frozen=True)
class ValidationIssue:
    """One structured validation failure.

    ``line`` is 1-based. ``message`` never contains raw input values so it is
    safe to print to a console or log.
    """

    path: str
    line: int
    field: str
    message: str

    def format(self) -> str:
        return f"{self.path}:{self.line}: {self.field}: {self.message}"


def format_errors(issues: Iterable[ValidationIssue]) -> str:
    """Render issues as ``file:line: field: message`` lines."""
    return "\n".join(issue.format() for issue in issues)


class DatasetValidationError(PreflabError):
    """Raised when a dataset file fails validation.

    Carries every issue found so the caller can report them all at once.
    """

    def __init__(self, path: str, issues: Iterable[ValidationIssue] | None = None) -> None:
        self.path = str(path)
        self.issues = list(issues or [])
        super().__init__(self.format_errors())

    def format_errors(self) -> str:
        if not self.issues:
            return f"{self.path}: invalid dataset"
        return format_errors(self.issues)


class StoreError(PreflabError):
    """Raised when a persistence operation cannot be completed."""
