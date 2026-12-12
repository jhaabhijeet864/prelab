# Stack Research

**Domain:** Local-first pairwise human-preference annotation (RLHF data collection) — Streamlit + JSONL
**Researched:** 2026-12-12
**Overall confidence:** HIGH (versions checked against PyPI, APIs against official docs, Windows file-locking behavior empirically tested)

> Scope: technology choices only. Product behavior and schema fields live in `PROJECT.md` / `REQUIREMENTS.md`.
> Every version below was verified on 2026-12-12, not recalled from training data.

---

## Bottom Line

Use a **uv-managed Python 3.12.16 project** with **Streamlit 1.68.0** for the UI, **Pydantic 2.14.4** for the data contract, and the **Python standard library** (`json`, `csv`, `hashlib`, `argparse`, `uuid`, `datetime`, `pathlib`, `os`) for persistence, validation plumbing, CLI, and export. Test with **pytest 9.2.0 + pytest-cov 7.1.0 + Streamlit AppTest**; lint/format with **ruff 0.17.7**. No database, API server, auth, pandas usage, or frontend framework.

The one immediate environment action: **the installed `uv` is 0.5.26 (Jan 2025) and only sees Python 3.12.8.** Upgrade to `uv >= 0.13.14` before creating the lockfile; current `uv` can install Python 3.12.16 (the current 3.12 patch) and is required for the `uv_build` backend.

---

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | **3.12.16** (`>=3.12,<3.13`) | Runtime | Project constraint. Streamlit 1.68 supports 3.12; the native dependencies checked (pydantic-core, pyarrow) publish cp312 Windows wheels. System Python 3.15.1 is brand new (Oct 2026) and is deliberately not used. |
| uv | **0.13.14** | Interpreter, env, lockfile, build backend | One tool pins Python, creates `.venv`, produces a universal `uv.lock`, and provides the pure-Python `uv_build` backend. Far less drift than pip + venv + requirements files. |
| Streamlit | **1.68.0** | Local annotator UI | Lowest-friction local UI; ships `streamlit.testing.v1.AppTest` for headless tests; no separate frontend or API server. |
| Pydantic | **2.14.4** (`pydantic-core 2.50.5`) | Schema validation | Structured, nested validation errors with field paths; JSON/UUID/datetime/Literal support. Makes `file:line: field: message` reporting trivial. |
| Python stdlib | 3.12 stdlib | Persistence, IDs, time, CLI, export | `json`/`csv`/`hashlib`/`argparse`/`uuid`/`datetime` are sufficient at 60–1,000 records and keep the dependency surface tiny. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | **9.2.0** (`>=9.2,<10`) | Test runner | Always; all data-layer, CLI, and AppTest tests. |
| pytest-cov | **7.1.0** (`>=7.1,<8`) | Coverage integration | Always; pulls `coverage[toml] >= 7.10.6` (resolves 7.18.0). |
| ruff | **0.17.7** (`>=0.17.7,<0.18`) | Lint + format | Always; replaces Black, isort, Flake8. |
| Streamlit AppTest | bundled with 1.68.0 | Headless UI tests | `tests/test_app.py`; no plugin or extra package. |

### Transitive-Only (Do Not Import Directly)

Streamlit 1.68 pulls these; they are implementation details of the UI framework, not application dependencies:

| Package | Resolved Range | Note |
|---------|----------------|------|
| pandas | `>=1.5.3,<4` (resolves 3.1.2) | Installed by Streamlit; app code must not use it. Export with `csv`/`json`. |
| pyarrow | `>=12,<27` (resolves 26.0.1; cp312 win_amd64 wheel verified) | Streamlit dependency. |
| numpy | `>=1.25,<3` | Streamlit dependency. |
| altair | `>=5,<7` (resolves 6.4.0) | Streamlit charts; not used in v1. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| `uv` | Env + lock | Commit `uv.lock`; use `uv sync --locked` / `uv run --locked` after the initial lock. |
| `pytest` + AppTest | Verification | AppTest default timeout is 3s; set 10s for the app test. |
| `pytest-cov` / `coverage` | Coverage gate | Branch coverage, `fail_under = 85`, `show_missing = true`. |
| `ruff check` + `ruff format` | Lint/format | `target-version = "py312"`, `line-length = 100`. |
| Git + `.gitattributes` | Byte stability | Force LF for `*.jsonl` so the manifest SHA-256 is reproducible on Windows. |

---

## Verified Versions (2026-12-12)

| Package | Latest | `requires-python` | Windows / cp312 evidence | Confidence |
|---------|--------|-------------------|--------------------------|------------|
| streamlit | 1.68.0 (2026-12-01) | `>=3.11` | `py3-none-any`; classifier includes 3.12 | HIGH |
| pydantic | 2.14.4 (2026-11-19) | `>=3.10` | `pydantic_core-2.50.5-cp312-cp312-win_amd64.whl` exists | HIGH |
| pytest | 9.2.0 (2026-10-27) | `>=3.10` | pure Python; classifier includes 3.12 | HIGH |
| pytest-cov | 7.1.0 (2026-03-21) | `>=3.9` | pure Python; requires `coverage[toml]>=7.10.6` | HIGH |
| coverage | 7.18.0 (2026-11-29) | `>=3.11` | classifier includes 3.12 | HIGH |
| ruff | 0.17.7 (2026-12-10) | `>=3.7` | binary wheels; classifier includes 3.12 | HIGH |
| uv | 0.13.14 (2026-12-10) | `>=3.8` | Windows binary | HIGH |
| Python | 3.12.16 (2026-10-25) | — | python-build-standalone asset `cpython-3.12.16+20261211-x86_64-pc-windows-msvc-install_only.tar.gz` verified | HIGH |
| pyarrow (transitive) | 26.0.1 | `>=3.11` | `pyarrow-26.0.1-cp312-cp312-win_amd64.whl` exists | HIGH |
| typer (alternative only) | 0.29.3 (2026-11-26) | `>=3.11` | pulls `rich>=13.8`; not recommended here | HIGH |

