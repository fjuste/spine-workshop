---
task_id: fj-007
title: Silver facts with the business definitions
goal: run.py builds the four silver facts from bronze, typed, at the declared grain, with the 6 business definitions applied as columns.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-007-silver-facts
base: develop
execution_skill: executing-plans
roadmap_idea: I2
epic: fj-E02
depends_on: [fj-006]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-007-silver-facts

## Discovery notes

- Scope: `fato_pedido`, `fato_item_pedido`, `fato_pagamento`, `fato_avaliacao` only, added to the silver module and tests of fj-006. Quality checks and reconciliation belong to the next task; gold (sums, term extraction) to idea I3.
- The 6 definitions, their silver column names, `faixa_atraso` values and the defaults (8 delivered orders without date, null approval date, zero freight) are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28).
- Original date columns (PRD annex C): bronze already keeps the text, so silver holds only the typed column, with the source name. A filled value that does not convert fails the run instead of becoming null (pilot, 2026-12-28).
- Keys keep the source names, as in the dimensions; Portuguese names only for annex D measures and definition columns.
- `fato_avaliacao` keeps the comment title and message, which gold needs to count terms (annex D `gold_termos_avaliacao`). The text stays in `data/`, never in gold, the reports or the log.
- Planning defaults, not asked to the pilot: `parcelas` and `nota` follow the rule for annex D measures; a tie on the latest answer goes to the latest creation date, then the greatest `review_id` (the order `pipeline/reference.py` uses; bronze has no such tie); the three day counts are null outside the delivery universe.
- Planning check (2026-12-28): the listings of § Implementation Plan ran on a copy of the project outside the repository, on top of the listings of fj-006. The 62 tests and both Ruff checks passed, and eleven deliberate rule changes each broke a test. Over the real `data/bronze`:
  - All official numbers of the epic and the money totals match to the cent.
  - `fato_pedido`: 98,207 `venda_valida`, 99,092 `na_janela`, 96,470 `entregue`. 5 of the 97,910 sales in the window have no item.
  - `faixa_atraso` in the window: `adiantado` 88,381, `sem_entrega` 2,889, `mais_de_7_dias` 2,860, `ate_3_dias` 1,869, `4_a_7_dias` 1,802, `no_prazo` 1,291.
  - `fato_avaliacao`: 98,673 valid reviews and 551 older ones.
  - Every key of a fact finds its order or dimension. No amount has more than 2 decimals, so no cast rounds.
  - Reconciliation from the facts: 303 orders differ by more than one cent, 775 have no item, 1 has no payment.
  - For idea I3: the mean promised time is 24.3 days in the window and 24.4 on the whole base (annex G and the definitions text).

## Objective

Build the four facts of the silver layer (PRD 7.2) in the module of fj-006, and apply definitions 1 to 5 and the order side of definition 6 as columns. Gold will only filter, join, sum and count.

### Module design

- Add `fato_pedido`, `fato_item_pedido`, `fato_pagamento` and `fato_avaliacao` to `silver.TABLES`, after the dimensions. `run()`, `run.py` and the logging do not change.
- Each query reads the bronze views only and ends with `ORDER BY` its key. No bronze row is filtered out: definitions are flags, never a `WHERE`.
- Each definition is written once. The other facts get `venda_valida`, `na_janela` and the address through `order_id`.
- Types are set with `CAST`, never `TRY_CAST`. Money is `DECIMAL(18,2)`.
- No new function, constant or public interface.

### Data contract

Column names: keys and plain attributes keep the source names. Annex D measures and definition columns are in Portuguese: `price` to `preco`, `freight_value` to `frete`, `payment_value` to `valor_pago`, `payment_installments` to `parcelas`, `review_score` to `nota`.

**`fato_pedido`**: one row per `order_id`. 99,441 rows.

| Column | Type | Rule |
|---|---|---|
| `order_id` | VARCHAR | Key, not null |
| `customer_unique_id` | VARCHAR | Person of the order (`customers`, through `customer_id`). Joins `dim_cliente` |
| `order_status` | VARCHAR | As received |
| `order_purchase_timestamp`, `order_approved_at`, `order_delivered_carrier_date`, `order_delivered_customer_date`, `order_estimated_delivery_date` | TIMESTAMP | Source names. Null stays null |
| `data_compra` | DATE | Date of the purchase. Joins `dim_data.data`, which gives `ano_mes` |
| `prefixo_cep`, `cidade`, `uf` | VARCHAR | Definition 6: from the order's own `customers` row, never from `dim_cliente` |
| `venda_valida` | BOOLEAN | Definition 2: status is not `canceled` nor `unavailable`. Not null |
| `na_janela` | BOOLEAN | Definition 4: `data_compra` from 2017-01-01 to 2018-08-31. Not null, whatever the status |
| `entregue` | BOOLEAN | Definition 3: status `delivered` with a delivery date. Not null |
| `no_prazo` | BOOLEAN | Delivery date not after the promised date. Null when not `entregue` |
| `dias_atraso` | INTEGER | Calendar days after the promised date, 0 when on time or early. Null when not `entregue` |
| `faixa_atraso` | VARCHAR | Not null. By calendar days from the promised to the delivery date: below 0 `adiantado`; 0 `no_prazo`; 1 to 3 `ate_3_dias`; 4 to 7 `4_a_7_dias`; 8 or more `mais_de_7_dias`; `sem_entrega` when not `entregue` |
| `dias_prazo_prometido` | INTEGER | Calendar days from purchase to promised date. Null when not `entregue` |
| `dias_prazo_real` | INTEGER | Calendar days from purchase to delivery date. Null when not `entregue` |

