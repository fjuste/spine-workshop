---
summary: >-
  Medallion layer contracts, silver model, quality checks and failure policy, join
  and additivity rules, and deviations agents must not revert. Open before
  changing any layer, table grain or the panel's data contract.
---

# System Patterns

Gold and panel are planned (PRD 7.3).

## Optional Complementary Tooling

MkDocs is not active. To enable it later, see the Spine README; `docs/memory/` stays the source of truth.

## Architecture

`data/raw` (9 CSV) → bronze → silver → gold → `painel/index.html`. Local batch, full rebuild, no server.

| Layer | Module | Does | Forbidden |
|---|---|---|---|
| bronze | `pipeline/ingest.py` | One Parquet per file, all columns as text, plus `_ingested_at`, `_source_file` | Cleaning, casting, filtering |
| profile | `pipeline/profile.py` | Counts to `data/profile/` and `docs/perfil-bronze.md`; feeds `gold_perfil` | Row values in the output |
| silver | `pipeline/silver.py` | Typing, nulls, grain, dimensions, facts, every business definition | Reading its own layer |
| quality | `pipeline/quality.py` | Checks silver: integrity failure stops, finding is `alerta` | Changing data |
| gold | `pipeline/gold.py` | Sums and counts of PRD annex D | New definitions |
| panel | `pipeline/painel.py` | Filter, sum, divide by annex D formulas | New indicators or rules |

- `run.py` is the single entry point. Tests: `tests/`.
- `pipeline/reference.py` (called by profile) only reproduces PRD numbers, no business definitions; `pipeline/markdown.py` renders report tables.
- Silver: `dim_cliente` (person), `dim_localizacao` (CEP prefix, median coordinates), `dim_vendedor`, `dim_produto`, `dim_data`, `fato_pedido`, `fato_item_pedido`, `fato_pagamento`, `fato_avaliacao`. Grains: PRD 7.2; keys: annex B; gold grains: annex D.

## Design Patterns
- Each step exposes `run()`; no step writes to a layer it reads.
- Transformation is SQL run by DuckDB; Python handles orchestration, paths and contracts, never row-by-row logic.
- Aggregate items and payments to pedido grain before joining them, with a total-sum test.
- Gold stores additive columns only. Distinct counts do not add up across categories or months: use the table at the right grain or say the card ignores that filter.
- `ano_mes` is the purchase month.
- Unknown categories become an explicit "not informed" value, never a silent drop.

## Dependencies
Runtime `duckdb`, `plotly`; dev `pytest`, `ruff`. Anything else needs prior approval. See `tech-context.md`.

## Project-Specific Alterations

| Area | Platform/default expectation | What this project does | Code paths | Decision ref |
|---|---|---|---|---|
| Tooling | dbt, orchestrator, BI server | Plain Python + DuckDB SQL, static HTML | `pipeline/`, `run.py` | DEC 2026-12-28-local-duckdb-static-panel |
| Bronze types | Infer types on ingest | Everything stays text | `pipeline/ingest.py` | PRD 7.1 |
| Customer key | `customer_id` | Person key `customer_unique_id` | `pipeline/silver.py` | PRD annex C |
| Payments by category | Prorate paid value | Never prorated; reconciled per pedido | `pipeline/silver.py` | PRD annex D |
| Column names | Keep source names | `*_lenght` typos fixed in silver, mapping documented | `pipeline/silver.py` | PRD annex C |
