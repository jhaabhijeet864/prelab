# Architecture Research

**Domain:** Local-first pairwise human-preference annotation (RLHF data collection) — Streamlit + append-only JSONL
**Researched:** 2026-12-12
**Confidence:** HIGH on platform behavior (Streamlit docs, CPython issue tracker, Python docs); MEDIUM on a few durability nuances called out inline.

## Recommended Architecture (The Short Version)

Use a **functional core / imperative shell** layout:

- One installable pure-Python package (`preflab`) that owns every rule, every file mutation, and every schema decision. It never imports Streamlit.
- Two thin adapters: `app.py` (Streamlit) and `preflab.cli` (argparse). Adapters translate user intent into one service call and render the result. No validation, hashing, or file I/O in adapters.
- A **run bundle** on disk: the run directory contains its own immutable copy of `pairs.jsonl`, a write-once `run.json` manifest, and an append-only `judgments.jsonl`. The manifest is the commit marker for run creation and pins the SHA-256 of the pairs bytes.
- Presentation is **derived deterministically** from `(seed, pair_id)` on every rerun. `display_order` is recorded only when a judgment is committed; the canonical choice is stored in pair-relative terms, never as "A"/"B".

This is deliberately not hexagonal/ports-and-adapters ceremony. There is one consumer (Streamlit), one CLI, and one storage format. The value is in the dependency rule and the file protocols, not in interfaces for their own sake.

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│ ADAPTERS (impure, thin, replaceable)                                │
│  ┌──────────────────┐   ┌──────────────────┐   ┌─────────────────┐  │
│  │ app.py           │   │ preflab.cli      │   │ scripts/        │  │
│  │ Streamlit UI     │   │ init/validate/   │   │ generate_pairs  │  │
│  │ widget ↔ service │   │ export/status    │   │ (Ollama)        │  │
│  └────────┬─────────┘   └────────┬─────────┘   └────────┬────────┘  │
├───────────┼──────────────────────┼──────────────────────┼───────────┤
│ ORCHESTRATION (pure Python, no st.*)                  │            │
│           ▼                      ▼                      ▼            │
│                  ┌──────────────────────────┐                        │
│                  │ preflab.service          │                        │
│                  │ open_run / current /     │                        │
│                  │ submit / undo / export   │                        │
│                  └────┬────────┬────────┬───┘                        │
├───────────────────────┼────────┼────────┼────────────────────────────┤
│ DOMAIN (pure Python)  ▼        ▼        ▼                            │
│   dataset.py    presentation.py    judgments.py    manifest.py       │
│   export.py                                                          │
│        └───────────────┬───────────────┬────────────┘                │
├────────────────────────┼───────────────┼─────────────────────────────┤
│ FOUNDATION             ▼               ▼                             │
│   schema.py (records, serde, SCHEMA_VERSION)   storage.py (fs ops)   │
│   errors.py                                    paths.py (RunPaths)   │
└──────────────────────────────────────────────────────────────────────┘
        Arrows point downward only. Lower layers never import upper layers.
