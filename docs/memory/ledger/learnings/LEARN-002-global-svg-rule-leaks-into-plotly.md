---
id: LEARN-002
date: 2026-12-28
title: Global svg rule restyled the Plotly charts
summary: A bare svg CSS rule meant for icons also strokes Plotly's SVG; scope icon styles by class and look at a screenshot.
tags:
  - area/ui
  - stack/python
  - type/feature
task: fj-011-panel-shell-sales-tab
---

**Symptoms:** Axis ticks and donut labels looked bold and outlined; every DOM test passed.

**Root cause:** `style.css` set `fill: none; stroke: currentColor` on the `svg` element selector for the line icons, and Plotly draws its charts and texts as SVG in the same page.

**Detect early:** Chart text that looks heavier than page text in a screenshot. `--dump-dom` tests do not see computed styles.

**Prevention:** Style icons through their containers or classes (`.marca svg`, `.menu svg`, `.sparkline`), never through a bare `svg` selector. Look at screenshots in both themes after a style change.

**Regression test:** None automated; screenshot of `painel/index.html` with headless Chrome.

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
- 2026-12-28 — task fj-016-workshop-slides (a descendant selector sized nested nodes and text spilled out of inner boxes; the DOM stage test passed, screenshots showed it)