The column `no_prazo` covers the bands `adiantado` and `no_prazo`. The three day counts are null outside the delivery universe, so gold sums them without a rule.

**`fato_item_pedido`**: one row per `order_id`, `order_item_id`. 112,650 rows.

| Column | Type | Rule |
|---|---|---|
| `order_id` | VARCHAR | Key. Joins `fato_pedido` |
| `order_item_id` | INTEGER | Key |
| `product_id` | VARCHAR | Joins `dim_produto` |
| `seller_id` | VARCHAR | Joins `dim_vendedor` |
| `shipping_limit_date` | TIMESTAMP | Source column. No definition uses it |
| `preco` | DECIMAL(18,2) | Definition 1: receita de itens is its sum |
| `frete` | DECIMAL(18,2) | Receita de frete is its sum. Zero stays zero |

**`fato_pagamento`**: one row per `order_id`, `payment_sequential`. 103,886 rows.

| Column | Type | Rule |
|---|---|---|
| `order_id` | VARCHAR | Key. Joins `fato_pedido` |
| `payment_sequential` | INTEGER | Key |
| `payment_type` | VARCHAR | As received |
| `parcelas` | INTEGER | From `payment_installments` |
| `valor_pago` | DECIMAL(18,2) | As received, never prorated, never called revenue |

**`fato_avaliacao`**: one row per `review_id`, `order_id`. 99,224 rows.

| Column | Type | Rule |
|---|---|---|
| `review_id` | VARCHAR | Key. Never unique alone |
| `order_id` | VARCHAR | Key. Joins `fato_pedido` |
| `nota` | INTEGER | From `review_score` |
| `review_comment_title`, `review_comment_message` | VARCHAR | As received. They stay in `data/`: never in gold, reports or logs |
| `review_creation_date`, `review_answer_timestamp` | TIMESTAMP | Source names |
| `avaliacao_valida` | BOOLEAN | Definition 5: true for one row per order, the latest answer. A tie goes to the latest creation date, then the greatest `review_id` |

### What gold takes from silver (PRD annex D)

Every indicator filters `na_janela`. The month is `dim_data.ano_mes` joined on `data_compra`; customer state and city are `fato_pedido.uf` and `.cidade`; status is `fato_pedido.order_status`. `venda_valida` depends only on the status, so gold can keep it beside the status without changing its grain.

| Gold table | Silver source of the measures |
|---|---|
| `gold_vendas` | `pedidos`: rows of `fato_pedido`. `itens`, `receita_itens`, `receita_frete`: count and sums of `fato_item_pedido`, aggregated per order and left joined, so an order without items still counts |
| `gold_receita_categoria_mes` | `fato_item_pedido` joined to `fato_pedido`, `dim_produto.categoria` and `dim_vendedor.uf`. `pedidos`: distinct `order_id` |
| `gold_vendas_cidade` | Same as `gold_vendas`, by `uf` and `cidade` |
| `gold_pagamentos` | `fato_pagamento` joined to `fato_pedido`. `transacoes`: rows; `pedidos`: distinct `order_id`; sums of `valor_pago` and `parcelas` |
| `gold_entrega_promessa` | `fato_pedido`: rows, `entregue`, `no_prazo`, sums of `dias_atraso`, `dias_prazo_prometido`, `dias_prazo_real` |
| `gold_satisfacao_atraso` | `fato_avaliacao` with `avaliacao_valida`, joined to `fato_pedido.faixa_atraso`: rows, sum of `nota`, rows per `nota` |
| `gold_avaliacao_categoria` | Valid review joined to the distinct categories of the order (`fato_item_pedido`, `dim_produto`) |
| `gold_termos_avaliacao` | The two comment columns of `fato_avaliacao` where `nota` is 1 or 2 |
| `gold_conciliacao` | `fato_item_pedido` and `fato_pagamento`, each aggregated per order, joined to `fato_pedido`. The one-cent tolerance of PRD annex C has no silver column |
| `gold_mapa` | Dimensions only (fj-006) |

The columns cover the panel filters of PRD §5: period, customer state, order status, category and seller state.

## Inputs

