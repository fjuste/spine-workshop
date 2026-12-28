"""Internal commands (``internal: true``) never reach a consumer project."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import spine  # noqa: E402

INTERNAL = "spine-promote"
INTERNAL_PATHS = (
    f".cursor/commands/{INTERNAL}.md",
    f".opencode/commands/{INTERNAL}.md",
    f".agents/skills/{INTERNAL}",
    f".claude/skills/{INTERNAL}",
    f".cursor/skills/{INTERNAL}",
)
PUBLIC_PATHS = (
    ".cursor/commands/spine-commit.md",
    ".opencode/commands/spine-commit.md",
    ".agents/skills/spine-commit/SKILL.md",
    ".claude/skills/spine-commit/SKILL.md",
    ".cursor/skills/spine-commit/SKILL.md",
)
LOCAL_FILES = (
    ".cursor/commands/my-promote.md",
    ".opencode/commands/my-promote.md",
    ".agents/skills/my-promote/SKILL.md",
)
MODES = pytest.mark.parametrize("mode", [("--symlink",), ()], ids=["symlink", "vendor"])


def _run(command: str, project: Path, *extra: str, source: Path = REPO_ROOT) -> int:
    return spine.main(
        [
            command,
            "--project-root",
            str(project),
            "--spine-dir",
            str(source),
            "--no-mkdocs-prompt",
            *extra,
        ]
    )


def _git(project: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True,
        capture_output=True,
    )


def _present(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _consumer(tmp_path: Path, mode: tuple[str, ...]) -> Path:
    project = tmp_path / "proj"
    project.mkdir()
    _git(project, "init", "-b", "develop")
    assert _run("install", project, "--no-pre-commit", *mode) == 0
    return project


def _seed_older_install(project: Path, mode: tuple[str, ...]) -> None:
    """Write the internal command the way an older installer wired it."""
    symlink = bool(mode)
    source = REPO_ROOT / "commands" / f"{INTERNAL}.md"
    files = [project / relative for relative in INTERNAL_PATHS[:2]]
    hubs = [project / ".agents" / "skills"]
    if not symlink:
        hubs += [project / ".claude" / "skills", project / ".cursor" / "skills"]
    for hub in hubs:
        (hub / INTERNAL).mkdir(parents=True, exist_ok=True)
        (hub / INTERNAL / "SKILL.md").write_text("old\n", encoding="utf-8")
        files.append(hub / INTERNAL / "procedure.md")
    for path in files:
        if _present(path):
            path.unlink()
        if symlink:
            target = project / ".spine" / "commands" / f"{INTERNAL}.md"
            path.symlink_to(os.path.relpath(target, path.parent))
        else:
            shutil.copy2(source, path)
    for relative in INTERNAL_PATHS:
        assert _present(project / relative), relative


def _commit_all(project: Path) -> None:
    _git(project, "add", "-A")
    _git(project, "commit", "-m", "chore: seed")


@MODES
def test_new_consumer_has_no_internal_command(
    tmp_path: Path, mode: tuple[str, ...]
) -> None:
    project = _consumer(tmp_path, mode)

    for relative in INTERNAL_PATHS:
        assert not _present(project / relative), relative
    for relative in PUBLIC_PATHS:
        assert (project / relative).is_file(), relative


@MODES
@pytest.mark.parametrize("command", [("update",), ("install", "--update")], ids=["update", "install"])
def test_update_removes_internal_command_and_keeps_local_files(
    tmp_path: Path, mode: tuple[str, ...], command: tuple[str, ...]
) -> None:
    project = _consumer(tmp_path, mode)
    _seed_older_install(project, mode)
    for relative in LOCAL_FILES:
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"local {relative}\n", encoding="utf-8")
    _commit_all(project)
    extra = ["--no-pull"] if command == ("update",) else []

    assert _run(command[0], project, *command[1:], *extra) == 0

    for relative in INTERNAL_PATHS:
        assert not _present(project / relative), relative
    for relative in LOCAL_FILES:
        assert (project / relative).read_text(encoding="utf-8") == f"local {relative}\n"
    for relative in PUBLIC_PATHS:
        assert (project / relative).is_file(), relative
    assert (REPO_ROOT / "commands" / f"{INTERNAL}.md").is_file()


def test_commands_directory_linked_into_spine_is_not_deleted_through(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path / "clone")
    project = tmp_path / "proj"
    project.mkdir()
    assert _run("install", project, "--symlink", source=clone) == 0
    commands = project / ".cursor" / "commands"
    shutil.rmtree(commands)
    commands.symlink_to("../.spine/commands")

    assert _run("install", project, "--update", source=clone) == 0

    assert (clone / "commands" / f"{INTERNAL}.md").is_file()


def _clone(clone: Path) -> Path:
    for name in ("agents", "commands", "rules", "scripts", "skills", "templates"):
        shutil.copytree(
            REPO_ROOT / name, clone / name, ignore=shutil.ignore_patterns("__pycache__")
        )
    return clone


def test_self_install_keeps_internal_command(tmp_path: Path) -> None:
    clone = _clone(tmp_path / "clone")

    assert _run("install", clone, "--no-pre-commit", source=clone) == 0

    for relative in INTERNAL_PATHS:
        assert (clone / relative).exists(), relative


@pytest.mark.parametrize("name", ["README.md", "AGENTS.md"])
def test_docs_describe_internal_command_as_maintainer_only(name: str) -> None:
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    mentions = [line for line in text.splitlines() if f"/{INTERNAL}" in line]

    assert mentions, name
    for line in mentions:
        assert "maintainer-only" in line, line
