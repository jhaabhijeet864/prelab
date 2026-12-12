# Project Research Summary

**Project:** Preference Lab
**Domain:** Local-first pairwise human-preference annotation (RLHF data collection) — Streamlit + JSONL on Windows
**Researched:** 2026-12-12
**Confidence:** HIGH (stack versions verified against PyPI; platform behavior verified against official docs; Windows replace behavior empirically tested)

## Executive Summary

Preference Lab is a single-annotator, local-first tool for collecting blind pairwise preference judgments and releasing a defensible dataset. Research across the stack, feature, architecture, and pitfall tracks converges on one shape: a thin Streamlit adapter over a pure-Python domain core that owns every schema, rule, and file mutation; append-only JSONL as the only ledger; a manifest that pins the input corpus by raw-byte SHA-256; and all navigation state derived from disk on every rerun. Off-the-shelf annotation platforms (Argilla, Label Studio, Prodigy) can collect a pairwise preference, but none natively provides blind, balanced-randomized four-way comparison with recorded display order, mandatory rationale validation, and a manifest-pinned local run. Building the small tool is less work than fighting a platform, and the dataset contract is the actual product.

The recommended implementation is uv-managed Python 3.12.16 with Streamlit 1.68.0, Pydantic 2.14.4, and the standard library for persistence, CLI, and export. Testing is pytest 9.2.0 plus Streamlit AppTest; lint/format is ruff 0.17.7. The one immediate environment action is upgrading uv from the installed 0.5.26 to at least 0.13.14 before creating the lockfile.

The dominant risks are not UI risks; they are data-integrity risks that pass every schema and count check while being wrong: display-order inversion, non-durable or Windows-unsafe rewrites, session-state drift producing duplicate/misattributed judgments, manifest drift, and tie/`both_bad` leakage into the training export. Each is mitigated by a single mapping function, fail-closed durable writes, file-derived state, a raw-byte hash guard, and physically separate export files. The highest-risk boundary is the adapter-to-judgment-store commit/undo seam; the protocol there must be frozen and crash-tested in Phase 2 before a single real judgment is collected. The approved five-phase vertical roadmap is retained verbatim; the data-contract design work that feature research wanted as its own phase is folded into Phase 1 rather than reordering the roadmap.

## Key Findings

### Recommended Stack

Use one installable pure-Python package (`preflab`) with two thin adapters: `app.py` (Streamlit) and `preflab.cli` (argparse). Pydantic 2 strict models define every persisted record; stdlib `json`, `csv`, `hashlib`, `uuid`, and `datetime` handle persistence, export, and provenance. No database, API server, auth, pandas usage, frontend framework, or Typer.

**Core technologies (versions verified 2026-12-12):**

| Technology | Version | Purpose | Why |
|---|---|---|---|
| Python | **3.12.16** (`>=3.12,<3.13`, pin `3.12`) | Runtime | Project constraint; Streamlit-compatible; cp312 Windows wheels verified for native deps. System Python 3.15 is too new. |
| uv | **0.13.14** (upgrade from 0.5.26 first) | Interpreter, env, lock, build backend | One tool pins Python and the lockfile; `uv_build` backend; installed uv predates it and only sees 3.12.8. |
| Streamlit | **1.68.0** | Annotator UI + AppTest | Lowest-friction local UI; bundled headless testing; no separate frontend/server. |
| Pydantic | **2.14.4** | Data contract | Field-path errors, nested models, strictness, UUID/Literal support; makes `file:line: field: message` reporting trivial. |
| stdlib | 3.12 | Storage, CLI, export | Sufficient at 60–1,000 records; tiny dependency surface. |

**Supporting:** pytest 9.2.0, pytest-cov 7.1.0 (coverage 7.18.0), ruff 0.17.7, AppTest bundled with Streamlit. All HIGH confidence.

**Non-negotiable stack constraints:**
- Upgrade uv before `uv lock`; set `requires-python = ">=3.12,<3.13"` and `required-version = ">=0.13.14"`. Commit `uv.lock`; use `--locked` thereafter.
- Every file open passes `encoding="utf-8"`; JSONL writes LF (`newline="\n"`), JSONL reads `newline=""`; `.gitattributes` forces LF for `*.jsonl` **before** the dataset is committed, or the manifest hash breaks on Windows checkout.
- pandas is transitive-only; export with `csv`/`json`. Never `st.cache_data` on judgments. Never `os.rename`; use `os.replace` with same-directory temp files and bounded Windows retry.
- AppTest: absolute app path, `default_timeout=10` (default is 3s), explicit `.run()` after every interaction, `PREFLAB_RUN_DIR`/`PREFLAB_DATA_DIR` env isolation, form submit via `form_submit_button`.
- Local-only: disable Streamlit telemetry, bind localhost, no `unsafe_allow_html` on model text.

