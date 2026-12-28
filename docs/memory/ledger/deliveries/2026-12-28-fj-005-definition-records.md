---
id: 2026-12-28-fj-005-definition-records
date: 2026-12-28
title: Business definition records
summary: The 6 business definitions are recorded in Portuguese for the client and as six ledger decisions, with profile evidence
why: Anyone who questions a number can now read the rule, the evidence and what it leaves out
tags:
  - area/data
  - type/docs
task: fj-005-definition-records
---

**Branch:** feature/fj-005-definition-records

**Description:** `docs/definicoes.md` states the 6 definitions of epic `fj-E02` in Portuguese, each with rule, evidence, what it leaves out and discarded alternatives, plus the official numbers; six entries in `ledger/decisions/` hold the same decisions in English. The domain glossary gained three terms (venda válida, janela de análise, nota válida) and `tech-context.md` replaced six `[Open]` lines with one. No pipeline code. Evidence: a one-off check against bronze printed `OK: 17 figures, 6 definitions`, the document equals the approved text, `uv run pytest` 39 passed, Ruff check and format check clean, memory validator without warnings. Follow-ups: sales and operations have not confirmed the definitions; the last task of the epic compares the figures with silver.
