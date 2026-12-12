# Walking Skeleton — Preference Lab

**Phase:** 1
**Generated:** 2026-12-12

## Capability Proven End-to-End

> A solo annotator launches the app from a clean checkout, sees one validated fixture pair rendered as blind A/B panels, records a reason-backed preference, and that judgment is durably appended to JSONL, reflected in progress, and still there — with the next unjudged pair shown — after a restart.

## Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Framework | Streamlit 1.68.0, single screen, no custom JS/components | One local annotator, one form; `AppTest` gives headless end-to-end coverage without a browser. |
| Runtime / env | Python 3.12 via uv 0.13.14+, `uv_build` backend, committed `uv.lock` | Pins interpreter and lockfile in one tool; system Python 3.15 is too new for reliable Streamlit wheels. |
| Data layer | Append-only `judgments.jsonl` + read-only `pairs.jsonl`, UTF-8/LF, no database | The dataset is the product; JSONL keeps lineage inspectable and the contract portable. |
| Schema | Pydantic v2 models (`Pair`, `Judgment`) with `extra="forbid"`, `frozen=True`, `SCHEMA_VERSION = 1` | Field-path validation errors make `file:line: field: message` diagnostics cheap and testable. |
| Module split | `app.py` is a two-line entrypoint importing `preflab.ui.main`; all data logic lives in `preflab.*` modules that never import Streamlit | Keeps the core testable without Streamlit and makes the adapter dumb. Only `preflab/ui.py` imports Streamlit. |
| Orientation | Fixed A-first in Phase 1: slot A = `response_a`, slot B = `response_b`; `display_order` recorded as `["a","b"]`; one `resolve_choice` function with a four-case truth-table test | Phase 2 can switch to seed-derived orientation without touching the form. |
| Persistence | Single-line append + `flush()` + `os.fsync()` before the UI confirms; malformed complete lines hard-fail with line numbers | Acknowledging a judgment that is not durable is worse than refusing the submission. |
| Configuration | `PREFLAB_DATA_DIR` read at call time (default `data`), never at import time | Lets `AppTest` isolate every test to `tmp_path`. |
| Deployment target | Local: `uv sync` then `uv run streamlit run app.py` (localhost only) | Local-first single-user tool; no cloud, auth, or API server. |
| Directory layout | `src/preflab/` package, `tests/` mirroring modules, `data/` for corpus and working ledger, root `app.py` and `pyproject.toml` | `src/` layout makes `uv sync` the single setup step and keeps imports honest. |

## Stack Touched in Phase 1

- [x] Project scaffold (uv, Python 3.12, Streamlit, Pydantic, ruff, pytest)
- [x] Screen — the single comparison screen renders from a real corpus
- [x] Data read — `pairs.jsonl` is parsed and validated through Pydantic
- [x] Data write — one schema-v1 judgment appended with flush + fsync
- [x] UI wired to the data layer — form submit calls `preflab.service.submit`, then reruns to the next pair
- [x] Local full-stack run command documented and exercised by tests: `uv sync`, `uv run streamlit run app.py`, `uv run pytest`

## Out of Scope (Deferred to Later Slices)

- Run manifest creation, raw-byte hash guard, drift blocking, truncated-tail repair (Phase 2)
- Seed-derived orientation and reversal (Phase 2)
- Undo with atomic rewrite and Windows retry (Phase 2)
- 30-character reason rule, generic-phrase blocklist, label-aware guidance (Phase 2)
- 60-pair Ollama generator, validation CLI, canonical/CSV/training exports (Phase 3)
- In-app guidelines, full completion state, post-run statistics, model reveal (Phase 4)
- Auth, multi-annotator support, cloud storage, dashboards, theming, mobile (out of scope for v1)
- Coverage fail-under gate (deferred to the Phase 4 quality gate)

## Subsequent Slice Plan

Each later phase adds one vertical slice on top of this skeleton without altering its architectural decisions:

- Phase 2: A trustworthy judgment lifecycle — manifest hash guard, seeded orientation, reason validation, resume hardening, atomic undo.
- Phase 3: The dataset factory — generated 60-pair corpus, validation CLI, reconciled JSONL/CSV/training exports.
- Phase 4: Product polish and docs — guidelines, completion state with statistics and model reveal, README and data contract.
- Phase 5: The annotation run and v1 release bundle with honest single-annotator provenance.