```

### Component Responsibilities

| Component | Owns | Must not do |
|-----------|------|-------------|
| `app.py` (Streamlit) | Render prompt, two anonymized responses, radio choice, reason box; call `service.submit/undo`; display `Result` objects; `st.rerun()` after success | Validate business rules, parse JSON, hash files, decide `display_order`, catch-all-swallow errors |
| `preflab.service` | Use-case orchestration: open/verify run, compute current item, submit, undo, blocked states; returns result/view-model objects | Import `streamlit`, render, handle argparse |
| `dataset.py` | Parse `pairs.jsonl`, validate fields, detect duplicate `pair_id`s, report per-line diagnostics | Write or normalize the input file |
| `presentation.py` | Deterministic pair permutation, `next_unjudged`, display-order derivation, slot→canonical resolution | Touch disk |
| `judgments.py` | Read/validate ledger, duplicate guard, append + flush + fsync, undo rewrite, truncated-tail repair | Know about widgets or CLI flags |
| `manifest.py` | Create run bundle, compute/verify SHA-256, write-once `run.json`, integrity checks | Mutate `pairs.jsonl` |
| `export.py` | Canonical JSONL/CSV, training JSONL join, export metadata, export validation | Innovate a second source of truth |
| `cli.py` | `init`, `validate`, `export`, `status`, `gc`; exit codes and human diagnostics | Write judgments while the app is running |
| `schema.py` | Dataclasses (`Pair`, `Response`, `Judgment`, `Presentation`), field order, canonical serialization, `SCHEMA_VERSION` | Import any other project module except `errors` |
| `storage.py` | `sha256_file`, `append_line_fsync`, `atomic_rewrite` (temp + `os.replace` + retry) | Import domain types |
| `paths.py` | `RunPaths` (run dir, pairs, manifest, judgments, exports), env resolution (`PREFLAB_RUN_DIR`) | Hard-code repo-relative paths in domain code |
| `scripts/generate_pairs.py` | Ollama generation, candidate pair construction, validate via `dataset.py` before publishing | Import Streamlit or service |

### Dependency Rules (enforce these)

1. `preflab` (everything under `src/preflab/`) **must not import `streamlit`**. Add a test that AST-scans the package for `import streamlit` / `from streamlit` and fails on a match.
2. Only `app.py` imports `streamlit`. Only `cli.py` imports `argparse`. Only `scripts/` talks to Ollama.
3. Adapters call `service`; they do not import `judgments.py` or `storage.py` directly.
4. Domain modules receive a `RunPaths` object; they never resolve paths from CWD or environment themselves.
5. `pairs.jsonl` is read-only after run creation. There is no writer function for it in the package; only `manifest.init_run` copies bytes during run creation.

## Recommended Project Structure

```
preflab/
├── pyproject.toml              # uv-managed; requires-python = ">=3.12,<3.13"
├── uv.lock
├── .python-version             # 3.12
├── app.py                      # Streamlit entry: streamlit run app.py
├── README.md
├── docs/
│   ├── DATA-CONTRACT.md        # schema, enums, canonicalization, versioning
│   └── RUNBOOK.md              # init → annotate → undo → export → validate
├── data/
│   ├── pairs.jsonl             # generator output; source for a new run
│   └── run/                    # default run bundle (created by init/first launch)
│       ├── pairs.jsonl         # immutable snapshot, hash pinned in run.json
│       ├── run.json            # write-once manifest (commit marker)
│       ├── judgments.jsonl     # append-only ledger
│       └── exports/
│           ├── judgments.jsonl
│           ├── judgments.csv
│           ├── train.jsonl
│           └── export_meta.json
├── scripts/
│   └── generate_pairs.py       # Ollama generation; separate from annotation
├── src/preflab/
│   ├── __init__.py             # __version__
│   ├── errors.py               # PreflabError hierarchy
│   ├── schema.py
│   ├── storage.py
│   ├── paths.py
│   ├── dataset.py
│   ├── presentation.py
│   ├── judgments.py
│   ├── manifest.py
│   ├── service.py
│   ├── export.py
│   └── cli.py
└── tests/
    ├── conftest.py             # run_dir fixture, sample corpus, crash helpers
    ├── fixtures/
    │   ├── pairs_small.jsonl
    │   └── judgments_small.jsonl
    ├── golden/                 # byte-exact expected exports
    ├── test_schema.py
    ├── test_dataset.py
    ├── test_presentation.py
    ├── test_judgments.py       # append/undo/repair/crash injection
    ├── test_manifest.py
    ├── test_service.py
    ├── test_export.py
    ├── test_cli.py
    └── test_app.py             # AppTest
```

### Structure Rationale

- **`src/` layout:** prevents accidental imports of the uninstalled package from the repo root and makes `uv sync` the single setup step. `streamlit run app.py` works because the project is installed in editable mode.
- **Root `app.py`:** Streamlit's documented entrypoint; keeps the UI adapter visible and small, and makes `AppTest.from_file("app.py")` trivial.
- **`data/run/` bundle:** the run is self-contained. Copying `pairs.jsonl` into the run directory eliminates the "which input file was this judged against?" question; moving/archiving the run moves everything needed. At 60 pairs the duplicate file is negligible.
- **One module per approved component:** loader → `dataset.py`, presentation engine → `presentation.py`, judgment manager → `judgments.py`, export/validation → `export.py`, UI → `app.py`. `manifest.py` and `storage.py` are the infrastructure the judgment manager depends on.
- **`service.py` is the seam that makes AppTest bearable:** the Streamlit adapter stays under ~150 lines because every decision lives in a service function testable without Streamlit.

## Architectural Patterns

### Pattern 1: Functional core, imperative shell

**What:** Domain rules and file protocols live in pure functions/classes; adapters only translate inputs and outputs.
**When to use:** Always here. This is what makes "each component independently testable" true rather than aspirational.
**Trade-offs:** Slightly more modules than a single `app.py`; in exchange, 90% of tests run in milliseconds without Streamlit and UI tests stay shallow.

```python
# app.py (adapter): no business logic
view = service.open_run(paths)
if view.blocked:
    st.error(view.blocked.message)
    st.stop()

item = view.item
with st.form(key=f"judge:{item.pair_id}"):
    choice = st.radio("Which response is better?", ["A", "B", "Tie", "Both bad"])
    reason = st.text_area("Why? (≥30 characters)")
    submitted = st.form_submit_button("Submit judgment")

if submitted:
    outcome = service.submit(paths, item.pair_id, slot=choice, reason=reason)
    st.session_state["flash"] = outcome.message
    if outcome.ok:
        st.rerun()          # next run re-derives the next item from disk
    else:
        st.error(outcome.message)   # widget keys unchanged → draft preserved
