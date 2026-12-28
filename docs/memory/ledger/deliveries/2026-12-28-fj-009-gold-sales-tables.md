---
id: 2026-12-28-fj-009-gold-sales-tables
date: 2026-12-28
title: Gold sales, payments and map tables
summary: Gold layer with the 5 sales, payments and map tables, built on every run.py; real data matches the official sales numbers.
why: The sales and map numbers the panel will show are now in gold and match the official ones.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-009-gold-sales-tables
---

**Branch:** feature/fj-009-gold-sales-tables

**Description:** `pipeline/gold.py` builds `gold_vendas`, `gold_receita_categoria_mes`, `gold_vendas_cidade`, `gold_pagamentos` and `gold_mapa` in `data/gold`, called by `run.py` after the quality checks. `uv run pytest` 84 passed (14 new), Ruff check and format clean. Full `run.py` run by the agent on 2026-12-28 over the real data: 68,565 gold rows; 97,910 valid orders, item revenue R$ 13,449,529.68, freight R$ 2,234,177.06, ticket R$ 137.37, 94,707 customers and 3,029 sellers on the map. Follow-ups: the other seven gold tables (fj-010); global memory still describes gold as planned.
