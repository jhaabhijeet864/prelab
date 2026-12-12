---
phase: 01-end-to-end-thin-slice
plan: 02
subsystem: judgment-write-path
tags: [jsonl, durability, fsync, pydantic, streamlit, apptest, pytest, canonical-mapping]

# Dependency graph
requires:
  - 01-01 (schema.Pair/Judgment, RunPaths, dataset.load_pairs, errors, render shell)
provides:
  - sha256_file and append_line_fsync storage primitives with fsync durability
  - Guarded judgment ledger: strict read, duplicate guard, monotonic seq, locked append
  - presentation.display_order_for and the only slot->canonical resolve_choice map
  - service.open_run view model and service.submit orchestration with outcome codes
  - Streamlit comparison form with a single write path and pair-namespaced widget keys
affects:
  - 01-03 (progress display, remaining UI states wiring)
  - Phase 2 (seed-derived orientation, manifest, undo, reason rules)
  - Phase 3 (exports consume canonical choice + display_order)

tech-stack:
  added: []
  patterns:
    - append one UTF-8 LF line, flush + os.fsync before returning
    - module-level threading.RLock serializes ledger read-check-append
    - derive current pair and progress from disk each run; session state holds only flash
    - one slot->canonical mapping function proven by an ab/ba truth table

key-files:
  created:
    - src/preflab/storage.py
    - src/preflab/judgments.py
    - src/preflab/presentation.py
    - src/preflab/service.py
    - tests/test_storage.py
    - tests/test_judgments.py
    - tests/test_presentation.py
    - tests/test_service.py
  modified:
    - src/preflab/ui.py
    - tests/test_app.py

key-decisions:
  - "submit trims the reason and persists the trimmed value; schema still rejects whitespace"
  - "Invalid slot maps to the store_error outcome rather than raising to the adapter"
  - "The advancing/blocked notices are flashed via session_state then st.rerun advances from disk"
  - "Progress is computed in the service but not yet rendered (deferred per plan scope)"

patterns-established:
  - "storage knows bytes only; judgments knows ledger semantics; service maps failures to outcomes"
  - "Symlinked or out-of-directory ledger targets are refused with StoreError"
  - "Pair-namespaced widget keys (radio_choice:{id}, text_reason:{id}) drop stale drafts on advance"

requirements-completed: [DATA-03, DATA-04, UI-03, UI-06, JUDG-01, TEST-01]

# Metrics
duration: 8min
completed: 2026-12-12
---

# Phase 1 Plan 02: Durable Judgment Write Path and Comparison Form

**Four labeled judgments over a blind A/B view append exactly one fsynced schema-v1 JSONL record each, then advance to the next unjudged pair. Durable storage primitives, a locked duplicate-guarded ledger, one truth-table-proven slot→canonical map, and a single-form Streamlit adapter — all covered by data-layer and AppTest tests.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-12T10:49:27Z
- **Completed:** 2026-12-12T10:57:03Z
- **Tasks:** 3
- **Files modified:** 10 (8 created, 2 modified)

## Accomplishments

- Added `storage.sha256_file` (streamed raw-byte hash) and `storage.append_line_fsync` (one UTF-8 LF line, flush + `os.fsync`, never holding the handle), with a `StoreError` guard refusing symlinked or out-of-directory ledger targets and a monkeypatchable `_fsync` alias.
- Built `judgments.read_judgments` (strict: BOM/blank/malformed/duplicate-`judgment_id`/duplicate-`pair_id`/non-increasing-`seq` all hard-fail with `file:line: field: message`) and `judgments.create_and_append` (RLock-wrapped re-read, duplicate guard, `seq = max+1`, durable append).
- Added `presentation.display_order_for` (fixed A-first) and `presentation.resolve_choice`, the single click→canonical mapping, proven by an 8-case ab/ba truth table including `tie`/`both_bad` pass-through.
- Wired `service.open_run` (derives first unjudged pair + progress from disk) and `service.submit` (trim + validate reason, resolve choice, hash raw pairs bytes, append under lock, map duplicate/invalid/store failures to outcome codes).
- Replaced the read-only render with one `st.form` (radio a/b/tie/both_bad with inline definitions, reason textarea, submit) that persists nothing until submit and advances via `st.rerun` from disk.
- Extended AppTest to prove: valid submit writes exactly one line and advances to the next prompt with an empty form; a blank/whitespace reason shows `Enter a reason before submitting.`, writes nothing, and retains the typed text.

## Task Commits

Each task was committed atomically:

1. **Task 1: Build durable storage primitives and the guarded judgment ledger** - `4772c0b` (feat)
2. **Task 2: Add canonical slot resolution and the submit service orchestration** - `e1b8818` (feat)
3. **Task 3: Wire the single comparison form to the submit service and advance** - `67178b6` (feat)

**Plan metadata:** recorded with this SUMMARY in the final docs commit.

## Files Created/Modified

