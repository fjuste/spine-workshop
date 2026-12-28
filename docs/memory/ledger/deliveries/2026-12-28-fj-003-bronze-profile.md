---
id: 2026-12-28-fj-003-bronze-profile
date: 2026-12-28
title: Bronze structural profile
summary: run.py now profiles bronze: column, key and category counts in data/profile Parquet and docs/perfil-bronze.md, with no row values
why: Counted evidence for the open definitions; person and review counts of annex C hold
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-003-bronze-profile
---

**Branch:** feature/fj-003-bronze-profile

**Description:** `pipeline/profile.py` profiles the 52 source columns of the 9 bronze tables (type, nulls, distinct values, 17 candidate keys, effective grain, values of categorical columns) into `data/profile/{columns,keys,categories}.parquet` and the versioned `docs/perfil-bronze.md`; `run.py` runs it after the ingestion. Tests: `uv run pytest` 27 passed, Ruff check and format check clean. Real-data run by the agent on 2026-12-28: row counts equal to bronze, same report bytes on rerun, no row value found in the report, raw checksums unchanged. Follow-ups: fj-004 adds the reference checks; `global/` narrative on the profile step needs the pilot's approval.
