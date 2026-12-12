# Feature Research: Preference Lab

**Domain:** Local-first pairwise human-preference annotation for RLHF
**Researched:** 2026-12-12
**Confidence:** HIGH for competitor feature inventory (official docs); MEDIUM for methodology trade-offs; LOW for commercial vendor internals (public marketing only)

## Executive Take

Preference-annotation tools converge on a small core: show one prompt and two responses side by side, collect a preference plus a rationale, show progress, provide guidelines and keyboard shortcuts, and export structured data. Everything else in the category — multi-user assignment, overlap and agreement, dashboards, active learning, model suggestions, in-app generation, reward-model training — is enterprise surface area built on top of that core.

For this project, the differentiator is not UI surface area. It is the **data contract**: blind randomized presentation with recorded display order, four labels with unambiguous semantics, mandatory reason quality, crash-safe resume/undo, a run manifest, validation, and two exports. That is exactly what off-the-shelf tools make awkward (Label Studio's `Pairwise` tag picks one side and has no native tie; Argilla models pairwise as a rating/ranking question; Prodigy needs a custom recipe for A/B + rationale).

The most important feature decision is not which widget to use. It is: **do not let Streamlit session state become a second source of truth.** Pending/judged status, progress, resume position, and undo must all be derived from the JSONL files and manifest. If that invariant holds, the rest of the weekend MVP is small.

Deliberately skipping multi-user, dashboards, training, active learning, and generation is not a compromise; it is what makes 50 high-quality judgments achievable and the resulting dataset defensible.

**Complexity key:** S ≈ up to half a day, M ≈ 1–2 days, L ≈ more than 2 days for one experienced developer. Estimates, not commitments.

## Feature Landscape

### Table Stakes (Users Expect These)

Features without which a preference-annotation tool does not feel credible. For this project, "users" includes the downstream consumer of the dataset: the data contract matters as much as the UI.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| One-pair-at-a-time comparison view | The core task. Every serious tool has a focus/stream view; side-by-side equal-width response panels reduce comparison errors. | M | Prompt + Response A + Response B; readable Markdown/code; scrollable long responses; no diff highlighting. **v1 — P1.** |
| Four-way labels with inline definitions | Forcing a winner on equal or poor pairs creates noisy labels. Ties are standard in Arena-style collection; "neither valid" is used in HelpSteer2-Preference. | S | `a`, `b`, `tie`, `both_bad`; definitions visible next to the buttons, not buried in docs. **v1 — P1.** |
| Blind annotation | Model names, generation parameters, and scores create brand/style priors. Blind review is the norm for credible preference data. | S | Hide model identity during annotation; reveal only in post-run stats or export. **v1 — P1.** |
| Mandatory comparative reason | A preference without rationale is weak training and analysis data. Rationales let you audit whether the annotator optimized the wrong thing (length, formatting). | S–M | Label-aware prompt; minimum length; generic-reason blocking; raw text preserved. **v1 — P1.** |
| Randomized presentation + recorded order | Position bias is real and measurable. `choice=a` is meaningless unless you record which underlying response was displayed as A. | S–M | Balanced side assignment; shuffled pair order; deterministic seed; `display_order` and `pair_order` recorded. **v1 — P1.** |
| Crash-safe JSONL persistence | The dataset is the product. A lost append or a half-written rewrite is a data-loss event. Windows open file handles make naive replacement unsafe. | M | Atomic temp file + `os.replace`; flush/fsync; single-writer guard; never edit in place. **v1 — P1.** |
| Resume from file state | Annotation sessions end. Streamlit reruns and browser restarts must not lose position or duplicate judgments. | M | Derive from judgments JSONL; first unjudged pair in run order; already-judged pairs excluded. **v1 — P1.** |
| Undo last judgment | Misclicks are inevitable; Argilla, Label Studio, and Prodigy all provide undo/reset/history. | M | LIFO undo; persists across restart; returns the pair to pending; only the last judgment, not arbitrary editing. **v1 — P1.** |
| Progress + completion state | The annotator needs to know how much remains, whether the 50-judgment target is met, and whether the run is complete. | S | Judged/total, remaining, target, label counts, side balance; completion screen when all pairs are judged. **v1 — P1.** |
| Canonical JSONL + CSV export | The data must be portable and inspectable without the app. JSONL is the RLHF ecosystem norm; CSV is for human review. | M | Normalized judgments JSONL; joined CSV view; stable ordering; checksums; schema version. **v1 — P1.** |
| Self-contained training export | Downstream training should not need to re-implement joins or label semantics. | M | Join pairs + judgments; inline `chosen`/`rejected`; exclude `tie`/`both_bad`; report exclusion counts. **v1 — P1.** |
| Validation CLI + release gate | A dataset is only as good as the process producing it. Validation must be reproducible outside Streamlit. | M | Validate pairs, judgments, manifest, referential integrity, reason rules, counts, balance; machine-readable report; exit codes; finalize/release command. **v1 — P1.** |
| Run manifest + startup guard | Pairs are immutable after annotation begins; drift silently invalidates judgments. | S–M | Pairs SHA-256, pair count, schema/app/guidelines versions, annotator ID, seed, generation metadata; block annotation on hash mismatch. **v1 — P1.** |
| Judgment-level provenance | Every judgment must be attributable and auditable. | S | `judgment_id`, `pair_id`, `choice`, `reason`, `display_order`, timestamps, annotator ID, schema/app version, sequence. **v1 — P1.** |
| Local-only, no telemetry | Local-first is a privacy promise, not just a deployment mode. | S | No network calls; disable Streamlit usage telemetry; document that data never leaves the machine. **v1 — P1.** |
| Dataset card + annotation guide | A released dataset needs methodology, label definitions, composition, limitations, and license. Also prevents overclaiming from 50 judgments. | S | Datasheets-for-Datasets structure; model provenance; known biases; citation. **v1 — P1.** |

**Quality bar, not a feature:** the data layer must be testable in plain Python before the UI depends on it, and the UI flow needs a headless AppTest smoke test. These are delivery requirements, not user-facing features.

### Differentiators (Cheap Wins, Not Required)

Features that improve the experience or data quality but are not needed to call the tool credible. In a single-annotator weekend tool, only add these when they are genuinely cheap.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| In-app guidelines + calibrated examples | Reduces context switching and label drift; makes the rubric reproducible for a future second annotator. | S | Expander/modal with label definitions, 2 worked examples, and tie/both_bad guidance. **v1 if time; otherwise v1.x.** |
| Completion screen with summary and download buttons | Gives a clear finish line and makes the export feel like a release, not a file hunt. | S | Show counts, label distribution, side balance, warnings, and download buttons. **v1 if time.** |
| Keyboard shortcuts | Large speed win for 50+ repetitive judgments; now cheap in Streamlit. | S | Streamlit 1.52+ supports `st.button(..., shortcut="A")`; use A/B/T/X, U for undo, Ctrl+Enter for submit; smoke-test focus behavior. **v1 if tested; otherwise v1.x.** |
| Post-run stats + model reveal | Satisfying and useful for analysis, without biasing live judgments. | S | Only after all judgments are complete; do not reveal model identity per judgment. **v1.x.** |
| Persisted draft reason / autosave | Protects a long rationale if the browser or session dies mid-typing. | M | Session-state drafts are nearly free; disk autosave is extra. **v1.x.** |
| Skip/flag pair with reason | Lets the annotator quarantine a broken pair without forcing a label. | M | Adds a third state and complicates completion/export semantics; not worth it in v1 when input validation can catch broken pairs. **v1.x.** |
| Duration per judgment | Cheap QA signal; useful for detecting rushing and analyzing annotation cost. | S–M | Streamlit rerun timing is fiddly; record only if easy. **v1.x.** |
| Preference strength (slight/clear/much) | HelpSteer2-Preference shows value in preference magnitude; richer than binary. | S–M | Changes the label schema and reason prompts; not needed for 50 judgments. **v2.** |
| Flipped-order repeats for consistency | Measures intra-annotator reliability without a second annotator. | M | Requires duplicate pair presentations and a consistency metric. **v2.** |
| Export preview + snapshot backup | Confidence before release; cheap insurance for local files. | S | Show first/last rows, counts, checksums; copy run directory. **v1.x.** |
| Progress ETA / time estimate | Mild convenience. | S | Low value at 60 pairs; skip unless trivial. **v1.x.** |
| Dataset release history / version selector | Useful once there are multiple exports. | M | v1 can use one `dataset_version` and a `finalize` command. **v2.** |

### Anti-Features (Deliberately Not Building)

Features that look impressive or "expected" in an annotation platform but add a second source of truth, a model in the loop, or operational surface area that does not improve this dataset.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Multi-user accounts, roles, permissions | "Real" annotation platforms have them. | Auth, sessions, assignment, conflict resolution, concurrent JSONL writes, and UI state explode the weekend scope. A single local annotator needs none of it. | Record a stable `annotator_id` in the manifest. Add a second annotator and overlap in v2 if needed. |
| Task assignment, overlap, inter-annotator agreement, adjudication | Quality control at scale. | Requires at least two independent annotators; a single annotator cannot measure kappa. Fake or self-agreement is misleading. | Document single-annotator limitation in the dataset card. V2: second annotator on overlapping pairs; compute agreement then. |
| Dashboards and rich analytics | Visibility feels professional. | No decision value at 60 pairs; charts invite over-interpretation and scope creep. Showing live label distribution can also anchor the annotator. | Progress count, label distribution, and side-balance warnings only. Put distribution on a separate stats/completion view, not next to the judgment buttons. |
| Active learning / model suggestions / pre-annotations | Faster labeling, less human effort. | A model in the loop biases the human labels, requires model serving, and breaks the blind randomized design. The point is to collect independent human preference, not imitate a model. | Blind annotation. Revisit active learning only after a baseline dataset exists and the research question changes. |
| In-app LLM generation | Convenience; "one tool for everything." | Couples generation to annotation, makes runs non-reproducible, adds model/API dependencies, and invalidates the immutable-pairs manifest. | Separate Ollama generation script that writes a stable `pairs.jsonl`. The annotation app only consumes it. |
| In-app reward-model training/evaluation | The end-to-end demo is tempting. | GPU/heavy dependencies, long runtimes, and evaluation claims that 50 judgments cannot support. It distracts from the dataset contract. | Export training JSONL. Do training/evaluation in a separate v2 notebook or repo. |
| Cloud database / remote backend / telemetry | Sync, backup, multi-device access. | Adds auth, network, ops, privacy, and concurrency concerns. A local JSONL file is inspectable, portable, and sufficient. | Local JSONL + manifest + manual copy/backup. If remote access is ever needed, put it behind a separate sync tool. |
| Annotation marketplace / crowd queue / payments | Scale. | Worker management, QA, legal, and auth are a different product. Weekend-scale single-machine annotation does not need a queue service. | Single local annotator. |
| Event-sourced audit history | Full auditability sounds rigorous. | Replay, storage, schema evolution, and UI complexity; overkill for a single annotator with undo. | Atomic rewrite + manifest + optional snapshots. Record an `undo_count`; revisit event sourcing with multi-user. |
| Search, filter, sort, bulk labeling | Speed and exploration. | Introduces selection bias, breaks the linear randomized queue, complicates progress/resume, and is unnecessary at 60 pairs. Argilla explicitly recommends focus view for unbiased samples. | Linear pending queue with a randomized run order. |
| Text diff highlighting | Makes differences obvious. | Draws attention to surface edits and amplifies style/length bias; preference should be about quality, not lexical distance. Prodigy ships diff/compare, but it is the wrong default here. | Equal side-by-side full responses. Use diffs only in post-hoc analysis. |
| Multi-dimensional rubric (helpfulness, harmlessness, etc.) | Richer signal; UltraFeedback-style. | More judgments per pair, rubric design overhead, and scope creep. The project needs a preference triple, not a full evaluation suite. | One preference + mandatory comparative reason. V2 if a specific research question requires dimensions. |
| LLM-as-judge / automatic quality scoring | Scale and QA. | Nondeterministic, network/model dependent, false rejects, and it replaces the human signal the dataset is supposed to capture. | Deterministic validation rules + human review. |
| Gold tasks / attention checks | Standard crowd-QA. | A single expert annotator does not need attention checks; they add state, answers can be gamed, and they dilute the judgment budget. | Guidelines + calibrated examples. V2 if crowd annotation is introduced. |
| Mobile, theming, localization, plugin system | Polish and extensibility. | No user value for a local desktop MVP; each adds maintenance and test surface. | Desktop Streamlit, one theme, English UI. Defer. |
| Arbitrary editing of past judgments / multiple judgments per pair | Flexibility and correction. | Breaks one-current-judgment-per-pair, complicates provenance and export, and invites silent inconsistency. | Undo last + re-judge. One current judgment per pair in v1. |
| In-app dataset editing / merging judgments from other runs | Convenience. | Violates pairs immutability and loses provenance; merges need IDs, conflict rules, and validation. | Fix the generator, create a new run with a new manifest. |

## Annotation Methodology Features (Deep Dive)

These are the features that determine whether the dataset is usable, independent of UI polish.

### Label semantics: `a`, `b`, `tie`, `both_bad`

| Label | Meaning | Reason prompt | Canonical export | Training export |
|-------|---------|---------------|------------------|-----------------|
| `a` | Displayed A is clearly better | "Why is A better?" | `choice="a"`; `display_order` maps A/B to underlying responses | `chosen` = underlying A, `rejected` = underlying B |
| `b` | Displayed B is clearly better | "Why is B better?" | `choice="b"`; `display_order` maps A/B | `chosen` = underlying B, `rejected` = underlying A |
| `tie` | Both are acceptable and roughly equal | "Why are they equally good?" | `choice="tie"` | Excluded; count reported |
| `both_bad` | Neither meets the minimum quality bar | "What makes both unacceptable?" | `choice="both_bad"` | Excluded; count reported |

**Why all four:** `tie` and `both_bad` are different signals. `tie` means the responses are both acceptable but indistinguishable; `both_bad` means neither clears the bar. Collapsing them loses the distinction between "equal quality" and "no acceptable option." HelpSteer2-Preference uses a "Neither response is valid" option; Arena-style collection uses ties. A four-way set is the smallest set that preserves both distinctions.

**Rules:**
- Require a reason for all four labels. A tie without a rationale is indistinguishable from annotator fatigue.
- Do not fabricate `chosen`/`rejected` for `tie` or `both_bad`. Exclude them from Bradley-Terry/DPO training export and report counts.
- Do not add a free "skip" in v1. If a pair is malformed, input validation should catch it before annotation; if it is merely low quality, `both_bad` + reason is the correct signal.
- Keep the canonical export lossless: all four labels and reasons remain. The training export is the filtered view.

### Reason quality enforcement

Rationales are the audit trail. Potato's RLHF guide notes that a short rationale lets you audit preference data and find cases where annotators optimized the wrong thing (length, formatting) instead of quality. HelpSteer2-Preference pairs every preference with a human-written justification.

| Check | Severity | Rule | Notes |
|-------|----------|------|-------|
| Non-empty after trim | Hard | Reject blank/whitespace-only | Inline error next to the field |
| Minimum length | Hard | ≥30 characters after whitespace collapse | Configurable; 30 is enough to force a sentence, not a paragraph |
| Generic/boilerplate blocklist | Hard | Normalize case/punctuation; reject exact boilerplate and very short generic patterns | Examples: "better", "a is better", "more helpful", "n/a", "none", "tie", "both bad". Avoid blocking legitimate specific reasons. |
| Repeated characters/whitespace | Hard | Reject "aaaa..." and whitespace spam | Cheap normalization |
| Label-aware comparative cue | Soft | Warn if the reason has no A/B/both/tie/equal/bad cue | Do not block legitimate reasons; warn in validation report |
| Minimum words | Soft | Warn if fewer than 5 words | Catches terse but technically long strings |
| Duplicate reason across judgments | Soft | Flag in validation CLI, not the UI | Detects copy-paste; may be legitimate for similar pairs, so warn only |
| Mentions both sides for tie/both_bad | Soft | Warn if neither side is referenced | Helps catch a reason accidentally written for a different label |
| Store raw reason | Always | Trim outer whitespace only; never rewrite user text | Preserve provenance; store flags separately if needed |

**Design rule:** keep hard blocks few and explainable. The annotator is the same person who wrote the tool; over-blocking is worse than a soft warning because it encourages gaming the validator. Put the shared `validate_reason(choice, text)` function in the data layer so the UI and CLI apply identical rules.

**Do not use an LLM judge in v1.** It is nondeterministic, adds a network/model dependency, and can reject legitimate reasons. Deterministic checks plus a validation report are enough for 50 judgments.

### Position-bias mitigation

| Control | Implementation | Why |
|---------|----------------|-----|
| Randomize side assignment | Balanced/blocked assignment (e.g., 30 `a_first`, 30 `b_first`) rather than independent coin flips | At n=60, independent flips can leave a lopsided split; balanced assignment improves the ability to detect position bias |
| Record `display_order` | `a_first` or `b_first` on every judgment | `choice="a"` is meaningless without knowing which underlying response was displayed as A; this is the key to mapping labels back to models |
| Randomize pair order | Shuffle with a run seed; record `pair_order` | Reduces sequence, fatigue, and ordering effects; makes resume deterministic |
| Deterministic seed | Store `run_seed` in the manifest | Reproducibility; avoids re-randomizing on every Streamlit rerun |
| Blind model identity | Hide model names, generation parameters, and scores during annotation | Reduces brand/style priors; consistent with blind review |
| Equal visual treatment | Same width, font, and container; no diff highlighting; no length/token counts | Prevents accidental style/length cues |
| Side-balance report | Counts of `a_first`/`b_first` and choice × display order | Detects residual position bias in the collected data |
| No per-judgment model reveal | Reveal only post-run, or never in the UI | Learning which model produced earlier responses can bias later judgments |
| Flipped-order repeats | V2 | Measures intra-annotator consistency without a second annotator |

**Do not re-randomize on rerun.** Either derive side assignment deterministically from `(run_seed, pair_id)` or store it in the run manifest. If the UI re-randomizes while a judgment is being edited, the recorded `display_order` can drift from what the annotator actually saw.

**Length/style bias is the companion problem.** Do not show response length, token counts, or "longer response" badges. Validate post hoc by correlating `choice` with response length in the analysis notebook; keep that analysis out of the annotation screen.

### Progress, resume, and undo semantics

| Concern | Semantics | Implementation | Notes |
|---------|-----------|----------------|-------|
| Source of truth | Judgments JSONL + run manifest, never `st.session_state` | Derive all state on each rerun | Restart-safe by construction |
| Pending | Pair with no current judgment | Derived set difference | Linear queue in `pair_order` |
| Judged | Exactly one current judgment per pair | Derived count | No duplicate judgments in v1 |
| Complete | All pairs judged | Derived | Completion screen; distinct from release eligibility |
| Release eligible | At least the minimum judgment target (default 50) and validation passes | `finalize`/validation CLI | 50/60 is a valid v1 release; report unjudged pair IDs |
| Resume | First pending pair in `pair_order` | Deterministic | No need to persist "last viewed" |
| Undo | Remove the last judgment (LIFO) | Atomic rewrite; return pair to pending | Only the last judgment; no arbitrary edit; record `undo_count` in manifest |
| Crash safety | Temp file + flush/fsync + `os.replace` | No partial file visible | Validate on startup; Windows open handles are the reason for replace-not-write-in-place |
| Concurrent tabs | Single-writer guard | Lock file; refuse a second writer | Prevents two Streamlit sessions corrupting the same run |
| Draft | Not persisted in v1 | Session state only | Disk autosave is v1.x |
| Progress display | Judged/total, remaining, target, label counts, side balance | Derived | Keep live distribution off the judgment screen to avoid anchoring; show it on a stats/completion view |

Argilla uses Pending/Draft/Submitted/Discarded; Prodigy keeps a short editable history; Label Studio autosaves drafts and exposes history. The v1 simplification is deliberate: two states (`pending`, `judged`) plus LIFO undo. It is enough for a single annotator and avoids a draft-state machine.

**Release vs completion:** the app is "complete" at 60/60, but the dataset is releasable at ≥50/60 if validation passes. The completion/release screen should show both numbers, not conflate them.

### Dataset integrity checks

| Layer | Checks | Failure behavior |
|-------|--------|------------------|
| Pairs file | JSONL parse; required fields; unique `pair_id`; non-empty prompt/responses; model metadata present; schema version known | Block startup and validation |
| Run manifest | Exists; schema; pairs SHA-256 matches; pair count matches; seed/versions present | Block annotation; print the expected vs actual hash |
| Judgments | Parse; schema; unique `judgment_id`; at most one current judgment per `pair_id`; valid `choice`; `pair_id` exists; reason rules; valid `display_order`; parseable timestamps; sequence present | Block export/finalize; show offending line numbers |
| Cross-file | Every judgment references a pair; every judged pair exists; counts reconcile; training join has no nulls | Block finalize |
| Balance | Side distribution; label distribution; duplicate reason warnings | Warnings only; never silently "fix" labels |
| Export | Join completeness; `chosen`/`rejected` non-null for training rows; tie/both_bad exclusion counts; checksums; row counts | Block finalize on errors; write a report |
| Tests | Pytest data-layer suite + headless AppTest smoke test | CI/local gate |

**Startup guard is a feature, not an implementation detail.** If `pairs.jsonl` no longer matches the manifest hash, the app must refuse to annotate. Silent drift is the most dangerous failure mode in this project because it invalidates every judgment without changing a single judgment record.

**Warnings vs errors:** hard errors block finalize; warnings are reported and require a human decision. Label/side imbalance is a warning, not a failure — at n=60, some imbalance is expected.

### Provenance and release

| Scope | Minimum fields | Why |
|-------|----------------|-----|
| Judgment | `judgment_id`, `pair_id`, `choice`, `reason`, `display_order`, `pair_order`, `created_at`, `annotator_id`, `schema_version`, `app_version`, `guidelines_version`, `sequence` | Attribution, audit, resume/undo, bias analysis |
| Run manifest | `run_id`, `dataset_version`, `pairs_sha256`, `pair_count`, `run_seed`, `annotator_id`, `app_version`, `guidelines_version`, `created_at`, model metadata | Immutability, reproducibility, drift detection |
| Export manifest | `export_id`, `created_at`, source run, row counts, exclusion counts, checksums, tool versions | Release integrity; downstream can verify what it got |
| Dataset card | Motivation, composition, collection process, preprocessing, recommended uses, limitations, license, citation | Responsible release; prevents overclaiming from a small dataset |

- Follow the **Datasheets for Datasets** structure for the README/dataset card. It is a documentation feature, not a heavy tooling project.
- Croissant metadata is optional for v2; at v1, a manifest + dataset card + checksums is sufficient and more honest.
- Do not use file mtimes as provenance. Use explicit UTC timestamps and version fields.
- Record model provenance from the generation script: model IDs, digests/quantization where available, generation parameters, and seed. The annotation app should consume this metadata, not invent it.
- `guidelines_version` should be a version or hash of the annotation guide so a later reader can tell which rubric produced the labels.

## Feature Dependencies

```
Validated pairs schema
    └──requires──> Run manifest (pairs SHA-256, seed, versions)
                        └──requires──> Deterministic randomization
                                            └──requires──> display_order + pair_order

Comparison UI
    ├──requires──> Validated pairs + run manifest
    ├──requires──> Four-way labels + inline definitions
    └──enhances──> Keyboard shortcuts

Reason validation
    ├──requires──> Four-way labels (label-aware prompts)
    └──requires──> Shared validate_reason() in the data layer

Durable JSONL persistence
    ├──requires──> Judgment schema
    └──requires──> Atomic write + single-writer guard

Resume
    ├──requires──> Stable pair order + display_order
    └──requires──> Judgments file as source of truth

Undo
    ├──requires──> Judgment sequence/order
    └──requires──> Atomic rewrite

Progress / completion
    ├──requires──> Judgments file
    └──enhances──> Completion screen

Canonical export
    ├──requires──> Schema-versioned judgments
    └──requires──> Pairs + display_order join

Training export
    ├──requires──> Canonical validation
    ├──requires──> Label semantics (exclude tie/both_bad)
    └──requires──> Pair join (chosen/rejected)

Validation CLI / finalize
    ├──requires──> Pairs schema + judgments schema + manifest
    └──enhances──> Release gate

Dataset card
    ├──requires──> Manifest + export stats
    └──enhances──> Release gate

In-app guidelines ──enhances──> label consistency
Post-run stats ──enhances──> progress and analysis
```

**Conflicts:**
- Multi-user/auth conflicts with the single local JSONL contract.
- Active learning/model suggestions conflict with blind randomized annotation.
- In-app generation conflicts with the immutable-pairs manifest.
- Search/filter/bulk labeling conflicts with a linear randomized queue and unbiased progress.
- Arbitrary past-judgment editing conflicts with one-current-judgment-per-pair provenance.
- LLM-as-judge conflicts with deterministic validation.

### Dependency Notes

- **Run manifest requires validated pairs:** the SHA-256 is only meaningful if the pairs file has already passed schema and uniqueness checks.
- **Randomization requires a deterministic seed:** otherwise resume can show a different side assignment than the one recorded, or re-randomize mid-edit.
- **Training export requires canonical validation and label semantics:** the join must not invent chosen/rejected for ties or both_bad.
- **Undo requires sequence/order:** JSONL line order is usually enough, but an explicit `sequence` makes LIFO undo unambiguous.
- **Progress requires file-derived state:** if progress is computed from session state, restart and resume diverge.
- **Keyboard shortcuts enhance the comparison UI:** they are optional and should not block the core loop.
- **Dataset card requires manifest and export stats:** it documents what was actually released, not what was intended.

## MVP Definition

### Launch With (v1)

Minimum viable product to validate the annotation pipeline and release a credible dataset:

- [ ] Validated pairs schema + run manifest with pairs SHA-256 and generation metadata
- [ ] Schema-versioned judgment records with provenance fields
- [ ] One-pair-at-a-time comparison view with readable Markdown/code and equal panels
- [ ] Four-way labels (`a`/`b`/`tie`/`both_bad`) with inline definitions
- [ ] Blind model identity during annotation
- [ ] Mandatory comparative reason with shared hard/soft validation
- [ ] Balanced side randomization + shuffled pair order; recorded `display_order` and `pair_order`
- [ ] Crash-safe JSONL persistence with atomic replacement and single-writer guard
- [ ] Resume from first unjudged pair; no duplicates
- [ ] LIFO undo that survives restart
- [ ] Progress + completion state; release eligibility separate from 60/60 completion
- [ ] Canonical JSONL + CSV export with checksums
- [ ] Self-contained training export excluding `tie`/`both_bad`, with exclusion counts
- [ ] Validation CLI + finalize/release gate
- [ ] Local-only/no-telemetry configuration
- [ ] Dataset card + annotation guide
- [ ] Pytest data-layer tests + headless AppTest smoke test

### Add After Validation (v1.x)

- [ ] In-app guidelines expander with calibrated examples — if not already in v1
- [ ] Completion screen with summary and download buttons — if not already in v1
- [ ] Keyboard shortcuts (A/B/T/X, U, Ctrl+Enter) — after a focus-behavior smoke test
- [ ] Post-run stats with label distribution, side balance, and model reveal
- [ ] Persisted draft reason / autosave
- [ ] Skip/flag pair with reason — only after the core state model is stable
- [ ] Duration per judgment
- [ ] Export preview + snapshot backup
- [ ] Progress ETA / time estimate

### Future Consideration (v2+)

- [ ] Second annotator on overlapping pairs + inter-annotator agreement (kappa)
- [ ] Preference strength (slight/clear/much)
- [ ] Multi-dimensional rubric (helpfulness/harmlessness/accuracy)
- [ ] Flipped-order repeats for intra-annotator consistency
- [ ] Active learning or model suggestions — only if the research question changes
- [ ] Reward-model training/evaluation notebook — separate from the annotation app
- [ ] Cloud sync / multi-device access — only with explicit auth and conflict design
- [ ] Event-sourced audit history — revisit with multi-user
- [ ] Multi-turn conversations, code execution, or image/audio pairs
- [ ] Dataset registry / release history UI
- [ ] Croissant metadata / Hugging Face dataset publishing

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Validated pairs schema + manifest | HIGH | MEDIUM | P1 |
| Judgment schema + provenance | HIGH | LOW | P1 |
| Comparison UI | HIGH | MEDIUM | P1 |
| Four-way labels + definitions | HIGH | LOW | P1 |
| Blind model identity | HIGH | LOW | P1 |
| Mandatory reason + validation | HIGH | LOW–MEDIUM | P1 |
| Randomized display + recorded order | HIGH | LOW–MEDIUM | P1 |
| Crash-safe JSONL + single-writer guard | HIGH | MEDIUM | P1 |
| Resume from file state | HIGH | MEDIUM | P1 |
| Undo last judgment | HIGH | MEDIUM | P1 |
| Progress + completion state | HIGH | LOW | P1 |
| Canonical JSONL/CSV export | HIGH | MEDIUM | P1 |
| Self-contained training export | HIGH | MEDIUM | P1 |
| Validation CLI + finalize | HIGH | MEDIUM | P1 |
| Dataset card + annotation guide | HIGH | LOW | P1 |
| Local-only/no telemetry | MEDIUM | LOW | P1 |
| In-app guidelines + examples | MEDIUM | LOW | P2 |
| Completion screen | MEDIUM | LOW | P2 |
| Keyboard shortcuts | MEDIUM | LOW | P2 |
| Post-run stats + model reveal | MEDIUM | LOW | P2 |
| Persisted draft reason | MEDIUM | MEDIUM | P3 |
| Skip/flag pair | MEDIUM | MEDIUM | P3 |
| Duration per judgment | LOW–MEDIUM | MEDIUM | P3 |
| Preference strength | MEDIUM | MEDIUM | P3 |
| Flipped-order repeats | MEDIUM | MEDIUM | P3 |
| Multi-user / agreement | LOW (for v1) | HIGH | Not v1 |
| Dashboards / analytics | LOW | MEDIUM | Not v1 |
| Active learning / suggestions | LOW (for v1) | HIGH | Not v1 |
| In-app generation | LOW | HIGH | Not v1 |
| In-app training/eval | LOW | HIGH | Not v1 |

**Priority key:** P1 = must have for launch; P2 = should have, add if cheap; P3 = nice to have, future; Not v1 = deliberately excluded.

## Competitor Feature Analysis

| Feature | Argilla | Label Studio | Prodigy | Scale / Surge | Open RLHF datasets | Preference Lab |
|---------|---------|--------------|---------|---------------|--------------------|----------------|
| Pairwise comparison | Rating/ranking questions; 0/1/2 rating can express tie | `Pairwise` tag selects one side | A/B via `choice`; custom recipe for preference + reason | Managed human workflow; UI varies by task | Not a UI; schemas only | Native A/B side-by-side |
| Tie / both_bad | Tie via rating 0; no native both_bad | No native tie in `Pairwise`; add separate control | Add options via `choice` | Depends on task spec | Arena uses tie; HelpSteer2 uses "neither valid" | Four-way labels with definitions |
| Mandatory reason | `TextQuestion` can be required | Add `TextArea` with `required` | `text_input` block in custom recipe | Guidelines + review; rationale often required by task | HelpSteer2 justifications; UltraFeedback rationales | Mandatory label-aware reason + validation |
| Position randomization | Not native; fields fixed | Not native; task order can be managed | Custom recipe; not native | Task design dependent | Datasets note position bias; HelpSteer2 measured 5.1% | Balanced randomization + recorded `display_order` |
| Blind model identity | Fields can omit model names | Data fields can omit model names | Custom recipe | Task design dependent | Often anonymized in UI | Blind by default |
| Resume / undo | Pending/Draft/Submitted/Discarded; Prev/Next | Draft autosave; history panel; undo region edits | One task at a time; last 10 decisions editable; undo | Worker queue; audit trails | Not applicable | File-derived resume + LIFO undo |
| Guidelines | Dataset guidelines panel | Project instructions | Instructions modal (`h`) | Extensive guidelines/calibration | Dataset cards/papers | In-app expander + dataset card |
| Progress | Progress bar + personal progress panel | Project progress / annotator dashboard | Sidebar stats + progress bar | Dashboards, gold accuracy, agreement | Not applicable | Judged/total + target + balance |
| Keyboard shortcuts | Yes | Yes, customizable | Yes, customizable | Varies | Not applicable | Streamlit `shortcut` if tested |
| Export | Python SDK; JSON/CSV/etc. | JSON/CSV/etc. | JSONL via `db-out` | Delivery APIs/files | Chosen/rejected, preference strength | Canonical JSONL/CSV + training JSONL |
| Multi-user / agreement | Yes | Yes | Named sessions / overlap | Yes, core business | Dataset-dependent | Deliberately no |
| Active learning / suggestions | Yes | ML backend | Yes, core feature | Human + AI QC possible | No | Deliberately no |
| In-app generation | SDK-side record creation | Templates can collect responses | Custom recipe | Managed generation possible | No | Deliberately no |
| Training/eval in app | Training integrations | ML backend / model training | Active learning + training recipes | Managed services | No | Deliberately no |

**What this means for us:** off-the-shelf tools are stronger at multi-user workflow and weaker at the exact data contract this project needs. Argilla and Label Studio can collect a pairwise preference, but neither gives us a native, blind, balanced-randomized four-way comparison with recorded display order, mandatory rationale validation, and a manifest-pinned local JSONL run. Prodigy can do it with a custom recipe, but then we are building a custom tool anyway. The weekend MVP should borrow their proven UX patterns (focus view, guidelines, progress, undo) and skip their platform surface area.

## Roadmap Implications

- **Phase 1 — Data contract first:** pairs schema, judgment schema, run manifest, checksum, validation primitives. No UI. This matches the project principle that each component is testable in plain Python before Streamlit depends on it.
- **Phase 2 — Annotation loop:** comparison view, four labels, reason validation, randomization, persistence, resume, undo, progress. This is the only phase where Streamlit rerun semantics are the main risk.
- **Phase 3 — Dataset release:** canonical and training exports, validation CLI, finalize gate, dataset card, tests. The dataset is the deliverable; the UI is a means.
- **Phase 4 — Cheap polish:** in-app guidelines, completion screen, keyboard shortcuts, post-run stats. These should not delay Phase 1–3.

**Research flags for later phases:**
- Streamlit `shortcut` behavior when focus is inside `st.text_area` needs a smoke test; if it interferes with typing, defer shortcuts.
- Windows atomic replacement with open handles needs a small integration test; `os.replace` is the right primitive but retries/unique temp names matter.
- Whether to show live label distribution is a judgment call; the recommendation is a separate stats/completion view to avoid anchoring.

## Research Gaps

- Scale AI and Surge AI internal QA details are not public; their public pages describe calibration, gold tasks, review, agreement, and dashboards, but not exact UI mechanics. Confidence: LOW/MEDIUM.
- The exact behavior of Streamlit shortcuts with focused text inputs should be verified in the target version (1.68 at research time).
- Preference strength is demonstrably useful in HelpSteer2-Preference, but it changes the label schema; it is deferred rather than rejected.
- Intra-annotator consistency via flipped repeats is a reasonable v2 substitute for inter-annotator agreement, but it is not needed to validate the pipeline.
- The project has no second annotator, so agreement/kappa claims are impossible in v1; the dataset card must say so explicitly.

## Sources

- Argilla — Annotate datasets (focus/bulk view, shortcuts, draft/submitted/discarded, progress, guidelines): https://docs.argilla.io/latest/how_to_guides/annotate — HIGH
- Argilla — Collecting comparison data (rating 0/1/2 for tie, ranking, guidelines, multi-labeler workflow): https://docs.v1.argilla.io/en/v1.27.0/conceptual_guides/llm/rm.html — HIGH
- Argilla — Questions reference (required questions, TextQuestion, RatingQuestion, RankingQuestion): https://docs.argilla.io/latest/reference/argilla/settings/questions/ — HIGH
- Label Studio — Labeling guide (drafts, history, undo, submit, skip, multi-user): https://labelstud.io/guide/labeling — HIGH
- Label Studio — Pairwise tag (selects one item; no native tie): https://labelstud.io/tags/pairwise — HIGH
- Label Studio — Human Preferences collection for RLHF template: https://labelstud.io/templates/generative-pairwise-human-preference.html — HIGH
- Label Studio — Side-by-Side LLM Output Comparison template: https://labelstud.io/templates/llm_side_by_side — HIGH
- Label Studio — Hotkeys: https://labelstud.io/guide/hotkeys — HIGH
- Prodigy — Web application (one task at a time, shortcuts, undo/history, stats/progress, instructions, flagging, multi-user sessions): https://prodi.gy/docs/api-web-app — HIGH
- Prodigy — Annotation interfaces (A/B comparisons, choice, text_input, diff/compare): https://prodi.gy/docs/api-interfaces — HIGH
- Potato — Collecting RLHF and Preference Data (pairwise recipe, rationale, position bias, length/style bias, calibration drift): https://potatoannotator.com/docs/guides/rlhf-preference-data — HIGH/MEDIUM
- Nathan Lambert — RLHF Book, Chapter 11: Preference Data (interfaces, rankings vs ratings, tie in Arena, bias): https://rlhfbook.com/c/11-preference-data — HIGH
- HelpSteer2-Preference (7-point preference strength, "Neither response is valid", justifications, measured position bias): https://arxiv.org/html/2410.01257v2 — HIGH
- NVIDIA HelpSteer2 dataset card: https://huggingface.co/datasets/nvidia/HelpSteer2 — HIGH
- Anthropic HH-RLHF dataset card (chosen/rejected schema): https://huggingface.co/datasets/Anthropic/hh-rlhf — HIGH
- UltraFeedback dataset card (fine-grained annotations, rationales, model diversity): https://huggingface.co/datasets/openbmb/UltraFeedback — HIGH
- Streamlit — `st.button` API, `shortcut` parameter (v1.68): https://docs.streamlit.io/develop/api-reference/widgets/st.button — HIGH
- Gebru et al. — Datasheets for Datasets: https://arxiv.org/abs/1803.09010 — HIGH
- ML Commons — Croissant metadata format (checksums, versioning): https://docs.mlcommons.org/croissant/docs/croissant-spec-1.1.html — HIGH
- Example small pairwise RLHF annotation tool (feature checklist: randomization, tie, rationale, position recording): https://github.com/rxue-dev/rlhf-annotator — LOW/MEDIUM (example project, not authoritative)
- Surge AI — RLHF products (public marketing; calibration/gold tasks/QA claims): https://surgehq.ai/products — LOW/MEDIUM
- Scale AI / RLHF vendor comparisons (public marketing and secondary sources; vendor internals not public): https://scale.com/ — LOW/MEDIUM

---

*Feature research for: local-first pairwise human-preference annotation (RLHF data collection)*
*Researched: 2026-12-12*
