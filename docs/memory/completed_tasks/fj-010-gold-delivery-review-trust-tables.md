---
task_id: fj-010
title: Gold delivery, review and trust tables
goal: The seven delivery, review and reliability tables of PRD annex D are built in data/gold and match the official numbers and the PRD reconciliation totals.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-010-gold-delivery-review-trust-tables
base: develop
execution_skill: executing-plans
roadmap_idea: I3
epic: fj-E03
depends_on: [fj-009]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: [LEARN-001]
---

# fj-010-gold-delivery-review-trust-tables

## Discovery notes

- Scope: extend `pipeline/gold.py` and `tests/test_gold.py` (created by fj-009) with seven tables: `gold_entrega_promessa`, `gold_satisfacao_atraso`, `gold_avaliacao_categoria`, `gold_termos_avaliacao`, `gold_conciliacao`, `gold_qualidade_dados`, `gold_perfil`. No panel work.
- Decisions, defaults and the module contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28). Not asked again here.
- `gold_entrega_promessa` has a `status` and is filtered by it in the panel, whose default is "Vendas válidas" (PRD 5), so it carries `venda_valida` like the sales tables.
- `gold_conciliacao` covers the whole base. Its totals must reproduce PRD 2.2 (items, delivered only and all orders; items plus freight; paid) and the 303 divergent orders, 775 without items and 1 without payment.
- DuckDB 2.0.1, found while planning fj-009: relations have no `fetchone()`, and an uncast sum of integers is written to Parquet as DOUBLE.
- Planning check (2026-12-28): the module, the tests and a full `run.py` from `data/raw` of this plan ran in a copy of the project outside the repository, on top of the fj-009 listings.
  - All 99 tests passed (15 new ones) with both Ruff checks. Sixteen deliberate rule changes each broke at least one test.
  - Every row count and figure in § Implementation Plan, Task 3 comes from that run. They agree with direct queries on silver, the official numbers, PRD 2.2 and annex C (303, 775, 1), and the bridge of `docs/definicoes.md` (92,183.10 and 49,930.92).
  - `profile.run` and `quality.run` work on the fj-009 sample. Without the two new folder arguments, a test would read the real `data/quality` and `data/profile`.
  - In the window the mean promised delivery time is 24.3 days and the real one 12.5. `docs/definicoes.md` § 3 quotes 24.4 for the whole base, so the panel shows 24.3.
  - Delay by state (AL 21.5%, MA 17.5%, SE 15.4%, SP 4.5%) and peak months (2018-03, 2018-02, 2017-11) match PRD annex G.
  - Categories: 74, of which 15 have fewer than 50 reviewed orders.
  - Terms: the source house names found in comments are lannister, stark, targaryen and baratheon. The 269 terms that pass the cutoff were read one by one: no person name.

## Objective

Complete the gold layer with the tables of the logistics, quality and reliability tabs. Gold only filters, joins, sums and counts what silver marked, and publishes the profile and quality results of the run. The one tolerance it applies (a paid value more than one cent off) is the one of the quality check.

- `pipeline/gold.py` (from fj-009) gets seven entries in `TABLES`, after the five existing ones.
- `run()` gets two folders: `run(silver_dir, gold_dir, quality_dir=quality.QUALITY_DIR, profile_dir=profile.PROFILE_DIR)`, and registers the views `quality_results` (`<quality_dir>/silver.parquet`) and `profile_columns` (`<profile_dir>/columns.parquet`).
- `run.py` does not change: fj-009 already calls `gold.run()` after `quality.run()`.

### Data contract

One Parquet file per table in `data/gold`, sorted by its columns in file order: the order of the rows below, grain first. No column is null. Counts and `soma_*` are BIGINT, money DECIMAL(18,2), `pct_nulos` DOUBLE, `venda_valida` BOOLEAN, the rest VARCHAR. `ano_mes` (`YYYY-MM`, purchase month) and `uf` (state of the order address) are as in fj-009.

