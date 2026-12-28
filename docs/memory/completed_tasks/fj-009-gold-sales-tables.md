---
task_id: fj-009
title: Gold sales, payments and map tables
goal: The five sales, payments and map tables of PRD annex D are built in data/gold from silver and match the official numbers.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-009-gold-sales-tables
base: develop
execution_skill: executing-plans
roadmap_idea: I3
epic: fj-E03
depends_on: []
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-009-gold-sales-tables

## Discovery notes

- Scope: create `pipeline/gold.py` and `tests/test_gold.py` with five tables: `gold_vendas`, `gold_receita_categoria_mes`, `gold_vendas_cidade`, `gold_pagamentos`, `gold_mapa`; wire `gold.run()` into `run.py` after `quality.run()`. The other seven tables belong to the next gold task, which extends this module.
- Decisions, defaults and the module contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28). Not asked again here.
- `gold_mapa` counts people and sellers with at least one valid sale in the window (pilot): 94,707 customers and 3,029 sellers. A person sits at the prefix of `dim_cliente`. Prefixes without coordinates stay in the table with null coordinates, so the totals hold.
- `venda_valida` is carried beside `status` in the four tables that have a status (epic default).
- Planning check over the real `data/silver` (2026-12-28), window and valid sales: 97,910 orders, 111,752 items, R$ 13,449,529.68 item revenue, R$ 2,234,177.06 freight, R$ 15,687,157.17 paid in 102,259 transactions. Payment types there: `credit_card` 75,676 transactions, `boleto` 19,479, `voucher` 5,590, `debit_card` 1,514. Rows at the declared grains, all statuses in the window: `gold_vendas` 1,328, `gold_receita_categoria_mes` 24,051, `gold_vendas_cidade` 23,236. City names repeat across states: 4,106 names, 4,296 state and city pairs.
- Planning check (2026-12-28): the module, the tests and the `run.py` change of this plan ran in a copy of the project outside the repository, over the real data.
  - A full `run.py` from `data/raw` ended with the five tables. The suite passed (84 tests, 14 of them new), and so did both Ruff checks. Fourteen deliberate rule changes each broke at least one new test, including one that drops `pedidos_unicos` and one that takes the seller state from the prefix.
  - Every value under § Implementation Plan, Task 3 is a result of that run. `gold_pagamentos` has 2,771 rows and `gold_mapa` 17,179 (14,948 customer and 2,231 seller rows; 265 people and 7 sellers are at prefixes without coordinates).
  - `pedidos` does not add up over category, seller state or payment type. With valid sales, 97,905 orders have items, but the rows of `gold_receita_categoria_mes` add up to 98,982 (98,706 pairs of order and category). The rows of `gold_pagamentos` add up to 100,116 for 97,910 orders.
  - Summing `pedidos` over the seller states counts 276 orders twice, 38 of 9,394 in `cama_mesa_banho`. Decision 6 below solves it.
  - The state of the CEP prefix (`dim_localizacao.uf`) differs from the registered state for 35 of the 3,029 sellers and for no customer. Decision 7 below picks the registered one.
  - 5 valid orders in the window have no item. They count in `pedidos` with zero revenue.
  - `payment_type` `not_defined` has 2 transactions of zero value in the window, both in orders that are not valid sales. They stay in the table.
  - DuckDB 2.0.1: Parquet stores `sum()` of an integer as DOUBLE, so every sum is cast. Relations have no `fetchone()`: use `con.execute(...).fetchone()` or `fetchall()`.
- Pilot decisions 6 and 7 of the epic (2026-12-28), taken after the first version of this plan:
  - 6: `gold_receita_categoria_mes` gets `pedidos_unicos`, one column beyond annex D, same grain. The order goes to the first of its seller states in alphabetical order, a technical choice that no screen shows.
  - 7: `gold_mapa.uf` is the registered state. The grain becomes `tipo`, `prefixo_cep`, `uf`. This replaces the `uf` source that fj-006 suggested for the map.
  - Checked over the real data against distinct counts in silver, every status: `pedidos_unicos` summed over the seller states is equal in all 13,241 cells of month, category, customer state and status, and `pedidos` in all 24,051 cells with the seller state. 17 prefixes hold sellers of more than one state. The sellers per state in `gold_mapa` equal the registered ones in every state.

## Objective

Create the gold layer with the five tables that feed the sales tab and the customers and sellers tab. Gold only filters, joins, sums and counts the columns that silver marked. It creates no definition and lists no order status.

### Module design