**Python 3.12 status:** in security-only maintenance since April 2025, supported with security fixes through October 2028. That is fine for a local weekend tool. Python 3.15 is only ~2 months old; do not use the system interpreter.

---

## Exact `uv` Setup

### Upgrade first (critical)

The installed toolchain is:

```text
uv 0.5.26 (2025-01-30)
Python 3.15.1 (system)
```

`uv 0.5.26` only lists `cpython-3.12.8` as an available download and predates the current `uv_build` backend. Do **not** generate `uv.lock` with it.

```powershell
# If uv was installed with the standalone installer:
uv self update

# If it was installed with WinGet:
winget upgrade --id astral-sh.uv -e

# Fresh install (official script):
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Target: `uv >= 0.13.14`.

### Bootstrap

```powershell
uv python install 3.12
uv python pin 3.12          # writes .python-version containing "3.12"
uv sync                     # resolves deps and creates uv.lock
uv sync --locked            # use this after the lockfile is committed
uv run pytest
uv run streamlit run app.py
```

`.python-version`:

```text
3.12
```

Use a **minor** pin (`3.12`), not `3.12.16`, unless strict patch reproducibility is required. uv resolves the latest available 3.12 patch (currently 3.12.16); patch releases are security/bugfix only. If you want an exact interpreter, run `uv python pin 3.12.16` and commit the file.

### `pyproject.toml` (complete, copy-ready)

```toml
[project]
name = "preflab"
version = "0.1.0"
description = "Local-first pairwise preference annotation for RLHF datasets"
readme = "README.md"
requires-python = ">=3.12,<3.13"
dependencies = [
    "pydantic>=2.14,<3",
    "streamlit>=1.68,<2",
]

[project.scripts]
preflab = "preflab.cli:main"

[dependency-groups]
dev = [
    "pytest>=9.2,<10",
    "pytest-cov>=7.1,<8",
    "ruff>=0.17.7,<0.18",
]

[build-system]
requires = ["uv_build>=0.13.14,<0.14"]
build-backend = "uv_build"

[tool.uv]
required-version = ">=0.13.14"

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --strict-markers --strict-config --cov=preflab --cov-branch --cov-report=term-missing"

[tool.coverage.run]
branch = true
source = ["preflab"]

[tool.coverage.report]
show_missing = true
skip_covered = true
fail_under = 85
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
]

[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM", "RUF"]
ignore = ["E501"]  # formatter owns line width
```

**Why these choices:**

- `uv_build` is the current uv-native backend, requires no extra build dependency, and defaults to `src/<package>/` discovery. It only supports pure Python — which this project is. Do not use setuptools/hatchling unless you add extension modules or complex build steps.
- `[dependency-groups]` is the PEP 735 standard uv now uses for `dev`; the `dev` group is synced by default by `uv run` and `uv sync`.
- `required-version` makes an old uv fail fast instead of silently producing a stale lockfile.
- `requires-python = ">=3.12,<3.13"` prevents an accidental 3.13/3.15 resolve.
- Commit `uv.lock`. Upgrade dependencies deliberately with `uv lock --upgrade`; never hand-edit the lockfile.
- Do not add a `requirements.txt`.

---

## Schema Validation: Pydantic v2 (recommended)

### Decision

Use **Pydantic 2.14.4 `BaseModel`** for every persisted JSONL record (`Pair`, `Response`, `Judgment`, `Manifest`, `TrainRecord`). Use plain dataclasses only for tiny internal value objects that are never parsed from disk (e.g., a `Progress` summary).

### Why not dataclasses + manual validation

| Criterion | Pydantic v2 | dataclasses + manual checks |
|-----------|-------------|-----------------------------|
| Field-path errors | `ValidationError.errors()` gives `loc`, `msg`, `type`, `ctx` | You build this yourself |
| Nested records (`responses[].text`) | Built-in nested models | Hand-written recursion |
| Type coercion policy | Explicit `strict=True` | Manual `isinstance` soup |
| JSON parsing | `model_validate()` / `model_validate_json()` | `json.loads` + checks |
| UUID/datetime/Literal | Native support | Manual parsing |
| Extra-field detection | `extra="forbid"` | Manual key-set diff |
| Code volume for 5 models | ~80 lines | 200–300 lines of validation |
| Dependency cost | 1 package + compiled core (cp312 wheel verified) | 0 packages |

For a project whose core value is **data integrity**, paying one well-supported dependency for structured validation is the right trade. Manual validation is exactly where line-number reporting and nested-field messages get sloppy.

Pydantic v1 is end-of-life. Use v2 only; do not import `pydantic.v1`.

### Model configuration that matters

```python
from typing import Literal, Annotated
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",          # catch schema drift and typos
        frozen=True,             # persisted records are immutable
        strict=True,             # no silent "1" -> 1 coercion
        validate_default=True,   # defaults are part of the contract
    )

