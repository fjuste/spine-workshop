---
id: 2026-12-28-fj-013-logistics-quality-tabs
date: 2026-12-28
title: Logistics and quality tabs
summary: Panel Logística and Qualidade tabs: delivery promise, delay by state and month, scores by delay band, category rankings and low-score terms
why: Operations and customer service now answer their questions with the same numbers as gold
tags:
  - area/ui
  - area/data
  - type/feature
task: fj-013-logistics-quality-tabs
---

**Branch:** feature/fj-013-logistics-quality-tabs

**Description:** Two new files, `tab_logistica.js` and `tab_qualidade.js`, with their tests; no shared file changed. The versioned `painel/index.html` was regenerated from the real data and shows 96,203 delivered orders, 93.2% on time, delay 10.6 days, slack 11.8 days, mean score 4.09 and 15 categories under the 50-review cutoff. Evidence: `uv run pytest` 197 passed, none skipped (49 new); `ruff check` and `ruff format --check` clean; agent check of the real page and headless screenshots at 1366 px and 390 px in both themes (2026-12-28; raw output temporary). Not looked at: mouse hover and a normal browser. Suggested follow-ups: singular form of the cutoff sentence with one category left out, and the missing label of a near-zero bar at 390 px.