- `pipeline/gold.py` has the shape of `pipeline/silver.py`: `GOLD_DIR = ROOT / "data" / "gold"`, `TABLES` (name to SQL), `run()`. The next gold task adds entries to `TABLES`.
- `run(silver_dir: Path = silver.SILVER_DIR, gold_dir: Path = GOLD_DIR) -> dict[str, int]` creates one view per table of `silver.TABLES`, writes `<gold_dir>/<table>.parquet` and returns the rows per table.
- Two shared CTE strings, so each rule is written once: `PEDIDO` (orders of the window, with `status` and `ano_mes`) and `ITENS` (items added up to the order).
- Inner joins to the dimensions lose no row: `quality.run()` stops the pipeline before gold when a key has no match.

### Data contract

One Parquet file per table in `data/gold`, sorted by its columns in file order. All tables cover the analysis window (`na_janela`). Only `latitude` and `longitude` can be null. Types: counts and `soma_parcelas` BIGINT, money DECIMAL(18,2), coordinates DOUBLE, `venda_valida` BOOLEAN, the rest VARCHAR.

| Table | Grain columns | Measures | Rows |
|---|---|---|---|
| `gold_vendas` | `ano_mes`, `uf`, `status` | `pedidos`, `itens`, `receita_itens`, `receita_frete` | 1,328 |
| `gold_receita_categoria_mes` | `ano_mes`, `categoria`, `uf`, `uf_vendedor`, `status` | `pedidos`, `pedidos_unicos`, `itens`, `receita_itens`, `receita_frete` | 24,051 |
| `gold_vendas_cidade` | `ano_mes`, `uf`, `cidade`, `status` | `pedidos`, `receita_itens` | 23,236 |
| `gold_pagamentos` | `ano_mes`, `uf`, `status`, `tipo_pagamento` | `transacoes`, `pedidos`, `valor_pago`, `soma_parcelas` | 2,771 |
| `gold_mapa` | `tipo`, `prefixo_cep`, `uf` | `latitude`, `longitude`, `quantidade` | 17,179 |

- File order: grain columns, then measures. `venda_valida` comes right after `status` in the first four tables and is not part of the grain.
- `ano_mes`: purchase month, `YYYY-MM`. `uf` and `cidade` in the first four tables: address of the order, never of the person. A city is the pair `uf`, `cidade`.
- `status`: `order_status` as received, every status kept. `categoria`: `dim_produto.categoria`, with `nao_informado`. `uf_vendedor`: `dim_vendedor.uf`. `tipo_pagamento`: `payment_type` as received.
- `pedidos`: distinct orders at the grain. In `gold_vendas` and `gold_vendas_cidade` it adds up over every column, and an order without items counts with zero items and revenue. In `gold_receita_categoria_mes` it does not add up over `categoria` or `uf_vendedor`, nor in `gold_pagamentos` over `tipo_pagamento`. The other measures always add up, except as the next item says.
- `pedidos_unicos`: each order counts in only one `uf_vendedor` row of its month, category, customer state and status, and with 0 in the others. It adds up over every column but `categoria`. The panel sums `pedidos_unicos` without a seller state filter and `pedidos` with one state picked. A single row of `pedidos_unicos` has no meaning on its own.
- `valor_pago` is never revenue. `soma_parcelas` is the sum over transactions.
- `gold_mapa`: `tipo` is `cliente` or `vendedor`. `quantidade` counts people (`customer_unique_id`) or sellers with at least one valid sale in the window. A person sits at the prefix of `dim_cliente`, even when that address comes from an order outside the window. It has no month and no status. `uf` is the registered state (`dim_cliente.uf`, `dim_vendedor.uf`), the same as `uf_vendedor`, never the state of the prefix. Two rows can share a prefix, with the same coordinates.

## Inputs