- `pipeline/silver.py` and `tests/test_silver.py` as fj-006 leaves them (`TABLES`, `run`, `SAMPLES`, `build`, `read`, `by_key`, `Cell`).
- `data/bronze/*.parquet`: all columns text. If missing, run `uv run python run.py`.
- Epic `fj-E02`, § Definitions (6) and § Consequences and defaults.
- PRD §5, §7.1, §7.2, annexes B, C, D and G.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/silver.py` | four queries in `TABLES`; module docstring lists renames and definitions |
| `tests/test_silver.py` | fact tests on synthetic data; the rerun test covers all tables |
| `data/silver/fato_*.parquet` | four files, ignored by Git |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `silver.run()` writes the four facts with exactly the columns and types of the contract, one row per key and per bronze row, a rerun writes the same rows, and a filled date, amount or score that does not convert fails the run.
  - Test: `test_facts_are_typed_at_their_grain`, `test_rerun_writes_the_same_rows`, `test_fact_value_that_does_not_fit_its_type_fails_the_run`, `test_logs_step_rows_and_duration`.
- [ ] Official revenue (definition 1): `preco`, `frete` and `valor_pago` are exact decimals as received, each at its own grain, and no monetary value is duplicated by a join.
  - Test: `test_revenue_is_item_price_with_freight_apart`, `test_no_monetary_value_is_duplicated_by_a_join`.
- [ ] Order statuses and analysis window (definitions 2 and 4): every order is kept; `venda_valida` is false only for `canceled` and `unavailable`; `na_janela` is true from 2017-01-01 to 2018-08-31 by purchase date.
  - Test: `test_every_status_but_canceled_and_unavailable_is_a_sale`, `test_analysis_window_follows_the_purchase_date`.
- [ ] Delay basis (definition 3): the delivery columns and the six `faixa_atraso` values follow calendar days against the promised date, over delivered orders with a date.
  - Test: `test_delay_is_counted_in_calendar_days_against_the_promise`.
- [ ] Review grain (definition 5): one row per `review_id` and order, and one valid review per order, the latest answer.
  - Test: `test_latest_answer_is_the_valid_review_of_an_order`.
- [ ] Customer address (definition 6): each order keeps its own address, while the person has the latest one.
  - Test: `test_order_keeps_its_own_customer_address`.
- [ ] On the real data the facts give the official numbers of the epic and the money totals of bronze to the cent, and the quality gate passes.
  - Test: the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: synthetic rows built so that a wrong reading gives a different result (latest answer is not the latest creation date; several items, payments and reviews on one order; delivery late in the day on the promised date).
- Negative: canceled and unavailable orders, both edges of the window, delivered order without a date, canceled order with a date, values that do not fit their type.
- Regression: the dimension tests of fj-006 and the rest of the suite. `SAMPLES` does not change; each fact test passes its own rows to `build`.
- Real data: a one-off check, not pytest, so the suite never depends on local data.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: build the silver facts with the business definitions`). This task does not touch `docs/`, except this task file, so it can run beside fj-005.

The listings below ran at planning time on top of the listings of fj-006 (see § Discovery notes). If fj-006 ended with different code, keep its code and add only what is listed here.

### Task 1: failing tests

**Files:**
- Modify: `tests/test_silver.py`

**Step 1:** Make three edits:

- Imports: `from datetime import date, datetime, timedelta`, and add `from decimal import Decimal`.
- `Cell = str | int | float | Decimal | date | None`.
- In `test_rerun_writes_the_same_rows`, replace `DIMENSION_SCHEMAS` with `silver.TABLES` (two places).

**Step 2:** Append at the end of the file, after two blank lines:

