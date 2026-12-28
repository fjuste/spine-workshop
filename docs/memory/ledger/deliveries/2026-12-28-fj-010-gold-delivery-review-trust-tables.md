---
id: 2026-12-28-fj-010-gold-delivery-review-trust-tables
date: 2026-12-28
title: Gold delivery, review and trust tables
summary: Gold now has all 12 tables of annex D: delivery, review, terms, reconciliation, quality and profile added; real data matches the official figures.
why: Every number the panel will show is now in gold, and the PRD reconciliation totals are reproduced.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-010-gold-delivery-review-trust-tables
---

**Branch:** feature/fj-010-gold-delivery-review-trust-tables

**Description:** `pipeline/gold.py` now also builds `gold_entrega_promessa`, `gold_satisfacao_atraso`, `gold_avaliacao_categoria`, `gold_termos_avaliacao`, `gold_conciliacao`, `gold_qualidade_dados` and `gold_perfil`; `run()` takes the quality and profile folders, and `run.py` is unchanged. `uv run pytest` 99 passed (15 new), Ruff check and format clean. Full `run.py` run by the agent on 2026-12-28 over the real data: 12 tables, 105,705 gold rows; 89,672 of 96,203 delivered orders on time, 98,330 reviewed orders, reconciliation R$ 13,221,498.11 / 13,591,643.70 / 15,843,553.24 / 16,008,872.12 with 303 divergent orders, 775 without items and 1 without payment. Follow-ups: the panel (fj-011 on); global memory still describes gold as planned.
