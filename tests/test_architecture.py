"""Architecture guardrails for the pure-core / Streamlit-adapter split."""

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src" / "preflab"
APP = REPO_ROOT / "app.py"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    return modules


def test_only_ui_module_imports_streamlit():
    offenders: list[str] = []
    for path in sorted(SRC.glob("*.py")):
        if path.name == "ui.py":
            continue
        if "streamlit" in _imports(path):
            offenders.append(path.name)
    assert offenders == []


def test_app_entrypoint_delegates_to_ui_only():
    modules = _imports(APP)
    assert "preflab" in modules or "ui" in modules
    source = APP.read_text(encoding="utf-8")
    assert "preflab.ui" in source
    forbidden = {"json", "hashlib", "judgments", "dataset", "storage"}
    assert forbidden.isdisjoint(modules)


def test_package_modules_present():
    names = sorted(p.name for p in SRC.glob("*.py"))
    assert "ui.py" in names
    assert "service.py" in names