```python
# Two orders: o1 delivered with two items, two payments and two reviews; o2 canceled.
FACTS: dict[str, list[str]] = {
    **SAMPLES,
    "orders": [
        SAMPLES["orders"][0],
        "o1|c1|delivered|2017-03-10 23:00:00|2017-03-11 08:00:00|2017-03-12 09:00:00|"
        "2017-03-15 10:00:00|2017-03-30 00:00:00",
        "o2|c2|canceled|2017-01-30 10:00:00||||2017-02-20 00:00:00",
    ],
    "order_items": [
        SAMPLES["order_items"][0],
        "o1|2|p2|s2|2017-03-14 00:00:00|20.20|0.00",
        "o1|1|p1|s1|2017-03-14 00:00:00|10.10|1.05",
        "o2|1|p1|s1|2017-02-03 00:00:00|5.05|2.10",
    ],
    "order_payments": [
        SAMPLES["order_payments"][0],
        "o1|1|credit_card|3|20.00",
        "o1|2|voucher|1|13.00",
        "o2|1|boleto|1|7.15",
    ],
    "order_reviews": [
        SAMPLES["order_reviews"][0],
        "r1|o1|2|late|very slow|2017-03-16 00:00:00|2017-03-17 00:00:00",
        "r2|o1|4|||2017-03-18 00:00:00|2017-03-19 00:00:00",
        "r1|o2|1|||2017-02-10 00:00:00|2017-02-11 00:00:00",
    ],
}

# fact -> (bronze source, number of key columns, (column, type) in file order, key first).
FACT_SCHEMAS: dict[str, tuple[str, int, list[tuple[str, str]]]] = {
    "fato_pedido": (
        "orders",
        1,
        [
            ("order_id", "VARCHAR"),
            ("customer_unique_id", "VARCHAR"),
            ("order_status", "VARCHAR"),
            ("order_purchase_timestamp", "TIMESTAMP"),
            ("order_approved_at", "TIMESTAMP"),
            ("order_delivered_carrier_date", "TIMESTAMP"),
            ("order_delivered_customer_date", "TIMESTAMP"),
            ("order_estimated_delivery_date", "TIMESTAMP"),
            ("data_compra", "DATE"),
            ("prefixo_cep", "VARCHAR"),
            ("cidade", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("na_janela", "BOOLEAN"),
            ("entregue", "BOOLEAN"),
            ("no_prazo", "BOOLEAN"),
            ("dias_atraso", "INTEGER"),
            ("faixa_atraso", "VARCHAR"),
            ("dias_prazo_prometido", "INTEGER"),
            ("dias_prazo_real", "INTEGER"),
        ],
    ),
    "fato_item_pedido": (
        "order_items",
        2,
        [
            ("order_id", "VARCHAR"),
            ("order_item_id", "INTEGER"),
            ("product_id", "VARCHAR"),
            ("seller_id", "VARCHAR"),
            ("shipping_limit_date", "TIMESTAMP"),
            ("preco", "DECIMAL(18,2)"),
            ("frete", "DECIMAL(18,2)"),
        ],
    ),
    "fato_pagamento": (
        "order_payments",
        2,
        [
            ("order_id", "VARCHAR"),
            ("payment_sequential", "INTEGER"),
            ("payment_type", "VARCHAR"),
            ("parcelas", "INTEGER"),
            ("valor_pago", "DECIMAL(18,2)"),
        ],
    ),
    "fato_avaliacao": (
        "order_reviews",
        2,
        [
            ("review_id", "VARCHAR"),
            ("order_id", "VARCHAR"),
            ("nota", "INTEGER"),
            ("review_comment_title", "VARCHAR"),
            ("review_comment_message", "VARCHAR"),
            ("review_creation_date", "TIMESTAMP"),
            ("review_answer_timestamp", "TIMESTAMP"),
            ("avaliacao_valida", "BOOLEAN"),
        ],
    ),
}


def records(silver_dir: Path, table: str) -> list[dict[str, Cell]]:
    """Return the rows of a silver table as column -> value."""
    schema, rows = read(silver_dir, table)
    names = [name for name, _ in schema]
    return [dict(zip(names, row, strict=True)) for row in rows]


def order_row(
    order_id: str,
    status: str = "delivered",
    bought: str = "2017-03-01 23:00:00",
    delivered: str = "",
) -> str:
    """Return one orders row of customer c1, promised for 2017-03-20."""
    return f"{order_id}|c1|{status}|{bought}|||{delivered}|2017-03-20 00:00:00"


def with_orders(tmp_path: Path, rows: list[str]) -> dict[str, dict[str, Cell]]:
    """Build silver with these orders and return fato_pedido by order_id."""
    silver_dir = build(tmp_path, {**SAMPLES, "orders": [SAMPLES["orders"][0], *rows]})
    return {str(row["order_id"]): row for row in records(silver_dir, "fato_pedido")}


def test_facts_are_typed_at_their_grain(tmp_path: Path) -> None:
    """Each fact has the contract columns and one row per bronze row and key."""
    silver_dir = build(tmp_path, FACTS)

    for table, (source, width, schema) in FACT_SCHEMAS.items():
        columns, found = read(silver_dir, table)
        keys = [row[:width] for row in found]
        assert columns == schema, table
        assert all(None not in key for key in keys), table
        assert keys == sorted(set(keys)), table
        assert len(found) == len(FACTS[source]) - 1, table

    delivered, canceled = records(silver_dir, "fato_pedido")
    assert delivered["order_approved_at"] == datetime(2017, 3, 11, 8)
    assert delivered["data_compra"] == date(2017, 3, 10)
    assert canceled["order_approved_at"] is None


def test_revenue_is_item_price_with_freight_apart(tmp_path: Path) -> None:
    """Price, freight and paid value stay as received, each at its own grain."""
    silver_dir = build(tmp_path, FACTS)

    items = records(silver_dir, "fato_item_pedido")
    assert [(row["preco"], row["frete"]) for row in items] == [
        (Decimal("10.10"), Decimal("1.05")),
        (Decimal("20.20"), Decimal("0.00")),
        (Decimal("5.05"), Decimal("2.10")),
    ]
    paid = records(silver_dir, "fato_pagamento")
    assert [(row["payment_type"], row["parcelas"], row["valor_pago"]) for row in paid] == [
        ("credit_card", 3, Decimal("20.00")),
        ("voucher", 1, Decimal("13.00")),
        ("boleto", 1, Decimal("7.15")),
    ]


def test_no_monetary_value_is_duplicated_by_a_join(tmp_path: Path) -> None:
    """The joins gold needs keep every total, with several items, payments and reviews."""
    silver_dir = build(tmp_path, FACTS)

    with duckdb.connect() as con:
        for table in silver.TABLES:
            con.read_parquet(str(silver_dir / f"{table}.parquet")).create_view(table)
        by_item = con.execute("""
            SELECT count(*), sum(i.preco), sum(i.frete)
            FROM fato_item_pedido i
            JOIN fato_pedido p USING (order_id)
            JOIN dim_data d ON d.data = p.data_compra
            JOIN dim_cliente c USING (customer_unique_id)
            JOIN dim_produto USING (product_id)
            JOIN dim_vendedor USING (seller_id)
        """).fetchone()
        by_order = con.execute("""
            SELECT count(*), sum(itens), sum(pago), count(nota)
            FROM fato_pedido
            LEFT JOIN (
                SELECT order_id, sum(preco + frete) AS itens FROM fato_item_pedido GROUP BY 1
            ) USING (order_id)
            LEFT JOIN (
                SELECT order_id, sum(valor_pago) AS pago FROM fato_pagamento GROUP BY 1
            ) USING (order_id)
            LEFT JOIN (
                SELECT order_id, nota FROM fato_avaliacao WHERE avaliacao_valida
            ) USING (order_id)
        """).fetchone()

    assert by_item == (3, Decimal("35.35"), Decimal("3.15"))
    assert by_order == (2, Decimal("38.50"), Decimal("40.15"), 2)


def test_every_status_but_canceled_and_unavailable_is_a_sale(tmp_path: Path) -> None:
    """Every order is kept; only two statuses do not count."""
    statuses = ["approved", "canceled", "created", "delivered"]
    statuses += ["invoiced", "processing", "shipped", "unavailable"]

    orders = with_orders(tmp_path, [order_row(status, status) for status in statuses])

    assert {key: row["venda_valida"] for key, row in orders.items()} == {
        status: status not in ("canceled", "unavailable") for status in statuses
    }


def test_analysis_window_follows_the_purchase_date(tmp_path: Path) -> None:
    """From the first moment of 2017-01 to the last of 2018-08, whatever the status."""
    purchases = {
        "w1": "2016-12-31 23:59:59",
        "w2": "2017-01-01 00:00:00",
        "w3": "2018-08-31 23:59:59",
        "w4": "2018-09-01 00:00:00",
    }

    orders = with_orders(
        tmp_path, [order_row(key, "canceled", bought) for key, bought in purchases.items()]
    )

    assert {key: row["na_janela"] for key, row in orders.items()} == {
        "w1": False,
        "w2": True,
        "w3": True,
        "w4": False,
    }


def test_delay_is_counted_in_calendar_days_against_the_promise(tmp_path: Path) -> None:
    """Bought 2017-03-01, promised 2017-03-20: bands and terms of delivered orders."""
    none = (False, None, None, "sem_entrega", None, None)
    # order_id -> (status, delivery, entregue, no_prazo, atraso, faixa, prometido, real)
    cases = {
        "d1": ("delivered", "2017-03-15 01:00:00", True, True, 0, "adiantado", 19, 14),
        "d2": ("delivered", "2017-03-20 23:59:59", True, True, 0, "no_prazo", 19, 19),
        "d3": ("delivered", "2017-03-21 00:10:00", True, False, 1, "ate_3_dias", 19, 20),
        "d4": ("delivered", "2017-03-23 10:00:00", True, False, 3, "ate_3_dias", 19, 22),
        "d5": ("delivered", "2017-03-24 10:00:00", True, False, 4, "4_a_7_dias", 19, 23),
        "d6": ("delivered", "2017-03-27 10:00:00", True, False, 7, "4_a_7_dias", 19, 26),
        "d7": ("delivered", "2017-03-28 10:00:00", True, False, 8, "mais_de_7_dias", 19, 27),
        "d8": ("delivered", "", *none),
        "d9": ("canceled", "2017-03-25 10:00:00", *none),
    }

    orders = with_orders(
        tmp_path,
        [order_row(key, case[0], delivered=case[1]) for key, case in cases.items()],
    )

    columns = ("entregue", "no_prazo", "dias_atraso", "faixa_atraso")
    columns += ("dias_prazo_prometido", "dias_prazo_real")
    for key, case in cases.items():
        assert tuple(orders[key][name] for name in columns) == case[2:], key


def test_latest_answer_is_the_valid_review_of_an_order(tmp_path: Path) -> None:
    """One row per review and order; ties go to the latest creation, then review_id."""
    reviews = [
        SAMPLES["order_reviews"][0],
        "r2|o1|1|||2017-03-16 00:00:00|2017-03-25 00:00:00",
        "r1|o1|5|||2017-03-18 00:00:00|2017-03-19 00:00:00",
        "r3|o2|4|||2017-03-16 00:00:00|2017-03-17 00:00:00",
        "r3|o3|4|||2017-03-16 00:00:00|2017-03-17 00:00:00",
        "r5|o4|3|||2017-03-16 00:00:00|2017-03-20 00:00:00",
        "r4|o4|2|||2017-03-16 00:00:00|2017-03-20 00:00:00",
    ]

    silver_dir = build(tmp_path, {**SAMPLES, "order_reviews": reviews})

    found = {
        (row["review_id"], row["order_id"]): (row["nota"], row["avaliacao_valida"])
        for row in records(silver_dir, "fato_avaliacao")
    }
    assert found == {
        ("r1", "o1"): (5, False),
        ("r2", "o1"): (1, True),
        ("r3", "o2"): (4, True),
        ("r3", "o3"): (4, True),
        ("r4", "o4"): (2, False),
        ("r5", "o4"): (3, True),
    }


def test_order_keeps_its_own_customer_address(tmp_path: Path) -> None:
    """The person has the latest address; the older order does not move."""
    silver_dir = build(tmp_path, SAMPLES)

    orders = {row["order_id"]: row for row in records(silver_dir, "fato_pedido")}
    columns = ("customer_unique_id", "prefixo_cep", "cidade", "uf")
    assert tuple(orders["o1"][name] for name in columns) == ("u1", "20000", "city b", "RJ")
    assert tuple(orders["o2"][name] for name in columns) == ("u1", "01000", "city a", "SP")
    assert by_key(silver_dir, "dim_cliente")["u1"] == ("20000", "city b", "RJ")


@pytest.mark.parametrize(
    ("table", "row"),
    [
        ("orders", "o1|c1|delivered|yesterday|||2017-03-15 10:00:00|2017-03-30 00:00:00"),
        ("order_items", "o1|1|p1|s1|2017-03-14 00:00:00|ten|1.00"),
        ("order_payments", "o1|1|credit_card|1|R$ 11"),
        ("order_reviews", "r1|o1|five|||2017-03-16 00:00:00|2017-03-17 00:00:00"),
    ],
)
def test_fact_value_that_does_not_fit_its_type_fails_the_run(
    tmp_path: Path, table: str, row: str
) -> None:
    """A filled date, amount or score never becomes null."""
    with pytest.raises(duckdb.ConversionException):
        build(tmp_path, {**SAMPLES, table: [SAMPLES[table][0], row]})
```