class Judgment(StrictModel):
    schema_version: Literal[1] = 1
    judgment_id: UUID = Field(default_factory=uuid4)
    pair_id: str = Field(min_length=1)
    choice: Literal["a", "b", "tie", "both_bad"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=30)]
    display_order: tuple[Literal["a", "b"], Literal["a", "b"]]
    created_at: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
```

Key details:

- **Do not** enable global `str_strip_whitespace`; prompt/response text must be preserved byte-for-byte (after UTF-8 decoding). Strip only the annotator's `reason`.
- Add a validator for the reason's generic-phrase blocklist; Pydantic structure does not replace product rules.
- `extra="forbid"` is right for v1. Future schema changes bump `schema_version`; do not silently accept unknown fields.
- `frozen=True` prevents accidental mutation between validation and serialization.
- `validate_default=True` ensures `schema_version=1` and generated IDs are validated, not trusted.
- Serialize with `model_dump(mode="json")`; `.dict()` and `.json()` are legacy patterns.

### Line-level error reporting

Pydantic's own errors do **not** know the file line number, because a model sees only one JSON value. The loader must own iteration — that is the whole trick:

```python
def load_pairs(path: Path) -> list[Pair]:
    pairs: list[Pair] = []
    seen: set[str] = set()
    with path.open("r", encoding="utf-8", newline="") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.rstrip("\r\n")
            if not line.strip():
                raise DatasetError(path, line_no, "blank line in JSONL")
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DatasetError(path, line_no, f"invalid JSON at column {exc.colno}: {exc.msg}") from exc
            try:
                pair = Pair.model_validate(obj)
            except ValidationError as exc:
                details = [
                    f"{'.'.join(map(str, e['loc'])) or '<root>'}: {e['msg']} [{e['type']}]"
                    for e in exc.errors(include_url=False, include_input=False)
                ]
                raise DatasetError(path, line_no, "; ".join(details)) from exc
            if pair.pair_id in seen:
                raise DatasetError(path, line_no, f"duplicate pair_id {pair.pair_id!r}")
            seen.add(pair.pair_id)
            pairs.append(pair)
    return pairs
```

- Catch `JSONDecodeError` separately from `ValidationError`: syntax errors and schema errors deserve different messages.
- Use `errors(include_url=False, include_input=False)` for concise CLI output; keep `input` only in debug logs.
- Duplicate IDs and cross-file references (judgment → pair) are **not** Pydantic's job; do them in the loader/service with the line number still available.
- For `judgments.jsonl`, also reject duplicate `judgment_id` and duplicate `pair_id` (one active judgment per pair). This makes resume and undo deterministic.

---

## JSONL Persistence and Windows-Safe Replacement

### File contract

- UTF-8 **without BOM**, one JSON object per line, LF (`\n`) line endings, exactly one trailing newline.
- `pairs.jsonl` is read-only to the app. `judgments.jsonl` is append-only during annotation; the single sanctioned rewrite is undo.
- JSONL is the storage contract; no DB, no index files, no event log.

### Read

```python
with path.open("r", encoding="utf-8", newline="") as f:
    for line_no, raw in enumerate(f, start=1):
        line = raw.rstrip("\r\n")
        ...
```

`newline=""` avoids platform newline translation and lets you strip both `\n` and `\r\n`. Tolerate CRLF on read; write LF only.

### Append (judgments)

```python
def append_jsonl(path: Path, record: dict) -> None:
    line = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())
```

- `newline="\n"` prevents Windows from turning every `\n` into `\r\n`.
- `ensure_ascii=False` keeps non-ASCII response text readable; the file is still UTF-8.
- `sort_keys=True` makes persisted bytes deterministic across refactors.
- `flush()` + `os.fsync()` is the documented pattern. On Windows, `os.fsync` calls `_commit()`. At 50–1,000 judgments, the cost is negligible and buys crash durability for the last judgment.

### Atomic rewrite (undo, manifest, export)

```python
def atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    try:
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)  # same directory / same volume
    finally:
        tmp.unlink(missing_ok=True)
```

### Windows facts you must design around

1. **`os.replace` is the correct primitive.** Python docs: if `dst` exists and is a file, it is replaced silently if the user has permission; the operation may fail across filesystems; atomicity is guaranteed on POSIX. On Windows it maps to `MoveFileExW(MOVEFILE_REPLACE_EXISTING)` and is atomic in practice for same-volume NTFS renames, but Python does not promise POSIX-level atomicity. Do not claim otherwise in docs.
2. **Open handles block replacement.** Empirically verified on this Windows host (CPython 3.15.1; same CRT file-sharing semantics as 3.12): `os.replace` raised `PermissionError [WinError 5]` when the destination had **either a read or a write handle open**, and succeeded immediately after the handle was closed.
   - Therefore: never keep `judgments.jsonl` open across Streamlit reruns. Read it fully inside a `with` block, close, then replace.
   - Put the temp file in the **same directory** as the target (not `%TEMP%`); cross-volume replace may fail.
3. **Bounded retry is pragmatic.** Antivirus, Windows Search, and OneDrive can transiently lock files. Retry `PermissionError`/`WinError 5`/`WinError 32` up to ~3 times with 50–100 ms backoff, then surface an actionable error. Do not retry forever.
4. **Never `os.rename`.** On Windows it fails when the destination exists. `os.replace` is the cross-platform replace operation.
5. **Clean up temps in `finally`.** A failed replace must not leave `*.tmp` files that confuse later validation.
6. **Do not attempt directory `fsync` on Windows.** `os.open()` on a directory is not portable; skip it. File-level `fsync` is the available guarantee.

### Manifest

- Hash the exact bytes: `hashlib.file_digest(f, "sha256").hexdigest()` with the file opened `"rb"` (available in 3.12).
- Store `pairs_sha256`, `pairs_bytes`, `pairs_lines`, `created_at`, `schema_version`, `run_id`, app/Python versions.
- Write the manifest with the same `atomic_write_text` helper.
- On every app start and CLI run: recompute the hash and refuse to annotate/export on mismatch. This is the drift detector, not a UI warning.

### Concurrency

Single annotator does not mean single writer: two browser tabs can submit at once. Add a module-level `threading.Lock` around append/rewrite (Streamlit sessions share one process). Validate duplicate `pair_id` judgments on load. Do **not** add a database or `filelock` for v1; document “one tab at a time” and fail loudly on duplicates.

---

## Timestamps, UUIDs, Unicode

### Timestamps

Store UTC ISO-8601 / RFC 3339 strings with **fixed millisecond precision and a `Z` suffix**:

```python
from datetime import UTC, datetime

