---
id: 2026-12-28-delay-against-promised-date
date: 2026-12-28
title: Delay is measured against the promised date
summary: Delay is the calendar days from promised to delivery date, over delivered orders with a date; the shipping deadline stays out of this cycle.
tags:
  - area/data
  - type/docs
task: fj-005-definition-records
superseded_by:
---

**Context:** The pilot decided this on behalf of the client on 2026-12-28, from `docs/perfil-bronze.md`; client text in `docs/definicoes.md`. Of 96,470 delivered orders with a date, 6,534 are late against the promised date (6.8%). 8,711 were handed to the carrier after the shipping deadline, but only 1,814 are late on both bases.

**Decision:** An order is late when its delivery calendar date is after the promised calendar date. The universe is status `delivered` with a delivery date. Silver columns: `fato_pedido.entregue`, `.no_prazo`, `.dias_atraso`, `.faixa_atraso`. Bands: `adiantado`, `no_prazo`, `ate_3_dias`, `4_a_7_dias`, `mais_de_7_dias`, and `sem_entrega` for an order outside the universe.

**Why:** The promised date is what the buyer sees, and the PRD already measures delay against it.

**Alternatives considered:** Shipping deadline: measures the seller, not the buyer's experience. Comparing timestamps: 7,826 late orders, because the promised date has no time and a delivery during the promised day would count as late.

**Consequences:** The promise is loose (24.4 days promised, 12.5 real), so the on-time rate looks good; both terms must be shown beside it. Seller delay is not visible in this cycle. Delay versus score is association, never cause, in every client text.
