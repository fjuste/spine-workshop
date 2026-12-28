---
id: 2026-12-28-fj-012-reliability-tab
date: 2026-12-28
title: Reliability tab
summary: Confiabilidade tab with definitions, reconciliation, quality checks, table profile and load date, all read from gold.
why: Any area can see where a number comes from, why totals differ and whether the load passed its checks.
tags:
  - area/ui
  - area/data
  - type/feature
task: fj-012-reliability-tab
---

**Branch:** feature/fj-012-reliability-tab

**Description:** `pipeline/painel_assets/tab_confiabilidade.js` adds the Confiabilidade tab (definitions, reconciliation and bridge, quality checks, source profile, load date) on the `core.js` contract, with no change to a shared panel file; `painel/index.html` regenerated. Two menu assertions of `tests/test_painel.py` were loosened so new tabs do not break them. `uv run pytest` 148 passed (9 new), `ruff check` and `ruff format --check` clean. Agent checks on 2026-12-28: every figure on the real page equals the expected one; screenshots at 1366 px and 390 px in both themes (temporary outputs, see the task's execution evidence). Follow-ups: `uv run pytest` rewrites the versioned page through `tests/test_bronze.py` (suggested task); no person has opened the page in a normal browser.