```

### Pattern 2: Run bundle + manifest-as-commit-marker

**What:** `init_run` copies `pairs.jsonl` into the run directory, fsyncs it, then writes `run.json` last as the commit marker. A run exists iff a valid `run.json` exists. The manifest stores the SHA-256 and byte size of the copied pairs file, the seed, `run_id`, schema versions, and creation time.
**When to use:** Run creation, exports, and any multi-file artifact. The same "data files first, metadata last" rule makes crash recovery trivial: if the metadata file is absent, the artifact is incomplete and can be regenerated.
**Trade-offs:** A second copy of the input; an extra verification step. Both are cheap and buy provenance.

```json
{
  "schema_version": 1,
  "run_id": "run-20261212-a1b2c3",
  "created_at": "2026-12-12T18:04:11Z",
  "annotator_id": "local",
  "seed": 2874431901,
  "pairs": {
    "path": "pairs.jsonl",
    "sha256": "9f2c…",
    "bytes": 48213,
    "count": 60
  },
  "judgment_schema_version": 1,
  "app_version": "0.1.0"
}
```

### Pattern 3: Deterministic presentation, resolved once

**What:** Pair order and side order are pure functions of `(seed, pair_id)`. The seed is pinned in `run.json`; no RNG state is stored or advanced. The word "randomized" means "unpredictable to the annotator", not "different on every rerun".
**When to use:** Every presentation. A rerun caused by a widget interaction, a browser refresh, or a server restart must show the same pair in the same orientation until a judgment is committed.
**Trade-offs:** Slightly more code than `random.random()`; prevents a whole class of bugs (side flipping mid-answer, unstable AppTest results, draft/decision mismatch).

```python
# presentation.py — domain-separated hashes avoid correlated order/side permutations
import hashlib

def _rank(seed: int, pair_id: str, domain: str) -> bytes:
    return hashlib.sha256(f"{seed}:{domain}:{pair_id}".encode()).digest()

def ordered_pair_ids(pair_ids: list[str], seed: int) -> list[str]:
    return sorted(pair_ids, key=lambda pid: _rank(seed, pid, "order"))

def display_order(pair_id: str, seed: int) -> dict[str, str]:
    first = "response_1" if _rank(seed, pair_id, "side")[0] & 1 == 0 else "response_2"
    second = "response_2" if first == "response_1" else "response_1"
    return {"a": first, "b": second}

def resolve_choice(slot: str, order: dict[str, str]) -> str:
    if slot in ("A", "B"):
        return order[slot.lower()]
    return {"Tie": "tie", "Both bad": "both_bad"}[slot]
```

### Pattern 4: Derived state, no pointers

**What:** The judged set, progress, and next item are recomputed from `judgments.jsonl` on every script run. `st.session_state` holds only ephemeral flashes/confirmation flags. The current pair is not pinned anywhere.
**When to use:** A single-writer, small-dataset tool where correctness matters more than microseconds.
**Trade-offs:** O(n) reads per rerun (irrelevant at 60–10,000 judgments). If the ledger ever exceeds ~10 MB, add a cache keyed by `(mtime_ns, size)` rather than introducing a pointer.

### Pattern 5: Write-new-then-replace for every rewrite

**What:** Appends write a single line + `\n`, flush, `os.fsync`, close. Undo and tail repair write the full new content to a uniquely named temp file in the same directory, fsync it, close it, then `os.replace(tmp, target)` with a bounded Windows retry. Never truncate the target in place.
**When to use:** `judgments.jsonl`, `run.json`, export files.
**Trade-offs:** O(file size) per undo; at 50–60 judgments this is microseconds. Event sourcing would avoid the rewrite but was explicitly deferred.

## Data Flow

### Startup / Resume Flow

```
app.py
  └─ paths.resolve_run()                    # PREFLAB_RUN_DIR or data/run
  └─ service.open_run(paths)
       ├─ manifest.load_and_verify()         # run.json exists? hash(pairs) == pinned?
       ├─ dataset.load_pairs(run/pairs.jsonl)# strict parse, schema + duplicate checks
       ├─ judgments.read_ledger(run/judgments.jsonl, repair_tail=True)
       │     ├─ validate every complete line (schema, run_id, pair_id exists,
       │     │   display_order is a 2-permutation, choice valid, reason valid)
       │     ├─ repair only a truncated final fragment (atomic rewrite)
       │     └─ return Ledger(judged_ids, count, last_record)
       └─ presentation.next_unjudged(pairs, ledger.judged_ids, seed)
             └─ first pid in seeded permutation not in judged_ids
  └─ render view: item | completion | blocked(reason)
```

Every rerun executes this flow. It is intentionally cheap: 60 pairs and ≤60 judgments are a few KB. The UI displays a blocking error (not a traceback) for hash mismatch, missing manifest with non-empty judgments, or invalid records, and disables the form.

### Judgment Commit Flow

```
form submit (slot ∈ {A,B,Tie,Both bad}, reason text)
  └─ service.submit(paths, pair_id, slot, reason)
       ├─ validate reason: ≥30 chars after strip, not in generic blocklist
       ├─ validate slot
       ├─ duplicate guard: pair_id already in ledger → outcome "already_judged"
       ├─ build Judgment:
       │     choice        = presentation.resolve_choice(slot, display_order)   ← mapping
       │     display_order = {"a": "response_2", "b": "response_1"}             ← recorded
       │     reason, created_at (UTC Z), judgment_id, run_id, schema_version
       ├─ judgments.append(record): one canonical JSON line + "\n", flush, fsync
       └─ return SubmitOutcome(ok, code, message)
  └─ app: flash message; st.rerun() on success
