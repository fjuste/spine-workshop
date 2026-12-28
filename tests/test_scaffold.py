"""Acceptance tests for the project scaffold."""

import importlib
import re
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUFF_EXCLUDED = [".agents", ".claude", ".cursor", ".opencode", ".spine", "docs"]


def load_pyproject() -> dict[str, Any]:  # TOML values are heterogeneous
    """Return the parsed pyproject.toml."""
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def package_names(requirements: list[str]) -> set[str]:
    """Return the package names of PEP 508 requirement strings."""
    return {re.split(r"[<>=!~\[; ]", item, maxsplit=1)[0] for item in requirements}


def is_ignored(path: str) -> bool:
    """Tell whether Git ignores a path relative to the project root."""
    command = ["git", "check-ignore", "-q", "--no-index", path]
    return subprocess.run(command, cwd=ROOT, check=False).returncode == 0


def test_project_declares_prd_stack() -> None:
    """The project uses Python 3.11 and only the PRD dependencies."""
    config = load_pyproject()
    project = config["project"]
    assert project["name"] == "vivalar-medalhao"
    assert project["requires-python"] == ">=3.11"
    assert (ROOT / ".python-version").read_text(encoding="utf-8").strip() == "3.11"
    assert package_names(project["dependencies"]) == {"duckdb", "plotly"}
    assert package_names(config["dependency-groups"]["dev"]) == {"pytest", "ruff"}
    assert (ROOT / "uv.lock").is_file()


def test_gitignore_lists_local_artifacts() -> None:
    """Data, environment, caches and archives are listed in .gitignore."""
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert {"*.zip", "/data/", ".venv/", "__pycache__/"} <= set(lines)


@pytest.mark.parametrize("path", ["data/raw/a.csv", "data/gold/a.parquet"])
def test_data_files_are_ignored(path: str) -> None:
    """Raw and generated data never reach Git."""
    assert is_ignored(path)


@pytest.mark.parametrize("path", ["pipeline/__init__.py", "docs/data/a.md", "uv.lock"])
def test_sources_are_not_ignored(path: str) -> None:
    """The ignore rules do not hide versioned files."""
    assert not is_ignored(path)


def test_pipeline_package_is_importable() -> None:
    """Tests import the pipeline package from the project root."""
    module = importlib.import_module("pipeline")
    assert Path(module.__file__ or "").resolve() == ROOT / "pipeline" / "__init__.py"
    assert load_pyproject()["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]


def test_ruff_follows_annex_f() -> None:
    """Ruff uses the PRD rules and checks project code only."""
    ruff = load_pyproject()["tool"]["ruff"]
    assert ruff["line-length"] == 100
    assert ruff["target-version"] == "py311"
    assert ruff["lint"]["select"] == ["E", "F", "I", "B", "UP"]
    assert ruff["extend-exclude"] == RUFF_EXCLUDED
