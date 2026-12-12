"""Streamlit adapter for Preference Lab.

This is the only module in the package allowed to import Streamlit.
All disk access happens inside ``main`` at call time so tests can control
the environment before the app runs.
"""

import streamlit as st

from preflab.dataset import load_pairs
from preflab.errors import DatasetValidationError
from preflab.paths import RunPaths
from preflab.schema import Pair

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


def _render_pair(pair: Pair) -> None:
    with st.container(key="prompt_card"):
        st.markdown(pair.prompt)

    left, right = st.columns(2, gap="medium")
    with left, st.container(key="panel_a"):
        st.markdown("**A**")
        st.markdown(pair.response_a)
    with right, st.container(key="panel_b"):
        st.markdown("**B**")
        st.markdown(pair.response_b)


def main() -> None:
    """Render the comparison screen for the first pair."""
    st.markdown(f"## {HEADING}")
    st.markdown(PANEL_CSS, unsafe_allow_html=True)

    paths = RunPaths.from_env()
    try:
        pairs = load_pairs(paths.pairs)
    except DatasetValidationError as exc:
        st.error(exc.format_errors())
        return

    if not pairs:
        st.markdown("### No pairs to judge")
        st.markdown(
            "The corpus is empty or already fully judged. Check pairs.jsonl and restart the app."
        )
        return

    _render_pair(pairs[0])
