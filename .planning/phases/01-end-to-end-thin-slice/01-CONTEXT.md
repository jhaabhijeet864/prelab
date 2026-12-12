# Phase 1: End-to-End Thin Slice - Context

**Gathered:** 2026-12-12
**Status:** Ready for planning

<domain>
## Phase Boundary

A runnable local Streamlit app that proves the full judgment loop on a small
hand-written fixture corpus: validate `pairs.jsonl`, create the run manifest,
present one blind comparison at a time, append a schema-v1 judgment durably,
advance without a reload, and resume at the first unjudged pair after restart.

Delivers: project scaffold (uv, Python 3.12, ruff, pytest), Pydantic schemas
for pairs and judgments, a JSONL loader with `file:line: field: message`
errors, append with flush/fsync, the comparison screen, the judgment form, the
progress display, and the tests that cover those seams.

Does not deliver: seed-derived orientation (Phase 2), undo (Phase 2), the full
30-character/generic-phrase reason rule (Phase 2), the 60-pair generator
(Phase 3), exports (Phase 3), guidelines/completion/model reveal (Phase 4).

</domain>

<decisions>
## Implementation Decisions

### Comparison layout
- **D-01:** Side-by-side, equal-width panels with the prompt pinned above them.
- **D-02:** Responses render as Markdown with raw HTML disabled. Model text cannot inject HTML.
- **D-03:** Panels have a fixed height with independent scrollbars so the prompt and judgment form stay visible for long or uneven answers.

### Ordering & blindness
- **D-04:** Phase 1 is fixed A-first. Slot 1 always shows `response_a`, slot 2 shows `response_b`, and every judgment records `display_order: ["a", "b"]`. Seed-derived orientation is Phase 2 work.
- **D-05:** Model identity stays hidden for the entire run and appears only with the post-run statistics in Phase 4. No per-submission reveal.
- **D-06:** The panels are labeled **A** and **B**. They are display slots only; submit resolves them to canonical identity through `display_order`. In Phase 1 that mapping is the identity mapping, but the resolution function and its truth-table test are still required so Phase 2 can change orientation without touching the form.
- **D-07:** Requirement wording note: `UI-02` literally says "Response 1/2". The user chose A/B with display-slot semantics; the intent of `UI-02` (neutral slots, no model identity) is preserved. Verification should judge A/B labeling against this decision, not the literal text.

### Judgment form
- **D-08:** One `st.form` contains the label radio, the reason textarea, and the Submit button. Nothing persists until Submit, and widget keys are explicit for AppTest lookups.
- **D-09:** The label control is a single segmented radio group with all four options (`a`, `b`, `tie`, `both_bad`) and inline definitions.
- **D-10:** Phase 1 enforces only a non-empty reason after trim. The 30-character threshold, generic-phrase blocklist, label-aware guidance, and input-preserving inline errors are Phase 2 (`UI-04`).

### the agent's Discretion
- Fixture corpus content (2–3 pairs), but include at least one long answer, one with code fences, and one with non-ASCII text.
- Panel height in pixels and exact CSS/`st.markdown` container approach.
- Streamlit widget keys, session-state keys, and file/module names within the architecture's proposed tree.
- Exact label definitions and progress-display formatting.
- Whether the manifest is created lazily on first rendered pair or eagerly at app start (must be before the first judgment).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase scope and requirements
- `.planning/ROADMAP.md` — Phase 1 goal, success criteria, and the 3-plan shape.
- `.planning/REQUIREMENTS.md` — v1 requirements; Phase 1 owns DATA-01, DATA-03, DATA-04, UI-01, UI-02, UI-03, UI-06, UI-07, UI-09, JUDG-01, TEST-01, TEST-05.
- `.planning/PROJECT.md` — core value, constraints, key decisions.

### Technical research
- `.planning/research/STACK.md` — pinned versions, uv setup, Pydantic configuration, Windows file semantics, test stack.
- `.planning/research/ARCHITECTURE.md` — module boundaries (pure core vs Streamlit adapter), data flows, proposed tree.
- `.planning/research/PITFALLS.md` — rerun duplication, display-order inversion, Windows `os.replace` failures, BOM/encoding, manifest drift.
- `.planning/research/SUMMARY.md` — resolved tensions and phase implications.

### Project instructions
- `AGENTS.md` — project workflow, stack summary, GSD conventions.

### External specifications
No external specs — requirements and research fully captured above.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield repository. Only `.planning/` artifacts and `AGENTS.md` exist.

### Established Patterns
- None yet. This phase establishes the package layout, the pure-core/Streamlit-adapter split, and the test conventions that later phases inherit.

### Integration Points
- `app.py` → `preflab.ui.main()` is the only entrypoint; all data logic must stay importable without Streamlit (`JUDG-03` pattern arrives in Phase 2, but the module split should already allow it).
- `PREFLAB_DATA_DIR` is read at runtime, never at import time, so AppTest tests can isolate to `tmp_path`.

### Known blockers
- Installed `uv` is 0.5.26; `uv_build` and `[dependency-groups]` behavior require ≥0.13.14. Upgrade before `uv sync`.
- `.gitattributes` with `*.jsonl text eol=lf` must be committed before the first `pairs.jsonl`/`judgments.jsonl`, or the manifest hash is not reproducible on Windows.

</code_context>

<specifics>
## Specific Ideas

- The comparison screen is the product surface: prompt above, two equal A/B panels, panel headers, progress line ("judged / total, %, remaining"), and the form beneath.
- Release eligibility (≥50/60) is displayed separately from completion (60/60).
- The app must advance to the next unjudged pair without a page reload after a durable submit.

</specifics>

<deferred>
## Deferred Ideas

- Seed-derived response orientation and the `ab`/`ba` × left/right truth table — Phase 2 (`UI-05`).
- 30-character reason rule, generic-phrase blocklist, input preservation — Phase 2 (`UI-04`).
- Undo with atomic rewrite and Windows retry — Phase 2 (`UI-08`, `JUDG-02`).
- Manifest hash enforcement on drift and truncated-tail repair — Phase 2 (`DATA-02`, `DATA-05`).
- Post-run label statistics and model reveal — Phase 4 (`UI-11`).

</deferred>

---

*Phase: 1-End-to-End Thin Slice*
*Context gathered: 2026-12-12*