### Expected Features

**Must have (v1 table stakes):**
- One-pair-at-a-time comparison view with equal panels, full scrollable responses, neutral slot labels, blind model identity.
- Four labels (`a`/`b`/`tie`/`both_bad`) with inline definitions and label-aware reason prompts.
- Mandatory comparative reason: ≥30 chars after trim, generic/boilerplate blocklist, shared validator in the data layer.
- Randomized presentation with recorded `display_order` and seeded pair order; balanced side assignment.
- Crash-safe JSONL persistence; resume from first unjudged pair; LIFO undo surviving restart; progress with release eligibility (≥50/60) distinct from completion (60/60).
- Run manifest pinning pairs SHA-256, created before the first judgment; startup guard blocks annotation on mismatch.
- Canonical JSONL + CSV export (all labels) and a separate joined training JSONL (strict `a`/`b` only, exclusion counts).
- Validation CLI + finalize/release gate with exit codes; dataset card + annotation guide; pytest data-layer suite + AppTest smoke test.

**Should have (cheap v1 / v1.x):** in-app guidelines with worked examples; completion screen with summary/downloads; keyboard shortcuts (only after a focus-behavior smoke test inside the reason box); post-run stats and model reveal after completion; draft autosave; skip/flag (v1.x, not v1); duration; export preview.

**Defer (v2+):** second annotator + inter-annotator agreement; preference strength; multi-dimensional rubric; flipped-order repeats; reward-model training/eval; cloud sync; Croissant/HF publishing; release history UI.

**Anti-features (deliberately excluded):** multi-user/auth/assignment/agreement; dashboards and live win rates during annotation; active learning/model suggestions; in-app LLM generation; in-app training; cloud DB/telemetry; marketplace/queue; event-sourced history; search/filter/bulk labeling; diff highlighting; LLM-as-judge; gold tasks; mobile/theming/plugins; arbitrary past-judgment editing or multiple judgments per pair; in-app dataset merging.

### Architecture Approach

Functional core / imperative shell. `preflab` owns all rules, schemas, and file mutations and **never imports Streamlit** (enforce with an AST test). `app.py` and `cli.py` translate intent into one service call and render the result. A run bundle on disk contains an immutable copy of `pairs.jsonl`, a write-once `run.json` manifest, an append-only `judgments.jsonl`, and regenerable exports.

**Major components:**
1. `schema.py` — Pydantic records, field order, canonical serialization, `SCHEMA_VERSION`; no I/O.
2. `storage.py` — raw-byte SHA-256, line append + fsync, atomic rewrite (same-dir temp, close, `os.replace`, bounded retry); no domain knowledge.
3. `paths.py` / settings — `RunPaths`, env-driven resolution (`PREFLAB_RUN_DIR`); no import-time globals.
4. `dataset.py` — strict JSONL parse, schema/duplicate validation, `file:line` diagnostics; never writes pairs.
5. `presentation.py` — seeded pair permutation, display-order derivation, slot→canonical resolution; the only mapping code.
6. `judgments.py` — ledger validation, duplicate guard, append, undo rewrite, truncated-tail repair.
7. `manifest.py` — run creation (data files first, manifest last as commit marker), hash pinning/verification.
8. `service.py` — open/submit/undo/export orchestration returning result/view-model objects; no Streamlit.
9. `export.py` — canonical JSONL/CSV, joined training JSONL, export metadata written last.
10. `cli.py` + `app.py` + `scripts/generate_pairs.py` — thin adapters; generation is outside the app.

**Key patterns:** manifest-as-commit-marker; deterministic presentation as a pure function of `(seed, pair_id)`; derived state with no index pointer; write-new-then-replace for every rewrite; per-pair widget keys; dependency rule pointing downward only.

**Highest-risk seam:** the **commit/undo boundary between the Streamlit adapter and the judgment store** — it combines irreversible data loss, Streamlit rerun/multi-session behavior, and Windows open-handle semantics. Isolate it with a dumb adapter, one write path, idempotent duplicate guard, all-or-nothing rewrites, and crash-injection tests in plain Python before any real judgment. Secondary seam: generator → loader, isolated by validating with `dataset.py` before publishing and copying bytes once into the run.

