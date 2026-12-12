"""Low-level filesystem primitives for the judgment ledger.

``storage`` knows how to hash a file and how to append one durable line. It has
no knowledge of judgment semantics; the domain rules live in ``judgments``.
In Phase 1 the only sanctioned mutation is an append; rewrite/temp-file/undo
logic arrives in Phase 2.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from preflab.errors import StoreError

# Module-level alias so a test can monkeypatch the fsync call and prove the
# durability step is actually exercised.
_fsync = os.fsync

_CHUNK_SIZE = 1024 * 1024


def sha256_file(path: Path | str) -> str:
    """Return the lowercase hex SHA-256 of the exact raw bytes of ``path``."""
    digest = hashlib.sha256()
    with open(Path(path), "rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _guard_target(target: Path, data_dir: Path | str | None) -> None:
    """Refuse to write through a symlink or outside the configured directory."""
    if target.is_symlink():
        raise StoreError(f"refusing to write through a symlink: {target}")

    base = (
        Path(data_dir).expanduser().resolve() if data_dir is not None else target.parent.resolve()
    )
    resolved = target.resolve()
    if resolved.parent != base:
        raise StoreError(f"refusing to write outside the data directory: {target}")


def append_line_fsync(
    path: Path | str,
    line: str,
    *,
    data_dir: Path | str | None = None,
) -> None:
    """Append exactly one UTF-8 line and ``fsync`` it before returning.

    The line is terminated by a single ``\\n``. The file is opened in append
    mode with ``newline="\\n"`` so Windows text translation cannot inject
    ``\\r\\n`` into the dataset. The handle is never held beyond this call.
    """
    target = Path(path)
    _guard_target(target, data_dir)

    payload = line.rstrip("\n") + "\n" if line.endswith("\n") else line + "\n"
    payload = payload.rstrip("\n") + "\n"

    try:
        with open(target, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            _fsync(handle.fileno())
    except OSError as exc:
        raise StoreError(f"could not append to {target}: {exc}") from exc
