---
summary: >-
  Scope, goals, phases, acceptance bar, out-of-scope list and stakeholders of
  vivalar-medalhao (medallion pipeline plus static HTML panel). Open when
  deciding whether something belongs in this cycle.
---

# Project Brief

Source: `docs/documentation/PRD-varejo-medalhao.md` (v7.4), cited below as PRD. It is self-contained; open its annexes for column-level detail.

## Project Name
vivalar-medalhao: single source of data in a medallion architecture for Vivalar Marketplace (home and lifestyle), delivered by Selbetti Tecnologia. This repo is a non-commercial workshop/demonstration on the public Olist dataset.

## Scope
1. Ingest the 9 CSV files into bronze as Parquet, untransformed.
2. Profile bronze: types, nulls, cardinality, duplicates, real grain (counts only, no row values).
3. Silver: 5 dimensions and 4 facts integrating all 9 sources (PRD 7.2).
4. Gold: the 12 aggregation tables of PRD annex D.
5. Panel: one HTML file with 5 tabs, filters and cards, generated from gold.
6. Acceptance tests, one file per layer, written before the code.
7. One entry point, `run.py`, that runs everything and regenerates the panel.
8. Agreed definitions documented in business language.

**Phases (PRD 8):** phase 1 = bronze + profile, which unlocks the definitions talk with the client; phase 2 = definitions, silver, gold, panel; phase 3 = out of the current scope.

**Panel delivery order if the cycle gets tight (PRD 10):** cards and sales, reliability, logistics, quality, maps last.

## Goals
- One definition per number, applied once in silver and visible to every team.
- The four team questions (PRD 2.3) answered with the same number by the panel and by a direct gold query.
- From-scratch run with a single command on a clean machine, no manual step.
- All three layer test suites pass, including "no monetary value is duplicated by a join".
- `ruff check` and `ruff format --check` report nothing.
- Every silver definition has a record with evidence from the profile; no new definition appears in gold or the panel.
- Panel checked against PRD 5.1 on a notebook and on a phone screen.

## Boundaries (Out of Scope)
- Next cycle: individual seller performance ranking (needs an agreed rule and minimum cutoff); comment sentiment analysis (this cycle counts frequent terms only); incremental load from the transactional system.
- Not planned: dbt, Docker, orchestrator, server, external database, BI tool, automatic refresh, predictive delay model.
- Personally identifiable data: the source is anonymized and stays that way.

## Stakeholders
- Client sponsor: Vivalar board, on behalf of operations, sales (comercial) and customer service (atendimento).
- Definition owners at the client: sales for revenue, operations for delay.
- Technical owner: data engineering, Selbetti; solo developer (Fernando Juste).