| Table | Grain columns | Other columns | Rows |
|---|---|---|---|
| `gold_entrega_promessa` | `ano_mes`, `uf`, `status`, then `venda_valida` (not grain) | `pedidos`, `pedidos_entregues`, `entregues_no_prazo`, `soma_dias_atraso`, `soma_prazo_prometido`, `soma_prazo_real` | 1,328 |
| `gold_satisfacao_atraso` | `ano_mes`, `uf`, `faixa_atraso` | `pedidos_avaliados`, `soma_nota`, `qtd_nota_1`, `qtd_nota_2`, `qtd_nota_3`, `qtd_nota_4`, `qtd_nota_5` | 1,954 |
| `gold_avaliacao_categoria` | `ano_mes`, `uf`, `categoria` | `pedidos_avaliados`, `soma_nota`, `notas_1_2`, `notas_4_5` | 11,619 |
| `gold_termos_avaliacao` | `ano_mes`, `uf`, `termo` | `ocorrencias` | 22,016 |
| `gold_conciliacao` | `ano_mes`, `status`, then `venda_valida` (not grain) | `receita_itens`, `receita_frete`, `valor_pago`, `diferenca`, `pedidos_divergentes`, `pedidos_sem_item`, `pedidos_sem_pagamento` | 136 |
| `gold_qualidade_dados` | `camada`, `tabela`, `verificacao` | `registros_afetados`, `resultado`, `executado_em` | 35 |
| `gold_perfil` | `camada`, `tabela`, `coluna` | `linhas`, `nulos`, `pct_nulos`, `distintos`, `duplicadas_na_chave`, `executado_em` | 52 |

Rules the panel tasks rely on:

- The first four tables cover the analysis window. `gold_conciliacao` covers the whole base (25 months). The last two describe the current run.
- `gold_entrega_promessa`: every status. `pedidos_entregues`, `entregues_no_prazo` and the three `soma_*` count only delivered orders with a delivery date, so they are 0 in other statuses. `soma_dias_atraso` adds late days only: divide by `pedidos_entregues - entregues_no_prazo`. All measures add up over every column.
- `gold_satisfacao_atraso`: reviewed orders in any status, with their valid score. `faixa_atraso` is `adiantado`, `no_prazo`, `ate_3_dias`, `4_a_7_dias`, `mais_de_7_dias` or `sem_entrega`; the mean score of 4.09 includes `sem_entrega`. All measures add up.
- `gold_avaliacao_categoria`: an order counts once in each of its categories, so measures add up over `ano_mes` and `uf`, never over `categoria`. An order without items is in none. The 50-order cutoff of the screen is the panel's (epic decision 3).
- `gold_termos_avaliacao`: `ocorrencias` counts the orders whose valid review has score 1 or 2 and has the term in title or message. `termo` is lower case, without accents, three letters or more, not a stop word nor a source house name, and found in 50 or more such reviews of the whole window. A filtered cell can hold less than 50. Adds up over `ano_mes` and `uf`, never over `termo`. No stemming (`produto` and `produtos` are two terms).
- `gold_conciliacao`: `diferenca` is `valor_pago - (receita_itens + receita_frete)`, orders without items or payment included. `pedidos_divergentes` counts orders with both sides that differ by more than R$ 0.01. Its `valor_pago` and the money of the months in `gold_vendas`, filtered by `venda_valida`, equal the official figures.
- `gold_qualidade_dados`: `camada` is `silver`; `resultado` is `ok`, `alerta` or `falha` (a `falha` stops the run before gold); `executado_em` is an ISO 8601 UTC string.
- `gold_perfil`: `camada` is `bronze`. `linhas` and `duplicadas_na_chave` are per table, repeated on each column: never add them over `coluna`. The source column order is not kept.

## Inputs