**Step 3:** Run `uv run pytest tests/test_silver.py`. Expect 11 failures and 12 passes. The `orders` case of the conversion test already passes, because `dim_cliente` casts the purchase time.

### Task 2: the four facts

**Files:**
- Modify: `pipeline/silver.py`

**Step 1:** In the module docstring, replace the two `*_lenght` mapping lines and the closing quotes with:

```text
    product_name_lenght        -> product_name_length
    product_description_lenght -> product_description_length

Fact measures take the names of PRD annex D:

    price -> preco, freight_value -> frete, payment_value -> valor_pago,
    payment_installments -> parcelas, review_score -> nota

The business definitions of epic fj-E02 are applied here and nowhere else:

    1 official revenue   fato_item_pedido.preco, .frete; fato_pagamento.valor_pago
    2 order statuses     fato_pedido.venda_valida
    3 delay              fato_pedido.entregue, .no_prazo, .dias_atraso, .faixa_atraso
    4 analysis window    fato_pedido.na_janela
    5 review grain       fato_avaliacao.avaliacao_valida
    6 customer address   dim_cliente and fato_pedido: prefixo_cep, cidade, uf
"""
```

**Step 2:** Add to `TABLES`, after the `dim_data` entry:

```python
    "fato_pedido": """
        WITH pedido AS (
            SELECT o.order_id, c.customer_unique_id, o.order_status,
                CAST(o.order_purchase_timestamp AS TIMESTAMP) AS order_purchase_timestamp,
                CAST(o.order_approved_at AS TIMESTAMP) AS order_approved_at,
                CAST(o.order_delivered_carrier_date AS TIMESTAMP) AS order_delivered_carrier_date,
                CAST(o.order_delivered_customer_date AS TIMESTAMP) AS order_delivered_customer_date,
                CAST(o.order_estimated_delivery_date AS TIMESTAMP) AS order_estimated_delivery_date,
                -- Definition 6: the order keeps its own address.
                c.customer_zip_code_prefix AS prefixo_cep, c.customer_city AS cidade,
                c.customer_state AS uf
            FROM orders o
            LEFT JOIN customers c USING (customer_id)
        ),
        calendario AS (
            SELECT *,
                CAST(order_purchase_timestamp AS DATE) AS data_compra,
                CAST(order_estimated_delivery_date AS DATE) AS prometido,
                CAST(order_delivered_customer_date AS DATE) AS recebido,
                -- Definition 3: the delivery universe, in calendar days.
                order_status = 'delivered' AND recebido IS NOT NULL AS entregue,
                CASE WHEN entregue THEN date_diff('day', prometido, recebido) END AS desvio
            FROM pedido
        )
        SELECT order_id, customer_unique_id, order_status, order_purchase_timestamp,
            order_approved_at, order_delivered_carrier_date, order_delivered_customer_date,
            order_estimated_delivery_date, data_compra, prefixo_cep, cidade, uf,
            -- Definition 2.
            order_status NOT IN ('canceled', 'unavailable') AS venda_valida,
            -- Definition 4.
            data_compra BETWEEN DATE '2017-01-01' AND DATE '2018-08-31' AS na_janela,
            entregue,
            desvio <= 0 AS no_prazo,
            -- greatest() skips nulls, so the CASE keeps an order without delivery null.
            CAST(CASE WHEN entregue THEN greatest(desvio, 0) END AS INTEGER) AS dias_atraso,
            CASE
                WHEN NOT entregue THEN 'sem_entrega'
                WHEN desvio < 0 THEN 'adiantado'
                WHEN desvio = 0 THEN 'no_prazo'
                WHEN desvio <= 3 THEN 'ate_3_dias'
                WHEN desvio <= 7 THEN '4_a_7_dias'
                ELSE 'mais_de_7_dias'
            END AS faixa_atraso,
            CAST(CASE WHEN entregue THEN date_diff('day', data_compra, prometido) END AS INTEGER)
                AS dias_prazo_prometido,
            CAST(CASE WHEN entregue THEN date_diff('day', data_compra, recebido) END AS INTEGER)
                AS dias_prazo_real
        FROM calendario
        ORDER BY order_id
    """,
    "fato_item_pedido": """
        SELECT order_id, CAST(order_item_id AS INTEGER) AS order_item_id, product_id, seller_id,
            CAST(shipping_limit_date AS TIMESTAMP) AS shipping_limit_date,
            -- Definition 1: item price is revenue; freight stays apart.
            CAST(price AS DECIMAL(18, 2)) AS preco,
            CAST(freight_value AS DECIMAL(18, 2)) AS frete
        FROM order_items
        ORDER BY order_id, order_item_id
    """,
    "fato_pagamento": """
        SELECT order_id, CAST(payment_sequential AS INTEGER) AS payment_sequential, payment_type,
            CAST(payment_installments AS INTEGER) AS parcelas,
            -- Definition 1: paid value is never prorated.
            CAST(payment_value AS DECIMAL(18, 2)) AS valor_pago
        FROM order_payments
        ORDER BY order_id, payment_sequential
    """,
    "fato_avaliacao": """
        SELECT review_id, order_id, CAST(review_score AS INTEGER) AS nota,
            review_comment_title, review_comment_message,
            CAST(review_creation_date AS TIMESTAMP) AS review_creation_date,
            CAST(review_answer_timestamp AS TIMESTAMP) AS review_answer_timestamp,
            -- Definition 5: the latest answer of the order.
            row_number() OVER (
                PARTITION BY order_id
                ORDER BY CAST(review_answer_timestamp AS TIMESTAMP) DESC,
                    CAST(review_creation_date AS TIMESTAMP) DESC,
                    review_id DESC
            ) = 1 AS avaliacao_valida
        FROM order_reviews
        ORDER BY review_id, order_id
    """,
```