def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
# 2026-12-12T14:30:00.123Z
```

- `datetime.UTC` exists in 3.12.
- Store the string, not a Pydantic `datetime`, so serialization never flips between `Z` and `+00:00` across Pydantic versions. Validate with a regex and parse with `datetime.fromisoformat(value.replace("Z", "+00:00"))` when comparisons are needed.
- Fixed width means lexicographic sort is chronological sort. Variable fractional digits would break that; do not allow them.
- Reject naive timestamps and non-UTC offsets at the boundary.
- Inject a `clock: Callable[[], str]` into services so tests can freeze time without `freezegun`.

### UUIDs

- `judgment_id: UUID = Field(default_factory=uuid4)`; Pydantic serializes it to the canonical 36-character string in JSON.
- UUID4 is correct here. Python 3.12 has no `uuid.uuid7`; do not add a dependency just for sortable IDs. Order is defined by file append order plus `created_at`.
- Never regenerate `pair_id`; it is the stable input identifier. Validate uniqueness, not format beyond a safe pattern.

### Unicode

- Every `open()` call passes `encoding="utf-8"` explicitly. **Python 3.12 does not default to UTF-8** (PEP 686 makes UTF-8 mode the default only in Python 3.15). On Windows, omitting `encoding` risks cp1252 corruption — a real, silent data-loss bug.
- Write JSONL with `ensure_ascii=False` and `newline="\n"`. Read with `newline=""`.
- Do **not** Unicode-normalize (NFC/NFD) or strip prompt/response content. Preserve model output exactly.
- Reject a BOM: open JSONL as `utf-8` (not `utf-8-sig`). A BOM is not part of the data contract and would break the manifest hash and first-field validation.
- Guard against unpaired surrogates if content comes from untrusted sources: `value.encode("utf-8")` in a validator; fail with a field-path error rather than a late `UnicodeEncodeError` at write time.
- CSV is the exception: use `utf-8-sig` for Excel compatibility (see Export).
- CLI: format errors from `errors()` without raw input values, or reconfigure `sys.stdout`/`sys.stderr` to UTF-8 (`errors="backslashreplace"`). This avoids `UnicodeEncodeError` when Windows redirects output to a cp1252 stream.

---

## CLI: `argparse`, not Typer

### Decision

Use the standard library **`argparse`** with subparsers for:

```text
preflab validate --pairs PATH [--run PATH]
preflab export   --run PATH --out DIR [--format csv,jsonl]
```

### Why

| Criterion | argparse | Typer 0.29.3 |
|-----------|----------|--------------|
| Dependencies | None (stdlib) | `typer` + `click` + `rich` |
| Two-command CLI | Ideal | Overkill |
| Testability | `main([...]) -> int` with `capsys` | Same, but more framework surface |
| Help output | Plain but adequate | Prettier |
| API stability | Stdlib-stable | 0.x churn (0.12 → 0.13 → 0.29) |
| Shell completion | Not built in | Built in |

The CLI is a thin validation/export wrapper; its job is exit codes and `file:line` messages, not UX polish. Adding three dependencies and a fast-moving 0.x framework is not justified. If the CLI later grows beyond ~4 commands or needs completion, migrating the parser to Typer is localized to `cli.py`.

### Shape

```python
def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="preflab")
    sub = parser.add_subparsers(dest="command", required=True)
    ...
    args = parser.parse_args(argv)
    return args.func(args)  # 0 ok, 1 data error; argparse uses 2 for usage errors
