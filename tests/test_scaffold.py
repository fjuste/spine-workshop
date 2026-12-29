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


@pytest.mark.parametrize(
    "path", ["pipeline/__init__.py", "docs/data/a.md", "uv.lock", "README.md", "docs/PRD.md"]
)
def test_sources_are_not_ignored(path: str) -> None:
    """The ignore rules do not hide versioned files."""
    assert not is_ignored(path)


@pytest.mark.parametrize("path", [".env", ".env.local", "docs/documentation/a.md"])
def test_secrets_and_local_docs_are_ignored(path: str) -> None:
    """Secrets and local documentation never reach Git."""
    assert is_ignored(path)


def tracked(*pathspecs: str) -> list[str]:
    """Return the files of the Git index that match the pathspecs."""
    command = ["git", "ls-files", "-z", "--", *pathspecs]
    listed = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
    return [name for name in listed.stdout.split("\0") if name]


def test_prd_is_versioned_and_referenced() -> None:
    """The PRD lives in docs/PRD.md and only history names its old path."""
    assert tracked("docs/PRD.md") == ["docs/PRD.md"]
    old_path = "/".join(("docs", "documentation", "PRD-varejo-medalhao.md"))
    history = ("docs/memory/completed_tasks/", "docs/memory/ledger/deliveries/")
    command = ["git", "grep", "-l", "--untracked", "-F", old_path]
    found = subprocess.run(command, cwd=ROOT, check=False, capture_output=True, text=True)
    live = [
        name
        for name in found.stdout.splitlines()
        if not name.startswith((*history, "docs/memory/active_tasks/"))
    ]
    assert live == []


def test_no_personal_paths() -> None:
    """Instructions use paths from the project root, not from someone's home."""
    files = [*tracked("workshop/*.md", "README.md"), ".spine-vendor"]
    files.append("docs/memory/ledger/progress.md")
    for name in files:
        content = (ROOT / name).read_text(encoding="utf-8")
        assert not re.findall(r"/home/|~/", content), name


def test_workshop_holds_one_set_of_material() -> None:
    """One activity book, one run sheet and one deck."""
    assert sorted(path.name for path in (ROOT / "workshop").iterdir()) == [
        "Caderno de atividades Vivalar.md",
        "Roteiro da demo SPINE.md",
        "Workshop-SPINE-Vivalar_v3.pdf",
    ]


def test_readme_guides_a_new_clone() -> None:
    """The README says how to set up, run and test, and its links resolve."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for expected in (
        "data/raw",
        "uv sync",
        "uv run python run.py",
        "uv run pytest",
        "python3 .spine/scripts/spine.py install",
        "google-chrome",
    ):
        assert expected in readme, expected
    links = re.findall(r"\]\((?!https?:|#)<?([^)>]+)>?\)", readme)
    assert links
    for link in links:
        assert (ROOT / link.split("#")[0]).exists(), link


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
