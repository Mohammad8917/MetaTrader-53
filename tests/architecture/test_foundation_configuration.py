from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT_FILE = ROOT / "pyproject.toml"
LOCK_FILE = ROOT / "uv.lock"
SOURCE_ROOT = ROOT / "src" / "metatrader"


def _project_config() -> dict[str, object]:
    with PROJECT_FILE.open("rb") as stream:
        return tomllib.load(stream)


def test_python_floor_and_future_minor_versions_are_unbounded() -> None:
    project = _project_config()["project"]
    assert isinstance(project, dict)
    assert project["requires-python"] == ">=3.13"
    assert project["dependencies"] == []


def test_supported_python_classifiers_are_explicit() -> None:
    project = _project_config()["project"]
    assert isinstance(project, dict)
    classifiers = project["classifiers"]
    assert isinstance(classifiers, list)
    assert {
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
    }.issubset(classifiers)


def test_mypy_strict_mode_is_mandatory() -> None:
    mypy = _project_config()["tool"]["mypy"]
    assert mypy["strict"] is True
    assert mypy["python_version"] == "3.13"


def test_ruff_rule_groups_match_the_canonical_baseline() -> None:
    ruff = _project_config()["tool"]["ruff"]["lint"]
    required = {"E", "W", "F", "I", "B", "C4", "UP", "ARG", "SIM", "TCH", "S", "RUF"}
    assert required.issubset(set(ruff["select"]))


def test_branch_coverage_has_a_hundred_percent_gate() -> None:
    tool = _project_config()["tool"]
    assert tool["coverage"]["run"]["branch"] is True
    assert tool["coverage"]["report"]["fail_under"] == 100


def test_python_source_paths_use_pep8_module_names() -> None:
    assert SOURCE_ROOT.is_dir()
    invalid_parts = [
        part
        for path in SOURCE_ROOT.rglob("*.py")
        for part in path.relative_to(SOURCE_ROOT).parts
        if part != "__init__.py" and not re.fullmatch(r"[a-z][a-z0-9_]*\.py|[a-z][a-z0-9_]*", part)
    ]
    assert invalid_parts == []


def test_test_modules_follow_pytest_discovery_convention() -> None:
    test_root = ROOT / "tests"
    invalid = [
        path.as_posix() for path in test_root.rglob("*.py") if not path.name.startswith("test_")
    ]
    assert invalid == []


def test_windows_ci_covers_each_supported_python_series() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "runs-on: windows-latest" in workflow
    assert 'python-version: ["3.13", "3.14", "3.15"]' in workflow
    assert (
        'uv sync --locked --python "${{ matrix.python-version }}" --extra desktop --group dev'
        in workflow
    )


def test_ci_verifies_the_committed_lock_before_installation() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "uv lock --check" in workflow
    assert "uv sync --locked" in workflow


def test_import_boundaries_have_one_static_enforcement_owner() -> None:
    tool = _project_config()["tool"]["importlinter"]
    assert tool["root_package"] == "metatrader"
    contracts = tool["contracts"]
    assert len(contracts) == 3
    assert {contract["type"] for contract in contracts} == {"forbidden"}


def test_uv_lock_is_committed_and_matches_the_python_floor() -> None:
    assert LOCK_FILE.is_file()
    lock = LOCK_FILE.read_text(encoding="utf-8")
    assert 'requires-python = ">=3.13"' in lock
    assert "[[package]]" in lock


def test_local_python_pin_is_the_latest_stable_release() -> None:
    assert (ROOT / ".python-version").read_text(encoding="utf-8").strip() == "3.15.3"


def test_desktop_extra_is_exactly_pinned() -> None:
    project = _project_config()["project"]
    assert project["optional-dependencies"]["desktop"] == [
        "mss==10.2.0",
        "numpy==2.5.5",
        "opencv-python-headless==5.1.0.95",
        "pywinauto==0.6.9",
    ]


def test_desktop_toolchain_imports_on_supported_python() -> None:
    import cv2
    from mss import MSS
    from pywinauto import Application

    assert cv2.__version__
    assert callable(MSS)
    assert callable(Application)