```

**Where `display_order` mapping happens — exactly two functions:**

1. `presentation.display_order(pair_id, seed)` decides which canonical response occupies slot A and slot B before rendering.
2. `presentation.resolve_choice(slot, order)` converts the clicked slot into the canonical choice at commit time.

Persistence stores both `choice` (canonical: `response_1` / `response_2` / `tie` / `both_bad`) and `display_order` (provenance). The export reads `choice` only and never re-maps slots. The UI never sees model names (blinding), and the export never sees "A"/"B".

Why canonical choice rather than slot choice: storing `"a"` forces every consumer to remember whether `"a"` meant response 1 or 2. One forgotten mapping silently inverts a label in a reward-model dataset. Canonical labels make the training export mechanically correct; `display_order` preserves position-bias analysis.

### Undo Flow

```
undo button (+ confirmation)
  └─ service.undo(paths)
       ├─ ledger empty? → outcome "nothing_to_undo"
       ├─ read judgments bytes; locate start offset of last line
       ├─ storage.atomic_rewrite(target, prefix_bytes)
       │     ├─ write .judgments.jsonl.tmp-<uuid> in the same directory
       │     ├─ flush + os.fsync + close
       │     ├─ os.replace(tmp, judgments.jsonl)  [bounded retry on PermissionError]
       │     └─ on failure: delete temp, raise StoreError; target untouched
       └─ return UndoOutcome(removed_record)
  └─ next rerun: the removed pair is now the first unjudged in permutation order
```

The removal rule is "last line in file order", not "max timestamp" (timestamps can tie at second resolution). Because judgments are appended in permutation order, removing the last line always makes that pair the next item again.

### Export Flow

```
cli export (or app button → service.export)
  ├─ manifest.verify() + dataset.load_pairs(strict) + judgments.load(validate)
  ├─ project records:
  │     canonical JSONL — all judgments, canonical field order
  │     CSV             — flattened, all judgments (Excel-friendly encoding)
  │     train JSONL     — join pairs + judgments; {prompt, chosen, rejected, ...};
  │                       exclude tie and both_bad; one row per decisive judgment
  ├─ write data files (atomic replace)
  └─ write export_meta.json LAST (counts, exclusions, hashes, source manifest)