- What fj-009 leaves: `pipeline/gold.py` (`TABLES`, the CTE strings `PEDIDO` and `ITENS`, `run()`), `tests/test_gold.py` (`SAMPLES`, `SCHEMAS`, `money`, `read`, fixture `gold_dir`), `run.py`. If its `## Execution notes` record a deviation, follow the code.
- `data/silver`, `data/quality/silver.parquet`, `data/profile/columns.parquet`. If missing, run `uv run python run.py`.
- `pipeline/quality.py` (`QUALITY_DIR`, `run`), `pipeline/profile.py` (`PROFILE_DIR`, `run`).
- Epic `fj-E03` § Decomposition rationale; PRD §5, §2.2 and annex D; `docs/definicoes.md`.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/gold.py` | seven queries, their constants, two parameters in `run()`, docstrings |
| `tests/test_gold.py` | new helpers and tests; the fj-009 tests keep their expected rows |
| `data/gold/*.parquet` | seven more files, ignored by Git |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `gold.run()` writes twelve tables, the seven new ones with exactly the columns, order and types of the contract and one row per grain key, reading only the folders it receives.
  - Test: `test_table_is_typed_at_its_grain` (12 cases), `test_rerun_writes_the_same_rows`, `test_logs_step_rows_and_duration`.
- [ ] `gold_entrega_promessa` counts every order of the window, and delivery measures only from delivered orders with a date; the promised day itself is on time.
  - Test: `test_delivery_sums_only_delivered_orders`.
- [ ] `gold_satisfacao_atraso` and `gold_avaliacao_categoria` count each reviewed order of any status once, with its latest score, and once per category.
  - Test: `test_satisfaction_counts_the_valid_score_per_delay_band`, `test_category_score_counts_an_order_once_per_category`.
- [ ] `gold_termos_avaliacao` follows the term rules of the contract, and no comment text reaches gold.
  - Test: `test_terms_count_reviews_and_drop_rare_words`.
- [ ] `gold_conciliacao` covers the whole base without repeating any value, and its order counts equal the quality findings.
  - Test: `test_reconciliation_covers_the_whole_base`, `test_reconciliation_counts_match_the_quality_findings`, `test_no_monetary_value_is_duplicated_by_a_join`.
- [ ] `gold_qualidade_dados` and `gold_perfil` hold the results of the run as they were written.
  - Test: `test_run_results_are_published_as_they_are` (2 cases).
- [ ] On the real data the tables give the official numbers and the PRD 2.2 totals, and the quality gate passes.
  - Test: the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: exact rows from synthetic CSV files through every layer under `tmp_path`.
- Negative: late, undated, canceled, shipped and out-of-window orders; a review answered twice; orders without items or payment; a one cent difference; a word in 49 reviews, a stop word, a house name, a score of 5.
- Regression: the fj-009 expected rows do not change. Real data: a one-off check, not pytest.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: build the gold delivery, review and trust tables`). Do not touch `docs/`, except this task file.

### Task 1: failing tests

**Files:**
- Modify: `tests/test_gold.py`

**Step 1:** Import `profile` and `quality` too, and add three helpers:

- `run_gold(root)`: `gold.run(root / "silver", root / "gold", root / "quality", root / "profile")`. Every `gold.run` call of the file becomes `run_gold(gold_dir.parent)`; a missing folder argument would read the local data.
- `build(root, samples) -> Path`: the body of the fj-009 `gold_dir` fixture, taking the rows as argument, with `profile.run(root / "bronze", root / "profile", root / "perfil-bronze.md")` (never `docs/`) after ingest, `quality.run(root / "bronze", root / "silver", root / "quality")` after silver, then `run_gold(root)`; returns `root / "gold"`. `gold_dir` becomes `return build(tmp_path, SAMPLES)`.
- `rows_of(*tables)`, with pairs (table, data rows): `SAMPLES | {table: [SAMPLES[table][0], *rows] for table, rows in tables}`.

**Step 2:** Add the seven contract tables to `SCHEMAS`, with grain width 4 for `gold_entrega_promessa` and 3 for the others. In the join test add `gold_conciliacao`: `sum(receita_itens), sum(receita_frete), sum(valor_pago)` = 158.45, 14.40, 185.85.

**Step 3:** Add `DELIVERY = rows_of(...)` and a fixture `delivery_dir` that returns `build(tmp_path, DELIVERY)`. Orders `aN` belong to customer `cN`, person `uN`, prefix 01000, city a; `c4` and `c5` in RJ, the rest of c1 to c9 in SP. `sellers`, `geolocation` and `category_translation` stay as in `SAMPLES`; `products` adds `p3|bebes|40|287|1|225|16|10|14`. Seller is always `s1`.

```text
orders: purchase at 10:00; delivery date; promised date (empty approved and carrier)
  a1 delivered 2017-03-01 -> 2017-03-08, 2017-03-20    a2 delivered 03-02 -> 03-20 18:00, 03-20
  a3 delivered 03-03 -> 03-13, 03-10                   a4 delivered 03-04 -> 03-19, 03-14
  a5 delivered 03-05 -> 03-23, 03-15                   a6 delivered 03-06 -> (none), 03-20
  a7 canceled  03-07 -> 03-30, 03-10                   a8 shipped   03-08 -> (none), 03-20
  a9 delivered 2018-09-02 -> 2018-09-20, 2018-09-10    (outside the window)
order_items (order item product price freight; any shipping date)
  a1 1 p1 10 1 | a1 2 p1 10 1 | a1 3 p3 5 0.50 | a2 1 p1 20 2 | a3 1 p2 30 3 | a4 1 p3 40 4
  a5 1 p1 50 5 | a6 1 p1 60 6 | a8 1 p1 80 8 | a9 1 p1 90 9                  (a7 has none)
order_payments (order sequential type value; 1 installment)
  a1 1 credit_card 27.50 | a2 1 boleto 22.01 | a3 1 boleto 33.02 | a4 1 credit_card 40
  a4 2 voucher 4 | a5 1 credit_card 50 | a6 1 boleto 66 | a7 1 voucher 12 | a9 1 boleto 99
order_reviews (review order score; no comment; a later review id is a later answer)
  r1 a1 1 | r2 a1 5 | r3 a2 4 | r4 a3 3 | r5 a4 2 | r6 a5 1 | r7 a7 1 | r9 a9 1
```

**Step 4:** Add the tests of the criteria, comparing whole rows in file order, money as `Decimal`:

```text
gold_entrega_promessa
  2017-03 RJ delivered True  2 2 0 13 20 33
  2017-03 SP canceled  False 1 0 0  0  0  0
  2017-03 SP delivered True  4 3 2  3 44 35
  2017-03 SP shipped   True  1 0 0  0  0  0
gold_satisfacao_atraso (avaliados, soma, notas 1..5)
  2017-03 RJ 4_a_7_dias     1 2  0 1 0 0 0
  2017-03 RJ mais_de_7_dias 1 1  1 0 0 0 0
  2017-03 SP adiantado      1 5  0 0 0 0 1
  2017-03 SP ate_3_dias     1 3  0 0 1 0 0
  2017-03 SP no_prazo       1 4  0 0 0 1 0
  2017-03 SP sem_entrega    1 1  1 0 0 0 0
gold_avaliacao_categoria (avaliados, soma, notas_1_2, notas_4_5)
  2017-03 RJ bebes 1 2 1 0        2017-03 RJ perfumaria 1 1 1 0     2017-03 SP bebes 1 5 0 1
  2017-03 SP nao_informado 1 3 0 0                                  2017-03 SP perfumaria 2 9 0 2
gold_conciliacao (itens, frete, pago, diferenca, divergentes, sem_item, sem_pagamento)
  2017-03 canceled  False   0     0    12.00  12.00  0 1 0
  2017-03 delivered True  225.00 22.50 242.53  -4.97 2 0 0
  2017-03 shipped   True   80.00  8.00   0    -88.00 0 0 1
  2018-09 delivered True   90.00  9.00  99.00   0    0 0 0
```

- Parity test: on `delivery_dir`, the sums of the three counts of `gold_conciliacao` are (2, 1, 1), and `gold_qualidade_dados` has the same numbers in `registros_afetados` for `Valor pago difere de itens mais frete`, `Pedido sem item` and `Pedido sem pagamento`.
- `test_run_results_are_published_as_they_are`, parametrized with (`gold_qualidade_dados`, `quality/silver`) and (`gold_perfil`, `profile/columns`): the gold rows are not empty and equal `SELECT <the gold columns> FROM read_parquet(<root>/<source>.parquet) ORDER BY ALL`, on `gold_dir`.
- Terms test, on `build(tmp_path, ...)` with rows generated in the test: 50 delivered orders `t00`..`t49` of 2017-05, the first 30 in SP and 20 in RJ, scores alternating 1 and 2, title `Péssimo`, message `O produto não chegou. Produto RUIM da Lannister, ok`, plus ` quebrado` in the first 49. Add one SP order with score 5 and one of 2018-09-02 with score 1, both with message `quebrado`. One item and one payment for `t00`. Expected: for `RJ` (20) then `SP` (30), the rows `("2017-05", uf, term, count)` of `chegou`, `pessimo`, `produto`, `ruim`.

**Step 5:** Run `uv run pytest tests/test_gold.py`. Expect failures: `run()` takes no quality or profile folder yet.

### Task 2: the queries

**Files:**
- Modify: `pipeline/gold.py`

**Step 1:** Import `from pipeline import profile, quality, silver`. Add after `ITENS` (the stop words are Portuguese function words; the list decides the figures, so copy it as it is):

```python
# CTE with the valid review of each order (definition 5, marked by silver).
NOTA = """
        nota AS (
            SELECT order_id, nota, review_comment_title, review_comment_message
            FROM fato_avaliacao WHERE avaliacao_valida
        )"""

# A term in fewer reviews of the window than this never reaches gold.
MIN_REVIEWS_PER_TERM = 50

# Names the source puts in the place of company names in the comments.
HOUSE_NAMES = ("baratheon", "lannister", "stark", "targaryen")

# Portuguese function words, without accents. Shorter words are dropped by length.
STOP_WORDS = tuple(
    """
    agora ainda alem antes aos apenas apos aquela aquelas aquele aqueles aquilo assim ate cada caso
    com como das dela delas dele deles depois desde dessa desse dos ela elas ele eles entao entre
    era eram eramos essa essas esse esses esta estamos estao estas estava estavam estavamos este
    esteja estejam estejamos estes esteve estive estivemos estiver estivera estiveram estiveramos
    estiverem estivermos estivesse estivessem estivessemos estou foi fomos for fora foram foramos
    forem formos fosse fossem fossemos fui haja hajam hajamos hao havemos havia hei houve houvemos
    houver houvera houveram houveramos houverao houverei houverem houveremos houveria houveriam
    houveriamos houvermos houvesse houvessem houvessemos isso isto lhe lhes mais mas mesma mesmo meu
    meus mim minha minhas muita muito nao nas nem nenhum nenhuma nessa nesse nos nossa nossas nosso
    nossos num numa onde outra outras outro outros para pela pelas pelo pelos pode pois por porem
    porque posso pra pro qual qualquer quando quanto quase que quem sao seja sejam sejamos sem
    sempre sendo ser sera serao serei seremos seria seriam seriamos seu seus sido sim sob sobre
    somente somos sou sua suas tambem tem temos tenha tenham tenhamos tenho ter tera terao terei
    teremos teria teriam teriamos teu teus teve tinha tinham tinhamos tive tivemos tiver tivera
    tiveram tiveramos tiverem tivermos tivesse tivessem tivessemos toda todas todo todos tua tuas
    tudo uma umas uns vai varias varios vcs voce voces vos vou
    """.split()
)

SKIPPED_TERMS = ", ".join(sql_text(word) for word in STOP_WORDS + HOUSE_NAMES)
```

**Step 2:** Add to `TABLES`, after `gold_mapa`:

```python
    "gold_entrega_promessa": f"""
        WITH {PEDIDO}
        SELECT ano_mes, uf, status, venda_valida, count(*) AS pedidos,
            count(*) FILTER (entregue) AS pedidos_entregues,
            count(*) FILTER (no_prazo) AS entregues_no_prazo,
            CAST(coalesce(sum(dias_atraso), 0) AS BIGINT) AS soma_dias_atraso,
            CAST(coalesce(sum(dias_prazo_prometido), 0) AS BIGINT) AS soma_prazo_prometido,
            CAST(coalesce(sum(dias_prazo_real), 0) AS BIGINT) AS soma_prazo_real
        FROM pedido GROUP BY ALL ORDER BY ALL
    """,
    "gold_satisfacao_atraso": f"""
        WITH {PEDIDO}, {NOTA}
        SELECT ano_mes, uf, faixa_atraso, count(*) AS pedidos_avaliados,
            CAST(sum(nota) AS BIGINT) AS soma_nota,
            count(*) FILTER (nota = 1) AS qtd_nota_1, count(*) FILTER (nota = 2) AS qtd_nota_2,
            count(*) FILTER (nota = 3) AS qtd_nota_3, count(*) FILTER (nota = 4) AS qtd_nota_4,
            count(*) FILTER (nota = 5) AS qtd_nota_5
        FROM pedido JOIN nota USING (order_id) GROUP BY ALL ORDER BY ALL
    """,
    "gold_avaliacao_categoria": f"""
        WITH {PEDIDO}, {NOTA},
        categoria_pedido AS (
            SELECT DISTINCT i.order_id, d.categoria
            FROM fato_item_pedido i JOIN dim_produto d USING (product_id)
        )
        SELECT ano_mes, uf, categoria, count(*) AS pedidos_avaliados,
            CAST(sum(nota) AS BIGINT) AS soma_nota,
            count(*) FILTER (nota <= 2) AS notas_1_2, count(*) FILTER (nota >= 4) AS notas_4_5
        FROM pedido JOIN nota USING (order_id) JOIN categoria_pedido USING (order_id)
        GROUP BY ALL ORDER BY ALL
    """,
    "gold_termos_avaliacao": f"""
        WITH {PEDIDO}, {NOTA},
        -- One row per order and word of its comment, title and message together.
        palavra AS (
            SELECT order_id, unnest(list_distinct(regexp_extract_all(strip_accents(lower(
                concat_ws(' ', review_comment_title, review_comment_message))), '[a-z]+'))) AS termo
            FROM nota WHERE nota <= 2
        ),
        termo_pedido AS (
            SELECT ano_mes, uf, termo FROM palavra JOIN pedido USING (order_id)
            WHERE length(termo) >= 3 AND termo NOT IN ({SKIPPED_TERMS})
            QUALIFY count(*) OVER (PARTITION BY termo) >= {MIN_REVIEWS_PER_TERM}
        )
        SELECT ano_mes, uf, termo, count(*) AS ocorrencias
        FROM termo_pedido GROUP BY ALL ORDER BY ALL
    """,
    "gold_conciliacao": f"""
        WITH {ITENS},
        pago_pedido AS (
            SELECT order_id, sum(valor_pago) AS valor_pago FROM fato_pagamento GROUP BY order_id
        ),
        -- The whole base, not only the analysis window (definition 4).
        base AS (
            SELECT d.ano_mes, p.order_status AS status, p.venda_valida, i.receita_itens,
                i.receita_frete, g.valor_pago, i.receita_itens + i.receita_frete AS devido
            FROM fato_pedido p
            JOIN dim_data d ON d.data = p.data_compra
            LEFT JOIN itens_pedido i USING (order_id)
            LEFT JOIN pago_pedido g USING (order_id)
        )
        SELECT ano_mes, status, venda_valida,
            CAST(coalesce(sum(receita_itens), 0) AS DECIMAL(18, 2)) AS receita_itens,
            CAST(coalesce(sum(receita_frete), 0) AS DECIMAL(18, 2)) AS receita_frete,
            CAST(coalesce(sum(valor_pago), 0) AS DECIMAL(18, 2)) AS valor_pago,
            CAST(coalesce(sum(valor_pago), 0) - coalesce(sum(devido), 0) AS DECIMAL(18, 2))
                AS diferenca,
            -- Same tolerance as the quality finding: more than one cent.
            count(*) FILTER (abs(valor_pago - devido) > 0.01) AS pedidos_divergentes,
            count(*) FILTER (devido IS NULL) AS pedidos_sem_item,
            count(*) FILTER (valor_pago IS NULL) AS pedidos_sem_pagamento
        FROM base GROUP BY ALL ORDER BY ALL
    """,
    "gold_qualidade_dados": """
        SELECT camada, tabela, verificacao, registros_afetados, resultado, executado_em
        FROM quality_results ORDER BY ALL
    """,
    "gold_perfil": """
        SELECT camada, tabela, coluna, linhas, nulos, pct_nulos, distintos,
            duplicadas_na_chave, executado_em
        FROM profile_columns ORDER BY ALL
    """,
```

**Step 3:** In `run()`, add the parameters `quality_dir: Path = quality.QUALITY_DIR` and `profile_dir: Path = profile.PROFILE_DIR` after `gold_dir`, document them, and after the silver views create the views `quality_results` and `profile_columns` over the two files of § Objective, quoting the paths with `sql_text`.

**Step 4:** Rewrite the sentences of the module docstring that are no longer true: `gold_conciliacao` covers the whole base, the last two tables copy the run results, and category and term counts do not add up over category or term.

**Step 5:** Run the command of § Test Strategy. Expect 15 more tests than fj-009 left, all passing.

### Task 3: real data check and evidence

**Step 1:** Run `uv run python run.py`, then `uv run python - <<'EOF'` … `EOF` with:

```python
import duckdb

from pipeline import gold

CHECKS = """
SELECT sum(pedidos), sum(pedidos_entregues), sum(entregues_no_prazo), sum(soma_dias_atraso),
  sum(soma_prazo_prometido), sum(soma_prazo_real) FROM gold_entrega_promessa;
SELECT sum(pedidos_avaliados), sum(soma_nota), sum(qtd_nota_1), sum(qtd_nota_2),
  sum(qtd_nota_3), sum(qtd_nota_4), sum(qtd_nota_5) FROM gold_satisfacao_atraso;
SELECT count(DISTINCT categoria), sum(pedidos_avaliados), sum(soma_nota), sum(notas_1_2),
  sum(notas_4_5) FROM gold_avaliacao_categoria;
SELECT count(DISTINCT termo), sum(ocorrencias) FROM gold_termos_avaliacao;
SELECT sum(receita_itens) FILTER (status = 'delivered'), sum(receita_itens),
  sum(receita_itens + receita_frete), sum(valor_pago), sum(diferenca), sum(pedidos_divergentes),
  sum(pedidos_sem_item), sum(pedidos_sem_pagamento) FROM gold_conciliacao;
SELECT sum(receita_itens), sum(receita_frete), sum(valor_pago) FROM gold_conciliacao
  WHERE venda_valida AND ano_mes IN (SELECT ano_mes FROM gold_vendas);
SELECT count(*) FILTER (resultado = 'ok'), count(*) FILTER (resultado = 'alerta')
  FROM gold_qualidade_dados;
SELECT count(*), count(DISTINCT tabela) FROM gold_perfil
"""
with duckdb.connect() as con:
    for table in gold.TABLES:
        con.read_parquet(str(gold.GOLD_DIR / f"{table}.parquet")).create_view(table)
    for query in CHECKS.split(";"):
        print(*con.execute(query).fetchone())
```

Expected output, one line per query:

```text
99092 96203 89672 69337 2336270 1200308
98330 402035 11263 3119 8110 18986 56852
74 98404 403207 14152 76102
269 54462
13221498.11 13591643.70 15843553.24 16008872.12 165318.88 303 775 1
13449529.68 2234177.06 15687157.17
29 6
52 9
```

The `step=gold` lines show the row counts of § Data contract. If a number differs, fix only a coding error; never change a rule to force a number. If the code follows the contract, record an `environment` note with both numbers.

**Step 2:** `git status --porcelain --untracked-files=all` lists no `.parquet` file.

**Step 3:** Fill `## Execution evidence` with the commands, the results, the `step=gold` lines and the check output, and `## Execution notes`.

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

- 2026-12-28 — deviation — Refresh check against fj-009: `tests/test_gold.py` has `CONTRACT` (not `SCHEMAS`) and the constant `MONEY` (not `money`), and already has a `build(tmp_path)` function and a `total()` helper. Follow the code: `CONTRACT` gets the new tables and `build` gets the `samples` argument. No change to criteria, scope or approach. → no promotion
- 2026-12-28 — deviation — Task 1 Step 2 gives grain width 4 for `gold_entrega_promessa` and 3 for the others; § Data contract, which the first criterion tests, has 3 key columns for it (`venda_valida` is not grain) and 2 for `gold_conciliacao`. The plan's widths would count a measure as part of the key. Using the contract: 2 for `gold_conciliacao`, 3 for the other six. → no promotion
- 2026-12-28 — incident — While writing the evidence, a script cut this file at the first mention of the evidence heading, which is inside Task 3 Step 3, and dropped the rest of that step and the execution notes; `task review` blocked. Fix: rebuilt from the committed file plus the status change, the two notes above and the evidence block. → LEARN-001

## Execution evidence

**Tests executed:**

- `uv run pytest tests/test_gold.py` (before the new queries existed)
- `uv run pytest`
- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run python run.py`, then the real data check of Task 3
- `git status --porcelain --untracked-files=all`

**Test results:**

- Red first: 2 failed, 27 errors, all `TypeError` because `run()` took no quality or profile folder.
- `pytest`: 99 passed (15 new in `tests/test_gold.py`), 0 failed.
- `ruff check`: all checks passed. `ruff format --check`: 16 files already formatted, after `ruff format` joined one f-string in the new terms test.
- `run.py`: exit 0; quality 35 checks, 29 ok, 6 alerta, 0 falha; gold built after it.
- Real data check: every line equal to the expected output of Task 3.
- `git status`: only the task file, `pipeline/gold.py` and `tests/test_gold.py`; no `.parquet` file.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: feature/fj-010-gold-delivery-review-trust-tables (uncommitted)
  - Command: `uv run python run.py` and the check of § Implementation Plan, Task 3
  - Summary: `step=gold` rows `gold_vendas` 1328, `gold_receita_categoria_mes` 24051, `gold_vendas_cidade` 23236, `gold_pagamentos` 2771, `gold_mapa` 17179, `gold_entrega_promessa` 1328, `gold_satisfacao_atraso` 1954, `gold_avaliacao_categoria` 11619, `gold_termos_avaliacao` 22016, `gold_conciliacao` 136, `gold_qualidade_dados` 35, `gold_perfil` 52 (`step=gold tables=12 rows=105705`). Check output, one line per query:
    - delivery: 99092 96203 89672 69337 2336270 1200308
    - satisfaction: 98330 402035 11263 3119 8110 18986 56852
    - category: 74 98404 403207 14152 76102
    - terms: 269 54462
    - reconciliation: 13221498.11 13591643.70 15843553.24 16008872.12 165318.88 303 775 1
    - valid sales of the window months: 13449529.68 2234177.06 15687157.17
    - quality: 29 6
    - profile: 52 9
  - Raw output: terminal of the run; repeat the command to reproduce

## Delivery summary

The gold layer is complete: the seven delivery, review and reliability tables of PRD annex D join the five sales tables in `data/gold`, built from silver and the run's quality and profile results, with no new business definition. Delivery entry: `ledger/deliveries/2026-12-28-fj-010-gold-delivery-review-trust-tables.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 99 passed (15 new); `ruff check` and `ruff format --check` clean; full `run.py` and the Task 3 check over the real data matched every expected line (agent, 2026-12-28).
- **Notes promoted:** both `deviation` notes stay in the task (no promotion); the `incident` note went to LEARN-001.
- **Learnings and decisions:** LEARN-001 (task file cut by a script edit); no decision entry, the rules were already decided in epic fj-E03.
- **Idea Bank:** I3 stays In Progress (open tasks remain)
