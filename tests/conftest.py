"""Shared pytest fixtures for Preference Lab tests."""

import shutil
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = REPO_ROOT / "app.py"
FIXTURE_PAIRS = REPO_ROOT / "data" / "pairs.jsonl"


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Isolated data directory exposed through PREFLAB_DATA_DIR."""
    directory = tmp_path / "data"
    directory.mkdir()
    if FIXTURE_PAIRS.exists():
        shutil.copyfile(FIXTURE_PAIRS, directory / "pairs.jsonl")
    monkeypatch.setenv("PREFLAB_DATA_DIR", str(directory))
    return directory


@pytest.fixture
def app_test(data_dir):
    """Factory that builds an AppTest against the real entrypoint."""

    def _build() -> AppTest:
        return AppTest.from_file(str(APP_PATH), default_timeout=10)

    return _build
