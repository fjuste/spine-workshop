---
task_id: fj-001
title: Project scaffolding and raw data layout
goal: A uv project with pytest and Ruff configured, and the 9 CSVs in data/raw outside Git.
status: DONE
tags:
  - area/infra
  - stack/python
  - type/infra
branch: feature/fj-001-project-scaffolding
base: develop
execution_skill: executing-plans
roadmap_idea: I1
epic: fj-E01
depends_on: []
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-001-project-scaffolding

## Discovery notes

- The 9 CSVs are in `datasets/` (untracked, 121 MB, names and headers match PRD annex A). Move them to `data/raw` (pilot, 2026-12-28).
- `data/` must be ignored before anything is committed. `*.zip` is already ignored.
- Setup commands and Ruff config: PRD annex F. Dependencies: only `duckdb`, `plotly`, `pytest`, `ruff`.

## Objective

Turn the repository, which has no application code yet, into a uv project (Python 3.11, PRD annex F) that the next tasks of `fj-E01` build on: locked dependencies, pytest able to import the `pipeline` package, Ruff limited to project code, and the 9 source CSVs in `data/raw`, invisible to Git.

Out of scope: `run.py`, any pipeline step (fj-002 onward), downloading data, a README and edits to `docs/memory/global/`.

## Inputs

- `datasets/` (untracked): `olist_customers_dataset.csv`, `olist_geolocation_dataset.csv`, `olist_order_items_dataset.csv`, `olist_order_payments_dataset.csv`, `olist_order_reviews_dataset.csv`, `olist_orders_dataset.csv`, `olist_products_dataset.csv`, `olist_sellers_dataset.csv`, `product_category_name_translation.csv`
- `docs/documentation/PRD-varejo-medalhao.md`: §6 (stack), §7.3 (layout), annex F (commands, Ruff config)
- `.gitignore` (today only `*.zip` and a comment)
- Tools: `uv` (0.9.18 at planning time), Python 3.11, network access to the package index for `uv add`

## Expected Outputs

| Path | Change | Contract for later tasks |
|---|---|---|
| `pyproject.toml` | new | Project `vivalar-medalhao`; runtime `duckdb`, `plotly`; dev `pytest`, `ruff`; pytest and Ruff config |
| `.python-version` | new | `3.11` |
| `uv.lock` | new | Versioned lock file |
| `pipeline/__init__.py` | new | Package for `ingest.py` (fj-002) and `profile.py` (fj-003); importable from tests as `pipeline` |
| `tests/test_scaffold.py` | new | Scaffold checks; later test files sit beside it, without `tests/__init__.py` |
| `.gitignore` | modified | Adds `/data/`, `.venv/`, `__pycache__/` |
| `data/raw/*.csv` (9 files) | moved from `datasets/`, not versioned | Input of fj-002 |
| `datasets/` | removed | |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] The uv project is named `vivalar-medalhao`, requires Python 3.11, declares only `duckdb` and `plotly` (runtime) and `pytest` and `ruff` (dev), and its lock file is current.
  - Test: `test_project_declares_prd_stack`; `uv sync --locked` exits 0.
- [ ] `.gitignore` covers `/data/`, `.venv/` and `__pycache__/`, keeps `*.zip`, and ignores no source file.
  - Test: `test_gitignore_lists_local_artifacts`, `test_data_files_are_ignored`, `test_sources_are_not_ignored`.
- [ ] `data/raw` holds the 9 CSVs listed in Inputs, byte-identical to the originals, and `datasets/` no longer exists.
  - Test: `sha256sum -c` against checksums taken before the move prints 9 `OK`; `ls data/raw/*.csv | wc -l` prints 9; `test ! -e datasets` exits 0.
- [ ] Git sees no data file.
  - Test: `git status --porcelain --untracked-files=all | grep -E '\.(csv|parquet)$|datasets/'` prints nothing (grep exit 1).
- [ ] `uv run pytest` passes, collects only `tests/` and imports `pipeline` from the project root.
  - Test: `test_pipeline_package_is_importable`; `uv run pytest` exits 0.
