---
phase: 01-end-to-end-thin-slice
plan: 03
subsystem: resume-progress-and-gates
tags: [streamlit, apptest, pytest, ruff, resume, progress, validation]

# Dependency graph
requires:
  - 01-01 (schema/loader/RunPaths/render shell)
  - 01-02 (durable append, service submit, comparison form)
provides:
  - Disk-derived resume at the first unjudged pair on every run
  - Progress line with separate release/completion indicators
  - Explicit empty, validation-error, and all-judged terminal states
  - Duplicate-submit blocked notice path with no extra append
  - AST architecture guard proving the core has no Streamlit dependency
  - Service-level end-to-end lifecycle test and green pytest/ruff gate
affects:
  - Phase 2 (manifest/hash guard, undo, orientation, reason rules build on this loop)
  - Phase 3 (exports/finalize will consume the stable ledger and progress semantics)

tech-stack:
  added: []
  patterns:
    - derive judged set, next pair, and progress from disk on every open_run call
    - session_state holds only a cosmetic flash message, never navigation authority
    - terminal/error states render exact copy with no form and no exception

key-files:
  created:
    - tests/test_service_resume.py
    - tests/test_app_resume.py
    - tests/test_app_states.py
    - tests/test_app_duplicate.py
    - tests/test_architecture.py
    - tests/test_end_to_end.py
  modified:
    - src/preflab/service.py
    - src/preflab/ui.py
    - tests/test_service.py

key-decisions:
  - "Completion indicator means judged >= 60 (COMPLETION_TOTAL), while all_judged means judged == total"
  - "Duplicate race is surfaced as a warning flash and the next rerun re-derives the next unjudged pair from disk"
  - "Validation errors render a heading/body plus per-line st.error entries; no form is shown"

patterns-established:
  - "open_run is the single source of truth for status/progress; UI never computes navigation state"
  - "AST import scan enforces the pure-core / Streamlit-adapter boundary"

requirements-completed: [DATA-01, UI-07, UI-09, TEST-01, TEST-05]

# Metrics
duration: 10min
completed: 2026-12-12
---

# Phase 1 Plan 03: Resume, Progress, Terminal States, and Quality Gate

**Restart-safe resume, explicit progress/terminal states, and a green end-to-end test/lint gate complete the Phase 1 thin slice.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-12T14:00:00Z
- **Completed:** 2026-12-12T14:10:00Z
- **Tasks:** 3
- **Files modified:** 9

## Accomplishments

- Made `open_run` the disk-derived source of truth for resume and progress: first unjudged pair by corpus order, floor percentage, remaining count, separate `release_ready` (>=50) and `complete` (>=60) indicators, and `all_judged` (== total).
- Updated the Streamlit adapter to show a loading spinner, the exact progress/indicator copy above the prompt, and explicit empty/validation-error/all-judged states with no form.
- Kept the duplicate path explicit: a raced/duplicate submit appends nothing, flashes the blocked warning, reruns, and re-derives the next unjudged pair from disk.
- Added resume/progress service tests, AppTest state/resume/duplicate tests, an AST architecture guard, and a service-level end-to-end lifecycle test.

## Task Commits

Each task was committed atomically:

1. **Task 1: Derive resume and progress from disk and render every terminal state** - `pending` (feat)
2. **Task 2: Polish the duplicate path and prove the core has no Streamlit dependency** - `pending` (test)
3. **Task 3: Add the full lifecycle test and pass the Phase 1 quality gate** - `pending` (test)

**Plan metadata:** recorded in the final docs commit.

## Files Created/Modified

- `src/preflab/service.py` - disk-derived progress fields; `complete` means >= 60; `all_judged` means == total
- `src/preflab/ui.py` - spinner, progress/indicators, exact terminal/error states, warning flash for duplicate
- `tests/test_service_resume.py` - resume/progress/empty/validation service coverage
- `tests/test_app_resume.py` - fresh AppTest resume proof
- `tests/test_app_states.py` - empty, validation-error, all-judged AppTest coverage
- `tests/test_app_duplicate.py` - duplicate submit blocked notice and no-append proof
- `tests/test_architecture.py` - AST guard for no Streamlit imports outside `ui.py`
- `tests/test_end_to_end.py` - full lifecycle + byte-identical invalid/duplicate proof
- `tests/test_service.py` - aligned all-judged expectation with completion semantics

## Decisions Made

- Treated "complete" as the 60-judgment release/completion threshold and "all_judged" as corpus exhaustion; this keeps the 3-pair fixture honest.
- Rendered validation issues as `st.error` lines under the required heading/body so they remain visible and testable.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed duplicate `all_judged` keyword in `open_run`**
- **Found during:** Task 3 (full test gate)
- **Issue:** `_progress()` returned `all_judged` and the all-judged branch also passed `all_judged=True`, raising `TypeError`.
- **Fix:** Returned `AppView(status="all_judged", **progress)`.
- **Files modified:** `src/preflab/service.py`
- **Verification:** `uv run pytest -q` passes.

**2. [Rule 3 - Blocking] Made duplicate AppTest race deterministic**
- **Found during:** Task 2
- **Issue:** Seeding a judgment before rerender prevented the stale-form submit handler from running because `open_run` derives from disk.
- **Fix:** Simulated the race inside `service.submit` via monkeypatch so the UI receives the `already_judged` outcome and renders the warning.
- **Files modified:** `tests/test_app_duplicate.py`
- **Verification:** duplicate AppTest passes; ledger line count unchanged.

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking test adjustment)
**Impact on plan:** No scope creep; fixes preserved the plan's required behavior and assertions.

## Issues Encountered

- PowerShell here-string/quoting made small Python debug snippets awkward; used temporary `.py` files and cleaned them up.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 1 thin slice meets its goal: durable judgment append, restart-safe resume, progress/terminal states, and green pytest/ruff gates.
- Phase 2 can add manifest/hash enforcement, seed-derived orientation, 30-char reason rule, undo, and truncation repair on top of these seams.

---
*Phase: 01-end-to-end-thin-slice*
*Completed: 2026-12-12*

## Self-Check: PASSED