- `src/preflab/storage.py` - `sha256_file`, `append_line_fsync`, `_fsync` alias, symlink/directory guard
- `src/preflab/judgments.py` - `read_judgments`, `create_and_append`, `DuplicateJudgmentError`, `_LEDGER_LOCK`
- `src/preflab/presentation.py` - `display_order_for`, `resolve_choice`, `CHOICES`
- `src/preflab/service.py` - `AppView`, `SubmitOutcome`, `open_run`, `submit`, release/completion constants
- `src/preflab/ui.py` - single `st.form`, pair-namespaced keys, flash + rerun, fail-closed states
- `tests/test_storage.py` - append/fsync/unicode/hash/symlink coverage
- `tests/test_judgments.py` - seq, duplicate pair/id, malformed line, empty/missing, two-thread race
- `tests/test_presentation.py` - ab/ba truth table, pass-through, invalid slot/order
- `tests/test_service.py` - ready view, record shape (DATA-03 fields), raw pairs hash, invalid/duplicate, advance
- `tests/test_app.py` - valid submit + advance, blank-reason rejection, preserved input

## Decisions Made

- **Persist trimmed reason:** `submit` stores `reason.strip()`; the schema still independently rejects whitespace-only text. This avoids trailing whitespace reaching the dataset.
- **Invalid slot → store_error outcome:** an unrecognized radio value (not reachable through the UI) is mapped to `store_error` instead of raising, keeping the adapter on a single non-throwing code path.
- **Flash + rerun:** success and already-judged outcomes stash the exact copy in `session_state["flash"]` then `st.rerun()`; `main` pops and renders the flash once and re-derives the next pair from disk.
- **Progress deferred:** `AppView` computes judged/total/pct/remaining/release/complete but the UI does not yet render a progress line (explicitly deferred by the plan).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed duplicate `complete` keyword in all-judged view**
- **Found during:** Task 2 verification
- **Issue:** `open_run`'s all-judged branch passed `complete=True` explicitly while also spreading `**_progress(...)`, which already contained a `complete` key, raising `TypeError: got multiple values for keyword argument 'complete'`.
- **Fix:** Dropped the explicit `complete=True` and relied on the progress dict (which is `True` when all pairs are judged).
- **Files modified:** `src/preflab/service.py`
- **Committed in:** `e1b8818` (Task 2 commit)

**2. [Rule 3 - Blocking] Test fixture defined and later used correctly**
- **Found during:** Task 1 test run
- **Issue:** A `make_paths` helper was first called directly as a function from some tests; pytest rejected direct fixture calls.
- **Fix:** Promoted it to a `@pytest.fixture` and changed the four affected tests to receive it as a parameter.
- **Files modified:** `tests/test_judgments.py`
- **Committed in:** `4772c0b` (Task 1 commit)

**3. [Rule 3 - Blocking] Removed unused imports to satisfy ruff**
- **Found during:** Task 1/Task 2 ruff gates (`json`, `pathlib.Path`, `preflab.schema.Judgment`)
- **Fix:** Deleted the unused imports; ruff check and format-check pass.
- **Files modified:** `tests/test_judgments.py`, `tests/test_storage.py`, `src/preflab/service.py`
- **Committed in:** `4772c0b`, `e1b8818`

---

**Total deviations:** 3 auto-fixed (1 bug, 2 blocking)
**Impact on plan:** All were mechanical corrections during verification; no scope change. The functional behavior matches the plan exactly.

## Threat Model Coverage

- **T-02-01 (durable append):** one UTF-8 LF line, flush + `os.fsync` before return; symlink/out-of-dir targets refused; UI advances only after the call returns. Proven by `test_append_invokes_fsync`, `test_unicode_and_embedded_newline_round_trips`, `test_symlinked_ledger_is_refused_and_target_unchanged`.
- **T-02-02 (duplicate guard):** `_LEDGER_LOCK` wraps re-read, duplicate check, seq assignment, and append; duplicate `pair_id`/`judgment_id` rejected. Proven by `test_two_threads_same_pair_produce_exactly_one_record`, `test_duplicate_pair_is_rejected_without_changing_file`.
- **T-02-03 (choice mapping):** `presentation.resolve_choice` is the only map, covered by the 8-case truth table.
- **T-02-04 (no identity leak):** UI renders only prompt/response bodies; existing `test_first_pair_renders_blind_panels` still asserts model names never appear.
- **T-02-05 (serialization):** `judgment_to_json_line` (ensure_ascii=False, allow_nan=False, sort_keys, compact) reused; schema rejects unpaired surrogates.
- **T-02-06 (single write path):** one `service.submit` call per submit, no callbacks plus body.

## Known Stubs

None. The form, ledger, and advance path are fully wired to real disk state.

## Issues Encountered

- `st.rerun()` and form submission interplay under AppTest worked on the first attempt; `default_timeout=10` absorbed cold-import latency on Windows.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The complete judgment loop works: open → select → reason → durable append → advance, all derived from disk each rerun.
- `display_order` is recorded as `["a","b"]` and `choice` is the canonical resolution, ready for Phase 2 to change orientation without touching the form.
- Phase 2 can add the seed-derived orientation branch in `display_order_for`, the manifest/hash guard, undo, and the 30-character/blocklist reason rule behind these seams.

---
*Phase: 01-end-to-end-thin-slice*
*Completed: 2026-12-12*

## Self-Check: PASSED
