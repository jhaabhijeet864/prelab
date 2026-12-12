# Requirements: Preference Lab

**Defined:** 2026-12-12
**Core Value:** Every judgment must be captured, attributable, resumable, and exportable without data loss — the dataset is the product, not the UI.

## v1 Requirements

Requirements for initial release. Each maps to exactly one roadmap phase.

### Dataset & Schema

- [x] **DATA-01**: App validates every `pairs.jsonl` record against schema v1 — required fields, non-empty prompt/responses, unique `pair_id` — and reports failures as `file:line: field: message`
- [ ] **DATA-02**: App creates a write-once run manifest before the first judgment, pinning raw-byte SHA-256 of `pairs.jsonl`, the orientation seed, and schema/app versions; annotation is blocked when size or hash no longer matches
- [x] **DATA-03**: Each judgment is one schema-v1 JSONL record with `judgment_id`, `pair_id`, monotonic `seq`, canonical `choice`, `display_order`, comparative `reason`, `annotator_id`, `pairs_sha256`, UTC ISO-8601 `timestamp`, and `schema_version`
- [x] **DATA-04**: App rejects a second active judgment for the same (`pair_id`, `annotator_id`) under a process lock
- [ ] **DATA-05**: Loader repairs only a truncated final fragment; any complete but invalid line is a hard error reported with its line number

### Dataset Generation

- [ ] **GEN-01**: Repo ships a 65+ prompt bank covering reasoning, coding, explanation/teaching, summarization, instruction following, and everyday advice, each tagged with a category
- [ ] **GEN-02**: `scripts/generate_pairs.py` generates `pairs.jsonl` through Ollama `/api/generate` using two distinct model families (qwen + phi), non-streaming, recording source, models, digests, options, and category
- [ ] **GEN-03**: Generator rejects duplicate prompts/IDs and failed or degenerate generations, retries once, validates every record with the core loader, and reports failures without writing partial records

### Annotation UX

- [x] **UI-01**: User starts the app with `uv sync` then `uv run streamlit run app.py`
- [x] **UI-02**: User sees one prompt and two equal, scrollable response panels labeled neutrally as Response 1/2, with model identity hidden until submission
- [x] **UI-03**: User selects exactly one of `a`, `b`, `tie`, `both_bad` in a single form, with inline definitions for each label
- [ ] **UI-04**: User must enter a label-aware comparative reason of at least 30 characters after trim; generic/boilerplate reasons are rejected with inline guidance and the input is preserved
- [ ] **UI-05**: Response order is derived deterministically from the run seed and `pair_id` (not re-shuffled on rerun), recorded as `display_order`, and resolved to canonical `choice` by one function proven with an `ab`/`ba` × left/right truth table
- [x] **UI-06**: After a durable submission, the app advances to the next unjudged pair without a page reload
- [x] **UI-07**: On restart, the app resumes at the first unjudged pair and never re-presents a judged pair
- [ ] **UI-08**: User can undo the latest judgment (LIFO); the pair becomes unjudged, the file is rewritten atomically, and the pair re-appears with the same orientation
- [x] **UI-09**: User sees judged/total, percentage, and remaining count, with release eligibility (≥50/60) shown separately from completion (60/60)
- [ ] **UI-10**: User can open annotation guidelines with the criteria hierarchy and worked examples from inside the app
- [ ] **UI-11**: When all pairs are judged, the app shows a completion state with dataset summary, export command, and post-run label statistics and model reveal

### Persistence

- [x] **JUDG-01**: Judgment append flushes and fsyncs before the UI confirms success; `judgment_id` is unique and `seq` is monotonic
- [ ] **JUDG-02**: Undo uses a same-directory temp file, flush/fsync, close, and `os.replace` with bounded Windows retry; interruption leaves a complete old or complete new file
- [ ] **JUDG-03**: Judgment store is a pure-Python module with no Streamlit import, testable with temp-dir fixtures and injectable clock/UUID/seed

### Validation & Export

- [ ] **VAL-01**: User can run `uv run preflab validate`; errors exit non-zero with file/line detail
- [ ] **VAL-02**: Validator detects orphan `pair_id`s, duplicate judgments, invalid choices, reason failures, mixed or mismatched `pairs_sha256`, and manifest drift
- [ ] **VAL-03**: Validator reports label distribution, per-category completion, and excluded-label counts
- [ ] **VAL-04**: User can run `preflab finalize` to verify ≥50 judgments, zero validation errors, and produce a release-ready bundle with recorded hashes
- [ ] **EXPO-01**: User can export canonical judgments JSONL
- [ ] **EXPO-02**: User can export judgments CSV as UTF-8 with correct quoting and LF newlines
- [ ] **EXPO-03**: User can export a self-contained training JSONL (`prompt`, `chosen`, `rejected`, metadata) containing strictly `a`/`b` judgments, with exclusion counts and no invented pairs
- [ ] **EXPO-04**: Every export writes a metadata manifest with dataset hash, record counts, excluded labels, and timestamp, written last

### Docs & Quality

- [ ] **DOC-01**: README covers setup, one-command run, annotation workflow, data layout, and known limitations
- [ ] **DOC-02**: Annotation guidelines define the criteria hierarchy, tie/`both_bad` policy, reason standard, and position-bias handling, with positive and negative examples
- [ ] **DOC-03**: Data contract documents both schemas, invariants, canonical `a`/`b` semantics, validation rules, and versioning policy
- [x] **TEST-01**: pytest covers loader validation, append durability, duplicate prevention, and resume
- [ ] **TEST-02**: pytest covers orientation mapping, undo atomicity, manifest guard, tail repair, and crash-injection cases
- [ ] **TEST-03**: pytest covers validation CLI and export golden bytes, counts, and exclusion reconciliation
- [ ] **TEST-04**: Headless `AppTest` covers submit → persist → advance, invalid reason, resume, and undo; an AST test proves the core never imports Streamlit; `uv run pytest` passes
- [x] **TEST-05**: `uv run ruff check` and `uv run ruff format --check` pass with `target-version = "py312"`

