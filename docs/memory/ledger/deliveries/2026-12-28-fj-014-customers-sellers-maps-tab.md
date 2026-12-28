---
id: 2026-12-28-fj-014-customers-sellers-maps-tab
date: 2026-12-28
title: Customers and sellers tab with maps
summary: "Panel Clientes e vendedores tab: people and places cards, customer and seller point maps and state rankings equal to gold"
why: The board now sees who buys, from where and where the sellers are, with the same numbers as gold
tags:
  - area/ui
  - area/data
  - type/feature
task: fj-014-customers-sellers-maps-tab
---

**Branch:** feature/fj-014-customers-sellers-maps-tab

**Description:** One new file, `tab_clientes.js`, with its tests; no shared file changed. The versioned `painel/index.html` was regenerated from the real data and shows 94,707 customers, 3,029 sellers, 4,296 cities and 27 states served, with 265 customers and 7 sellers left off the maps for lack of coordinates. Evidence: `uv run pytest` 231 passed, none skipped (34 new); `ruff check` and `ruff format --check` clean; agent check of the real page, headless screenshots at 1366 px and 390 px in both themes and both base maps drawn with software WebGL (2026-12-28; raw output temporary). Pending: a person looking at the maps in a normal browser, with mouse hover. Suggested follow-up: fit the initial map view of `core.js`, which cuts the south of Brazil at 1366 px and also the east and west at 390 px.
