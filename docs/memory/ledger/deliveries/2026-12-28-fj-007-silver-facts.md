---
id: 2026-12-28-fj-007-silver-facts
date: 2026-12-28
title: Silver facts with the business definitions
summary: Silver now has the four facts, typed and at their grain, with the business definitions applied as tested columns.
why: Revenue, delay and review rules now live in one tested place, so gold only has to filter and add up.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-007-silver-facts
---

**Branch:** feature/fj-007-silver-facts

**Description:** `pipeline/silver.py` now also writes `fato_pedido`, `fato_item_pedido`, `fato_pagamento` and `fato_avaliacao`, with definitions 1 to 5 and the order side of definition 6 as columns. `uv run pytest` 62 passed, Ruff check and format check clean. Real data run by the agent (2026-12-28, task branch; output not stored): 99,441 / 112,650 / 103,886 / 99,224 rows; price, freight and paid totals equal bronze to the cent; official numbers of the epic match. Follow-ups: quality checks and reconciliation (fj-008); the `global/` docs still describe the pipeline without silver (suggested in fj-006).
