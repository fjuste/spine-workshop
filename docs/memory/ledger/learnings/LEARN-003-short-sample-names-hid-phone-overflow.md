---
id: LEARN-003
date: 2026-12-28
title: Short sample names hid a phone overflow
summary: A select grows to its longest option; sample text as long as the real one and check phone width on the real page too.
tags:
  - area/ui
  - area/data
  - type/feature
task: fj-011-panel-shell-sales-tab
---

**Symptoms:** The real panel scrolled sideways at 390 px (scroll width 376, client width 375) while the phone test on synthetic gold passed. Screenshots with `--hide-scrollbars` did not show it.

**Root cause:** A `select` takes the width of its longest option, and the real category names (up to 46 characters) are much longer than the sample ones.

**Detect early:** `painel_dom.dump_phone` on `painel/index.html`: `data-scroll-width` greater than `data-client-width`.

**Prevention:** Lay controls in `minmax(0, 1fr)` columns with `width: 100%`. Give layout tests sample text as long as the real data, and run the phone measure once over the real page.

**Regression test:** `test_phone_width_has_one_column_and_no_horizontal_scroll` (`tests/test_painel.py`).

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
