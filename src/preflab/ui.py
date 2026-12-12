"""Streamlit adapter for Preference Lab.

This is the only module in the package allowed to import Streamlit.
All disk access happens inside ``main`` at call time so tests can control
the environment before the app runs.
"""

import streamlit as st


def main() -> None:
    """Render the comparison screen."""
    st.markdown("## Preference Lab — Comparison")
