---
id: 2026-12-28-fj-015-panel-acceptance
date: 2026-12-28
title: Acceptance on a clean run
summary: "Clean run gives 12 gold tables and the panel, screen matches gold, display rules documented, 4 defects fixed; maps checked by the pilot."
why: "The four team questions now give the same number on screen and in gold, from one command."
tags:
  - area/data
  - area/ui
  - type/feature
  - type/docs
task: fj-015-panel-acceptance
---

**Branch:** feature/fj-015-panel-acceptance

**Description:** Acceptance of epic fj-E03 and PRD 9. One command on a clean clone with only `data/raw` rebuilds every layer and the panel; gold gives the official numbers; `docs/definicoes.md` has the section `Regras de exibição do painel`; `painel/index.html` is the page of that run. Fixed: the entry point test no longer rewrites the versioned page, the maps open with the whole of Brazil, "1 ficou de fora" in the singular, and near-zero bars keep their label. Evidence: 234 passed, none skipped, on the clone and on the branch; `ruff check` and `ruff format --check` clean; screen against gold `checked=105 failures=0`; agent, 2026-12-28, 20 screenshots at 1366 px and 390 px in both themes and software WebGL maps (raw output in the session scratch folder, temporary). The pilot checked the base maps in a normal browser, in both themes, on 2026-12-28, after the harvest. Follow-up: the map subtitle does not say that a prefix with sellers of two registered states gets two points.