```

- `[project.scripts] preflab = "preflab.cli:main"` makes `uv run preflab ...` work after sync.
- Use `type=Path`; resolve paths in the command handler.
- Print validation failures to **stderr** as `path:line: field: message`; return 1.
- Keep `main` free of `sys.exit`; the console-script wrapper and `__main__.py` handle exit codes.
- Add `src/preflab/__main__.py` (`raise SystemExit(main())`) if `python -m preflab` is wanted.

---

## Export

### CSV (human/analysis-facing)

Use the stdlib `csv` module:

```python
with out.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=FIELDS,
        extrasaction="raise",
        quoting=csv.QUOTE_ALL,
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(rows)
```

- `newline=""` is required by the `csv` docs; otherwise embedded newlines and Windows `\r\n` produce doubled line endings.
- `lineterminator="\n"` makes output deterministic and git-friendly. The default is `\r\n`.
- `QUOTE_ALL` is deliberate: responses contain commas, quotes, and newlines; quoting everything is unambiguous and Excel-safe. File size is irrelevant at this scale.
- `utf-8-sig` writes a BOM so Excel opens non-ASCII correctly. Use plain `utf-8` if a downstream tool rejects BOMs; document the choice.
- `extrasaction="raise"` catches accidental field drift instead of silently dropping columns.
- Include **all** judgments (including `tie` and `both_bad`) in `judgments.csv` for analysis. Flatten pair context (prompt, both response texts, model names) so the CSV is self-contained.
- Do not use `csv.QUOTE_NOTNULL` / `csv.QUOTE_STRINGS`: added in 3.12, but the reader behavior is buggy until 3.13. Not worth the trap.

### Training JSONL (machine-facing)

- Join judgments to pairs by `pair_id`; validate every reference and reject orphans/duplicates before writing.
- Keep only `choice in {"a", "b"}`. Map canonical choice to `chosen`/`rejected`; exclude `tie` and `both_bad` from the training file.
- Include provenance in each record: `pair_id`, `prompt`, `chosen`, `rejected`, `chosen_model`, `rejected_model`, `reason`, `judgment_id`, `created_at`, `schema_version`, `pairs_sha256`.
- Deterministic order: iterate `pairs.jsonl` order; do not shuffle in export. Training code can shuffle with its own seed.
- Write UTF-8, LF, one compact object per line, `json.dumps(..., ensure_ascii=False, sort_keys=True)`. Write via `atomic_write_text`.
- This joined export is the artifact v2 reward-model work consumes; judgments remain the normalized source of truth.

### Do not use pandas for this

pandas is installed transitively by Streamlit, but importing it for a 50-row join adds dtype coercion (IDs becoming floats/`NaN`), empty-string-to-NaN behavior, and CSV quoting differences for zero benefit. `csv` + `json` + dicts is clearer, dependency-free, and exactly reproducible.

---

## Testing Stack

### Versions and configuration

- **pytest 9.2.0**, **pytest-cov 7.1.0**, **coverage 7.18.0**.
- `tests/` mirrors modules; plain functions, no classes required.
- Built-in fixtures only: `tmp_path`, `monkeypatch`, `capsys`, `caplog`. No `pytest-mock`, no `freezegun`, no `pytest-asyncio`, no `pytest-xdist` for v1.
- Inject `clock` and `id_factory` into services; tests pass fixed values. This is cleaner than monkeypatching `datetime`/`uuid`.

### Test pyramid

1. **Data layer (most tests):** models, JSONL read/append/atomic replace, manifest hash, export join, CSV round-trip.
2. **Service layer:** resume, undo, progress, duplicate detection, deterministic presentation order.
3. **CLI (in-process):** call `main([...])`, assert exit code and `capsys` output; no subprocess.
4. **AppTest (few, high-value):** load app, submit a judgment, resume, undo, validation error display.

### AppTest specifics (verified against Streamlit 1.68 docs)

```python
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"

def test_submit_judgment(tmp_path, monkeypatch):
    monkeypatch.setenv("PREFLAB_DATA_DIR", str(tmp_path))
    seed_run(tmp_path)  # pairs + manifest in tmp_path
    at = AppTest.from_file(APP, default_timeout=10).run()
    assert not at.exception
    at.radio(key="choice").set_value("a")
    at.text_area(key="reason").input("Response A is more accurate and complete.")
    at.button(key="submit").click().run()   # or at.form_submit_button(key="submit")
    assert not at.exception
    assert count_lines(tmp_path) == 1
```

- `AppTest.from_file` resolves a **relative** path against the Python file that calls it, not the cwd. Use an absolute `Path(__file__).resolve().parents[1] / "app.py"`.
- Default timeout is **3 seconds**; use 10 for the app test to absorb first-import/Windows slowness.
- `AppTest.run()` must be called explicitly after widget changes; it does not auto-rerun like a live app.
- Form widget values are only sent when the form submit button is clicked (`at.form_submit_button(...).click().run()`). Use `st.form` for the judgment form and explicit widget `key`s for stable lookups.
- `at.exception` is the failure signal; assert it is empty at each step.
- AppTest does not execute JavaScript/custom components; do not use them in v1.

### Isolation patterns

- The app reads `PREFLAB_DATA_DIR` at runtime (not import time). `monkeypatch.setenv` before `AppTest.from_file(...).run()` isolates every test in `tmp_path`.
- Seed pairs/manifest with fixture factories; do not rely on the real `data/` directory.
- For Windows-specific behavior, mock `os.replace` to raise `PermissionError` twice then succeed, and assert the retry helper and temp cleanup. Do **not** test real OS file locking; it is timing-dependent and flaky.
- Test Unicode with emoji, CJK, combining marks, and a string containing `,`, `"`, and `\n`; assert JSONL and CSV round-trips.
- Coverage gate: 85% branch overall. The data layer should be ~95%+; do not exclude `ui.py` to game the gate.

---

## Lint / Format

