---
summary: >-
  Setup and run commands, dependencies, local-only constraints, security,
  testing and logging choices, plus open points and data risks. Open
  before setting up the environment, changing silver or touching raw data.
---

# Tech Context

## Development Setup
uv project scaffolded per PRD annex F (including the Ruff config).

- Install: `uv sync`.
- Data: Kaggle `olistbr/brazilian-ecommerce` unzipped into `data/raw` (browser login or CLI token).
- Run: `uv run python run.py` (ingest, profile, silver, quality, gold, panel; rewrites `docs/perfil-bronze.md` and `painel/index.html`, writes `data/silver`, `data/quality`, `data/gold`; fails on an integrity error). Test: `uv run pytest`; panel tests need Google Chrome and are skipped without it.
- Lint: `uv run ruff check --fix .`, `uv run ruff format .`
- Branches: solo developer, `main` + `develop` + `feature/*`, task prefix `fj`.

## Key Dependencies
Python 3.11, DuckDB (SQL over Parquet), Plotly (embedded in the HTML), uv with `uv.lock`, pytest, Ruff (line length 100).

## Technical Constraints
- Local only (VS Code, terminal); no new dependency without approval.
- Merge gate is local, no CI service: `pytest`, `ruff check`, `ruff format --check`.
- Observability: terminal log with step, rows written and duration. Silver check results (counts, never row values) go to `data/quality/silver.parquet`, all written before an integrity failure stops the run; `gold_qualidade_dados` publishes them.
- Security: no authentication, since the output is a local file; data is anonymized. Review comment text never reaches gold, only term counts.
- `data/`, `.venv/`, `__pycache__/` are ignored by Git.
- Raw CSVs need a real CSV parser: review comments contain line breaks and commas.
- Panel base maps need internet. Headless Chrome does not draw them and opens no window under 500 px (phone checks use a 390 px iframe).
- Coral `#E36414` (3.44:1 on white) colors marks, icons and borders only, never text.

## Environment Variables
None for the pipeline. The Kaggle CLI reads its own token; never commit it.

## Known Risks
- The 6 business definitions were decided by the pilot on behalf of the client, not confirmed with sales and operations (`docs/definicoes.md`, DEC 2026-12-28 entries) — a change is made in silver only.
- [Open] Corporate BI tool at Vivalar — impact: panel is final or a bridge.
- License: Olist data is CC BY-NC-SA 4.0. Use is non-commercial with attribution; commercial use needs other data or permission.
- Items joined directly to payments inflate paid value to R$ 20.31M — `pipeline/silver.py`.
- The profile confirmed PRD annex C and the 13 reference items. Two matches depend on the reading: on time compares calendar dates (timestamps give 91.9%, not 93.2%); latest review is by answer time (creation date gives 32.4%, not 32.5%).
