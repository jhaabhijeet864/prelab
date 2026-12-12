"""Streamlit adapter for Preference Lab.

This is the only module in the package allowed to import Streamlit. All disk
access happens inside ``main`` at call time so tests can control the
environment first. The adapter is deliberately thin: it renders a view-model
and delegates every decision to ``preflab.service``.
"""

import uuid

import streamlit as st

from preflab import presentation, service
from preflab.paths import RunPaths

HEADING = "Preference Lab — Comparison"

PANEL_CSS = """
<style>
[class*="st-key-panel_"],
[class*="st-key-prompt_card"] {
    background-color: #F4F5F7;
    border: 1px solid #D9DDE3;
    border-radius: 8px;
    padding: 16px;
    line-height: 1.5;
}
[class*="st-key-panel_"] {
    height: 320px;
    overflow-y: auto;
}
[class*="st-key-panel_"]:focus-within {
    outline: 2px solid #2563EB;
    outline-offset: 2px;
}
</style>
"""

CHOICE_DEFINITIONS = {
    "a": "A is better than B.",
    "b": "B is better than A.",
    "tie": "Both responses are equally good.",
    "both_bad": "Both responses are unacceptable.",
}


def _render_progress(view: service.AppView) -> None:
    st.markdown(f"Judged {view.judged} of {view.total} • {view.pct}% • {view.remaining} remaining")
    st.markdown("Release ready" if view.release_ready else "Release ready at 50")
    st.markdown("Complete" if view.complete else "Complete at 60")


def _render_pair(prompt: str, response_a: str, response_b: str) -> None:
    with st.container(key="prompt_card"):
        st.markdown(prompt)

    left, right = st.columns(2, gap="medium")
    with left, st.container(key="panel_a"):
        st.markdown("**A**")
        st.markdown(response_a)
    with right, st.container(key="panel_b"):
        st.markdown("**B**")
        st.markdown(response_b)


def _render_form(paths: RunPaths, view: service.AppView) -> None:
    pair_id = view.pair_id
    with st.form(key=f"judge:{pair_id}"):
        st.radio(
            "Your choice",
            options=list(presentation.CHOICES),
            key=f"radio_choice:{pair_id}",
            format_func=lambda slot: CHOICE_DEFINITIONS[slot],
        )
        st.text_area(
            "Reason for your choice",
            key=f"text_reason:{pair_id}",
            placeholder="Explain why, comparing both responses.",
        )
        submitted = st.form_submit_button("Submit judgment", key=f"form_submit:{pair_id}")

    if not submitted:
        return

    slot = st.session_state.get(f"radio_choice:{pair_id}", "a")
    reason = st.session_state.get(f"text_reason:{pair_id}", "")
    outcome = service.submit(paths, pair_id, slot, reason, clock=None, id_factory=uuid.uuid4)

    if outcome.ok:
        st.session_state["flash"] = ("info", outcome.message)
        st.rerun()
    elif outcome.code == "already_judged":
        st.session_state["flash"] = ("warning", outcome.message)
        st.rerun()
    else:
        st.error(outcome.message)


def main() -> None:
    """Render the comparison screen for the first unjudged pair."""
    st.markdown(f"## {HEADING}")
    st.markdown(PANEL_CSS, unsafe_allow_html=True)

    flash = st.session_state.pop("flash", None)
    if flash:
        kind, message = flash
        if kind == "warning":
            st.warning(message)
        else:
            st.info(message)

    paths = RunPaths.from_env()
    with st.spinner("Loading pairs…"):
        view = service.open_run(paths)

    if view.status == "validation_error":
        st.markdown("### The corpus could not be loaded")
        st.markdown("Fix these rows in pairs.jsonl, then restart the app.")
        if view.errors:
            for line in view.errors.splitlines():
                st.error(line)
        return

    if view.status == "empty":
        st.markdown("### No pairs to judge")
        st.markdown(
            "The corpus is empty or already fully judged. Check pairs.jsonl and restart the app."
        )
        return

    if view.status == "all_judged":
        st.markdown("### All pairs judged")
        st.markdown(
            f"Judged {view.judged} of {view.total}. Export and full summary arrive in a later phase."
        )
        return

    _render_progress(view)
    _render_pair(view.prompt, view.response_a, view.response_b)
    _render_form(paths, view)
