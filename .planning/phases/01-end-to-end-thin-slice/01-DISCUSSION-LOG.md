# Phase 1: End-to-End Thin Slice - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-12
**Phase:** 1-End-to-End Thin Slice
**Areas discussed:** Comparison layout, Ordering & blindness, Judgment form

---

## Comparison layout

| Option | Description | Selected |
|--------|-------------|----------|
| Side-by-side | Equal-width columns, prompt above. Best for direct comparison and matches the research recommendation; assumes desktop. | ✓ |
| Stacked vertical | Response 1 above Response 2. Better for very long text, but comparison requires scrolling back and forth. | |
| Tabs | One response visible at a time. Saves space but forces memory and weakens comparison. | |
| You decide | Pick the layout that best fits the research and the annotator workflow. | |

**User's choice:** Side-by-side
**Notes:** Prompt pinned above the panels.

| Option | Description | Selected |
|--------|-------------|----------|
| Markdown, no HTML | Render Markdown with raw HTML disabled: lists, emphasis, and code fences display well, and model text cannot inject HTML. | ✓ |
| Plain text | Show the exact text in a monospace preformatted block. Safest for judging raw output, but code and lists look unpolished. | |
| Markdown + raw toggle | Render Markdown by default with a toggle for the exact raw text. More faithful, adds UI complexity. | |

**User's choice:** Markdown, no HTML

| Option | Description | Selected |
|--------|-------------|----------|
| Fixed-height scroll | Equal-height panels with their own scrollbars. Prompt and judgment form stay visible; good for long, uneven answers. | ✓ |
| Full page scroll | Panels grow to fit the full response and the page scrolls. Natural reading, but long answers push the form far down. | |
| Preview + expand | Show a clamped preview with a "show full response" expander. Compact, but hides content by default. | |

**User's choice:** Fixed-height scroll

---

## Ordering & blindness

| Option | Description | Selected |
|--------|-------------|----------|
| Fixed A-first now | Always show response_a in slot 1 and record display_order ["a","b"]. Phase 2 swaps in the seed-derived orientation plus the truth-table test. Keeps Phase 1 scope clean and avoids untested randomization. | ✓ |
| Seeded random now | Implement seed + pair_id derivation immediately, record display_order, and defer only the truth-table/crash tests to Phase 2. Earlier bias protection, more Phase 1 surface. | |
| Unseeded shuffle | Shuffle per render without a seed. Cheapest, but the order changes on every Streamlit rerun — the exact pitfall research warns about. | |

**User's choice:** Fixed A-first now

| Option | Description | Selected |
|--------|-------------|----------|
| Only at completion | Model names stay hidden for the entire run and appear only with the post-run statistics in Phase 4. Prevents anchoring on model reputation. | ✓ |
| After each submit | Reveal model names immediately after each submission. Helpful feedback, but later judgments can be influenced by earlier reveals. | |
| Never in v1 | Never show model names in v1; provenance stays in the data files only. | |

**User's choice:** Only at completion

| Option | Description | Selected |
|--------|-------------|----------|
| Response 1 / 2 | Neutral slot names that cannot be confused with the stored a/b identity; display_order does the mapping. | |
| A / B | Familiar, but when order is reversed, screen "A" is not response_a — the exact inversion risk research flags. | ✓ |
| Left / Right | Spatial labels. Fine on desktop, but brittle for stacked layouts and still require mapping. | |

**User's choice:** A / B
**Notes:** User was told about the inversion risk and chose A/B anyway.

| Option | Description | Selected |
|--------|-------------|----------|
| Display slots, mapped | Screen A/B are display slots only. Submit resolves them to canonical a/b through display_order; a truth-table test proves the mapping. Labels stay familiar, identity stays safe. | ✓ |
| Canonical identity | A always means response_a and B always response_b. The labels never move, so the visual randomization signal is weaker and the mapping still needs care. | |
| Revisit in Phase 2 | Use A/B for the fixed-order fixture run, then revisit the label semantics when Phase 2 adds randomization. | |

**User's choice:** Display slots, mapped

---

## Judgment form

| Option | Description | Selected |
|--------|-------------|----------|
| Segmented radio | One horizontal radio group with all four labels and inline definitions. Simple, keyboard-accessible, no extra selection state before submit. | ✓ |
| Four buttons | Four large click targets. Good touch targets, but needs session state to hold the choice and is easier to misclick. | |
| Selectbox | Compact dropdown. Saves space but hides the definitions and makes a four-way comparison less scannable. | |

**User's choice:** Segmented radio

| Option | Description | Selected |
|--------|-------------|----------|
| In-form, submit-button | Labels, reason textarea, and Submit inside one st.form; nothing persists until Submit. Makes widget state and AppTest behavior explicit and prevents partial reruns. | ✓ |
| Outside form | Reason textarea is a standalone widget; a separate Submit button persists. More live feedback, but rerun state is easier to lose. | |
| Only for tie/both_bad | Show the reason field only when the choice is tie or both_bad. Fewer keystrokes on A/B wins, asymmetric data. | |

**User's choice:** In-form, submit-button

| Option | Description | Selected |
|--------|-------------|----------|
| Non-empty only | Phase 1 rejects empty/whitespace-only reasons. Phase 2 adds the 30-char threshold, blocklist, and input-preserving inline errors (UI-04). | ✓ |
| Full rule now | Implement the full 30-char + generic-phrase rule now, pulling UI-04 work into Phase 1. Safer fixture data, more scope. | |
| Optional reason | No reason required in Phase 1; store an empty string and add enforcement in Phase 2. Fastest, but schema records would need rewriting. | |

**User's choice:** Non-empty only

---

## the agent's Discretion

- Fixture corpus composition (must include long, code-fenced, and non-ASCII answers).
- Panel height and exact rendering container approach.
- Widget keys, session-state keys, and module/file naming within the proposed tree.
- Label definitions copy and progress formatting.
- Lazy vs eager manifest creation (must precede the first judgment).

## Deferred Ideas

- Seed-derived orientation + truth table — Phase 2.
- 30-char/generic-phrase reason rule — Phase 2.
- Undo + atomic rewrite — Phase 2.
- Manifest drift enforcement + tail repair — Phase 2.
- Model reveal and post-run statistics — Phase 4.