### Collection & Release

- [ ] **DSET-01**: `pairs.jsonl` contains 60 valid, unique pairs with model provenance metadata
- [ ] **DSET-02**: `judgments.jsonl` contains at least 50 completed judgments from one annotator
- [ ] **DSET-03**: Final dataset validates with zero errors; exports reconcile with source counts and exclusion counts
- [ ] **REL-01**: v1 release bundle is committed under `data/releases/v1/` with pairs, judgments, exports, run manifest, dataset card, and a limitations note covering single-annotator and small-n caveats

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Reward Modeling

- **RM-01**: Train a DistilBERT pairwise reward model on the exported `a`/`b` preferences
- **RM-02**: Evaluate on held-out comparisons and report metrics with explicit small-n caveats

### Annotation Science

- **ANNO-01**: A second independent annotator labels 20 overlapping pairs
- **ANNO-02**: Compute Cohen's kappa and analyze disagreement cases
- **ANNO-03**: Repeat a subset of pairs in flipped order to measure position bias

### Platform

- **AUDIT-01**: Event-sourced append-only retraction history
- **MULTI-01**: Multi-annotator identities, permissions, and assignment
- **ANAL-01**: Agreement and per-category bias dashboard

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| In-app LLM generation | Generation is a separate script over stable JSONL; keeps annotation independent |
| Reward-model training/eval | V1 must produce the dataset first; deferred to v2 |
| Multi-user auth/permissions | Single local annotator only; agreement needs a v2 design |
| Cloud database or backend | Local JSONL is the storage contract |
| Marketplace/distributed queue | Weekend-scale single-machine tool |
| Event-sourced history | Safe-rewrite undo is sufficient for one annotator |
| Complex analytics/dashboards | Progress and label distribution are enough for v1 |
| Live win-rate distribution during judging | Anchoring risk; stats appear only after submission |
| Multiple judgments per pair | One active judgment; revise via undo, not parallel labels |
| Mobile app, theming, plugins | Not needed to validate the data pipeline |
| In-app dataset merging | Out of scope for a single curated corpus |

## Traceability

Which phases cover which requirements. Populated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 2 | Pending |
| DATA-03 | Phase 1 | Complete |
| DATA-04 | Phase 1 | Complete |
| DATA-05 | Phase 2 | Pending |
| GEN-01 | Phase 3 | Pending |
| GEN-02 | Phase 3 | Pending |
| GEN-03 | Phase 3 | Pending |
| UI-01 | Phase 1 | Complete |
| UI-02 | Phase 1 | Complete |
| UI-03 | Phase 1 | Complete |
| UI-04 | Phase 2 | Pending |
| UI-05 | Phase 2 | Pending |
| UI-06 | Phase 1 | Complete |
| UI-07 | Phase 1 | Pending |
| UI-08 | Phase 2 | Pending |
| UI-09 | Phase 1 | Pending |
| UI-10 | Phase 4 | Pending |
| UI-11 | Phase 4 | Pending |
| JUDG-01 | Phase 1 | Complete |
| JUDG-02 | Phase 2 | Pending |
| JUDG-03 | Phase 2 | Pending |
| VAL-01 | Phase 3 | Pending |
| VAL-02 | Phase 3 | Pending |
| VAL-03 | Phase 3 | Pending |
| VAL-04 | Phase 3 | Pending |
| EXPO-01 | Phase 3 | Pending |
| EXPO-02 | Phase 3 | Pending |
| EXPO-03 | Phase 3 | Pending |
| EXPO-04 | Phase 3 | Pending |
| DOC-01 | Phase 4 | Pending |
| DOC-02 | Phase 2 | Pending |
| DOC-03 | Phase 4 | Pending |
| TEST-01 | Phase 1 | Complete |
| TEST-02 | Phase 2 | Pending |
| TEST-03 | Phase 3 | Pending |
| TEST-04 | Phase 4 | Pending |
| TEST-05 | Phase 1 | Complete |
| DSET-01 | Phase 5 | Pending |
| DSET-02 | Phase 5 | Pending |
| DSET-03 | Phase 5 | Pending |
| REL-01 | Phase 5 | Pending |

**Coverage:**
- v1 requirements: 42 total
- Mapped to phases: 42
- Unmapped: 0 ✓

## Definition of Done

- [ ] One command starts the app locally
- [ ] `pairs.jsonl` loads and validates
- [ ] Prompt and two blind responses render correctly
- [ ] `a`/`b`/`tie`/`both_bad` judgments work
- [ ] Reasons are mandatory and meaningful
- [ ] Presentation is randomized and recorded
- [ ] Judgments persist durably in JSONL
- [ ] Resume never duplicates completed pairs
- [ ] Undo restores the previous pair atomically
- [ ] Progress and completion are accurate
- [ ] JSONL, CSV, and training exports validate
- [ ] Dataset integrity checks pass
- [ ] README, guidelines, and data contract are complete
- [ ] At least 50 judgments collected and released

---
*Requirements defined: 2026-12-12*
*Last updated: 2026-12-12 after initial definition*
