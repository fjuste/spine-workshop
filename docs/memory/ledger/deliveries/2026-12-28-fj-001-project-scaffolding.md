---
id: 2026-12-28-fj-001-project-scaffolding
date: 2026-12-28
title: Project scaffolding and raw data layout
summary: uv project with pytest and Ruff, pipeline package, data ignore rules; 9 source CSVs moved to data/raw outside Git.
why: Gives the rest of epic fj-E01 a reproducible base and keeps source data out of Git.
tags:
  - area/infra
  - stack/python
  - type/infra
task: fj-001-project-scaffolding
---

**Branch:** feature/fj-001-project-scaffolding

**Description:** uv project `vivalar-medalhao` (Python 3.11, locked `duckdb`, `plotly`, `pytest`, `ruff`), `pipeline/` package, `tests/test_scaffold.py`, `/data/`, `.venv/` and `__pycache__/` ignored, 9 CSVs moved from `datasets/` to `data/raw`. Evidence: `uv run pytest` 9 passed; `uv sync --locked`, Ruff check and format check exit 0; agent-run move on 2026-12-28 with 9 of 9 checksums OK. Follow-up: `global/tech-context.md` and `system-patterns.md` are partly stale; updating them needs the pilot's approval.
