"""AppTest proof that a fresh run resumes from disk."""

from pathlib import Path

from preflab.dataset import load_pairs

REPO_ROOT = Path(__file__).resolve().parents[1]


def _by_key(elements, key):
    for element in elements:
        if getattr(element, "key", None) == key:
            return element
    raise AssertionError(f"no widget with key {key!r}")


def _markdown_values(at):
    return [block.value for block in at.markdown]


def test_restart_resumes_at_first_unjudged_pair(app_test, data_dir):
    pairs = load_pairs(REPO_ROOT / "data" / "pairs.jsonl")
    first, second = pairs[0], pairs[1]

    at = app_test().run()
    _by_key(at.radio, f"radio_choice:{first.pair_id}").set_value("a")
    _by_key(at.text_area, f"text_reason:{first.pair_id}").set_value(
        "A is more complete and precise."
    )
    _by_key(at.button, f"form_submit:{first.pair_id}").click()
    at.run()
    assert not at.exception

    # Fresh AppTest instance with the same PREFLAB_DATA_DIR, no carried session state.
    resumed = app_test().run()

    assert not resumed.exception
    values = _markdown_values(resumed)
    assert any(second.prompt in value for value in values)
    assert not any(first.prompt in value for value in values)
    assert any("Judged 1 of 3 • 33% • 2 remaining" in value for value in values)
