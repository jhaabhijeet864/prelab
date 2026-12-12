# Roadmap: Preference Lab

## Overview

Preference Lab is built as five vertical phases that each deliver a working, verifiable capability. The journey starts with an end-to-end thin slice â€” a fixture run that validates pairs, presents one blind comparison, and durably appends a judgment â€” proving the data contract before anything is hardened. Phase 2 freezes the highest-risk seam: the manifest hash guard, seed-derived orientation, reason validation, resume, and atomic undo, so no real annotation happens under a moving protocol. Phase 3 builds the dataset factory: the Ollama pair generator, the validation CLI, and canonical/training exports with reconciliation tests. Phase 4 makes the app self-explanatory with in-app guidelines, a completion state, and the data contract docs. Phase 5 is the one clean annotation run and the release of a validated v1 dataset with honest single-annotator, small-n provenance.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: End-to-End Thin Slice** - Runnable app validating a fixture corpus, one blind comparison, durable judgment append
- [ ] **Phase 2: Trustworthy Judgment Lifecycle** - Frozen commit/undo protocol: orientation, reasons, resume, undo, dataset integrity
- [ ] **Phase 3: Dataset Factory & Exports** - Real 60-pair corpus generated and validated; reconciled JSONL/CSV/training exports
- [ ] **Phase 4: Product Polish & Docs** - Self-explanatory annotation run: guidelines, completion state, README and data contract
- [ ] **Phase 5: Annotation Run & Release** - At least 50 judgments collected; validated v1 dataset released with provenance

## Phase Details

### Phase 1: End-to-End Thin Slice

**Goal**: A runnable local app that validates a fixture corpus, presents one blind comparison, and durably persists a judgment.
**Mode:** mvp
**UI hint**: yes
**Depends on**: Nothing (first phase)
**Requirements**: DATA-01, DATA-03, DATA-04, UI-01, UI-02, UI-03, UI-06, UI-07, UI-09, JUDG-01, TEST-01, TEST-05
**Success Criteria** (what must be TRUE):

  1. `uv sync` and `uv run streamlit run app.py` start the app from a clean checkout; `uv run pytest` and `uv run ruff check` pass.
  2. Judging a fixture pair appends exactly one schema-v1 record with `seq` and `pairs_sha256` and advances to the next unjudged pair.
  3. Restarting resumes at the first unjudged pair with correct progress and cannot duplicate the prior judgment.

**Plans**: 3 plans

Plans:
**Wave 1**

- [x] 01-01: Scaffold uv project (Python 3.12, Streamlit, Pydantic, ruff, pytest) and finalize the data contract and schema field names

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01-02: Core vertical slice â€” loader, deterministic presentation, append-only judgment store, and service orchestration, all Streamlit-free

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 01-03: Streamlit app with blind comparison form and progress, plus core tests and AppTest happy path

### Phase 2: Trustworthy Judgment Lifecycle

**Goal**: Freeze the commit/undo protocol so orientation, reasons, resume, undo, and dataset integrity are correct before any real annotation.
**Mode:** mvp
**UI hint**: yes
**Depends on**: Phase 1
**Requirements**: DATA-02, DATA-05, UI-04, UI-05, UI-08, JUDG-02, JUDG-03, DOC-02, TEST-02
**Success Criteria** (what must be TRUE):

  1. Reversed-orientation truth-table tests prove `display_order` and canonical `choice` cannot invert, and rerenders keep the same orientation.
  2. The manifest hash guard blocks annotation after any `pairs.jsonl` edit; a truncated tail repairs without losing complete rows.
  3. Invalid reasons are rejected with input preserved; undo atomically restores the pair; crash-injection tests pass.

**Plans**: 3 plans

Plans:

- [ ] 02-01: Run manifest with write-once creation, raw-byte SHA-256 pinning, and startup/export hash guard
- [ ] 02-02: Hardened judgment lifecycle â€” reason validator, duplicate guard, resume, atomic undo, truncated-tail repair, blocked-state UI
- [ ] 02-03: Orientation truth-table, crash-injection, and AppTest lifecycle suites; annotation guidelines doc

### Phase 3: Dataset Factory & Exports

**Goal**: Generate the real 60-pair corpus and produce validated, V2-ready exports.
**Mode:** mvp
**UI hint**: no
**Depends on**: Phase 2
**Requirements**: GEN-01, GEN-02, GEN-03, VAL-01, VAL-02, VAL-03, VAL-04, EXPO-01, EXPO-02, EXPO-03, EXPO-04, TEST-03
**Success Criteria** (what must be TRUE):

  1. The generator produces 60 valid unique pairs with provenance; validation exits 0.
  2. The validator catches seeded orphans, duplicates, bad labels, and hash mismatches, and reports label distribution.
  3. JSONL, CSV, and training exports reconcile exactly; the training export contains only `a`/`b` with exclusion counts.
  4. `preflab finalize` produces a release-ready hashed bundle or fails closed.

**Plans**: 3 plans

Plans:

- [ ] 03-01: Ollama pair generator with prompt bank, provenance recording, and loader-gated publishing
- [ ] 03-02: Validation CLI detecting orphans, duplicates, bad labels, hash mismatches, and reporting distributions
- [ ] 03-03: Canonical JSONL/CSV and joined training exports with metadata manifests, finalize gate, and golden-byte tests

### Phase 4: Product Polish & Docs

**Goal**: Make the app self-explanatory and safe for the real annotation run.
**Mode:** mvp
**UI hint**: yes
**Depends on**: Phase 3
**Requirements**: UI-10, UI-11, DOC-01, DOC-03, TEST-04
**Success Criteria** (what must be TRUE):

  1. Guidelines and a completion state with summary, post-run statistics, and model reveal work in-app; empty and error states are handled.
  2. The README fresh-clone path and the data contract match implemented behavior.
  3. The AppTest lifecycle suite and the full pytest suite pass.

**Plans**: 2 plans

Plans:

- [ ] 04-01: In-app guidelines, completion state with post-run stats and model reveal, and empty/error states
- [ ] 04-02: README, data contract docs, and the full AppTest lifecycle suite

### Phase 5: Annotation Run & Release

**Goal**: Collect at least 50 judgments and release a validated v1 dataset with honest provenance.
**Mode:** mvp
**UI hint**: no
**Depends on**: Phase 4
**Requirements**: DSET-01, DSET-02, DSET-03, REL-01
**Success Criteria** (what must be TRUE):

  1. At least 50 of 60 pairs are judged by one annotator.
  2. Validation reports zero errors; exports reconcile with exclusion counts.
  3. `data/releases/v1/` is committed with pairs, judgments, exports, run manifest, dataset card, and limitations note.

**Plans**: 1 plan

Plans:

- [ ] 05-01: Run the annotation session to â‰¥50 judgments, finalize, validate, and commit the v1 release bundle

## Progress

**Execution Order:**
Phases execute in numeric order: 1 â†’ 2 â†’ 3 â†’ 4 â†’ 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. End-to-End Thin Slice | 3/3 | Complete | 2026-12-12 |
| 2. Trustworthy Judgment Lifecycle | 0/3 | Not started | - |
| 3. Dataset Factory & Exports | 0/3 | Not started | - |
| 4. Product Polish & Docs | 0/2 | Not started | - |
| 5. Annotation Run & Release | 0/1 | Not started | - |


