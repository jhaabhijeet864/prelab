"""AppTest coverage for the Streamlit adapter."""

from pathlib import Path

from preflab.dataset import load_pairs

HEADING = "Preference Lab — Comparison"
REPO_ROOT = Path(__file__).resolve().parents[1]


def _markdown_values(at):
    return [block.value for block in at.markdown]


def _by_key(elements, key):
    for element in elements:
        if getattr(element, "key", None) == key:
            return element
    raise AssertionError(f"no widget with key {key!r}")


def _judgment_lines(data_dir):
    path = data_dir / "judgments.jsonl"
    if not path.exists():
        return []
    return [line for line in path.read_text(encoding="utf-8").split("\n") if line]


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


def test_valid_submit_appends_one_record_and_advances(app_test, data_dir):
    pairs = load_pairs(REPO_ROOT / "data" / "pairs.jsonl")
    first, second = pairs[0], pairs[1]

    at = app_test().run()
    assert not at.exception

    _by_key(at.radio, f"radio_choice:{first.pair_id}").set_value("a")
    _by_key(at.text_area, f"text_reason:{first.pair_id}").set_value(
        "A is more complete and precise."
    )
    _by_key(at.button, f"form_submit:{first.pair_id}").click()
    at.run()

    assert not at.exception
    lines = _judgment_lines(data_dir)
    assert len(lines) == 1

    values = _markdown_values(at)
    assert any(second.prompt in value for value in values)
    assert _by_key(at.text_area, f"text_reason:{second.pair_id}").value == ""


def test_blank_reason_shows_error_and_keeps_input(app_test, data_dir):
    first = load_pairs(REPO_ROOT / "data" / "pairs.jsonl")[0]

    at = app_test().run()
    assert not at.exception

    _by_key(at.radio, f"radio_choice:{first.pair_id}").set_value("b")
    _by_key(at.text_area, f"text_reason:{first.pair_id}").set_value("   ")
    _by_key(at.button, f"form_submit:{first.pair_id}").click()
    at.run()

    assert not at.exception
    assert any("Enter a reason before submitting." in error.value for error in at.error)
    assert _judgment_lines(data_dir) == []
    assert _by_key(at.text_area, f"text_reason:{first.pair_id}").value == "   "
