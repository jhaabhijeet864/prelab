"""AppTest coverage for the Streamlit adapter."""

HEADING = "Preference Lab — Comparison"


def test_heading_renders(app_test):
    at = app_test().run()

    assert not at.exception
    assert any(HEADING in block.value for block in at.markdown)
