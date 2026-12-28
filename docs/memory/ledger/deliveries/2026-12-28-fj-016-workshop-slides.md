---
id: 2026-12-28-fj-016-workshop-slides
date: 2026-12-28
title: Workshop slides, run sheet and speaker lines
summary: "One-hour Spine workshop: offline 20-slide HTML deck, Portuguese run sheet with speaker lines and demo plan, and 9 acceptance tests."
why: "The talk about how the project was built is ready to rehearse, with its numbers checked against the repository."
tags:
  - type/docs
  - area/ui
task: fj-016-workshop-slides
---

**Branch:** feature/fj-016-workshop-slides

**Description:** `workshop/slides.html` (self-contained, opens from disk), `workshop/roteiro.md` (preparation, live demo, fallbacks and one section per slide) and `tests/test_workshop.py`. Evidence: red step 9 failed, then 9 passed; full suite 243 passed, `ruff check` and `ruff format --check` clean, at execution and again at harvest; screenshots of the 20 slides by the agent, 2026-12-28 (raw output in the session scratch folder, temporary). Follow-ups for the pilot: read the lines aloud; prepare and rehearse the two demo copies; check that the audience can open the repository addresses of the last slide; try the deck with the projector and clicker. Slide `errado` and its test quote "ainda não as confirmaram" from `docs/definicoes.md`, so confirming the definitions breaks `test_quoted_facts_match_their_source` until the slide is updated.
