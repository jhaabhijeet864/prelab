"""Run path resolution.

Environment is read at call time, never at import time, so tests can point
``PREFLAB_DATA_DIR`` at an isolated directory before invoking the app.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

PAIRS_FILENAME = "pairs.jsonl"
JUDGMENTS_FILENAME = "judgments.jsonl"


def resolve_data_dir(env: Mapping[str, str] | None = None) -> Path:
    """Resolve ``PREFLAB_DATA_DIR`` (default ``data``) to an absolute path."""
    source = os.environ if env is None else env
    raw = source.get("PREFLAB_DATA_DIR", "data")
    return Path(raw).expanduser().resolve()


@dataclass(frozen=True)
class RunPaths:
    """Absolute paths for the files used during a run."""

    data_dir: Path
    pairs: Path
    judgments: Path

    @classmethod
    def from_dir(cls, data_dir: Path | str) -> RunPaths:
        base = Path(data_dir).expanduser().resolve()
        return cls(
            data_dir=base,
            pairs=base / PAIRS_FILENAME,
            judgments=base / JUDGMENTS_FILENAME,
        )

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> RunPaths:
        return cls.from_dir(resolve_data_dir(env))
