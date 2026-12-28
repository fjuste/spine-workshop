---
id: 2026-12-28-sales-exclude-canceled-unavailable
date: 2026-12-28
title: Sales count every status except canceled and unavailable
summary: Sales indicators count every order status except canceled and unavailable; silver keeps all orders and marks the ones that count.
tags:
  - area/data
  - type/docs
task: fj-005-definition-records
superseded_by:
---

**Context:** The pilot decided this on behalf of the client on 2026-12-28, from `docs/perfil-bronze.md`; client text in `docs/definicoes.md`. 625 orders are `canceled` (R$ 0.10M in items) and 609 are `unavailable`, 603 of them without items. 1,729 other orders are not delivered yet.

**Decision:** Item revenue, freight, orders and average ticket count every status except `canceled` and `unavailable`. Silver keeps every order and marks the ones that count in `fato_pedido.venda_valida`.

**Why:** An order in progress is a sale already made; a canceled or unavailable one is not.

**Alternatives considered:** Delivered only, R$ 13.22M: drops sales still on the way. Every status: counts orders that were canceled or could not be served.

**Consequences:** Inside the analysis window, 1,182 orders and R$ 92,183.10 in items do not count. The 8 delivered orders without a delivery date count as sales but stay out of the delivery indicators. The mean score ignores this mark. A sales total can fall when an order is canceled later.