**Step 3:** Run `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`. All pass (62 tests, if nothing else was merged).

### Task 3: real data and evidence

**Step 1:** Run `uv run python run.py`. Then run this check:

```bash
uv run python - <<'EOF'
import duckdb

con = duckdb.connect()
for table in ("fato_pedido", "fato_item_pedido", "fato_pagamento", "fato_avaliacao"):
    con.execute(f"CREATE VIEW {table} AS SELECT * FROM 'data/silver/{table}.parquet'")
con.execute("""
    CREATE VIEW itens AS SELECT order_id, sum(preco) AS preco, sum(frete) AS frete
    FROM fato_item_pedido GROUP BY order_id
""")
checks = {
    "rows": "SELECT (SELECT count(*) FROM fato_pedido), (SELECT count(*) FROM fato_item_pedido), "
    "(SELECT count(*) FROM fato_pagamento), (SELECT count(*) FROM fato_avaliacao)",
    "price, freight, paid": "SELECT (SELECT sum(preco) FROM itens), "
    "(SELECT sum(frete) FROM itens), (SELECT sum(valor_pago) FROM fato_pagamento)",
    "sales, revenue, freight, ticket": "SELECT count(*), sum(preco), sum(frete), "
    "round(sum(preco) / count(*), 2) FROM fato_pedido LEFT JOIN itens USING (order_id) "
    "WHERE venda_valida AND na_janela",
    "delivered, on time, percent": "SELECT count(*), count(*) FILTER (WHERE no_prazo), "
    "round(100 * avg(no_prazo::INTEGER), 1) FROM fato_pedido WHERE entregue AND na_janela",
    "reviewed, mean score": "SELECT count(*), round(avg(nota), 2) FROM fato_pedido "
    "JOIN fato_avaliacao USING (order_id) WHERE avaliacao_valida AND na_janela",
}
for label, query in checks.items():
    print(f"{label}: {' | '.join(str(value) for value in con.execute(query).fetchone())}")
EOF
```