- [ ] Ruff follows PRD annex F, skips the vendored agent folders and `docs/`, and reports nothing.
  - Test: `test_ruff_follows_annex_f`; `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: the declared stack, the ignore rules, the Ruff config and the `pipeline` import, all in `tests/test_scaffold.py`.
- Negative: `pipeline/__init__.py`, `uv.lock` and a nested `docs/data/` path stay visible to Git.
- Regression: none, there is no earlier code.
- Data move: one-off shell checks, not pytest, so the suite never depends on local data.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `chore: scaffold uv project and raw data layout`). `task ship` stages everything (`git add -A`), so Tasks 2 and 4 must pass before it runs. Never use `git add -f` on anything under `data/`.

If `uv` cannot reach the package index, do not hand-write `uv.lock` or swap tools: record an `environment` note and a `resume` note and stop.

### Task 1: uv project and failing tests

**Files:**
- Create: `pyproject.toml`, `.python-version`, `uv.lock`, `tests/test_scaffold.py`

**Step 1:** Create the project (skip `uv init` if `pyproject.toml` already exists).

```bash
uv init --bare --name vivalar-medalhao --python 3.11
uv python pin 3.11
uv add duckdb plotly
uv add --dev pytest ruff
```

**Step 2:** Write `tests/test_scaffold.py`:

```python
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
```

**Step 3:** Run `uv run pytest`. Expect failures in the gitignore, data-ignore, import and Ruff tests; the stack and source-visibility tests already pass.

### Task 2: ignore rules, then move the data

**Files:**
- Modify: `.gitignore`
- Move: `datasets/*.csv` → `data/raw/`

**Step 1:** Append to `.gitignore`, keeping the existing lines. `/data/` is anchored so it never hides a `data/` folder inside the vendored agent trees.

```gitignore

# Local data and Python artifacts
/data/
.venv/
__pycache__/
```

**Step 2:** Move the files. Run as one block, because the checksum variable does not survive between shell calls:

```bash
set -e
test "$(ls datasets/*.csv | wc -l)" -eq 9
sums=$(mktemp)
(cd datasets && sha256sum -- *.csv) > "$sums"
mkdir -p data/raw
mv -n datasets/*.csv data/raw/
(cd data/raw && sha256sum -c "$sums")
rmdir datasets
```

Resume rule: if `datasets/` is already gone and `data/raw` holds the 9 names in Inputs, the move is done; record that no checksum comparison was possible. If the 9 files are split between the two folders, move only the ones still in `datasets/`. If any name is in neither folder, record an `incident` and stop. Never download or recreate data.

**Step 3:** Run the `git status` check of criterion 4 (no output) and `uv run pytest`: only the import and Ruff tests still fail.

### Task 3: package and tool config

**Files:**
- Create: `pipeline/__init__.py`
- Modify: `pyproject.toml`

**Step 1:** Create `pipeline/__init__.py` with the single line `"""Medallion pipeline: bronze, profile, silver, gold and panel."""`.

**Step 2:** Append to `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]

[tool.ruff]
line-length = 100
target-version = "py311"
# Vendored agent tooling and documentation are not project code.
extend-exclude = [".agents", ".claude", ".cursor", ".opencode", ".spine", "docs"]

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]
```

**Step 3:** Run `uv run pytest`: all pass.

### Task 4: final verification and evidence

**Step 1:** Run `uv sync --locked`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and the shell checks of criteria 3 and 4. All must succeed.

**Step 2:** Fill `## Execution evidence`, with the data move as manual evidence. In `## Execution notes`, add an `out-of-scope` entry: `docs/memory/global/tech-context.md` (nothing scaffolded, `.gitignore` gap) and `system-patterns.md` (no planned path exists) are now partly stale; updating `global/` needs the pilot's approval.

## Execution notes

(Written by `/spine-execute` at the moment each fact happens — not in a batch at the end. Append-only: add new entries, never rewrite or delete earlier ones. `/spine-harvest` reads this section as its primary source, possibly in a new session, and appends the destination to each entry, e.g. `→ LEARN-023`, `→ DEC 2026-11-11-short-slug`, `→ no promotion`.)

Entry format: `- YYYY-MM-DD — <type> — <what happened>`. Types:

- `deviation` — what changed relative to the plan and why. If the change contradicts the plan, record it and stop for the human before continuing.
- `incident` — symptom, root cause, fix.
- `rework` — what was redone and why.
- `decision` — choice made during execution and its reason (candidate for a `ledger/decisions/` entry).
- `out-of-scope` — improvement found and not done.
- `environment` — fact discovered about infrastructure or an external service.
- `resume` — resume point when execution stops midway (see below). Temporary state; harvest does not promote it.

If execution stops midway (blocker, end of session), append a `resume` entry with the resume point: last completed step, next step, open blocker. Record the blocker itself as a separate `incident` or `environment` entry when it is worth learning from.

When nothing deviated, keep a single line: `No deviations from plan.`

- 2026-12-28 — out-of-scope — `docs/memory/global/tech-context.md` (says nothing is scaffolded, lists the `.gitignore` gap) and `system-patterns.md` (says no planned path exists) are now partly stale; updating `global/` needs the pilot's approval. → suggested task
- 2026-12-28 — environment — No `origin` remote is configured, so `task start` warns "offline" and works on the local `develop`. → no promotion

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest`
- `uv sync --locked`
- `uv run ruff check .` and `uv run ruff format --check .`
- `git status --porcelain --untracked-files=all | grep -E '\.(csv|parquet)$|datasets/'`

**Test results:**

- pytest: 9 passed, 0 failed (collected from `tests/` only). Red first: 5 failed / 4 passed before the implementation, 2 failed / 7 passed after the ignore rules and data move.
- `uv sync --locked` exit 0; Ruff check: all checks passed; format check: 2 files already formatted.
- Git data check: no output (grep exit 1).

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: feature/fj-001-project-scaffolding (uncommitted)
  - Command: `sha256sum` of `datasets/*.csv`, `mv -n` to `data/raw/`, `sha256sum -c`, `rmdir datasets`
  - Summary: 9 of 9 files OK after the move; `data/raw` holds 9 CSVs; `datasets/` no longer exists.
  - Raw output: session scratchpad only (checksum list `fj-001-raw.sha256`, temporary); result summarized here.

## Delivery summary

The repository is now a uv project (`vivalar-medalhao`, Python 3.11) with locked `duckdb` and `plotly` (runtime) and `pytest` and `ruff` (dev), an importable `pipeline` package, Ruff limited to project code, ignore rules for local data, and the 9 source CSVs in `data/raw`, outside Git. Delivery entry: `ledger/deliveries/2026-12-28-fj-001-project-scaffolding.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 9 passed; `uv sync --locked`, `uv run ruff check .` and `uv run ruff format --check .` exit 0; no data file visible to Git. Data move run by the agent on 2026-12-28: 9 of 9 checksums OK, `datasets/` removed.
- **Notes promoted:** out-of-scope (stale `global/` narrative) → suggested task, needs pilot approval; environment (no `origin` remote) → no promotion.
- **Learnings and decisions:** none.
- **Idea Bank:** I1 stays In Progress (open tasks remain)
