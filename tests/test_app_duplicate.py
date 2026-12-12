"""AppTest proof that a duplicate submit is blocked and does not append."""

from pathlib import Path

from preflab import service
from preflab.dataset import load_pairs

REPO_ROOT = Path(__file__).resolve().parents[1]


def _by_key(elements, key):
    for element in elements:
        if getattr(element, "key", None) == key:
            return element
    raise AssertionError(f"no widget with key {key!r}")


def _markdown_values(at):
    return [block.value for block in at.markdown]


def _warning_values(at):
    return [warning.value for warning in at.warning]


def _judgment_lines(data_dir):
    path = data_dir / "judgments.jsonl"
    if not path.exists():
        return []
    return [line for line in path.read_text(encoding="utf-8").split("\n") if line]


def test_duplicate_submit_shows_blocked_notice_and_does_not_append(app_test, data_dir, monkeypatch):
    pairs = load_pairs(REPO_ROOT / "data" / "pairs.jsonl")
    first, second = pairs[0], pairs[1]

    at = app_test().run()
    assert not at.exception
    assert any(first.prompt in value for value in _markdown_values(at))

    real_submit = service.submit

    def raced_submit(paths, pair_id, slot, reason, clock, id_factory):
        # Simulate a race: another process judged this pair before our write.
        record = (
            '{"annotator_id":"local","choice":"a","display_order":["a","b"],'
            f'"judgment_id":"00000000-0000-0000-0000-000000000001","pair_id":"{pair_id}",'
            f'"pairs_sha256":"{__import__("preflab.storage", fromlist=["sha256_file"]).sha256_file(paths.pairs)}",'
            '"reason":"Pre-seeded judgment for duplicate test.","schema_version":1,"seq":1,'
            '"timestamp":"2026-12-12T14:30:00.123Z"}\n'
        )
        paths.judgments.write_text(record, encoding="utf-8", newline="\n")
        return real_submit(paths, pair_id, slot, reason, clock, id_factory)

    monkeypatch.setattr(service, "submit", raced_submit)

    _by_key(at.radio, f"radio_choice:{first.pair_id}").set_value("b")
    _by_key(at.text_area, f"text_reason:{first.pair_id}").set_value(
        "This should be blocked because the pair is already judged."
    )
    _by_key(at.button, f"form_submit:{first.pair_id}").click()
    at.run()

    assert not at.exception
    lines = _judgment_lines(data_dir)
    assert len(lines) == 1
    assert any(
        "This pair was already judged. Showing the next unjudged pair." in value
        for value in _warning_values(at)
    )
    values = _markdown_values(at)
    assert any(second.prompt in value for value in values)