- **ruff 0.17.7** only. `ruff check --fix .` replaces Flake8/isort; `ruff format .` replaces Black.
- Configuration is in the `pyproject.toml` above: `target-version = "py312"`, `line-length = 100`, `select = ["E","F","I","UP","B","SIM","RUF"]`, `ignore = ["E501"]`.
- Pin the ruff minor (`<0.18`) because ruff is pre-1.0 and new minor releases can add lint rules; upgrade deliberately.
- No Black, isort, Flake8, pylint, or pre-commit in v1. Run the two ruff commands manually (or add a `Makefile`/PowerShell script later).
- Type checking (mypy/pyright) is optional and not a v1 gate. Pydantic provides the runtime validation that matters; add a type checker only if it starts paying for itself.

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| SQLite/Postgres/DuckDB | Violates the JSONL storage contract; adds migrations, connections, and a second source of truth | Append-only `judgments.jsonl` + manifest |
| FastAPI/Flask/separate backend | Streamlit already runs the local server; a second process/API adds deployment and testing surface | Streamlit + imported Python service modules |
| Auth / `streamlit-authenticator` / OAuth | Single local annotator; no accounts or permissions in scope | Local filesystem trust boundary |
| React/Next/Electron frontend | Heavy build chain for one form | Streamlit widgets |
| pandas for export/join | Transitive-only; dtype/NaN/quoting surprises | stdlib `csv`, `json`, dicts |
| Pydantic v1 | End-of-life; different API/serialization | Pydantic 2.14 |
| marshmallow / jsonschema / cerberus | Redundant with Pydantic; extra schema layer | Pydantic models |
| Typer/Click for 2 commands | Adds `click` + `rich`; Typer is 0.x and churns | `argparse` |
| `requirements.txt` + pip/venv | No universal lock, no interpreter pin, easy drift | `uv` + `pyproject.toml` + `uv.lock` |
| `os.rename` for replace | Fails on Windows when destination exists | `os.replace` |
| Temp file in `%TEMP%` | Cross-volume replace may fail; not atomic | Temp in target directory |
| `utf-8-sig` for JSONL | BOM breaks hashing/first-field parsing | `utf-8` + `ensure_ascii=False` |
| `st.cache_data` on judgments | Stale reads after append/undo; file is the source of truth | Read the small file each rerun |
| `st.experimental_*` APIs | Deprecated/unstable | Stable Streamlit 1.68 APIs |
| `orjson`/`ujson` | Premature optimization at 60–1,000 lines | stdlib `json` |
| `hypothesis`/`pandera`/`great_expectations` | Overkill for a weekend dataset | Example-based pytest |
| `freezegun` | Monkeypatching time is fragile | Injectable `clock` |
| `pytest-xdist` | Tiny suite; parallel tmp dirs add complexity | Plain `pytest` |
| `python-dotenv`/`pydantic-settings` | Two env vars do not need a settings framework | `os.getenv("PREFLAB_DATA_DIR", ...)` |
| `ollama` SDK in app dependencies | Generation is a separate script; keep the app import-light | stdlib `urllib.request` in `scripts/generate_pairs.py` |
| `filelock` | Single annotator/process; over-engineering | `threading.Lock` + duplicate validation |

---

## Alternatives Considered

| Category | Recommended | Alternative | When the Alternative Wins |
|----------|-------------|-------------|---------------------------|
| UI | Streamlit 1.68 | Gradio | ML-demo ergonomics, but weaker layout/state control and a different test story. Streamlit wins for a multi-step annotator with resume/undo. |
| UI | Streamlit 1.68 | NiceGUI | More app-like routing, but more frontend work and no built-in AppTest equivalent. Overkill for one screen. |
| Storage | JSONL + manifest | SQLite | Multi-annotator, concurrent writes, queries, partial updates. Explicitly out of scope; revisit in v2. |
| Validation | Pydantic 2 | dataclasses + manual | Zero dependencies or extremely simple flat records. With nested responses and line-level errors, Pydantic wins. |
| Validation | Pydantic 2 | msgspec | Raw throughput at 100k+ records. Irrelevant at this scale; Pydantic's error ergonomics are better. |
| CLI | argparse | Typer 0.29.3 | More commands, shell completion, rich help. Add later if the CLI grows. |
| Export | stdlib `csv` | pandas `to_csv` | Large tabular analysis where pandas is already the working format. Do not use it as the canonical export path. |
| Env/build | uv + `uv_build` | pip + setuptools | Existing corporate tooling constraints. Not applicable here; uv is the project constraint. |
| Timestamps | UTC ISO string | Unix epoch integer | Compact storage or high-frequency event streams. ISO strings are inspectable and sort correctly. |
| IDs | UUID4 | UUID7/ULID | Time-sortable IDs at scale. Python 3.12 lacks UUID7; adding a package is not justified. |

---

## Stack Patterns by Variant

**If annotations move beyond one machine/annotator:**
- Add `annotator_id`, file locking or SQLite/Postgres, and an API. Keep the Pydantic models and service interface so the UI and export do not change. This is v2, not v1.

**If the UI grows beyond one comparison screen:**
- Split `ui.py` into `src/preflab/ui/` with one module per screen; use `st.navigation`/`st.Page` and AppTest `switch_page()`. Keep the entrypoint `app.py` stable.

**If the CLI grows beyond ~4 commands:**
- Migrate `cli.py` to Typer 0.29.3. The service/export functions remain unchanged; only the parser layer moves.

**If the dataset grows past ~100k records:**
- Stream the loader, consider `orjson`, and benchmark before optimizing. At 60 pairs / 50–1,000 judgments, stdlib is faster than the complexity budget.

**If strict patch-level reproducibility is required:**
- Pin `.python-version` to `3.12.16` and use `uv sync --locked` everywhere. Accept manual patch upgrades.

