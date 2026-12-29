---
id: 2026-12-29-fj-017-state-revenue-share
date: 2026-12-29
title: Revenue share column in the states table
summary: "The states table of the Vendas tab shows each state's share of the item revenue in the filter."
why: "Shows how much each state weighs in revenue; it is the column of the live workshop demo."
tags:
  - area/ui
  - type/feature
task: fj-017-state-revenue-share
---

**Branch:** feature/fj-017-state-revenue-share

**Description:** Added the column "Participação" (state item revenue over the item revenue of the block's filters, pt-BR percentage) to the `estados` table, and rebuilt the versioned `painel/index.html` with `uv run python run.py`. Tests: 3 new or extended cases failed before the change; full suite at harvest 244 passed, none failed or skipped. Follow-up: the column was not checked visually on a phone width beyond the existing tests.
