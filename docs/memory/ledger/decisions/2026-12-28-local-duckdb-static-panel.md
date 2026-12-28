---
id: 2026-12-28-local-duckdb-static-panel
date: 2026-12-28
title: Local Python and DuckDB pipeline with a static HTML panel
summary: Medallion pipeline runs locally on Python, DuckDB and Parquet; the panel is one static HTML file. No dbt, Docker, orchestrator or BI tool.
tags:
  - area/data
  - stack/python
  - type/infra
task:
superseded_by:
---

**Context:** Vivalar needs one trusted data source and a BI view, has not chosen a corporate BI tool, and gives no access to its transactional system yet. Source: PRD sections 4, 6 and 11.

**Decision:** SQL transformations run by DuckDB inside Python 3.11, Parquet storage per layer, and a panel generated as a single `painel/index.html` with data and Plotly embedded. Everything runs locally.

**Why:** Smallest stack for the client to maintain, no server or license, versioned with the code, and infrastructure stays undecided until the base proves useful.

**Alternatives considered:** dbt: an extra tool layer to maintain. Docker, orchestrator or server: premature before the infrastructure decision. Corporate BI tool: unknown whether Vivalar has a license.

**Consequences:** Gold Parquet is the output contract, so a BI tool can replace the panel without pipeline changes. Refresh is manual and full; incremental load waits for phase 3. All panel data ships inside the file, so gold grain drives its size.