- `data/silver/*.parquet`, as `pipeline/silver.py` writes them. If missing, run `uv run python run.py`.
- `pipeline/ingest.py` (`ROOT`, `sql_text`, `SOURCES`), `pipeline/silver.py` (`SILVER_DIR`, `TABLES`, the pattern of `run()`), `run.py`.
- `tests/test_silver.py`: pattern of the synthetic CSV rows, `build` and `read`.
- Epic `fj-E03` § Decomposition rationale; PRD §7.1 and annex D; `docs/definicoes.md` § Números oficiais.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/gold.py` | new: `GOLD_DIR`, `TABLES` with five queries, `run()` |
| `tests/test_gold.py` | new: acceptance tests on synthetic data |
| `run.py` | imports `gold` and calls `gold.run()` after `quality.run()` |
| `data/gold/*.parquet` | five files, ignored by Git |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `gold.run()` writes the five tables with exactly the columns, order and types of the contract and one row per grain key, logs one line per table and one total, and a rerun writes the same rows.
  - Test: `test_table_is_typed_at_its_grain` (one case per table), `test_rerun_writes_the_same_rows`, `test_logs_step_rows_and_duration`.
- [ ] `gold_vendas` and `gold_vendas_cidade` count every order of the window, in every status with `venda_valida` beside it; an order without items counts with zero, never null; the same city name in two states is two cities.
  - Test: `test_sales_count_every_order_of_the_window`, `test_city_is_kept_apart_per_state`.
- [ ] `gold_receita_categoria_mes` counts an order once per grain key in `pedidos`, however many items it has there, and once over all seller states in `pedidos_unicos`; it keeps products without category as `nao_informado`.
  - Test: `test_category_counts_an_order_once`, `test_unique_orders_add_up_over_the_seller_states`.
- [ ] `gold_pagamentos` counts transactions and distinct orders apart, per payment type.
  - Test: `test_payments_count_transactions_and_orders`.
- [ ] `gold_mapa` counts each person once, at the `dim_cliente` prefix, and each seller once, only with a valid sale in the window, under the registered state, and keeps prefixes without coordinates.
  - Test: `test_map_counts_people_and_sellers_with_a_valid_sale`.
- [ ] No monetary value is duplicated by a join: the totals of each table equal the fact rows of the orders in the window.
  - Test: `test_no_monetary_value_is_duplicated_by_a_join`.
- [ ] `uv run python run.py` builds gold after the quality checks, the real tables give the official numbers, and the quality gate passes.
  - Test: the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: exact rows of each table, from synthetic CSV files that go through `ingest.run`, `silver.run` and `gold.run`.
- Negative: orders canceled, unavailable, outside the window and without items; a person and a seller without any valid sale; a prefix without coordinates; one category bought from two seller states; two sellers of different states at one prefix.
- Regression: the rest of the suite. No existing test changes.
- Real data: a one-off check, not pytest, so the suite never depends on local data.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: build the gold sales, payments and map tables`). Do not touch `docs/`, except this task file.

### Task 1: failing tests

**Files:**
- Create: `tests/test_gold.py`

**Step 1:** Write `SAMPLES` in the format of `tests/test_silver.py` (header first, fields split on `|`; same headers). Rows:

```text
orders (approved and carrier dates empty; estimated date is any later day)
  o1|c1|delivered|2017-01-31 23:59:59|||2017-02-10 10:00:00|2017-02-20 00:00:00
  o2|c2|delivered|2017-01-10 10:00:00|||2017-01-20 10:00:00|2017-02-20 00:00:00    no item
  o3|c3|canceled|2017-01-10 10:00:00||||2017-02-20 00:00:00
  o4|c4|delivered|2018-09-01 00:00:00|||2018-09-10 10:00:00|2018-09-20 00:00:00    outside the window
  o5|c5|shipped|2018-08-31 23:59:59||||2018-09-20 00:00:00
  o6|c6|unavailable|2017-01-05 10:00:00||||2017-02-20 00:00:00                     no item
  o7|c7|delivered|2017-01-20 10:00:00|||2017-01-30 10:00:00|2017-02-20 00:00:00
order_items (order, item, product, seller, price, freight; any shipping_limit_date)
  o1 1 p1 s1 10.10 1.05    o1 2 p1 s1 10.10 1.05    o1 3 p2 s2 20.20 0.00    o3 1 p1 s3 5.05 2.10
  o4 1 p1 s4 99.00 9.00    o5 1 p1 s2 7.00 0.50     o7 1 p1 s1 3.00 0.30
  o7 2 p1 s5 4.00 0.40    (o7: one category, sellers of two states)
order_payments (order, sequential, type, installments, value)
  o1 1 credit_card 3 20.00    o1 2 voucher 1 10.00    o1 3 voucher 1 12.50        o2 1 boleto 1 9.00
  o3 1 boleto 1 7.15          o4 1 credit_card 1 108.00    o5 1 credit_card 2 7.50
  o6 1 voucher 1 4.00         o7 1 credit_card 4 7.70
customers  c1|u1|01000|city a|SP  c2|u2|01000|city a|SP  c3|u3|30000|city b|MG  c4|u2|40000|city d|BA
           c5|u1|30000|city a|MG  c6|u4|01000|city a|SP  c7|u5|30000|city b|MG
sellers    s1|01000|city a|SP  s2|88000|city f|PR  s3|30000|city b|MG  s4|30000|city b|MG
           s5|88000|city f|SC
products   p1 perfumaria (any attributes); p2 with every other field empty
category_translation  perfumaria|perfumery        order_reviews  one review of o1
geolocation  01000 -23.50 -46.60 SP;  30000 -19.90 -43.90 MG;  40000 40.00 -3.00 BA (outside Brazil);
             88000 -27.60 -48.50 SC (the record of s2 says PR)
```

**Step 2:** Add a `gold_dir` fixture (write the CSV files, run the three layers under `tmp_path`, return `tmp_path / "gold"`), a `read` helper as in `tests/test_silver.py`, and the tests named in the criteria. Compare whole rows, in file order, with money as `Decimal`:

```text
gold_vendas
  2017-01 MG canceled    False  1 1  5.05  2.10
  2017-01 MG delivered   True   1 2  7.00  0.70
  2017-01 SP delivered   True   2 3 40.40  2.10
  2017-01 SP unavailable False  1 0  0.00  0.00
  2018-08 MG shipped     True   1 1  7.00  0.50
gold_receita_categoria_mes (pedidos, pedidos_unicos, itens, money)
  2017-01 nao_informado SP PR delivered True   1 1 1 20.20 0.00
  2017-01 perfumaria    MG MG canceled  False  1 1 1  5.05 2.10
  2017-01 perfumaria    MG SC delivered True   1 1 1  4.00 0.40
  2017-01 perfumaria    MG SP delivered True   1 0 1  3.00 0.30
  2017-01 perfumaria    SP SP delivered True   1 1 2 20.20 2.10
  2018-08 perfumaria    MG PR shipped   True   1 1 1  7.00 0.50
gold_vendas_cidade
  2017-01 MG "city b" canceled    False  1  5.05
  2017-01 MG "city b" delivered   True   1  7.00
  2017-01 SP "city a" delivered   True   2 40.40
  2017-01 SP "city a" unavailable False  1  0.00
  2018-08 MG "city a" shipped     True   1  7.00
gold_pagamentos
  2017-01 MG canceled    False boleto      1 1  7.15 1
  2017-01 MG delivered   True  credit_card 1 1  7.70 4
  2017-01 SP delivered   True  boleto      1 1  9.00 1
  2017-01 SP delivered   True  credit_card 1 1 20.00 3
  2017-01 SP delivered   True  voucher     2 1 22.50 2
  2017-01 SP unavailable False voucher     1 1  4.00 1
  2018-08 MG shipped     True  credit_card 1 1  7.50 2
gold_mapa (coordinates with pytest.approx)
  cliente  30000 MG -19.90 -43.90 2
  cliente  40000 BA null   null   1
  vendedor 01000 SP -23.50 -46.60 1
  vendedor 88000 PR -27.60 -48.50 1
  vendedor 88000 SC -27.60 -48.50 1
```

- Seller state test: for the valid `perfumaria` rows of 2017-01 and `MG`, the sum of `pedidos` is 2 and the sum of `pedidos_unicos` is 1.
- Join test: `receita_itens` adds up to 59.45 in the three sales tables, `receita_frete` to 5.40 in the two that have it, `valor_pago` to 77.85. Read them with `con.execute("SELECT ... FROM read_parquet(?)", [path]).fetchone()`.
- Log lines: `step=gold table=<name> rows=<n> duration=<s>s`, then `step=gold tables=<n> rows=<n> duration=<s>s`. Compare the count with `len(gold.TABLES)`, so the next gold task does not break the test.

**Step 3:** Run `uv run pytest tests/test_gold.py`. Expect a collection error: `gold` cannot be imported.

### Task 2: the gold module

**Files:**
- Create: `pipeline/gold.py`
- Modify: `run.py:5` (import) and `run.py:14` (after `quality.run()`)

**Step 1:** Write a module docstring that says: sums and counts of PRD annex D, no definition created here, every status kept with `venda_valida` beside it, over which columns `pedidos` does not add up, and that `pedidos_unicos` also adds up over the seller state. Then the queries:

```python
# CTE with one row per order of the analysis window, whatever its status.
PEDIDO = """
        pedido AS (
            SELECT p.*, p.order_status AS status, d.ano_mes
            FROM fato_pedido p
            JOIN dim_data d ON d.data = p.data_compra
            WHERE p.na_janela
        )"""

# CTE with the items added up to the order, so a join never repeats an order.
ITENS = """
        itens_pedido AS (
            SELECT order_id, count(*) AS itens, sum(preco) AS receita_itens,
                sum(frete) AS receita_frete
            FROM fato_item_pedido
            GROUP BY order_id
        )"""

# Gold table name -> query over the silver views.
TABLES: dict[str, str] = {
    "gold_vendas": f"""
        WITH {PEDIDO}, {ITENS}
        SELECT ano_mes, uf, status, venda_valida,
            count(*) AS pedidos,
            CAST(coalesce(sum(itens), 0) AS BIGINT) AS itens,
            CAST(coalesce(sum(receita_itens), 0) AS DECIMAL(18, 2)) AS receita_itens,
            CAST(coalesce(sum(receita_frete), 0) AS DECIMAL(18, 2)) AS receita_frete
        FROM pedido
        LEFT JOIN itens_pedido USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_receita_categoria_mes": f"""
        WITH {PEDIDO},
        venda AS (
            SELECT i.order_id, d.categoria, v.uf AS uf_vendedor, count(*) AS itens,
                sum(i.preco) AS receita_itens, sum(i.frete) AS receita_frete,
                -- One seller state per order and category, the first in alphabetical order.
                v.uf = min(v.uf) OVER (PARTITION BY i.order_id, d.categoria) AS linha_unica
            FROM fato_item_pedido i
            JOIN dim_produto d USING (product_id)
            JOIN dim_vendedor v USING (seller_id)
            GROUP BY i.order_id, d.categoria, v.uf
        )
        SELECT ano_mes, categoria, uf, uf_vendedor, status, venda_valida,
            count(*) AS pedidos,
            count(*) FILTER (linha_unica) AS pedidos_unicos,
            CAST(sum(itens) AS BIGINT) AS itens,
            CAST(sum(receita_itens) AS DECIMAL(18, 2)) AS receita_itens,
            CAST(sum(receita_frete) AS DECIMAL(18, 2)) AS receita_frete
        FROM venda
        JOIN pedido USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_vendas_cidade": f"""
        WITH {PEDIDO}, {ITENS}
        SELECT ano_mes, uf, cidade, status, venda_valida,
            count(*) AS pedidos,
            CAST(coalesce(sum(receita_itens), 0) AS DECIMAL(18, 2)) AS receita_itens
        FROM pedido
        LEFT JOIN itens_pedido USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_pagamentos": f"""
        WITH {PEDIDO}
        SELECT p.ano_mes, p.uf, p.status, p.venda_valida, f.payment_type AS tipo_pagamento,
            count(*) AS transacoes,
            count(DISTINCT f.order_id) AS pedidos,
            CAST(sum(f.valor_pago) AS DECIMAL(18, 2)) AS valor_pago,
            CAST(sum(f.parcelas) AS BIGINT) AS soma_parcelas
        FROM fato_pagamento f
        JOIN pedido p USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_mapa": f"""
        WITH {PEDIDO},
        venda AS (SELECT order_id, customer_unique_id FROM pedido WHERE venda_valida),
        ponto AS (
            SELECT 'cliente' AS tipo, prefixo_cep, uf
            FROM dim_cliente
            WHERE customer_unique_id IN (SELECT customer_unique_id FROM venda)
            UNION ALL
            SELECT 'vendedor', prefixo_cep, uf
            FROM dim_vendedor
            WHERE seller_id IN (SELECT seller_id FROM fato_item_pedido JOIN venda USING (order_id))
        )
        SELECT tipo, prefixo_cep, p.uf, l.latitude, l.longitude, count(*) AS quantidade
        FROM ponto p
        JOIN dim_localizacao l USING (prefixo_cep)
        GROUP BY ALL
        ORDER BY ALL
    """,
}
```

**Step 2:** Write `run()` as in `pipeline/silver.py`, with views over `silver.TABLES` (use `from pipeline import silver`, because both modules have a `TABLES`) and `step=gold` in the log lines.

**Step 3:** In `run.py`, import `gold` and call `gold.run()` after `quality.run()`.

**Step 4:** Run the command of § Test Strategy. Expect 14 new tests to pass, with the parametrized cases counted, and no failure in the suite.

### Task 3: real data check and evidence

**Step 1:** Run `uv run python run.py`, then this check from the project root, with `uv run python - <<'EOF'` … `EOF`:

```python
import duckdb

from pipeline import gold

SALES = "sum(pedidos), sum(itens), sum(receita_itens), sum(receita_frete)"
CHECKS = {
    "sales": f"SELECT {SALES}, round(sum(receita_itens) / sum(pedidos), 2) "
    "FROM gold_vendas WHERE venda_valida",
    "category": "SELECT sum(pedidos), sum(pedidos_unicos), sum(itens), sum(receita_itens), "
    "sum(receita_frete) "
    "FROM gold_receita_categoria_mes WHERE venda_valida",
    "city": "SELECT sum(pedidos), sum(receita_itens), count(DISTINCT (uf, cidade)) "
    "FROM gold_vendas_cidade WHERE venda_valida",
    "payments": "SELECT sum(transacoes), sum(valor_pago), sum(soma_parcelas) "
    "FROM gold_pagamentos WHERE venda_valida",
    "map": "SELECT tipo, count(*), sum(quantidade), sum(quantidade) FILTER (latitude IS NULL) "
    "FROM gold_mapa GROUP BY ALL ORDER BY ALL",
    "all statuses": f"SELECT {SALES} FROM gold_vendas",
}
with duckdb.connect() as con:
    for table in gold.TABLES:
        con.read_parquet(str(gold.GOLD_DIR / f"{table}.parquet")).create_view(table)
    for name, query in CHECKS.items():
        for row in con.execute(query).fetchall():
            print(f"{name}:", *row)
```

Expected output:

```text
sales: 97910 111752 13449529.68 2234177.06 137.37
category: 98982 98706 111752 13449529.68 2234177.06
city: 97910 13449529.68 4296
payments: 102259 15687157.17 291699
map: cliente 14948 94707 265
map: vendedor 2231 3029 7
all statuses: 99092 112279 13541712.78 2244490.79
```

The `step=gold` log lines show the row counts of § Data contract. If a number differs, compare the code with the contract and fix only a coding error. Never change a rule to force a number. If the code follows the contract, record an `environment` note with both numbers.

**Step 2:** `git status --porcelain --untracked-files=all` lists no `.parquet` file.

**Step 3:** Fill `## Execution evidence` with the commands, the results, the `step=gold` lines and the check output, and `## Execution notes` with the dated notes or `No deviations from plan.`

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

**Tests executed:**

- `uv run pytest tests/test_gold.py` (before `pipeline/gold.py` existed)
- `uv run pytest`
- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run python run.py`, then the real data check of Task 3
- `git status --porcelain --untracked-files=all`

**Test results:**

- Red first: collection error, `cannot import name 'gold' from 'pipeline'`.
- `pytest`: 84 passed (14 new in `tests/test_gold.py`), 0 failed.
- `ruff check`: all checks passed. `ruff format --check`: 16 files already formatted.
- `run.py`: exit 0; quality 35 checks, 29 ok, 6 alerta, 0 falha; gold built after it.
- Real data check: every line equal to the expected output of Task 3.
- `git status`: no `.parquet` file listed.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: feature/fj-009-gold-sales-tables (uncommitted)
  - Command: `uv run python run.py` and the check of § Implementation Plan, Task 3
  - Summary: rows `gold_vendas` 1328, `gold_receita_categoria_mes` 24051, `gold_vendas_cidade` 23236, `gold_pagamentos` 2771, `gold_mapa` 17179 (`step=gold tables=5 rows=68565`). Valid sales: 97910 orders, 111752 items, 13449529.68 item revenue, 2234177.06 freight, ticket 137.37; category 98982 `pedidos`, 98706 `pedidos_unicos`; 4296 cities; 102259 transactions, 15687157.17 paid, 291699 installments; map 14948 customer rows with 94707 people (265 without coordinates), 2231 seller rows with 3029 sellers (7 without); all statuses 99092 orders, 112279 items, 13541712.78 and 2244490.79.
  - Raw output: terminal of the run; repeat the command to reproduce

## Delivery summary

The gold layer now exists with the five sales, payments and map tables of PRD annex D (plus `pedidos_unicos`, pilot decision 6 of the epic), built from silver on every `run.py`. Delivery entry: `ledger/deliveries/2026-12-28-fj-009-gold-sales-tables.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 84 passed (14 new); `ruff check` and `ruff format --check` clean; full `run.py` and the Task 3 check over the real data matched every expected line (agent, 2026-12-28).
- **Notes promoted:** none to route (`No deviations from plan.`).
- **Learnings and decisions:** none. Pilot decisions 6 and 7 stay recorded with their reasons in epic fj-E03.
- **Idea Bank:** I3 stays In Progress (open tasks remain)
