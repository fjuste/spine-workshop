---
epic_id: fj-E02
title: One definition per number
goal: The 6 open business definitions are recorded with profile evidence and applied only in a tested silver layer of 9 tables.
roadmap_goal: G2
tags:
  - area/data
  - stack/python
  - type/feature
created_at: 2026-12-28
updated_at: 2026-12-28
---

# fj-E02-one-definition-per-number

## Goal

Deliver the silver part of phase 2 of the PRD (`docs/documentation/PRD-varejo-medalhao.md` §7.2, §8), which covers roadmap goal G2: each open definition is decided from `docs/perfil-bronze.md`, recorded in business language and as a ledger decision, and applied in one place, the silver layer. Gold (idea I3) will only add up what silver marks.

## Ideas

- I2

## Acceptance Criteria

- [ ] `docs/definicoes.md` (Portuguese, for the client) states the 6 definitions, each with rule, evidence and what it leaves out, and `docs/memory/ledger/decisions/` holds one entry per definition.
- [ ] `uv run python run.py` rebuilds bronze, profile and the 9 silver tables of PRD 7.2 in `data/silver`, at the declared grain, with no row lost against bronze.
- [ ] Each of the 6 definitions has at least one silver test on synthetic data, including "no monetary value is duplicated by a join".
- [ ] Silver totals equal bronze to the cent: item price R$ 13,591,643.70, freight R$ 2,251,909.54, paid R$ 16,008,872.12.
- [ ] On the real data the official numbers are: 97,910 valid orders, item revenue R$ 13,449,529.68, freight revenue R$ 2,234,177.06, average ticket R$ 137.37; 96,203 delivered orders, 89,672 of them on time (93.2%); 98,330 reviewed orders with mean score 4.09.
- [ ] Every check result is written for `gold_qualidade_dados`. An integrity failure stops the run after writing the results; a data finding is recorded as an alert and the run goes on.
- [ ] `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` pass.

## Decomposition rationale

Four slices: the definition records, the silver dimensions, the silver facts, and the checks that prove the layer. The records need nothing from the code, so they can run in parallel with the dimensions. The facts extend the silver module and its tests that the dimensions create. The checks read the finished silver tables and compare the documented figures with them, so they come last.

### Definitions (pilot on behalf of the client, 2026-12-28)

| # | Definition | Decision | Silver column |
|---|---|---|---|
| 1 | Official revenue | Receita de itens: sum of item price, freight excluded. Freight is a separate measure. Valor pago is only reconciled per order, never called receita and never prorated | `fato_item_pedido.preco`, `.frete`; `fato_pagamento.valor_pago` |
| 2 | Order statuses | Sales indicators count every status except `canceled` and `unavailable`. Silver keeps every order and marks the ones that count | `fato_pedido.venda_valida` |
| 3 | Delay basis | Promised date, in calendar days. Universe: status `delivered` with a delivery date. Shipping deadline stays out of this cycle | `fato_pedido.entregue`, `.no_prazo`, `.dias_atraso`, `.faixa_atraso` |
| 4 | Analysis window | Purchase month from 2017-01 to 2018-08. Silver keeps every order and marks the window; reconciliation against bronze uses the whole base | `fato_pedido.na_janela` |
| 5 | Review grain | One row per `review_id` and order. The valid score of an order is its latest answer | `fato_avaliacao.avaliacao_valida` |
| 6 | Customer address | A person has the address of the latest purchase. An order keeps its own address | `dim_cliente` and `fato_pedido`: `prefixo_cep`, `cidade`, `uf` |

### Consequences and defaults derived from the PRD

- `faixa_atraso` values: `adiantado`, `no_prazo`, `ate_3_dias`, `4_a_7_dias`, `mais_de_7_dias`, plus `sem_entrega` for an order outside the delivery universe. The average score counts every reviewed order in the window, whatever the status, as in annex G.
- A delivered order without a delivery date (8) counts as a sale and stays out of the delivery indicators.
- A null `order_approved_at` (160) stays null; no indicator uses it.
- A product without category becomes `nao_informado`. The Portuguese category is the display name; the 2 untranslated ones keep it and have a null English name.
- Freight zero (383 items) is kept as zero: every one of those items was shipped or delivered.
- Coordinates outside the Brazil box are dropped before the median. A CEP prefix used by a customer or seller with no valid point stays in `dim_localizacao` with null coordinates.

### Design

- `pipeline/silver.py` reads bronze only and writes `data/silver/<table>.parquet`. Money is `DECIMAL(18,2)`.
- Checks live in `pipeline/quality.py`, apart from silver, because no step reads the layer it writes. They write `data/quality/silver.parquet`.

## Out of scope

- Gold tables, panel and the reliability tab (idea I3).
- Seller performance, sentiment analysis and any indicator on the shipping deadline.
- Cleaning seller city names (some hold a state, a postal code or an e-mail). No planned table uses them.
- Confirming the definitions with the client: the pilot decides on their behalf.
