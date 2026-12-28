---
id: 2026-12-28-bootstrap-baseline
date: 2026-12-28
title: Memory bank baseline from the greenfield kickoff
summary: Kickoff held from PRD v7.4 plus five pilot answers; business definitions stay open until the phase 1 profile.
tags:
  - area/data
  - type/docs
task:
superseded_by:
---

**Context:** Empty repo with a self-contained PRD (`docs/documentation/PRD-varejo-medalhao.md`, v7.4). There was no code to assess, so the kickoff interview replaced the assessment.

**Decision:** The PRD answered product, problem, scope, domain, stack and hosting. The pilot settled the rest on 2026-12-28:

- Nature: workshop or demonstration, non-commercial, with attribution to Olist.
- Reference products: none beyond PRD 5.1.
- Merge gate: local only (pytest and Ruff), no CI service.
- Observability: terminal log only.
- Team: solo, `main` + `develop` + `feature/*`, task prefix `fj`.

**Why:** The PRD defers business definitions to phase 1 on purpose, so they rest on profile evidence and not on assumption. The baseline records them as open instead of choosing.

**Alternatives considered:** Adopting the PRD defaults (promised date for delay, 2017-01 to 2018-08 window) as final: rejected, because the PRD marks them as pending confirmation.

**Consequences:** Silver planning depends on the phase 1 profile. Deferred topics are the `[Open]` items in `global/tech-context.md` § Known Risks. Stack rationale: DEC 2026-12-28-local-duckdb-static-panel.