```

`export_meta.json` is the commit marker: if it is missing, the export is incomplete and must be regenerated. The training export is a join, never a second stored dataset.

## State Ownership

| State | Owner | Location | Lifetime | Rebuildable? |
|-------|-------|----------|----------|--------------|
| Input corpus snapshot | Run bundle | `run/pairs.jsonl` | Immutable after init | Copied from `data/pairs.jsonl` at init |
| Run identity, seed, versions, pairs hash | Manifest | `run/run.json` | Write-once | Only by creating a new run |
| Judgments | Ledger | `run/judgments.jsonl` | Append-only (undo removes last line) | No — this is the product |
| Judged ID set, progress, last record | Derived | Memory | Per script run | Yes, from ledger |
| Current pair, display order | Derived | Memory | Per script run | Yes, from `(seed, judged set)` |
| Form draft (choice/reason) | Streamlit widget state | Session | Until submit or session end | No; unsubmitted drafts are allowed to be lost |
| Flash message / undo confirmation | `st.session_state` | Session | Next rerun | Yes, cosmetic only |
| Exports | Derived artifacts | `run/exports/` | Regenerable | Yes, from run bundle |
| Optional parse cache | Adapter | Memory | Process | Yes, keyed by file signature |

Rules:

- **Never** store judged IDs, the current pair ID, or an index pointer in `st.session_state`. They are derivable and would become a second source of truth.
- **Never** store the manifest contents in session state. Re-read `run.json` per run; it is tiny and is the integrity authority.
- Widget keys are namespaced by `pair_id` (`key=f"choice:{pair_id}"`, `key=f"reason:{pair_id}"`). Streamlit deletes widget state for widgets that are not rendered, so committing and moving to a new pair naturally discards the old draft. Namespacing also prevents a stale draft from leaking onto the next pair.
- Do not use `st.cache_data` for judgments in v1; after undo or an external repair, a cached ledger is wrong. If caching is added later, key it on `(path, mtime_ns, size)` and invalidate on every mutation.

## Session and Resume Model

**Algorithm:** `next = first(pair_id for pair_id in seeded_permutation(pairs, seed) if pair_id not in judged_ids)`.

**Why filtering judged IDs beats an index pointer:**

| Failure mode | Filtering judged IDs | Index pointer |
|--------------|----------------------|---------------|
| Browser refresh / server restart | Recomputed correctly | Pointer may be in ephemeral state and lost |
| Undo | Removed pair automatically becomes next | Pointer must be decremented; can drift |
| Crash between write and pointer update | Self-heals; the written judgment is seen | Pointer stale → duplicate or skipped pair |
| Hand-edited / merged judgments file | Self-heals | Pointer silently wrong |
| Duplicate judgment attempt | Duplicate guard rejects; pair already judged | Pointer may re-present a judged pair |
| Cost | O(n) scan at n ≤ thousands | O(1), irrelevant at this scale |

The pointer is optimization for a problem this project does not have, at the cost of a second source of truth. The filter is idempotent and requires zero recovery code.

**Multi-tab reality:** Streamlit runs each browser session's script in its own thread within one server process. Two tabs can both show the same pair. The first submit wins; the second receives `already_judged` and reruns to the next pair. `display_order` is stored per record, so both tabs agree on orientation. Protect the small critical sections (append/undo/tail repair) with one process-level `threading.RLock` in `storage.py`. Do not build a cross-process lock; the single-writer invariant is documented and enforced by convention: only the Streamlit process writes judgments.

## Persistence and Integrity

### Manifest and Hash Guard

- Hash the **exact bytes** of `run/pairs.jsonl` (streamed SHA-256) and store size + hex in `run.json`. Verify size first (fast reject), then hash, on every app open and every CLI command that touches the run.
- Mismatch → hard block. Render the expected/actual hash and remediation (`restore the file`, or `create a new run from the intended input`). Never auto-repair, never continue in read-only mode that allows more judgments.
- Manifest missing but judgments non-empty → refuse (unknown provenance). Offer explicit `init --adopt` only with a printed hash and a confirmation flag.
- `pairs.jsonl` is never rewritten after init. Because the manifest pins bytes, any normalization/reformatting changes the hash and invalidates the run.

### Append Protocol (default online path)

1. Read the ledger fully and validate it; repair a truncated final fragment first if present.
2. Duplicate guard: reject if `pair_id` is already judged.
3. Serialize the record in schema field order; UTF-8; compact separators; `ensure_ascii=False`; one line ending `\n`.
4. Open `judgments.jsonl` in append mode (`"a"`, `encoding="utf-8"`, `newline="\n"`), write the line in one call, `flush()`, `os.fsync(fileno())`, close with `with`.
5. If fsync raises, the line may or may not be durable. Do **not** delete it. Report failure; on the next run the ledger is re-read and the duplicate guard resolves the ambiguity (already judged → treat as recorded).
6. Never hold the judgments file open across reruns.

On Windows `os.fsync` maps to the C runtime `_commit`, which calls `FlushFileBuffers`; it requires a descriptor open for writing (HIGH confidence, Python docs + Microsoft). One fsync per judgment is trivially affordable at 50–60 judgments.

### Undo Protocol and Crash Windows

Temp file must be in the **same directory** as the target (same volume is required by `MoveFileExW`; a system-temp file can land on another volume). Use a unique name that is ignored by readers: `.judgments.jsonl.tmp-<uuid4hex>`.

| Crash point | On-disk state | Recovery |
|-------------|---------------|----------|
| During temp write | Original intact; orphan temp fragment | Ignore/log orphan; a new attempt uses a new temp name |
| After temp fsync, before replace | Original intact; complete orphan temp | Ignore; deterministic new temp supersedes it |
| During `os.replace` | Either old or new complete file (the temp is already fully written) | Load whichever exists; both are valid prefixes |
| After replace, before UI rerun | New file; UI shows stale count | Next rerun rebuilds from disk |
| `os.replace` raises (Windows lock) | Original intact; temp complete | Bounded retry, then surface `StoreError`; target untouched |

Never delete the target before replacing it. That creates a window with no ledger and makes recovery ambiguous.

### Windows-Specific Caveats (verified)

- **Open handles block replacement.** `os.replace` uses `MoveFileExW(..., MOVEFILE_REPLACE_EXISTING)`. Python's `open()` on Windows requests read/write sharing but **not** delete sharing, and CPython's tracker notes that existing opens of the destination are not allowed even when they share delete access. Any reader — a second thread, an editor, antivirus/indexer — can produce `PermissionError [WinError 5]`. (HIGH confidence: CPython issue 90161 comment; multiple 2025–2026 bug reports reproduce it.)
- **Mitigation:** read fully and close before rewriting; never return lazy generators that keep the file open; retry `os.replace` on `PermissionError` only, Windows only, bounded (e.g. 5 attempts with 50 ms linear backoff). Retry helps with transient AV/indexer locks; it cannot help a handle held for the process lifetime, so surface a clear error after the budget.
- **Same volume:** temp file in the target directory, not `%TEMP%`.
- **Read-only destination:** `MoveFileExW` refuses read-only files. Do not set read-only attributes on the ledger; if found, fail with a clear message.
- **No directory fsync:** `os.open(dir)` is not usable on Windows, so the POSIX "fsync the directory after rename" step is unavailable. On Windows, rely on `os.replace` after fsyncing the temp file; do not attempt a directory fsync. (MEDIUM confidence; universally reported, not explicitly documented.)
- **fsync needs a writable handle:** do not re-open files `O_RDONLY` just to fsync them.
- **Atomicity nuance:** Python documents rename atomicity as a POSIX requirement. On NTFS, replacement of a fully written temp file does not produce a half-written target, but strict power-loss durability of the rename itself is weaker than POSIX+dir-fsync. Treat "crash-safe" as "the target is always a complete old or complete new file", not as a power-loss guarantee.

### Truncated-Line Recovery

- A crash mid-append can leave a final fragment without `\n`. Before any append, inspect the last byte.
- If the file does not end with `\n`: try to parse the final fragment. If it parses as a complete judgment, accept it and normalize by rewriting with the missing newline. If it does not parse, drop only that fragment via atomic rewrite.
- A **complete-looking but invalid line in the middle** (bad JSON, unknown schema, invalid reason, duplicate `pair_id`, unknown `pair_id`, bad `display_order`) is a hard error with line number. Never silently skip it; silent skipping turns corruption into plausible-looking data.
- Tail repair itself uses the undo atomic-rewrite path, with the same Windows retry rules.

### Single-Writer Model

- One Streamlit server process, one annotator. Within the process, a `threading.RLock` serializes append/undo/repair across session threads.
- The CLI never writes judgments. It may `init` (before annotation) and `export` (different files). This removes the only realistic cross-process conflict.
- A lock file / PID file is deferred. It adds stale-lock recovery and Streamlit lifecycle complexity for a risk the workflow already excludes.

## Testing Architecture

### Seams

| Seam | Test style | What it proves |
|------|-----------|----------------|
| `schema` serde | Pure unit + golden strings | Field order, enum handling, versioning, UTF-8 |
| `dataset` | Pure unit with raw JSONL fixtures | Valid parse, duplicate IDs, every line-error path |
| `presentation` | Pure unit, fixed seed | Determinism, permutation validity, side mapping, undo re-presentation |
| `judgments` | Pure unit + tmp_path | Append bytes, fsync called, duplicate guard, undo prefix, tail repair, crash injection |
| `manifest` | Pure unit + tmp_path | Hash pinning, write-once, commit-marker ordering, mismatch block |
| `service` | Integration test against a temp run bundle | Full lifecycle without Streamlit: open → submit → reload → undo → complete |
| `app.py` | AppTest | Widget wiring, form behavior, blocked states, flash/rerun |
| `cli` | Call `main([...])` in-process, `capsys` | Exit codes, diagnostics, exported files |
| Exports | Golden byte comparison | The data contract does not drift silently |

### Pure-Core Tests

- `tmp_path` run bundles built by `manifest.init_run` (for lifecycle tests) and by raw fixture files (for parser contract tests). Both are needed: constructors keep tests readable; raw fixtures lock the wire format.
- Inject `seed`, `now()` (UTC), and `judgment_id` factory into service/store functions. Do not monkeypatch `datetime` globally.
- Crash injection: monkeypatch `os.replace` to raise `PermissionError` N times, then succeed; assert retry, target untouched on final failure, temp cleaned. Truncate the ledger mid-line; assert repair drops only the fragment. Append a corrupt complete line; assert a hard error with the line number.
- Assert fsync is exercised by wrapping `storage`'s fsync call; one such test is enough.
- Enforce the dependency rule with an AST scan over `src/preflab` for `streamlit` imports.
- Keep golden export files checked in. Regenerate only via an explicit flag/target and review the diff.

### Streamlit AppTest

Verified current behavior (Streamlit docs, 1.6x):

- `AppTest.from_file("app.py", default_timeout=10).run()` runs in-process, headless. Default timeout is 3 s; raise it because fsync and imports can exceed it on a cold Windows machine.
- You must call `.run()` explicitly after every simulated interaction.
- Form widgets do not rerun the script until the submit button is clicked; the submit button is accessible via `at.button`/`at.form_submit_button`.
- Widgets that are not rendered on a run lose their session state. This is why pair-derived keys are safe and why `clear_on_submit` is unnecessary: after a successful submit the next pair uses different keys. Avoid `clear_on_submit=True` anyway, because a validation failure would erase the annotator's reason.
- Custom components and iframes are not supported by AppTest — irrelevant here because the UI uses only core widgets.
- AppTest always performs a full script rerun, even for fragments; do not use fragments for correctness-critical state.

Test isolation:

- `app.py` resolves the run directory through `paths.resolve_run()`, which honors `PREFLAB_RUN_DIR`. Tests use `monkeypatch.setenv("PREFLAB_RUN_DIR", str(tmp_path / "run"))`; never the repo's `data/run`.
- App module-level code must do nothing but define functions/constants and call `main()`. All disk access happens inside `main()` so a test can control the environment first.
- A fresh `AppTest` instance per test gives a fresh session; `.session_state` assignments are visible to the app and are useful to simulate a flash, but do not use them to fake judgments.
- AppTest flow to cover: initial render; short reason → error and no file growth; valid submit → one line appended and next prompt shown; undo → line count decreases and pair returns; restart (new AppTest) → resume at correct pair; manifest mismatch → blocking error and no form; all judged → completion view.

### What Not to Test Through AppTest

- Hash computation, JSON canonicalization, permission retries, crash windows, export joins. These belong to core tests; AppTest should only prove the adapter wires widgets to service calls.

## Build Order Implications

The five vertical phases map cleanly onto this structure. Each phase adds a core module plus its adapter wiring; no phase requires a layering change.

| Phase | Architecture work | Exit criteria | Notes |
|-------|-------------------|---------------|-------|
| **1. Thin slice** | `schema`, `storage` (append+fsync), `dataset`, `presentation`, `judgments` (append only), `service`, minimal `app.py`; `src/` scaffold, fixtures | One judgment appended through the UI from a 2–3 pair fixture; valid next pair shown; core tests for load/present/append; AppTest happy path | Hard-code paths via `RunPaths` from day one even if env resolution is stubbed. Do not build undo/manifest yet. |
| **2. Trustworthy lifecycle** | `manifest` + run init and hash guard; judgment validation; duplicate guard; tail repair; undo atomic rewrite + Windows retry; resume; process lock; blocked-state UI | Kill/restart resumes exactly; undo restores the pair; double-submit produces one line; truncated tail self-heals; hash mismatch blocks; crash-injection tests pass | Highest-risk phase. Freeze the file protocol here before adding surface area. |
| **3. Dataset factory + exports** | `scripts/generate_pairs.py`, loader hardening (duplicate diagnostics), `export` (canonical JSONL/CSV/train/meta), `cli` validate/export, golden tests | 60 valid pairs generated from two model families; exports byte-stable; `validate` catches tampering and referential errors; training export excludes tie/both_bad | Generation stays outside Streamlit; it only shares the schema/validator. |
| **4. Polish + docs** | Progress/clipboard UX, reason quality UX, completion/empty/error states, `DATA-CONTRACT.md`, `RUNBOOK.md`, screenshots | Fresh-clone runbook works; UI surfaces progress and label distribution; docs match schema exactly | No new core modules; if a new rule appears, it goes into core first. |
| **5. Annotation run + release** | `preflab freeze`/archive flow if needed; final export + validate; release notes | ≥50 judgments collected; manifest/export hashes recorded; v1 tagged with validation output | Architecture is frozen; this phase is operational and must not change the data contract. |

Ordering rationale: phase 1 proves the vertical path with throwaway-level durability; phase 2 makes that path trustworthy before a single real judgment exists. Doing manifest/undo earlier would slow the thin slice; doing them later risks collecting data under a protocol that changes underneath it. Exports (phase 3) depend on a stable ledger, so they come after phase 2. Real annotation (phase 5) comes last because there is exactly one chance to collect the dataset cleanly.

## Highest-Risk Boundary

**The commit/undo boundary between the Streamlit adapter and the judgment store is the highest-risk boundary in the system.** It combines three hazards that no other boundary has together:

1. **Irreversible data loss:** a bad append or undo rewrite can destroy the only copy of judgments.
2. **Rerun lifecycle:** Streamlit can execute the script multiple times per click sequence, in multiple session threads; a naive adapter can double-append, act on a stale pair, or lose form state.
3. **Windows handle semantics:** `os.replace` fails while any reader holds the target; undo is exactly the operation that rewrites it.

This boundary is riskier than the pairs-generation boundary because generation errors are caught before annotation begins by the loader, while persistence errors happen after real human effort and are unrecoverable.

**How to isolate it:**

- Make the adapter dumb: one call to `service.submit(...)` or `service.undo()`, then render the returned outcome. No branching on files, no direct writes.
- Make mutations all-or-nothing and idempotent: duplicate guard on `pair_id`; append writes one line; undo writes temp then replaces; every failure leaves the original file intact.
- Test the protocol without Streamlit: append/undo/repair against `tmp_path`, including injected `PermissionError` and truncated bytes. Then use one AppTest path to prove the adapter calls it correctly.
- Add a contract test for the full cycle: `open → submit → reopen (new service call) → undo → reopen` and assert the ledger contents at each step.
- Keep `display_order` and reason validation inside core so the adapter cannot bypass them.
- Freeze this protocol in phase 2 with tests before building exports or polish.

A secondary risk boundary is **pairs.jsonl between the Ollama generator and the loader**. It is isolated by the same principle: the generator must validate with `dataset.py` before publishing, the run copies bytes once, and the manifest makes later drift a loud failure rather than a silent label corruption.

## Scaling Considerations

This is not a user-scaling system; the axis that matters is dataset size.

| Scale | Architecture impact |
|-------|---------------------|
| 60 pairs / 50 judgments (target) | Re-read and re-hash everything on every rerun. Undo rewrites a few KB. Zero caching. |
| ~10k pairs / judgments | Re-read per rerun still tens of milliseconds; undo rewrite of a few MB is fine. Add an optional ledger cache keyed by `(mtime_ns, size)` if UI latency is noticeable. |
| ~100k+ pairs / judgments | Undo-by-rewrite becomes the first real bottleneck (rewriting tens of MB per undo). That is the point to reconsider event-sourced undo (append a `retract` record) — explicitly out of scope for v1. |

Scaling priorities: (1) keep the ledger read fast enough for reruns via a signature-keyed cache; (2) revisit undo strategy only if the ledger grows by orders of magnitude; (3) never introduce a database merely for scale — the JSONL contract is the product.

## Anti-Patterns

### Anti-Pattern 1: Streamlit owns domain state

**What people do:** Keep `st.session_state["judged"]`, `st.session_state["index"]`, or the current pair in session state as the authority.
**Why it's wrong:** A browser refresh, server restart, or second tab diverges from disk; resume and undo become guesswork. Widget state is also deleted when a widget is not rendered.
**Do this instead:** Derive judged set, progress, and next pair from files every run; keep only cosmetic flashes in session state.

### Anti-Pattern 2: Index pointer for resume

**What people do:** Persist `next_index` in the manifest/session and increment it.
**Why it's wrong:** It is a second source of truth that desynchronizes on undo, crash, or manual file edits; it can skip or duplicate pairs.
**Do this instead:** First unjudged pair in a seeded permutation. O(n) at this scale.

### Anti-Pattern 3: In-place rewrite of the ledger

**What people do:** `path.write_text(prefix)` or truncate-then-write for undo.
**Why it's wrong:** A crash between truncate and write leaves no valid ledger; Windows readers see a partially written file.
**Do this instead:** Complete temp file in the same directory + fsync + `os.replace` with bounded retry.

### Anti-Pattern 4: Randomize orientation on every render

**What people do:** `random.shuffle([left, right])` inside the render path.
**Why it's wrong:** Any rerun flips the sides under the annotator; the recorded `display_order` no longer matches what was seen; AppTest becomes nondeterministic.
**Do this instead:** Derive orientation from `(seed, pair_id)` so it is stable until committed.

### Anti-Pattern 5: Store slot choice as the canonical label

**What people do:** Persist `choice: "a"` and expect export to map later.
**Why it's wrong:** One consumer eventually forgets the mapping or applies the current pair's mapping to an old record; labels silently invert.
**Do this instead:** Persist canonical `response_1`/`response_2` + the recorded `display_order` mapping.

### Anti-Pattern 6: Keep the ledger open across reruns

**What people do:** Module-level file handles or lazy line iterators.
**Why it's wrong:** On Windows, the open handle makes `os.replace` fail with `WinError 5`; the undo path then fails exactly when it is needed.
**Do this instead:** Read bytes fully, close, parse; open for append only for the duration of one write.

### Anti-Pattern 7: Silent corruption tolerance

**What people do:** `except Exception: continue` while loading judgments.
**Why it's wrong:** A malformed complete line gets skipped, the pair looks unjudged, and the annotator re-judges it; the dataset now has conflicting labels and no error trail.
**Do this instead:** Repair only a truncated final fragment; hard-fail on any complete but invalid line with its line number.

### Anti-Pattern 8: Fat `app.py`

**What people do:** Put validation, serialization, hashing, and export logic in Streamlit callbacks.
**Why it's wrong:** Every rule becomes testable only through the UI framework; the CLI/export cannot reuse it; the rerun lifecycle leaks into business logic.
**Do this instead:** Thin adapter + `service`/domain modules; AppTest only verifies wiring.

## Integration Points

### External Services

| Service | Integration pattern | Notes |
|---------|---------------------|-------|
| Ollama (local models) | `scripts/generate_pairs.py` writes candidate `pairs.jsonl`, validates via `dataset.py`, then publishes | Generation is not part of the app process; no network calls from Streamlit |
| Streamlit runtime | `streamlit run app.py`; AppTest in pytest | Script reruns on every interaction; forms batch input; use `PREFLAB_RUN_DIR` for isolation |
| Windows filesystem | `storage.py` only | Same-directory temp files, fsync, bounded replace retry, no directory fsync |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `app.py` ↔ `service` | Function calls with explicit `RunPaths`; result/view-model objects | The only UI-facing API; no exceptions for expected outcomes |
| `service` ↔ domain | Direct calls; `IntegrityError` for true corruption | Service maps validation failures to outcomes; corruption blocks the app |
| `judgments` ↔ `storage` | Byte-level primitives (`append_line_fsync`, `atomic_rewrite`, `sha256_file`) | Storage knows nothing about judgment semantics |
| `cli` ↔ `service`/`export` | Direct calls; argparse exit codes | CLI is read-only for judgments |
| `scripts/generate_pairs` ↔ `dataset` | Validator call before publish | Same schema as the app; no drift |

## Sources

- Streamlit docs — Session State and widget lifecycle (unrendered widgets lose state): https://docs.streamlit.io/develop/concepts/architecture/widget-behavior — HIGH (official, current)
- Streamlit docs — Forms batch widgets and rerun only on submit: https://docs.streamlit.io/develop/concepts/architecture/forms — HIGH
- Streamlit docs — App testing (`AppTest`, `default_timeout=3`, explicit `.run()`, form submit buttons): https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest and https://docs.streamlit.io/develop/concepts/app-testing/cheat-sheet — HIGH
- Streamlit docs — AppTest limitations (no custom components/iframes/charts): https://docs.streamlit.io/develop/concepts/app-testing/cheat-sheet#limitations — HIGH
- Python docs — `os.replace` (rename semantics, POSIX atomicity requirement): https://docs.python.org/3/library/os.html#os.replace — HIGH
- Python docs — `os.fsync` calls `_commit` on Windows; flush before fsync: https://docs.python.org/3/library/os.html#os.fsync — HIGH
- CPython issue 90161 — `MoveFileExW(MOVEFILE_REPLACE_EXISTING)`, destination open handles block replacement, same-volume requirement: https://github.com/python/cpython/issues/90161 — HIGH (maintainer/contributor analysis, corroborated by multiple 2025–2026 bug reports)
- Microsoft — `FlushFileBuffers` requires a writable handle and flushes to media: https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers — HIGH
- Windows atomic-replace retry practice (AV/indexer transient locks; bounded retry on `PermissionError`): community issue reports, e.g. https://github.com/aden-hive/hive/issues/7369 and https://github.com/jamesdchen/hpc-agent/issues/153 — MEDIUM (consistent, reproducible, but not vendor documentation)
- Architecture pattern (functional core / imperative shell, derived state over pointers): design judgment informed by the project constraints; MEDIUM confidence as a recommendation, HIGH as a fit for the stated single-writer/small-dataset requirements.

---

*Architecture research for: Preference Lab (local-first pairwise preference annotation)*
*Researched: 2026-12-12*
