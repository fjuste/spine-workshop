---
id: 2026-12-28-fj-008-silver-quality-checks
date: 2026-12-28
title: Silver quality checks and reconciliation
summary: run.py checks silver on every run: 29 integrity checks stop it, 6 data findings alert; results in data/quality. Closes epic fj-E02.
why: Each run now proves silver keeps every bronze row and cent before any number is built on it.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-008-silver-quality-checks
---

**Branch:** feature/fj-008-silver-quality-checks

**Description:** `pipeline/quality.py` runs after silver and writes 35 results to `data/quality/silver.parquet` for `gold_qualidade_dados`: 29 integrity checks (keys, lost rows, money amounts, references) that stop the run after writing, and 6 data findings recorded as alerts. Tests: red step on the missing module, then `uv run pytest` 70 passed, Ruff check and format check clean. Real data, run by the agent on 2026-12-28 (terminal, not stored): clean rebuild with exit 0, 29 `ok`, 6 `alerta` (303, 775, 1, 8, 610, 166); one-off check `OK: 17 figures and 3 totals` against `docs/definicoes.md`. Follow-up: `system-patterns.md` and `tech-context.md` do not describe the quality step.
