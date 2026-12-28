---
id: 2026-12-28-customer-address-latest-purchase
date: 2026-12-28
title: A person takes the address of the latest purchase
summary: A person takes the address of the latest purchase; each order keeps its own address, so sales by state follow the order.
tags:
  - area/data
  - type/docs
task: fj-005-definition-records
superseded_by:
---

**Context:** The pilot decided this on behalf of the client on 2026-12-28, from `docs/perfil-bronze.md`; client text in `docs/definicoes.md`. 96,096 persons have 99,441 customer codes. 250 persons have more than one CEP prefix, 122 more than one city and 39 more than one state. 43 orders were placed from a state other than the person's latest one (query on bronze).

**Decision:** `dim_cliente` holds the address of the latest purchase of the person. `fato_pedido` keeps the address of each order. Both use `prefixo_cep`, `cidade` and `uf`.

**Why:** The person needs one current address, and past sales must stay where they happened.

**Alternatives considered:** First address: becomes outdated when the person moves. Address of the person on every order: would move past sales to the current state.

**Consequences:** Customer counts by place use the person; sales, delivery and score by place use the order, so the two can differ. 269 persons have a tie on the latest purchase time, always with the same address (query on bronze), so the tie does not change the result.