### Critical Pitfalls

1. **Display order re-randomized per rerun, or the clicked slot stored as the label** — derive orientation deterministically from `(manifest seed, pair_id)`, record `display_order`, resolve to canonical choice in one function, and prove the four-case truth table with sentinel-text golden tests. *Phase 1 (schema/render), Phase 2 (lifecycle).*
2. **Non-durable or Windows-unsafe writes, with the UI advancing anyway** — same-directory temp, flush + fsync, close, `os.replace`, bounded retry on `PermissionError`; never advance or acknowledge before durability; truncated-tail repair only for the final fragment, hard-fail any complete invalid line. *Phase 1 (write path), Phase 2 (lock/recovery).*
3. **Streamlit rerun/session-state duplication, staleness, or misattribution** — derive current pair, judged set, and progress from the file every rerun; namespace widget keys by pair; no `clear_on_submit`; single write path; idempotent submission; AppTest coverage for valid/invalid/rerun/resume. *Phase 1 (flow), Phase 2 (idempotency).*
4. **Undo/resume edge cases deleting or duplicating the wrong row** — undo the max-`seq` row under the same lock as append, re-read inside the lock, treat empty file as valid zero-state, disable double-undo, test 0/1/2 rows, after restart, and undo-then-rejudge. *Phase 2.*
5. **Manifest drift: wrong bytes hashed, checked too rarely, or judgments not pinned to their pairs** — hash raw bytes, write `run.json` atomically before the first judgment, verify size then hash on every open and export, store `pairs_sha256` per judgment, hard-fail with expected/actual hash. *Phase 2 create/enforce; Phase 3 export; Phase 5 freeze.*

**Remaining pitfalls and owner phases:** reason quality and tie/`both_bad` semantics → Phase 2; tie/`both_bad` leakage or chosen/rejected inversion in training export → Phase 3; generation provenance/degenerate pairs → Phase 3 (provenance fields designed Phase 1); encoding/timestamps/IDs → Phase 1 I/O and Phase 3 exports; overclaiming/limitations → Phase 4 docs and Phase 5 release.

## Resolved Design Tensions

### 1. Display order: derive from `(seed, pair_id)` — do not preassign in `pairs.jsonl`

**Recommendation:** Keep `pairs.jsonl` immutable and free of presentation fields. Derive display orientation as a pure function of the manifest seed and `pair_id` (domain-separated SHA-256), then persist the result in `judgment.display_order`. The judgment is authoritative for what the annotator actually saw.

**Why least drift:** Both approaches eliminate per-rerun shuffling, but deterministic derivation has one fewer source of truth and one fewer versioning dependency. Preassigning `display_order` in `pairs.jsonl` makes the immutable corpus seed-specific: a new run with a new seed would require a new pairs file, or the manifest seed becomes decorative for orientation. Derivation also satisfies "undo then re-show must use the same orientation" automatically — the function returns the same value — without storing a lookup. Position-bias analysis reads `display_order` from judgments, which is the only place it can be trustworthy anyway.

**Guardrails:** freeze the derivation algorithm for a run (record app/schema version; changing it is a new run); add golden tests proving two renders of the same pair are identical; record `display_order` on every judgment; never expose canonical A/B identity in the UI.

### 2. Canonical label naming: `choice: "a"|"b"` means canonical `response_a`/`response_b`, never a display slot

**Recommendation:** Persist `choice` as `"a" | "b" | "tie" | "both_bad"` per the approved contract. Define once, in schema docs and `DATA-CONTRACT.md`, that `a` = the pair's `response_a` field and `b` = `response_b` — canonical identity, never left/right and never "slot 1/slot 2." Store `display_order` as the canonical labels in display order (`["a","b"]` means `response_a` rendered in slot 1). The UI renders neutral `Response 1`/`Response 2` and maps them through the single resolution function at submit time.

**Why this avoids the PITFALLS/ARCHITECTURE naming clash:** `response_1`/`response_2` and `response_a`/`response_b` as *persisted choice values* would create a third namespace and invite the exact inversion the architecture warns about. Keeping one persisted vocabulary (`a`/`b`) plus named pair fields (`response_a`/`response_b`) and one UI-only vocabulary (`Response 1`/`Response 2`) is unambiguous. Because the stored choice is canonical, the export never consults `display_order` — elimination of mapping at export time is the strongest anti-inversion guarantee available. Enforce with a four-case truth-table test (`ab`/`ba` × left/right) using distinct sentinel texts, and never serialize "left"/"right" or "A"/"B" display slots.

