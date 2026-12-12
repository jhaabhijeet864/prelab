"""AppTest coverage for the Streamlit adapter."""

from pathlib import Path

from preflab.dataset import load_pairs

HEADING = "Preference Lab — Comparison"
REPO_ROOT = Path(__file__).resolve().parents[1]


def _markdown_values(at):
    return [block.value for block in at.markdown]


def test_heading_renders(app_test):
    at = app_test().run()

    assert not at.exception
    assert any(HEADING in value for value in _markdown_values(at))


def test_first_pair_renders_blind_panels(app_test):
    pairs = load_pairs(REPO_ROOT / "data" / "pairs.jsonl")
    first = pairs[0]

    at = app_test().run()

    assert not at.exception
    values = _markdown_values(at)
    assert any(HEADING in value for value in values)
    assert any(first.prompt in value for value in values)
    assert any(first.response_a in value for value in values)
    assert any(first.response_b in value for value in values)
    assert not any(first.model_a in value for value in values)
    assert not any(first.model_b in value for value in values)


def test_malformed_corpus_reports_error_without_panels(app_test, data_dir):
    (data_dir / "pairs.jsonl").write_bytes(b'{"pair_id": "broken"\n')

    at = app_test().run()

    assert not at.exception
    assert any("pairs.jsonl:1: json: invalid JSON" in error.value for error in at.error)
    assert not any(HEADING in value and "broken" in value for value in _markdown_values(at))


def test_empty_corpus_shows_empty_state(app_test, data_dir):
    (data_dir / "pairs.jsonl").write_bytes(b"")

    at = app_test().run()

    assert not at.exception
    assert any("No pairs to judge" in value for value in _markdown_values(at))
