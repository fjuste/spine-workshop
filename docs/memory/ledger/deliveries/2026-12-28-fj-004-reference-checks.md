---
id: 2026-12-28-fj-004-reference-checks
date: 2026-12-28
title: PRD reference checks in the profile report
summary: Profile report checks 13 PRD figures (all match) and 18 annex C hypotheses (all confirmed) and counts the 6 open definitions
why: Phase 1 closed: PRD numbers reproduce from bronze and the G2 definitions have counts
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-004-reference-checks
---

**Branch:** feature/fj-004-reference-checks

**Description:** `pipeline/reference.py` adds three sections to `docs/perfil-bronze.md`: the 13 reference items (PRD 2.2 and annex G), the 18 annex C hypotheses and the counts behind the 6 open definitions; `markdown_table` moved to `pipeline/markdown.py`. Tests: `uv run pytest` 39 passed, Ruff check and format check clean. Real-data run by the agent on 2026-12-28: 13 of 13 match, 18 of 18 confirmed, same report bytes on rerun, no row value found in the report, raw checksums unchanged. A clean copy (`uv sync`, `run.py`) wrote 9 bronze files with 1,550,922 records, equal to an independent CSV count, and the same report. Matches depend on the chosen rules printed in the report (calendar dates; latest review by answer timestamp). Follow-ups: `/spine-epic I2`; `global/` narrative on the profile step needs the pilot's approval.
