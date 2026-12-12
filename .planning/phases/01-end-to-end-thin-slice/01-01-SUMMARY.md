---
phase: 01-end-to-end-thin-slice
plan: 01
subsystem: foundation
tags: [uv, python312, streamlit, pydantic, jsonl, pytest, ruff]

# Dependency graph
requires: []
provides:
  - Pinned uv project with Python 3.12, Streamlit 1.68, Pydantic 2.14, pytest and ruff
  - Schema v1 Pair and Judgment records with canonical serialization helpers
  - Strict JSONL pairs loader with file:line: field: message diagnostics
  - Runtime PREFLAB_DATA_DIR resolution to absolute RunPaths
  - Rendered first pair as blind A/B scroll panels in the Streamlit adapter
  - Three-pair fixture corpus (long answer, code fence, non-ASCII)
affects:
  - 01-02 judgment lifecycle (consumes schema, paths, loader, display_order)
  - 01-03 remaining UI states and wiring
  - Phase 2 orientation, manifest, undo
  - Phase 3 generation and exports

tech-stack:
  added:
    - uv 0.13.14
    - Python 3.12.16
    - Streamlit 1.68.0
    - Pydantic 2.14.4
    - pytest 9.2.0
    - pytest-cov 7.1.0
    - ruff 0.17.7
  patterns:
    - functional core in src/preflab, Streamlit allowed only in preflab.ui
    - environment read at call time, never import time
    - frozen Pydantic records with extra="forbid"
    - canonical JSONL serialization (sorted keys, compact, ensure_ascii=False)

key-files:
  created:
    - pyproject.toml
    - uv.lock
    - .python-version
    - .gitattributes
    - .streamlit/config.toml
    - app.py
    - src/preflab/__init__.py
    - src/preflab/errors.py
    - src/preflab/schema.py
    - src/preflab/paths.py
    - src/preflab/dataset.py
    - src/preflab/ui.py
    - data/pairs.jsonl
    - tests/conftest.py
    - tests/test_schema.py
    - tests/test_dataset.py
    - tests/test_app.py
  modified: []

key-decisions:
  - "Ruff excludes .planning so formatter/linter never touch planning documents"
  - "A/B are display slots; panel headers are literal A and B per D-06/D-07"
  - "Only the static CSS block uses unsafe_allow_html; response text is raw-HTML-disabled Markdown"
  - "Loader collects all failures, never rewrites input, and treats empty file as zero pairs"

patterns-established:
  - "Pure core / Streamlit adapter split: only preflab.ui imports streamlit"
  - "Call-time env resolution through RunPaths.from_env for AppTest isolation"
  - "Structured validation issues rendered as file:line: field: message"

requirements-completed: [DATA-01, UI-01, UI-02, TEST-01, TEST-05]

# Metrics
duration: 9min
completed: 2026-12-12
---

# Phase 1 Plan 01: Thin-Slice Scaffold and Blind A/B Comparison

**Pinned uv/Python 3.12 project with schema-v1 JSONL validation and a Streamlit screen rendering the first pair as blind A/B scroll panels**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-12T05:07:00Z
- **Completed:** 2026-12-12T05:16:00Z
- **Tasks:** 3
- **Files modified:** 17

## Accomplishments

- Upgraded uv from 0.5.26 to 0.13.14, locked and synced Python 3.12.16 with Streamlit 1.68 and Pydantic 2.14.4.
- Fixed the schema-v1 contract in Pydantic: Pair and Judgment field names, frozen/extra-forbid config, UUID judgment IDs, fixed-millisecond UTC timestamps, and display_order permutation enforcement.
- Built a strict JSONL loader that rejects BOM/invalid UTF-8/bad JSON/blank lines/duplicates/missing trailing newline and reports every failure as `file:line: field: message`.
- Shipped a three-pair fixture corpus including a long multi-paragraph answer, a fenced-code answer, and non-ASCII text.
- Rendered the first validated pair with a prompt card and equal fixed-height A/B panels; response Markdown is raw-HTML-disabled and model identity is never shown.

## Task Commits

Each task was committed atomically:

1. **Task 1: Upgrade uv and scaffold the pinned, runnable project shell** - `7f9dced` (feat)
2. **Task 2: Finalize schema v1 and the validating JSONL loader with the fixture corpus** - `bc4d12a` (feat)
3. **Task 3: Render the first validated pair as blind A/B panels** - `923d3d4` (feat)

**Plan metadata:** recorded with this SUMMARY in the final docs commit.

## Files Created/Modified

- `pyproject.toml` - uv project, dependency pins, ruff/pytest configuration
- `uv.lock` - reproducible resolve
- `.python-version` - Python 3.12 pin
- `.gitattributes` - `*.jsonl text eol=lf` byte stability
- `.streamlit/config.toml` - approved theme, telemetry off, localhost bind
- `app.py` - Streamlit entrypoint delegating to `preflab.ui.main`
- `src/preflab/__init__.py` - package version
- `src/preflab/errors.py` - PreflabError hierarchy and formatted validation issues
- `src/preflab/schema.py` - Pair/Judgment v1 models, utc_now_iso, canonical JSON line
- `src/preflab/paths.py` - RunPaths and call-time PREFLAB_DATA_DIR resolution
- `src/preflab/dataset.py` - strict pairs.jsonl loader
- `src/preflab/ui.py` - heading, prompt card, blind A/B panels, fail-closed states
- `data/pairs.jsonl` - three-pair fixture corpus
- `tests/conftest.py` - isolated data_dir and AppTest factory
- `tests/test_schema.py` - schema contract tests
- `tests/test_dataset.py` - loader validation tests
- `tests/test_app.py` - heading, render, malformed, and empty-state AppTest coverage

## Decisions Made

- Added `extend-exclude = [".planning"]` to `[tool.ruff]` because ruff 0.17 formats Python code blocks inside planning Markdown, which made `ruff format --check .` fail on unrelated documents.
- Empty corpus renders the empty-state copy and returns without panels; malformed corpus renders the formatted loader errors and no panels (fail closed).
- Panel headers are literal `A`/`B` rendered as bold Markdown; the single CSS block styles the keyed containers (`st-key-panel_a`, `st-key-panel_b`, `st-key-prompt_card`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Excluded `.planning/` from ruff formatting**
- **Found during:** Task 1 (scaffold verification)
- **Issue:** `uv run ruff format --check .` tried to reformat Python code fences inside `.planning/research/ARCHITECTURE.md` and `.planning/research/STACK.md`, failing the plan's verification command on unrelated docs.
- **Fix:** Added `extend-exclude = [".planning"]` to `[tool.ruff]`.
- **Files modified:** `pyproject.toml`
- **Verification:** `uv run ruff check .` and `uv run ruff format --check .` both exit 0.
- **Committed in:** `7f9dced` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The exclusion is limited to planning documents; all source and test files remain linted and format-checked. No scope creep.

## Issues Encountered

- The installed uv was 0.5.26; `uv self update` upgraded it to 0.13.14 on the first attempt, unblocking `uv_build` and `[dependency-groups]`.
- `AppTest` passed on the first scaffold run; no timeout adjustment beyond the planned `default_timeout=10`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Schema, paths, loader, and first-pair rendering are in place for plan 01-02.
- `display_order` semantics are fixed in the schema even though Phase 1 renders A-first.
- No manifest or judgment write path exists yet; plan 01-02 owns durable append and progress.

---
*Phase: 01-end-to-end-thin-slice*
*Completed: 2026-12-12*

## Self-Check: PASSED