Expected output:

```text
rows: 99441 | 112650 | 103886 | 99224
price, freight, paid: 13591643.70 | 2251909.54 | 16008872.12
sales, revenue, freight, ticket: 97910 | 13449529.68 | 2234177.06 | 137.37
delivered, on time, percent: 96203 | 89672 | 93.2
reviewed, mean score: 98330 | 4.09
```

A different number: check the code against the data contract and fix only a coding error. Never change a rule to force a number. If the code follows the contract, record an `environment` note with both numbers.

**Step 2:** `git status --porcelain --untracked-files=all` lists no `.parquet` or `.csv` file, and `docs/perfil-bronze.md` is unchanged.

**Step 3:** Fill `## Execution evidence` with the commands, the results, the `step=silver` log lines and the check output. In `## Execution notes`, write `No deviations from plan.` or the dated notes. The definitions already have their ledger entries (fj-005), so harvest adds no decision for them.

## Execution notes

(Written by `/spine-execute` at the moment each fact happens — not in a batch at the end. Append-only: add new entries, never rewrite or delete earlier ones. `/spine-harvest` reads this section as its primary source, possibly in a new session, and appends the destination to each entry, e.g. `→ LEARN-023`, `→ DEC 2026-11-11-short-slug`, `→ no promotion`.)