### 3. Phase ordering: keep the approved five vertical phases; fold data-contract design into Phase 1

**Recommendation:** Adopt the approved roadmap unchanged: (1) end-to-end thin slice, (2) trustworthy lifecycle, (3) dataset factory + exports, (4) polish + docs, (5) annotation run + release. FEATURES.md and STACK.md both suggested a data-contract-first sequence with no UI; that ordering is **rejected as a phase structure** because the approved vertical slice already forces the contract to be designed and exercised end-to-end in Phase 1. The design work is not dropped, it is a Phase 1 deliverable: field names for pairs (prompt, `response_a`/`response_b`, `model_a`/`model_b`, generation metadata), judgment provenance, timestamp format, reason-validator API, display-order derivation, and `RunPaths` indirection.

**Risk control:** Phase 1 may use throwaway fixture runs; Phase 2 freezes the judgment schema and file protocol (manifest, duplicate guard, undo, tail repair) and bumps `schema_version` if provenance fields such as `seq` and `pairs_sha256` are added. No real judgment is collected until Phase 2's crash-injection tests pass, so contract churn has zero data cost. Exports and the final dataset card remain in Phases 3–5 as approved.

### 4. Write path: append + fsync for submit, atomic rewrite for undo

**Recommendation:** PITFALLS' suggestion of whole-file atomic rewrite for both append and undo is safe but unnecessary at this scale. Use single-line append + flush + fsync + fail-closed UI for submit, atomic temp/replace with bounded Windows retry for undo, and truncated-final-fragment repair on load. This achieves the same "target is always a complete old or complete new state" guarantee with less write amplification, and it matches the approved "safe-rewrite undo" contract. Either way, the UI must not advance until the write returns successfully.

### 5. Concurrency and encoding defaults

Process-level `threading.RLock` around append/undo/repair, duplicate-`pair_id` rejection inside the lock, and a documented "one tab at a time" rule — no lockfile in v1. Canonical CSV is UTF-8 without BOM; add a separate `*_excel.csv` with BOM only if Excel viewing is actually needed. Show no live label distribution on the judgment screen (anchoring risk); put it on a separate stats/completion view.

## Implications for Roadmap

The approved five-phase structure is adopted. The mappings below show what each phase must deliver and which research risks it closes.

