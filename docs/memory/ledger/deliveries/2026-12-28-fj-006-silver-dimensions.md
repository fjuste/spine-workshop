---
id: 2026-12-28-fj-006-silver-dimensions
date: 2026-12-28
title: Silver dimensions
summary: Silver layer started: pipeline/silver.py builds the five dimensions from bronze, typed, with address and category rules.
why: One person, one address: the customer and map numbers now come from a single tested table.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-006-silver-dimensions
---

**Branch:** feature/fj-006-silver-dimensions

**Description:** `pipeline/silver.py` (one DuckDB query per table, bronze views only) writes `dim_cliente`, `dim_localizacao`, `dim_vendedor`, `dim_produto` and `dim_data` to `data/silver`; `run.py` calls it after the profile. `uv run pytest` 50 passed, Ruff check and format check clean. Real data run by the agent (2026-12-28, task branch; output not stored): 96,096 / 19,177 / 3,095 / 32,951 / 800 rows, each equal to its distinct keys, as planned. Follow-up: `global/system-patterns.md` and `global/tech-context.md` still describe `run.py` without silver.