Entry format: `- YYYY-MM-DD — <type> — <what happened>`. Types:

- `deviation` — what changed relative to the plan and why. If the change contradicts the plan, record it and stop for the human before continuing.
- `incident` — symptom, root cause, fix.
- `rework` — what was redone and why.
- `decision` — choice made during execution and its reason (candidate for a `ledger/decisions/` entry).
- `out-of-scope` — improvement found and not done.
- `environment` — fact discovered about infrastructure or an external service.
- `resume` — resume point when execution stops midway (see below). Temporary state; harvest does not promote it.

If execution stops midway (blocker, end of session), append a `resume` entry with the resume point: last completed step, next step, open blocker. Record the blocker itself as a separate `incident` or `environment` entry when it is worth learning from.

When nothing deviated, keep a single line: `No deviations from plan.`

No deviations from plan.

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest tests/test_silver.py` (red step, before the four queries)
- `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`

**Test results:**

- Red step: 11 failed, 12 passed, as the plan expected.
- Green: 62 passed; Ruff check `All checks passed!`; format check `12 files already formatted`.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-007-silver-facts` (before commit)
  - Command: `uv run python run.py`, then the check script of § Implementation Plan, Task 3, and `git status --porcelain --untracked-files=all`
  - Summary: the output matches the expected values of Task 3 in every line. Rows 99,441 / 112,650 / 103,886 / 99,224; price, freight and paid R$ 13,591,643.70 / 2,251,909.54 / 16,008,872.12; 97,910 valid sales in the window with item revenue R$ 13,449,529.68, freight R$ 2,234,177.06 and ticket R$ 137.37; 96,203 delivered, 89,672 on time (93.2%); 98,330 reviewed orders, mean score 4.09. No `.parquet` or `.csv` file listed by Git; `docs/perfil-bronze.md` unchanged.
  - Log lines: `step=silver table=fato_pedido rows=99441 duration=0.37s`; `table=fato_item_pedido rows=112650 duration=0.19s`; `table=fato_pagamento rows=103886 duration=0.12s`; `table=fato_avaliacao rows=99224 duration=0.26s`; `step=silver tables=9 rows=567320 duration=1.53s`
  - Raw output: terminal of the session, not stored

## Delivery summary

The silver layer now has its nine tables: the four facts were added to `pipeline/silver.py`, typed, at the declared grain, with the business definitions applied as columns and no bronze row filtered out. Quality checks and reconciliation (fj-008) remain. Delivery entry: `ledger/deliveries/2026-12-28-fj-007-silver-facts.md`.

- **Evidence (from `## Execution evidence`):** red step 11 failed, 12 passed; then `uv run pytest` 62 passed, Ruff check and format check clean. Real data run by the agent: row counts, money totals and official numbers match the plan in every line; no data file listed by Git.
- **Notes promoted:** none to promote (`No deviations from plan.`).
- **Learnings and decisions:** none; the definitions already have their ledger entries (fj-005).
- **Idea Bank:** I2 stays In Progress (open tasks remain)