### Phase 1: End-to-end thin slice
**Rationale:** Proves the full vertical path — validated pairs → deterministic presentation → form → durable append → next pair — before durability hardening. Carries all contract design so later phases do not make format decisions.
**Delivers:** uv scaffold (after upgrade) with `pyproject.toml`, `.python-version`, `uv.lock`, `.gitattributes`, ruff/pytest config; `schema`, `storage` (read/append+fsync), `dataset`, `presentation`, `judgments` (append only), `service`, minimal `app.py`; `RunPaths`/env isolation from day one; finalized field names and a/b semantics; 2–3 pair fixture run; core tests + AppTest happy path.
**Uses:** Python 3.12.16, uv 0.13.14, Streamlit 1.68.0, Pydantic 2.14.4, stdlib; pytest/AppTest.
**Addresses:** comparison view, four labels, blind rendering, reason field, deterministic display order, JSONL append, basic progress.
**Avoids:** display inversion (#1), unsafe write path (#2), basic rerun duplication (#3), encoding mistakes (#9). No manifest, hash guard, or undo yet — deliberately deferred.

### Phase 2: Trustworthy judgment lifecycle
**Rationale:** The highest-risk phase. Freeze the commit/undo protocol with tests before any real human effort is at stake; every later phase depends on a stable ledger.
**Delivers:** `manifest.py` with run bundle creation, write-once `run.json`, raw-byte SHA-256, startup hash guard; judgment validation, duplicate guard, per-judgment provenance (`seq`, `pairs_sha256`), tail repair; atomic undo with bounded Windows retry; resume from first unjudged pair; shared label-aware reason validator; process lock; blocked-state UI; per-pair widget keys; crash-injection and AppTest lifecycle tests.
**Uses:** `storage` primitives, `manifest`, `judgments`, `service`; no new libraries.
**Addresses:** manifest + startup guard, reason quality, resume, undo, progress/release eligibility.
**Avoids:** lifecycle display inversion (#1), lock/recovery writes (#2), idempotency/rerun issues (#3), undo/resume edges (#4), manifest creation/enforcement (#5), reason/tie semantics (#6). Exit gate: kill/restart resumes exactly, undo restores the pair, double-submit yields one line, one-byte pairs edit blocks startup.

### Phase 3: Dataset factory + exports
**Rationale:** Exports depend on a stable ledger and pinned manifest; generation depends on provenance fields designed in Phase 1. Producing the real 60 pairs only makes sense once the validator is trustworthy.
**Delivers:** `scripts/generate_pairs.py` (Ollama, non-streaming, digest and options recorded, no silent fallback, validate before publish); loader hardening; canonical JSONL/CSV export (all labels); joined training JSONL (strict a/b only, exclusion counts, no invented chosen/rejected); export metadata written last; `cli validate`/`export` with exit codes; golden byte tests.
**Uses:** stdlib `urllib.request` in the script only; `csv`/`json`/`hashlib`; `dataset.py` validator as the single gate.
**Addresses:** 60-pair dataset, canonical + training exports, validation CLI.
**Avoids:** tie/`both_bad` leakage and chosen/rejected inversion (#7), degenerate/provenance-free pairs (#8), export encoding/timestamp/ID errors (#9). Verifies manifest hash on export and rejects orphans/mixed hashes.

### Phase 4: Polish + docs
**Rationale:** UX and documentation should not delay the contract; by now the schema is frozen and docs can describe what actually exists.
**Delivers:** progress/completion/empty/error states, reason-quality UX, guidelines expander, optional shortcuts only after a focus smoke test; `docs/DATA-CONTRACT.md`, `docs/RUNBOOK.md`, dataset card draft, README limitations; no new core modules (any new rule lands in core first).
**Uses:** existing service/UI boundaries.
**Addresses:** in-app guidelines, completion screen, post-run stats (post-completion only), documentation deliverable.
**Avoids:** overclaiming in draft docs (#10), anchoring via live distributions, form-clearing UX.

### Phase 5: Annotation run + release
**Rationale:** Exactly one clean chance to collect the dataset; the contract must not change during or after collection.
**Delivers:** ≥50 real judgments; stop-app → final export → validate → record all hashes → tag v1; release notes/dataset card stating single annotator, n, exclusions, position-bias handling, confounds, and "what this cannot tell you."
**Addresses:** the release gate and the actual dataset.
**Avoids:** manifest/export drift at release (#5), unqualified accuracy/win-rate claims (#10). Operational only — no schema or protocol changes.

### Phase Ordering Rationale

- Thin slice first proves the vertical path cheaply; contract design is embedded in it rather than spun into a separate phase.
- Phase 2 must precede real annotation because persistence errors occur after irreplaceable human effort; freezing the protocol earlier would slow the slice, later would risk collecting under a moving contract.
- Exports follow a stable ledger and manifest; generation follows finalized provenance fields.
- Polish and docs follow the frozen contract, and release is strictly last.
- Every pitfall maps to exactly one phase owner, with Phase 2 owning the largest cluster.

### Research Flags

**Needs deeper research during planning:**
- **Phase 3:** the only external integration (Ollama generation). API shape and provenance requirements are documented, but digest pinning, non-streaming completion checks, and generation determinism are MEDIUM confidence and untested in this repo. Use `/gsd-plan-phase --research-phase 3` if the generation script has not been prototyped.

**Standard patterns (skip research-phase):**
- **Phase 1:** stack and AppTest patterns are verified and fully specified here; this is execution.
- **Phase 2:** platform behavior is HIGH confidence and the protocol is specified; this is high-risk execution, not unknown research.
- **Phase 4:** documentation and UI polish with established patterns.
- **Phase 5:** operational checklist.

**Verify early instead of researching:** AppTest form-submit behavior and the 10s timeout (Phase 1 smoke test); `os.replace` retry under simulated `PermissionError` (Phase 1/2 tests); keyboard-shortcut focus inside the reason box (Phase 4, defer shortcuts if it interferes).

## Open Questions and Blockers

**True blockers (resolve before/at Phase 1 setup):**
1. **uv upgrade:** installed 0.5.26 only sees Python 3.12.8 and predates `uv_build`. Upgrade to ≥0.13.14 before scaffolding or generating `uv.lock`.
2. **`.gitattributes`:** LF enforcement for `*.jsonl` must be committed before the dataset file is first added, or the pinned SHA-256 is not reproducible on Windows.

**Decisions to make in Phase 1 (not external blockers):**
- Exact pair fields (generation metadata, model digests) and judgment provenance fields (`seq`, `pairs_sha256`) — design now, freeze in Phase 2 with a `schema_version` bump if needed.
- Python patch pin: minor `3.12` (recommended) vs exact `3.12.16`.
- CSV BOM policy: canonical UTF-8, optional Excel copy (recommended).

**Validate during execution:**
- AppTest `form_submit_button` wiring and reason retention on failed validation; `default_timeout=10`.
- Reason hard/soft thresholds against the real corpus; keep hard blocks few and explainable.
- Streamlit 1.69+ must not be adopted until the AppTest suite passes; pin 1.68.0.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | **HIGH** | Versions verified against PyPI on 2026-12-12; APIs against official docs; Windows open-handle behavior empirically tested. |
| Features | **HIGH** for competitor inventory / **MEDIUM** for methodology trade-offs | Official docs for Argilla, Label Studio, Prodigy; reason thresholds and bias magnitude at n≈50 are judgment calls. |
| Architecture | **HIGH** for platform behavior / **MEDIUM** as a pattern recommendation | Streamlit/CPython/Python docs verified; functional-core fit is a design judgment but strongly matches the single-writer, small-dataset constraints. |
| Pitfalls | **HIGH** for mechanics / **MEDIUM** for methodology | Streamlit/Windows/JSONL mechanics verified; annotation-methodology claims at n≈50 are reasonable but not empirically settled. |

**Overall confidence:** HIGH for execution.

### Gaps to Address

- **Reason-quality thresholds and blocklist** have no universal standard; tune on the real corpus during Phase 2 and keep soft flags separate from hard blocks.
- **Position-bias magnitude at n≈50** is unknowable in advance; only aggregate balancing is possible, and the dataset card must say so.
- **Ollama reproducibility** is best-effort; the frozen `pairs.jsonl` is the authoritative artifact, digests must be recorded, and determinism must not be promised.
- **Single-annotator limitation** is structural; no kappa/agreement claims are possible in v1 and the docs must state this.
- **AppTest cannot simulate multi-tab or browser refresh**; test those semantics at the data/service layer, not through the UI harness.
- **Streamlit test behavior can drift across minor versions**; keep 1.68.0 pinned and upgrade only after the suite passes.

## Sources

### Primary (HIGH confidence)
- PyPI JSON API (streamlit, pydantic, pytest, pytest-cov, coverage, ruff, uv, typer, pandas, pyarrow, altair) — versions, `requires-python`, cp312 Windows wheels.
- Streamlit docs — AppTest (`from_file`, timeout, explicit `run`, `form_submit_button`), forms, widget behavior, session state.
- Python 3.12 docs — `os.replace`, `os.fsync`, `csv` newline/quoting, `json` `allow_nan`, `hashlib.file_digest`, `datetime.UTC`.
- uv docs — project layout, dependency groups (PEP 735), `uv_build`, Python pinning, `--locked`.
- Pydantic v2 docs — strict models, `extra="forbid"`, `ValidationError.errors()` structure.
- CPython issue 90161 and Microsoft `MoveFileExW` / `FlushFileBuffers` docs — Windows replace and durability semantics.
- Ollama API docs — `/api/generate`, `/api/tags`, `/api/show`, seed/temperature options.
- Hugging Face TRL dataset formats — `prompt`/`chosen`/`rejected`; DPO has no tie representation.
- Argilla, Label Studio, Prodigy, Potato docs — comparison UX, resume/undo, guidelines, progress, shortcuts.
- RLHF Book ch. 11, HelpSteer2-Preference, HH-RLHF, UltraFeedback — label semantics, rationale value, position bias.
- OWASP CSV Injection; Datasheets for Datasets (Gebru et al.).

### Secondary (MEDIUM confidence)
- Windows atomic-replace retry practice from reproduced community reports (antivirus/indexer locks) — bounded retry is pragmatic, not vendor-guaranteed.
- Architecture pattern recommendation (functional core / imperative shell, derived state over pointers) — design judgment fit to stated constraints.

---

*Research completed: 2026-12-12*
*Ready for roadmap: yes*
