# Preference Lab

## What This Is

Preference Lab is a local-first Streamlit application for collecting pairwise human preference judgments over AI-generated response pairs. It validates a structured input dataset, presents one comparison at a time, persists judgments as versioned JSONL, and exports a clean dataset for reward-model work. It is a miniature version of the human-feedback infrastructure used in RLHF, built as a weekend engineering project.

## Core Value

Every judgment must be captured, attributable, resumable, and exportable without data loss — the dataset is the product, not the UI.

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — greenfield; ship to validate)

### Active

<!-- Current scope. Building toward these. Full list lives in REQUIREMENTS.md. -->

- [ ] A local annotator can compare two responses to a prompt and submit a preference with a mandatory comparative reason
- [ ] Judgments persist in schema-versioned JSONL with randomized presentation, resume, undo, and progress tracking
- [ ] The system validates both datasets and exports canonical JSONL/CSV plus a self-contained training export
- [ ] The repo ships a 60-pair input dataset generated with distinct local Ollama models
- [ ] One annotator collects at least 50 judgments and releases a validated v1 dataset
- [ ] Tests and documentation make the data contract reproducible

### Out of Scope

<!-- Explicit boundaries. Includes reasoning to prevent re-adding. -->

- Reward-model training or evaluation — deferred to v2; v1 must produce the dataset first
- Multi-user authentication and permissions — single local annotator only
- Cloud database or remote backend — local JSONL is the storage contract
- Annotation marketplace or distributed queue — weekend-scale single-machine tool
- Integrated LLM generation inside Streamlit — generation is a separate script consuming/producing stable JSONL
- Complex analytics or dashboards — v1 needs progress and label distribution only
- Event-sourced audit history — revisit with multi-annotator support
- In-app active learning or model scoring — not needed to validate the annotation pipeline

## Context

- Pairs are generated separately with Ollama and consumed as a stable file. Installed models: `qwen3.5:4b`, `qwen2.5:7b`, `qwen2.5:3b`, `phi3:mini`. Prefer two distinct model families (qwen + phi) for genuine comparison diversity.
- Preference triples `(x, y_w, y_l)` are the training signal for pairwise reward modeling. Ties and `both_bad` are retained for analysis but excluded from the training export.
- A single annotator cannot measure inter-annotator agreement. A second independent annotator on overlapping pairs is a v2 experiment.
- Fifty judgments validate the data pipeline, not model generalization. Documentation must not manufacture accuracy claims from a tiny dataset.
- Weekend-scale project: each component should be testable in plain Python before the UI depends on it.
- Windows development environment: atomic file replacement must account for open file handles.
- The project is also a learning vehicle for JSONL persistence, data contracts, Streamlit rerun semantics, and annotation methodology.

## Constraints

- **Platform**: Local Streamlit app, Python pinned to 3.12 via uv — system Python 3.15 is too new for reliable Streamlit wheels.
- **Storage**: JSONL only, no database — keeps lineage inspectable and the data contract portable.
- **Dataset**: 60 input pairs, ≥50 judgments, single annotator — fixed target for the weekend milestone.
- **Immutability**: `pairs.jsonl` cannot change after annotation begins — a run manifest pins its SHA-256.
- **Timeline**: Weekend-scope MVP — no auth, cloud, training, or marketplace.
- **Quality**: Automated tests are a deliverable, not optional polish — a dataset is only as good as the process producing it.

## Key Decisions

<!-- Decisions that constrain future work. Add throughout project lifecycle. -->

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Local Streamlit + JSONL | Lowest-friction local UI with inspectable, portable data | — Pending |
| Canonical `choice` + recorded `display_order` | Randomization reduces position bias without corrupting labels | — Pending |
| Ties and `both_bad` allowed | Forcing a winner on equally poor answers creates noisy labels | — Pending |
| Reasons mandatory (≥30 chars, generic blocked) | A preference without rationale is weak training and analysis data | — Pending |
| Undo via temp file + `os.replace` | Simple and crash-safe at weekend scale; event sourcing deferred | — Pending |
| Manifest pins pairs SHA-256 | Detects dataset drift that would silently invalidate judgments | — Pending |
| Generation separated from annotation | Keeps the annotation system independent of model generation | — Pending |
| Normalized judgments (pair_id reference) | One source of truth; training export joins pairs + judgments | — Pending |
| pytest + headless AppTest | Data-layer correctness and UI flow are both verified | — Pending |
| Python 3.12 via uv | Avoids Streamlit incompatibility with system Python 3.15 | — Pending |
| Single annotator, no kappa in v1 | Agreement requires an independent second annotator | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-12 after initialization*
