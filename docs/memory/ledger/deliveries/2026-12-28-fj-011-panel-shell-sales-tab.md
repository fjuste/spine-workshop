---
id: 2026-12-28-fj-011-panel-shell-sales-tab
date: 2026-12-28
title: Panel shell and sales tab
summary: run.py writes painel/index.html with the Vivalar shell, filters, themes and the Vendas tab, matching direct queries on gold.
why: First screen with the official sales numbers, and the contract the other four tabs plug into.
tags:
  - area/ui
  - area/data
  - stack/python
  - type/feature
task: fj-011-panel-shell-sales-tab
---

**Branch:** feature/fj-011-panel-shell-sales-tab

**Description:** `pipeline/painel.py` and `pipeline/painel_assets/` write `painel/index.html` (7.9 MB, data and Plotly inside, versioned) at the end of `run.py`: shell, filters kept in the URL hash, both themes, `core.js` contract and the Vendas tab. `uv run pytest` 139 passed (40 new, none skipped), `ruff check` and `ruff format --check` clean. Agent checks on 2026-12-28: cards equal the query on the real gold (13,449,529.68 revenue, 97,910 orders); screenshots at 1366 px and 390 px in both themes; map helper drawn once with software WebGL (temporary outputs, see the task's execution evidence). Follow-ups: no person has opened the page in a normal browser and mouse hover was not looked at; Clientes e vendedores, Logística, Qualidade and Confiabilidade tabs are fj-012 to fj-014.