---

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Python 3.12.16 | streamlit 1.68.0 | Streamlit requires `>=3.11`; classifier includes 3.12. Verified cp312 Windows wheels for native deps. |
| streamlit 1.68.0 | pandas `>=1.5.3,<4`, numpy `>=1.25,<3`, pyarrow `>=12,<27`, altair `>=5,<7` | Transitive; resolves pandas 3.1.2, pyarrow 26.0.1, altair 6.4.0. Do not import directly. |
| pydantic 2.14.4 | pydantic-core 2.50.5 | Exact pin by Pydantic; cp312 win_amd64 wheel verified. |
| pytest 9.2.0 | pytest-cov 7.1.0 | pytest-cov requires `pytest>=7`; no upper bound. |
| pytest-cov 7.1.0 | coverage 7.18.0 | Requires `coverage[toml]>=7.10.6`; 7.18.0 satisfies. |
| uv 0.13.14 | uv_build `>=0.13.14,<0.14` | uv_build is bundled with uv; old uv 0.5.26 predates it. |
| ruff 0.17.7 | Python 3.12 | Independent binary; `target-version = "py312"`. |
| Typer 0.29.3 (alt) | Python `>=3.11`, rich `>=13.8` | Only if migrating the CLI; not part of the recommended stack. |

---

## Recommended Repository Tree

```text
D:\Coding\Projects\preflab\
├── app.py                       # Streamlit entrypoint: thin, imports preflab.ui
├── pyproject.toml
├── uv.lock                      # committed
├── .python-version              # "3.12"
├── .gitignore
├── .gitattributes               # force LF for *.jsonl, *.py, *.toml, *.md, uv.lock
├── README.md
├── .streamlit/
│   └── config.toml              # [browser] gatherUsageStats = false
├── data/
│   ├── pairs.jsonl              # 60 immutable input pairs (committed)
│   ├── runs/                    # working runs (gitignored)
│   │   └── <run_id>/
│   │       ├── manifest.json
│   │       ├── judgments.jsonl
│   │       └── exports/
│   │           ├── judgments.csv
│   │           └── train.jsonl
│   └── releases/
│       └── v1/                  # validated release artifacts (committed)
├── scripts/
│   └── generate_pairs.py        # Ollama generation; imports preflab.models only
├── src/
│   └── preflab/
│       ├── __init__.py          # __version__
│       ├── __main__.py          # optional: python -m preflab
│       ├── settings.py          # env-driven paths (PREFLAB_DATA_DIR), no globals
│       ├── models.py            # Pydantic schemas + schema_version
│       ├── storage.py           # JSONL read/append/atomic replace/fsync
│       ├── manifest.py          # SHA-256, create/verify manifest
│       ├── service.py           # resume, undo, progress, ordering, duplicate checks
│       ├── export.py            # CSV + joined training JSONL
│       ├── cli.py               # argparse: validate/export
│       └── ui.py                # Streamlit rendering; calls service, no direct I/O
└── tests/
    ├── conftest.py              # temp run/pairs factories, fixed clock/id fixtures
    ├── test_models.py
    ├── test_storage.py
    ├── test_manifest.py
    ├── test_service.py
    ├── test_export.py
    ├── test_cli.py
    └── test_app.py              # AppTest
```

### Module boundaries

| Module | Responsibility | Must Not |
|--------|----------------|----------|
| `app.py` | Entrypoint only: `from preflab.ui import main; main()` | Contain data logic |
| `settings.py` | Resolve `PREFLAB_DATA_DIR`, run paths, config at call time | Hold import-time globals that tests cannot override |
| `models.py` | Pydantic schemas, enums, validators, `schema_version` | Read/write files |
| `storage.py` | JSONL iteration, append, atomic replace, fsync, retry | Know about Streamlit or product rules |
| `manifest.py` | Hash pairs bytes, create/verify manifest | Mutate `pairs.jsonl` |
| `service.py` | Resume/undo/progress/next-pair/order; cross-record validation | Import Streamlit |
| `export.py` | CSV and training JSONL generation | Import Streamlit or pandas |
| `cli.py` | argparse wiring, exit codes, error formatting | Contain validation logic |
| `ui.py` | Widgets, layout, session state, error display | Open files directly; use `service`/`storage` |

This separation is what makes “test in plain Python before the UI depends on it” real, and it is what makes AppTest tests small.

### `.gitattributes` (important for the SHA contract)

```gitattributes
* text=auto
*.py text eol=lf
*.toml text eol=lf
*.md text eol=lf
*.jsonl text eol=lf
uv.lock text eol=lf
```

Without this, Git for Windows may check out CRLF, changing the bytes of `pairs.jsonl` and breaking the pinned SHA-256. Set it before the dataset is committed; renormalizing later changes hashes.

### `.streamlit/config.toml`

```toml
[browser]
gatherUsageStats = false
```

Local-first tool; no telemetry. Do not set `server.headless = true` for normal local use — it suppresses the browser launch and is unnecessary for AppTest.

---

## Roadmap Implications

The stack is deliberately layered so the roadmap can build data-first:

1. **Scaffold + data contract:** `pyproject.toml`, `.python-version`, `uv.lock`, `models.py`, `storage.py`, tests. No Streamlit yet.
2. **Dataset + manifest:** generate/validate 60 pairs, SHA-256 manifest, CLI `validate`. This locks the input contract before annotation.
3. **Service semantics:** resume, undo, progress, deterministic randomized order, duplicate detection.
4. **Streamlit UI + AppTest:** one comparison form, save/undo/resume flows, headless tests.
5. **Export + release:** CSV + joined training JSONL, full validation, v1 release directory, README/data contract docs.

Phases 1–3 require no UI and can be fully tested with pytest. Phase 4 should not introduce file-format decisions; it should only call the service. Phase 5 is where the training export and release validation live.

