---
id: 2026-12-28-official-revenue-item-price
date: 2026-12-28
title: Official revenue is item revenue, without freight
summary: Vivalar revenue is the sum of item prices; freight is a separate measure and paid value is only reconciled per order, never called revenue.
tags:
  - area/data
  - type/docs
task: fj-005-definition-records
superseded_by:
---

**Context:** The pilot decided this on behalf of the client on 2026-12-28, from `docs/perfil-bronze.md`; client text in `docs/definicoes.md`. On the whole base, item price is R$ 13.59M, items plus freight R$ 15.84M and paid R$ 16.01M. Paid differs from items plus freight by more than one cent in 303 orders and includes R$ 0.16M from 775 orders without items.

**Decision:** Official revenue is receita de itens (`fato_item_pedido.preco`). Freight is a separate measure (`fato_item_pedido.frete`). Valor pago (`fato_pagamento.valor_pago`) is only reconciled per order. Average ticket is item revenue divided by the orders that count as sales.

**Why:** Item price exists per product, category and seller, so it adds up in every sales view. Paid value has no category.

**Alternatives considered:** Items plus freight: mixes product price with shipping. Paid value: includes orders without items and would need proration by category. Items joined to payments, R$ 20.31M: an engineering error that repeats payments.

**Consequences:** Item revenue does not equal the cash received; the reconciliation shows the difference. Silver aggregates items and payments per order before comparing them. Money is never prorated.
