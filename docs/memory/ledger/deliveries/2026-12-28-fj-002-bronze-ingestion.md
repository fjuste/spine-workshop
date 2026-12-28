---
id: 2026-12-28-fj-002-bronze-ingestion
date: 2026-12-28
title: Bronze ingestion of the 9 sources
summary: run.py writes the 9 CSVs as all-text bronze Parquet; 1,550,922 records, counts checked with an independent parser.
why: The sources are now queryable as received, so the profile can give evidence for the open definitions.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-002-bronze-ingestion
---

**Branch:** feature/fj-002-bronze-ingestion

**Description:** `pipeline/ingest.py` writes one Parquet per CSV into `data/bronze` (every column text, plus `_ingested_at` and `_source_file`; only empty fields become NULL; missing files and malformed records fail the run), `run.py` is the single entry point and `tests/test_bronze.py` holds the acceptance tests on synthetic CSVs. Evidence: `uv run pytest` 18 passed; Ruff check and format check clean; agent-run `uv run python run.py` on 2026-12-28 wrote 9 files, 1,550,922 records, equal to Python `csv` and PRD annex A, with `data/raw` unchanged by checksum and no data file visible to Git.