**Research flags for later phases:**
- Phase 1: pin the exact Pydantic schema fields and error-message format (product decisions, not stack).
- Phase 2: verify Ollama model outputs and generation reproducibility; the HTTP endpoint is stdlib-friendly (`POST http://localhost:11434/api/generate` with `"stream": false`), but sampling parameters and model versions affect the dataset.
- Phase 4: AppTest form/rerun behavior is the most likely place for friction; budget time for keys and explicit runs.
- Phase 5: decide CSV `utf-8-sig` vs `utf-8` based on whether Excel or a Python consumer is the primary audience.

---

## Open Questions / Validate Later

- **Exact schema fields** (`pair_id` format, response/model metadata, reason rules) belong to REQUIREMENTS/Phase 1. This document fixes the validation mechanism, not the field list.
- **Patch pin:** `3.12` (auto patch) vs `3.12.16` (exact). Recommended default is `3.12`; revisit if reproducibility issues appear.
- **CSV BOM:** `utf-8-sig` is Excel-friendly; plain `utf-8` is friendlier to naive parsers. Make it a documented constant.
- **Multi-tab concurrency:** v1 assumes one annotator/one tab; the `threading.Lock` only covers one process. Cross-process locking is a v2 concern.
- **Ollama generation reproducibility:** model sampling is nondeterministic; do not promise identical pairs. The dataset is a fixed artifact once generated.
- **Streamlit upgrades:** 1.69+ should be adopted only after the AppTest suite passes; minor releases can change widget/test behavior.

---

## Sources

| Source | What Was Verified | Confidence |
|--------|-------------------|------------|
| PyPI JSON API for `streamlit`, `pydantic`, `pytest`, `pytest-cov`, `coverage`, `ruff`, `uv`, `typer`, `pandas`, `pyarrow`, `altair` | Latest versions, `requires_python`, classifiers, dependency ranges, cp312 Windows wheel filenames | HIGH |
| [Streamlit AppTest docs (v1.68.0)](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest) | `AppTest.from_file`, `default_timeout=3`, relative path resolution, `run()`, `session_state`, form submit behavior | HIGH |
| [Streamlit config docs](https://docs.streamlit.io/develop/api-reference/configuration/config.toml) | `browser.gatherUsageStats` default | HIGH |
| [uv project layout](https://docs.astral.sh/uv/concepts/projects/layout/) | `pyproject.toml`/`uv.lock`/`.venv` semantics | HIGH |
| [uv dependencies / dependency groups](https://docs.astral.sh/uv/concepts/projects/dependencies/) | PEP 735 `[dependency-groups]`, `dev` synced by default, `uv add --dev` | HIGH |
| [uv build backend](https://docs.astral.sh/uv/concepts/build-backend/) | `uv_build>=0.13.14,<0.14`, `src/<package>` default, pure-Python-only limitation | HIGH |
| [uv Python versions](https://docs.astral.sh/uv/concepts/python-versions/) | `.python-version`, `uv python pin`, install behavior | HIGH |
| [uv sync docs](https://docs.astral.sh/uv/concepts/projects/sync/) | `--locked` vs `--frozen` semantics | HIGH |
| [uv settings](https://docs.astral.sh/uv/reference/settings/) | `[tool.uv] required-version` syntax | HIGH |
| [Python 3.12 `os` docs](https://docs.python.org/3.12/library/os.html#os.replace) | `os.replace` replacement semantics; atomicity guaranteed on POSIX; `os.fsync` uses `_commit` on Windows and requires flush first | HIGH |
| [Python 3.12 `csv` docs](https://docs.python.org/3.12/library/csv.html) | `newline=''` requirement; default `lineterminator='\r\n'`; `QUOTE_ALL`; 3.12 `QUOTE_NOTNULL`/`QUOTE_STRINGS` reader bug fixed in 3.13 | HIGH |
| [Python 3.12 `hashlib` docs](https://docs.python.org/3.12/library/hashlib.html) | `hashlib.file_digest(f, "sha256")` | HIGH |
| [Python 3.12 `datetime` docs](https://docs.python.org/3.12/library/datetime.html) | `datetime.UTC` alias | HIGH |
| [Microsoft `MoveFileExW` docs](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw) | `MOVEFILE_REPLACE_EXISTING` behavior | MEDIUM |
| Empirical test on this Windows host (CPython 3.15.1) | `os.replace` raises `PermissionError [WinError 5]` with an open read **or** write handle; succeeds after close | HIGH |
| [python-build-standalone releases](https://github.com/astral-sh/python-build-standalone/releases) | `cpython-3.12.16+20261211-x86_64-pc-windows-msvc-install_only.tar.gz` exists | HIGH |
| [Pydantic validation errors](https://docs.pydantic.dev/latest/errors/validation_errors/) | `ValidationError.errors()` structure (`type`, `loc`, `msg`), `extra_forbidden`, strict/JSON behavior | HIGH |
| [Ruff configuration](https://docs.astral.sh/ruff/configuration/) | `target-version`, `line-length`, `[tool.ruff.lint]` | HIGH |
| [Ollama generate API](https://docs.ollama.com/api/generate) | `POST /api/generate` request/response shape | MEDIUM (API stable; generation script not built yet) |
| [PEP 686](https://peps.python.org/pep-0686/) | UTF-8 mode default only in Python 3.15, so 3.12 needs explicit encodings | HIGH |
| [PEP 735](https://peps.python.org/pep-0735/) | Dependency groups standard used by uv | HIGH |

---

*Stack research for: local-first pairwise preference annotation (RLHF data collection)*
*Researched: 2026-12-12*
