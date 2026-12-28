---
summary: >-
  Setup and run commands, dependencies, local-only constraints, security,
  testing and logging choices, plus open definitions and data risks. Open
  before setting up the environment, planning silver or touching raw data.
---

# Tech Context

## Development Setup
uv project scaffolded per PRD annex F (including the Ruff config).

- Install: `uv sync`.
- Data: Kaggle `olistbr/brazilian-ecommerce` unzipped into `data/raw` (browser login or CLI token).
- Run: `uv run python run.py` (ingest, then profile; rewrites `docs/perfil-bronze.md`). Test: `uv run pytest`.
- Lint: `uv run ruff check --fix .`, `uv run ruff format .`
- Branches: solo developer, `main` + `develop` + `feature/*`, task prefix `fj`.

## Key Dependencies
Python 3.11, DuckDB (SQL over Parquet), Plotly (embedded in the HTML), uv with `uv.lock`, pytest, Ruff (line length 100).

## Technical Constraints
- Local only (VS Code, terminal); no new dependency without approval.
- Merge gate is local, no CI service: `pytest`, `ruff check`, `ruff format --check`.
- Observability: terminal log with step, rows written and duration. Check results go to `gold_qualidade_dados`.
- Security: no authentication, since the output is a local file; data is anonymized. Review comment text never reaches gold, only term counts.
- `data/`, `.venv/`, `__pycache__/` are ignored by Git.
- Raw CSVs need a real CSV parser: review comments contain line breaks and commas.

## Environment Variables
None for the pipeline. The Kaggle CLI reads its own token; never commit it.

## Known Risks
- [Open] Official revenue, with sales — impact: silver measures, all sales numbers.
- [Open] Delay basis, promised date (PRD default) or shipping deadline, with operations — impact: `gold_entrega_promessa`, `gold_satisfacao_atraso`.
- [Open] Which order statuses, cancelled included, enter each indicator — impact: every gold table.
- [Open] Analysis window, suggested 2017-01 to 2018-08 — impact: trends.
- [Open] Review grain: `review_id` repeats and 547 orders have several; annex G keeps the latest per order — impact: `fato_avaliacao`.
- [Open] Address of a person with several CEP prefixes; the PRD sets no rule — impact: `dim_cliente`, `gold_mapa`.
- [Open] Corporate BI tool at Vivalar — impact: panel is final or a bridge.
- [Open] Coral `#E36414` has 3.44:1 contrast on white, below the 4.5:1 rule of PRD 5.1 — impact: light theme alert text.
- License: Olist data is CC BY-NC-SA 4.0. Use is non-commercial with attribution; commercial use needs other data or permission.
- Items joined directly to payments inflate paid value to R$ 20.31M — `pipeline/silver.py`.
- The profile confirmed PRD annex C and the 13 reference items. Two matches depend on the reading: on time compares calendar dates (timestamps give 91.9%, not 93.2%); latest review is by answer time (creation date gives 32.4%, not 32.5%).
