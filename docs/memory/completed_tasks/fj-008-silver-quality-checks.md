---
task_id: fj-008
title: Silver quality checks and reconciliation
goal: run.py checks the silver layer, writes every result to data/quality/silver.parquet and stops on an integrity failure.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-008-silver-quality-checks
base: develop
execution_skill: executing-plans
roadmap_idea: I2
epic: fj-E02
depends_on: [fj-005, fj-007]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-008-silver-quality-checks

## Discovery notes

- Failure policy (pilot, 2026-12-28): an integrity failure (duplicated key at a declared grain, row lost against bronze, money total different from bronze, reference with no match) writes all results and then stops the run with an error. A finding about the data (paid value different from items plus freight, order without items or payment, and the like) is recorded as an alert and the run goes on.
- Checks live in `pipeline/quality.py`, apart from silver, because no step reads the layer it writes. Results feed `gold_qualidade_dados` (PRD annex D: `camada`, `tabela`, `verificacao`, `registros_afetados`, `resultado`, `executado_em`).
- Includes the reconciliation per order of paid value against items plus freight, each side aggregated to the order first; payments are never prorated (PRD annex D, definition 1). Silver has no column for the one-cent tolerance: the check applies it, as in PRD annex C.
- The official figures of the epic and of `docs/definicoes.md` hold for this dataset only. Default: compare them with the silver tables once, as execution evidence of this task, and do not make `run.py` or the tests depend on them.
- `docs/definicoes.md` comes from fj-005: if a figure there differs from silver, report it to the pilot instead of editing either side silently.
- Planning check (2026-12-28): read-only DuckDB queries over `data/bronze` gave the expected count of each finding: 303 orders paid differently from items plus freight by more than one cent, 775 orders without item, 1 without payment, 8 delivered orders without delivery date, 610 products without category, 166 CEP prefixes without coordinates. No amount in bronze has more than 2 decimals.
- Planning check (2026-12-28): the listings of fj-006, fj-007 and § Implementation Plan ran on a copy of the project outside the repository. The 70 tests and both Ruff checks passed. Seven deliberate changes to the check code each broke a test. On the real data: 35 checks, 29 `ok`, 6 `alerta`, 0 `falha`, in about 1.2 s. The figures of the `docs/definicoes.md` text of fj-005 and the three money totals matched silver.
- Planning defaults, not asked to the pilot: the findings are the six of § Data contract (the last three come from the epic consequences and PRD annex C); check names are in Portuguese, because the panel shows them; the results file holds the last run only, like every other layer.

## Objective

Prove on every run that the silver layer can be trusted. A new module, `pipeline/quality.py`, runs after silver. It compares silver with bronze and with itself, counts the known facts about the source, and writes one result per check for `gold_qualidade_dados` (PRD annex D). An integrity failure stops the run after the results are written. A data finding is an alert. The task also closes the epic: a clean rebuild on the real data, and the documented figures compared with silver.

### Module design

- `quality.run()` reads bronze and silver and writes only `data/quality/silver.parquet`.
- A check is data: table, name, severity and one query that returns the number of records affected.
- All checks run first. Then the file is written. Then one line is logged per check that is not `ok`, plus one total. Then, if any check is `falha`, `IntegrityError` is raised.
- `run.py` does not catch it. Python ends with a non-zero exit code, and no later step runs.
- Silver files stay on disk after a failure. A missing file or a failing query raises the DuckDB error, with no extra handling.

Public interface:

```python
QUALITY_DIR: Path                      # data/quality
CHECKS: tuple[Check, ...]              # Check(tabela, verificacao, severidade, query)
class IntegrityError(Exception): ...
def run(bronze_dir: Path = BRONZE_DIR, silver_dir: Path = SILVER_DIR,
        quality_dir: Path = QUALITY_DIR) -> dict[str, int]: ...   # checks per result
```

### Data contract

**`data/quality/silver.parquet`**: one row per check, 35 rows, rebuilt on each run.

| Column | Type | Value |
|---|---|---|
| `camada` | VARCHAR | `silver` |
| `tabela` | VARCHAR | Silver table checked |
| `verificacao` | VARCHAR | Check name. Unique together with `tabela` |
| `registros_afetados` | BIGINT | Records affected, 0 or more |
| `resultado` | VARCHAR | `ok` when 0 records are affected; otherwise `falha` (integrity) or `alerta` (finding) |
| `executado_em` | VARCHAR | Start of the run, ISO 8601 UTC, one value per run |

**Integrity checks** (29, `falha`):

| `verificacao` | `tabela` | Rule | Records affected |
|---|---|---|---|
| `Chave nula ou repetida` | all 9 | The declared grain: `customer_unique_id`; `prefixo_cep`; `seller_id`; `product_id`; `data`; `order_id`; `order_id, order_item_id`; `order_id, payment_sequential`; `review_id, order_id` | Silver rows with a null or repeated key |
| `Linha da bronze ausente` | 8, not `dim_data` | Every bronze key is in silver. Person, prefix (geolocation, customers and sellers), seller and product keys are distinct values; facts keep every row | Bronze keys missing in silver |
| `Preço diferente da bronze` | `fato_item_pedido` | Same key and amount as `order_items.price`. Bronze is read with 6 decimals | Rows that differ, the larger of the two directions |
| `Frete diferente da bronze` | `fato_item_pedido` | Same, for `freight_value` | Same |
| `Valor pago diferente da bronze` | `fato_pagamento` | Same, for `payment_value` | Same |
| `Cliente sem localização` | `dim_cliente` | `prefixo_cep` is in `dim_localizacao` | Rows without match, null included |
| `Vendedor sem localização` | `dim_vendedor` | `prefixo_cep` is in `dim_localizacao` | Same |
| `Pedido sem cliente` | `fato_pedido` | `customer_unique_id` is in `dim_cliente` | Same |
| `Data da compra fora do calendário` | `fato_pedido` | `data_compra` is in `dim_data` | Same |
| `Item sem pedido` | `fato_item_pedido` | `order_id` is in `fato_pedido` | Same |
| `Item sem produto` | `fato_item_pedido` | `product_id` is in `dim_produto` | Same |
| `Item sem vendedor` | `fato_item_pedido` | `seller_id` is in `dim_vendedor` | Same |
| `Pagamento sem pedido` | `fato_pagamento` | `order_id` is in `fato_pedido` | Same |
| `Avaliação sem pedido` | `fato_avaliacao` | `order_id` is in `fato_pedido` | Same |

**Data findings** (6, `alerta`), over the whole base, with no window or status filter:

| `verificacao` | `tabela` | Rule (records affected) | Real data |
|---|---|---|---|
| `Valor pago difere de itens mais frete` | `fato_pagamento` | Orders with both sides where paid and items plus freight differ by more than one cent, either direction. Each side is added up to the order first | 303 |
| `Pedido sem item` | `fato_pedido` | Orders with no row in `fato_item_pedido` | 775 |
| `Pedido sem pagamento` | `fato_pedido` | Orders with no row in `fato_pagamento` | 1 |
| `Pedido entregue sem data de entrega` | `fato_pedido` | Status `delivered` with no delivery date | 8 |
| `Produto sem categoria` | `dim_produto` | Category `nao_informado` | 610 |
| `Prefixo de CEP sem coordenadas` | `dim_localizacao` | Null latitude | 166 |

### Logging

- One line per check that is not `ok`: `step=quality table=<tabela> check="<verificacao>" records=<n> result=<resultado>`. `alerta` is a warning, `falha` an error.
- One total: `step=quality rows=35 ok=<n> alerta=<n> falha=<n> duration=<s>s`.
- The log, the exception message and the results file hold table names, check names and counts. Never a row value.
- `IntegrityError` message: `Silver integrity failed: <tabela>: <verificacao> (<n>); ...`.

## Inputs

- `pipeline/silver.py` as fj-006 and fj-007 leave it: `SILVER_DIR`, `TABLES` (9 tables), `run(bronze_dir, silver_dir)` and their column names.
- `pipeline/ingest.py`: `BRONZE_DIR`, `ROOT`, `SOURCES`, `sql_text`, `run(raw_dir, bronze_dir)`.
- `run.py` and `tests/test_bronze.py`: the `run.main` test, as fj-006 leaves it.
- `docs/definicoes.md` from fj-005.
- `data/raw`: the 9 CSV files.
- Epic `fj-E02`, § Acceptance Criteria and § Design; PRD §7.1, §9, §10, annexes B, C and D.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/quality.py` | new |
| `tests/test_quality.py` | new, synthetic CSVs only |
| `run.py` | calls `quality.run()` after `silver.run()` |
| `tests/test_bronze.py` | the `run.main` test expects the quality step |
| `data/quality/silver.parquet` | 35 rows, ignored by Git |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `quality.run()` writes `data/quality/silver.parquet` with the six columns and types of the contract and one row per check (29 integrity, 6 findings). Clean data is all `ok`, and a rerun replaces the file.
  - Test: `test_clean_data_passes_every_check`.
- [ ] A duplicated key, a lost bronze row, an amount different from bronze and a reference with no match each give `falha`; every result is written and then `IntegrityError` is raised.
  - Test: `test_integrity_failure_writes_results_and_stops` (four cases), `test_rounded_amount_is_an_integrity_failure`.
- [ ] The six data findings give `alerta` with their counts and the run goes on. Paid value is compared once per order, with a tolerance of one cent.
  - Test: `test_data_findings_are_alerts_and_the_run_goes_on`.
- [ ] The log and the error hold one line per check that is not `ok`, one total and no row value.
  - Test: `test_logs_and_error_hold_counts_only`.
- [ ] `run.py` runs ingestion, profile, silver and the checks, in this order.
  - Test: `test_run_main_executes_the_steps_in_order`.
- [ ] A rebuild from `data/raw` alone ends with exit code 0, the 9 silver tables and 35 results (29 `ok`, 6 `alerta` with the counts of the contract), and the quality gate passes.
  - Test: the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.
- [ ] On the real data, the figures of `docs/definicoes.md` match the silver tables, and the silver totals are R$ 13,591,643.70 of item price, R$ 2,251,909.54 of freight and R$ 16,008,872.12 paid.
  - Test: `check_official.py` (Task 4) prints `OK: 17 figures and 3 totals`.

## Test Strategy

- Positive: a small synthetic base where all 35 checks are `ok`.
- Negative, integrity: one silver table is rewritten after the build, once per family (silver keeps every bronze row, so bronze input cannot produce a lost row). One case needs no rewrite: a bronze amount with three decimals.
- Negative, findings: one case of each finding, plus a difference of exactly one cent that must not count, and an order with two items and two payments that a direct join would break.
- Regression: the whole suite. `tests/test_bronze.py` must patch `quality.run`, or its `run.main` test would check local data.
- Real data: one-off checks, not pytest, so neither the suite nor `run.py` depends on local data or on the official figures.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: check the silver layer on every run`).

The listings below ran at planning time on top of the listings of fj-006 and fj-007 (see § Discovery notes). If those tasks ended with different table or column names, keep their names and record a `deviation`.

### Task 1: failing tests

**Files:**
- Create: `tests/test_quality.py`
- Modify: `tests/test_bronze.py`

**Step 1:** Create `tests/test_quality.py`:

```python
"""Acceptance tests for the silver quality checks, on synthetic CSV files."""

import csv
import logging
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pytest

from pipeline import ingest, quality, silver

Row = tuple[str, str, str, int, str, str]

# table -> rows, header first, fields split on "|". Every check passes on these rows.
CLEAN: dict[str, list[str]] = {
    "orders": [
        "order_id|customer_id|order_status|order_purchase_timestamp|order_approved_at|"
        "order_delivered_carrier_date|order_delivered_customer_date|order_estimated_delivery_date",
        "o1|c1|delivered|2017-03-01 10:00:00|||2017-03-10 10:00:00|2017-03-20 00:00:00",
        "o2|c2|delivered|2017-03-02 10:00:00|||2017-03-11 10:00:00|2017-03-20 00:00:00",
    ],
    "order_items": [
        "order_id|order_item_id|product_id|seller_id|shipping_limit_date|price|freight_value",
        "o1|1|p1|s1|2017-03-05 00:00:00|10.00|1.00",
        "o1|2|p1|s1|2017-03-05 00:00:00|20.00|2.00",
        "o2|1|p1|s1|2017-03-05 00:00:00|5.00|0.50",
    ],
    "order_payments": [
        "order_id|payment_sequential|payment_type|payment_installments|payment_value",
        "o1|1|credit_card|1|13.00",
        "o1|2|voucher|1|20.00",
        "o2|1|boleto|1|5.50",
    ],
    "order_reviews": [
        "review_id|order_id|review_score|review_comment_title|review_comment_message|"
        "review_creation_date|review_answer_timestamp",
        "r1|o1|5|||2017-03-12 00:00:00|2017-03-13 00:00:00",
        "r2|o2|4|||2017-03-12 00:00:00|2017-03-13 00:00:00",
    ],
    "customers": [
        "customer_id|customer_unique_id|customer_zip_code_prefix|customer_city|customer_state",
        "c1|u1|01000|city a|SP",
        "c2|u2|30000|city b|MG",
    ],
    "sellers": [
        "seller_id|seller_zip_code_prefix|seller_city|seller_state",
        "s1|01000|city a|SP",
    ],
    "products": [
        "product_id|product_category_name|product_name_lenght|product_description_lenght|"
        "product_photos_qty|product_weight_g|product_length_cm|product_height_cm|product_width_cm",
        "p1|perfumaria|40|287|1|225|16|10|14",
    ],
    "category_translation": [
        "product_category_name|product_category_name_english",
        "perfumaria|perfumery",
    ],
    "geolocation": [
        "geolocation_zip_code_prefix|geolocation_lat|geolocation_lng|"
        "geolocation_city|geolocation_state",
        "01000|-23.50|-46.60|city a|SP",
        "30000|-19.90|-43.90|city b|MG",
    ],
}

# The same rows with one case of each data finding.
DIRTY: dict[str, list[str]] = {
    **CLEAN,
    "orders": [
        *CLEAN["orders"],
        "o3|c1|delivered|2017-03-03 10:00:00||||2017-03-20 00:00:00",
        "o4|c2|canceled|2017-03-04 10:00:00||||2017-03-20 00:00:00",
        "o5|c2|created|2017-03-05 10:00:00||||2017-03-20 00:00:00",
    ],
    "order_items": [
        *CLEAN["order_items"],
        "o3|1|p1|s1|2017-03-05 00:00:00|7.00|0.00",
        "o5|1|p1|s1|2017-03-09 00:00:00|3.00|0.00",
    ],
    "order_payments": [
        *CLEAN["order_payments"][:3],
        "o2|1|boleto|1|5.51",  # one cent above: inside the tolerance
        "o3|1|boleto|1|6.98",  # two cents below
        "o4|1|boleto|1|9.00",
    ],
    "products": [*CLEAN["products"], "p2||||||||"],
    "geolocation": [*CLEAN["geolocation"][:2], "30000|40.00|-3.00|city b|MG"],
}

FINDINGS: dict[tuple[str, str], int] = {
    ("fato_pagamento", "Valor pago difere de itens mais frete"): 1,
    ("fato_pedido", "Pedido sem item"): 1,
    ("fato_pedido", "Pedido sem pagamento"): 1,
    ("fato_pedido", "Pedido entregue sem data de entrega"): 1,
    ("dim_produto", "Produto sem categoria"): 1,
    ("dim_localizacao", "Prefixo de CEP sem coordenadas"): 1,
}


def build(tmp_path: Path, tables: dict[str, list[str]]) -> tuple[Path, Path, Path]:
    """Ingest the rows and build silver; return the bronze, silver and quality folders."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for table, rows in tables.items():
        with (raw_dir / ingest.SOURCES[table]).open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(row.split("|") for row in rows)
    folders = tmp_path / "bronze", tmp_path / "silver", tmp_path / "quality"
    ingest.run(raw_dir, folders[0])
    silver.run(folders[0], folders[1])
    return folders


def tamper(silver_dir: Path, table: str, query: str) -> None:
    """Replace one silver table by the result of a query over its own rows, named t."""
    path = silver_dir / f"{table}.parquet"
    with duckdb.connect() as con:
        con.execute(f"CREATE TABLE t AS SELECT * FROM read_parquet('{path}')")
        con.execute(f"COPY ({query}) TO '{path}' (FORMAT parquet)")


def read(quality_dir: Path) -> tuple[list[tuple[str, str]], list[Row]]:
    """Return the (column, type) pairs and the rows of the results file."""
    with duckdb.connect() as con:
        relation = con.read_parquet(str(quality_dir / "silver.parquet"))
        types = [str(kind) for kind in relation.types]
        return list(zip(relation.columns, types, strict=True)), relation.fetchall()


def affected(rows: list[Row], result: str) -> dict[tuple[str, str], int]:
    """Return (table, check) -> records affected for the rows with this result."""
    return {(row[1], row[2]): row[3] for row in rows if row[4] == result}


def test_clean_data_passes_every_check(tmp_path: Path) -> None:
    """One row per check, with the PRD annex D columns, replaced on each run."""
    bronze_dir, silver_dir, quality_dir = build(tmp_path, CLEAN)

    quality.run(bronze_dir, silver_dir, quality_dir)
    counts = quality.run(bronze_dir, silver_dir, quality_dir)

    schema, rows = read(quality_dir)
    assert schema == [
        ("camada", "VARCHAR"),
        ("tabela", "VARCHAR"),
        ("verificacao", "VARCHAR"),
        ("registros_afetados", "BIGINT"),
        ("resultado", "VARCHAR"),
        ("executado_em", "VARCHAR"),
    ]
    assert counts == {"ok": 35}
    assert Counter(check.severidade for check in quality.CHECKS) == {"falha": 29, "alerta": 6}
    assert [(row[1], row[2]) for row in rows] == [(c.tabela, c.verificacao) for c in quality.CHECKS]
    assert len({(row[1], row[2]) for row in rows}) == 35
    assert {(row[0], row[3], row[4]) for row in rows} == {("silver", 0, "ok")}
    [stamp] = {row[5] for row in rows}
    assert datetime.fromisoformat(stamp).utcoffset() == timedelta(0)


@pytest.mark.parametrize(
    ("table", "query", "failures"),
    [
        pytest.param(
            "fato_pagamento",
            "SELECT * FROM t UNION ALL SELECT * FROM t WHERE order_id = 'o2'",
            {
                ("fato_pagamento", "Chave nula ou repetida"): 2,
                ("fato_pagamento", "Valor pago diferente da bronze"): 1,
            },
            id="duplicated key",
        ),
        pytest.param(
            "fato_avaliacao",
            "SELECT * FROM t WHERE order_id <> 'o2'",
            {("fato_avaliacao", "Linha da bronze ausente"): 1},
            id="lost row",
        ),
        pytest.param(
            "fato_item_pedido",
            "SELECT * REPLACE (preco + 0.01 AS preco) FROM t",
            {("fato_item_pedido", "Preço diferente da bronze"): 3},
            id="money",
        ),
        pytest.param(
            "fato_item_pedido",
            "SELECT * REPLACE ('px' AS seller_id) FROM t",
            {("fato_item_pedido", "Item sem vendedor"): 3},
            id="reference",
        ),
    ],
)
def test_integrity_failure_writes_results_and_stops(
    tmp_path: Path, table: str, query: str, failures: dict[tuple[str, str], int]
) -> None:
    """Every result is written before the run stops."""
    bronze_dir, silver_dir, quality_dir = build(tmp_path, CLEAN)
    tamper(silver_dir, table, query)

    with pytest.raises(quality.IntegrityError) as error:
        quality.run(bronze_dir, silver_dir, quality_dir)

    rows = read(quality_dir)[1]
    assert len(rows) == 35
    assert affected(rows, "falha") == failures
    for (name, check), count in failures.items():
        assert f"{name}: {check} ({count})" in str(error.value)


def test_rounded_amount_is_an_integrity_failure(tmp_path: Path) -> None:
    """A bronze amount that silver can only round is not equal to the cent."""
    items = [CLEAN["order_items"][0], "o1|1|p1|s1|2017-03-05 00:00:00|32.995|0.00"]
    bronze_dir, silver_dir, quality_dir = build(tmp_path, {**CLEAN, "order_items": items})

    with pytest.raises(quality.IntegrityError):
        quality.run(bronze_dir, silver_dir, quality_dir)

    failures = affected(read(quality_dir)[1], "falha")
    assert failures == {("fato_item_pedido", "Preço diferente da bronze"): 1}


def test_data_findings_are_alerts_and_the_run_goes_on(tmp_path: Path) -> None:
    """Findings are counted and recorded; paid value is compared once per order."""
    bronze_dir, silver_dir, quality_dir = build(tmp_path, DIRTY)

    counts = quality.run(bronze_dir, silver_dir, quality_dir)

    assert counts == {"ok": 29, "alerta": 6}
    assert affected(read(quality_dir)[1], "alerta") == FINDINGS


def test_logs_and_error_hold_counts_only(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """One line per check that is not ok and one total; no identifier or amount."""
    caplog.set_level(logging.INFO, logger="pipeline.quality")
    bronze_dir, silver_dir, quality_dir = build(tmp_path, DIRTY)
    tamper(silver_dir, "fato_item_pedido", "SELECT * REPLACE ('px' AS seller_id) FROM t")

    with pytest.raises(quality.IntegrityError) as error:
        quality.run(bronze_dir, silver_dir, quality_dir)

    records = [r for r in caplog.records if r.name == "pipeline.quality"]
    messages = [record.getMessage() for record in records]
    line = r'step=quality table=\w+ check="[^"]+" records=\d+ result=(alerta|falha)'
    assert all(re.fullmatch(line, message) for message in messages[:-1])
    assert Counter(record.levelname for record in records[:-1]) == {"WARNING": 6, "ERROR": 1}
    total = r"step=quality rows=35 ok=28 alerta=6 falha=1 duration=\d+\.\d\ds"
    assert re.fullmatch(total, messages[-1])
    written = " ".join(str(value) for row in read(quality_dir)[1] for value in row[:5])
    output = " ".join([*messages, str(error.value), written])
    assert not re.search(r"\b([ocpsur]\d|px)\b|\d+\.\d\d\b|01000|30000|city", output)
```

**Step 2:** In `tests/test_bronze.py`:

- change the import to `from pipeline import ingest, profile, quality, silver`;
- in `test_run_main_executes_the_steps_in_order`, add `monkeypatch.setattr(quality, "run", lambda: calls.append("quality"))`, expect `["bronze", "profile", "silver", "quality"]` and change the docstring to `"""The single entry point runs ingestion, profile, silver and the quality checks."""`.

**Step 3:** Run `uv run pytest tests/test_quality.py tests/test_bronze.py`. Expect collection errors: `cannot import name 'quality' from 'pipeline'`.

### Task 2: the checks and the entry point

**Files:**
- Create: `pipeline/quality.py`
- Modify: `run.py`

**Step 1:** Create `pipeline/quality.py`:

```python
"""Quality checks of the silver layer.

An integrity check compares silver with bronze or with itself. One affected record is a
failure: every result is written and then the run stops. A data finding is a fact about
the source. It is recorded as an alert and the run goes on.

Results and logs hold counts and check names, never row values. The names are in
Portuguese because the panel shows them.
"""

import logging
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, NamedTuple

import duckdb

from pipeline.ingest import BRONZE_DIR, ROOT, SOURCES, sql_text
from pipeline.silver import SILVER_DIR, TABLES

QUALITY_DIR = ROOT / "data" / "quality"

# Result of a check that affects at least one record; with none it is "ok".
Severity = Literal["falha", "alerta"]


class Check(NamedTuple):
    """One rule over one silver table."""

    tabela: str
    verificacao: str
    severidade: Severity
    query: str  # one row, one column: records affected


class IntegrityError(Exception):
    """An integrity check failed. The results are already written."""


# silver table -> (key columns, query of the same keys in bronze). dim_data is generated.
GRAINS: dict[str, tuple[tuple[str, ...], str | None]] = {
    "dim_cliente": (("customer_unique_id",), "SELECT DISTINCT customer_unique_id FROM customers"),
    "dim_localizacao": (
        ("prefixo_cep",),
        "SELECT geolocation_zip_code_prefix FROM geolocation "
        "UNION SELECT customer_zip_code_prefix FROM customers "
        "UNION SELECT seller_zip_code_prefix FROM sellers",
    ),
    "dim_vendedor": (("seller_id",), "SELECT DISTINCT seller_id FROM sellers"),
    "dim_produto": (("product_id",), "SELECT DISTINCT product_id FROM products"),
    "dim_data": (("data",), None),
    "fato_pedido": (("order_id",), "SELECT order_id FROM orders"),
    "fato_item_pedido": (
        ("order_id", "order_item_id"),
        "SELECT order_id, CAST(order_item_id AS INTEGER) FROM order_items",
    ),
    "fato_pagamento": (
        ("order_id", "payment_sequential"),
        "SELECT order_id, CAST(payment_sequential AS INTEGER) FROM order_payments",
    ),
    "fato_avaliacao": (
        ("review_id", "order_id"),
        "SELECT review_id, order_id FROM order_reviews",
    ),
}

# (name, silver table, amount column, bronze query of the key and the same amount)
# Bronze is read with 6 decimals, so an amount that silver rounds is a difference.
AMOUNTS: tuple[tuple[str, str, str, str], ...] = (
    (
        "Preço diferente da bronze",
        "fato_item_pedido",
        "preco",
        "SELECT order_id, CAST(order_item_id AS INTEGER), CAST(price AS DECIMAL(18, 6)) "
        "FROM order_items",
    ),
    (
        "Frete diferente da bronze",
        "fato_item_pedido",
        "frete",
        "SELECT order_id, CAST(order_item_id AS INTEGER), CAST(freight_value AS DECIMAL(18, 6)) "
        "FROM order_items",
    ),
    (
        "Valor pago diferente da bronze",
        "fato_pagamento",
        "valor_pago",
        "SELECT order_id, CAST(payment_sequential AS INTEGER), "
        "CAST(payment_value AS DECIMAL(18, 6)) FROM order_payments",
    ),
)

# (name, table, column, referenced table, referenced column)
REFERENCES: tuple[tuple[str, str, str, str, str], ...] = (
    ("Cliente sem localização", "dim_cliente", "prefixo_cep", "dim_localizacao", "prefixo_cep"),
    ("Vendedor sem localização", "dim_vendedor", "prefixo_cep", "dim_localizacao", "prefixo_cep"),
    (
        "Pedido sem cliente",
        "fato_pedido",
        "customer_unique_id",
        "dim_cliente",
        "customer_unique_id",
    ),
    ("Data da compra fora do calendário", "fato_pedido", "data_compra", "dim_data", "data"),
    ("Item sem pedido", "fato_item_pedido", "order_id", "fato_pedido", "order_id"),
    ("Item sem produto", "fato_item_pedido", "product_id", "dim_produto", "product_id"),
    ("Item sem vendedor", "fato_item_pedido", "seller_id", "dim_vendedor", "seller_id"),
    ("Pagamento sem pedido", "fato_pagamento", "order_id", "fato_pedido", "order_id"),
    ("Avaliação sem pedido", "fato_avaliacao", "order_id", "fato_pedido", "order_id"),
)

# Each side is added up to the order before the join, so no amount is repeated.
PAID_DIFFERS = """
    SELECT count(*)
    FROM (SELECT order_id, sum(preco + frete) AS devido FROM fato_item_pedido GROUP BY order_id)
    JOIN (SELECT order_id, sum(valor_pago) AS pago FROM fato_pagamento GROUP BY order_id)
        USING (order_id)
    WHERE abs(pago - devido) > 0.01
"""

logger = logging.getLogger(__name__)


def _without_match(table: str, column: str, target: str, key: str) -> str:
    """Count the rows of a table whose value is not found in another table."""
    return (
        f"SELECT count(*) FROM {table} t "
        f"WHERE NOT EXISTS (SELECT 1 FROM {target} r WHERE r.{key} = t.{column})"
    )


def _bad_keys(table: str, key: tuple[str, ...]) -> str:
    """Count the rows whose key is null or repeated."""
    has_null = " OR ".join(f"{column} IS NULL" for column in key)
    return (
        "SELECT coalesce(sum(n), 0) FROM ("
        f"SELECT count(*) AS n, bool_or({has_null}) AS has_null "
        f"FROM {table} GROUP BY {', '.join(key)}) WHERE n > 1 OR has_null"
    )


def _lost_rows(table: str, key: tuple[str, ...], source: str) -> str:
    """Count the bronze rows whose key is not in the silver table."""
    return f"SELECT count(*) FROM (({source}) EXCEPT ALL SELECT {', '.join(key)} FROM {table})"


def _changed_amounts(table: str, column: str, source: str) -> str:
    """Count the rows whose key and amount are not the same in bronze and silver.

    No difference means that both totals are equal to the cent.
    """
    silver = f"SELECT {', '.join(GRAINS[table][0])}, {column} FROM {table}"
    return (
        f"SELECT greatest((SELECT count(*) FROM (({source}) EXCEPT ALL ({silver}))), "
        f"(SELECT count(*) FROM (({silver}) EXCEPT ALL ({source}))))"
    )


def _checks() -> tuple[Check, ...]:
    """Return every check, in the order of the results."""
    integrity = [
        Check(table, "Chave nula ou repetida", "falha", _bad_keys(table, key))
        for table, (key, _) in GRAINS.items()
    ]
    integrity += [
        Check(table, "Linha da bronze ausente", "falha", _lost_rows(table, key, source))
        for table, (key, source) in GRAINS.items()
        if source is not None
    ]
    integrity += [
        Check(table, name, "falha", _changed_amounts(table, column, source))
        for name, table, column, source in AMOUNTS
    ]
    integrity += [
        Check(table, name, "falha", _without_match(table, column, target, key))
        for name, table, column, target, key in REFERENCES
    ]
    findings = (
        ("fato_pagamento", "Valor pago difere de itens mais frete", PAID_DIFFERS),
        (
            "fato_pedido",
            "Pedido sem item",
            _without_match("fato_pedido", "order_id", "fato_item_pedido", "order_id"),
        ),
        (
            "fato_pedido",
            "Pedido sem pagamento",
            _without_match("fato_pedido", "order_id", "fato_pagamento", "order_id"),
        ),
        (
            "fato_pedido",
            "Pedido entregue sem data de entrega",
            "SELECT count(*) FROM fato_pedido "
            "WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL",
        ),
        (
            "dim_produto",
            "Produto sem categoria",
            "SELECT count(*) FROM dim_produto WHERE categoria = 'nao_informado'",
        ),
        (
            "dim_localizacao",
            "Prefixo de CEP sem coordenadas",
            "SELECT count(*) FROM dim_localizacao WHERE latitude IS NULL",
        ),
    )
    return (*integrity, *(Check(table, name, "alerta", query) for table, name, query in findings))


CHECKS: tuple[Check, ...] = _checks()


def run(
    bronze_dir: Path = BRONZE_DIR,
    silver_dir: Path = SILVER_DIR,
    quality_dir: Path = QUALITY_DIR,
) -> dict[str, int]:
    """Check the silver layer and write one result per check.

    Args:
        bronze_dir: Folder with one `<table>.parquet` per source.
        silver_dir: Folder with one `<table>.parquet` per silver table.
        quality_dir: Folder that receives `silver.parquet`.

    Returns:
        Number of checks per result.

    Raises:
        IntegrityError: An integrity check affected at least one record. The results
            are written before this is raised.
    """
    started = time.perf_counter()
    stamp = datetime.now(UTC).isoformat(timespec="seconds")
    results: list[tuple[str, str, int, str]] = []
    quality_dir.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as con:
        for folder, names in ((bronze_dir, SOURCES), (silver_dir, TABLES)):
            for name in names:
                path = sql_text(str(folder / f"{name}.parquet"))
                con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet({path})")
        for check in CHECKS:
            affected = int(con.execute(check.query).fetchone()[0])
            result = check.severidade if affected else "ok"
            results.append((check.tabela, check.verificacao, affected, result))
        con.execute(
            "CREATE TABLE results (camada VARCHAR, tabela VARCHAR, verificacao VARCHAR, "
            "registros_afetados BIGINT, resultado VARCHAR, executado_em VARCHAR)"
        )
        con.executemany(
            "INSERT INTO results VALUES ('silver', ?, ?, ?, ?, ?)",
            [(*row, stamp) for row in results],
        )
        target = sql_text(str(quality_dir / "silver.parquet"))
        con.execute(f"COPY results TO {target} (FORMAT parquet)")

    levels = {"alerta": logging.WARNING, "falha": logging.ERROR}
    for table, name, affected, result in results:
        if result != "ok":
            logger.log(
                levels[result],
                'step=quality table=%s check="%s" records=%d result=%s',
                table,
                name,
                affected,
                result,
            )
    counts = Counter(result for *_, result in results)
    logger.info(
        "step=quality rows=%d ok=%d alerta=%d falha=%d duration=%.2fs",
        len(results),
        counts["ok"],
        counts["alerta"],
        counts["falha"],
        time.perf_counter() - started,
    )
    failed = [
        f"{table}: {name} ({affected})"
        for table, name, affected, result in results
        if result == "falha"
    ]
    if failed:
        raise IntegrityError("Silver integrity failed: " + "; ".join(failed))
    return dict(counts)
```

**Step 2:** In `run.py`, import `quality` with the other steps and call `quality.run()` after `silver.run()`.

**Step 3:** Run `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`. All pass (70 tests, if nothing else was merged).

### Task 3: clean rebuild on the real data

**Step 1:** Delete the generated folders only, never `data/raw`: `rm -rf data/bronze data/profile data/silver data/quality`. Run `uv run python run.py; echo $?`; expect `0`. Run `ls data/silver`; expect 9 files.

**Step 2:** Run this check:

```bash
uv run python - <<'EOF'
import duckdb

con = duckdb.connect()
con.execute("CREATE VIEW r AS SELECT * FROM 'data/quality/silver.parquet'")
print(*con.execute("""
    SELECT count(*), count(*) FILTER (WHERE resultado = 'ok'),
        count(*) FILTER (WHERE resultado = 'alerta'), count(*) FILTER (WHERE resultado = 'falha')
    FROM r
""").fetchone())
for row in con.execute(
    "SELECT tabela, verificacao, registros_afetados FROM r WHERE resultado <> 'ok'"
).fetchall():
    print(*row, sep=" | ")
EOF
```

Expected output:

```text
35 29 6 0
fato_pagamento | Valor pago difere de itens mais frete | 303
fato_pedido | Pedido sem item | 775
fato_pedido | Pedido sem pagamento | 1
fato_pedido | Pedido entregue sem data de entrega | 8
dim_produto | Produto sem categoria | 610
dim_localizacao | Prefixo de CEP sem coordenadas | 166
```

A `falha` or a different count: check the code against the contract and fix only a coding error. Never change a rule to force a number. If the code follows the contract, record an `environment` note with both numbers and stop.

**Step 3:** `git status --porcelain --untracked-files=all` lists no `.parquet` or `.csv` file, and `docs/perfil-bronze.md` is unchanged.

### Task 4: documented figures against silver

**Files:**
- Temporary, outside the repository: `$CHECK_DIR/check_official.py`

**Step 1:** Choose a temporary directory outside the repository (`CHECK_DIR=$(mktemp -d)`, or the session scratchpad) and save this script there:

```python
"""One-off check of the documented figures against silver. Run from the project root."""

import sys
from pathlib import Path

import duckdb

doc = Path("docs/definicoes.md").read_text(encoding="utf-8")
con = duckdb.connect()
for table in ("fato_pedido", "fato_item_pedido", "fato_pagamento", "fato_avaliacao"):
    con.execute(f"CREATE VIEW {table} AS SELECT * FROM 'data/silver/{table}.parquet'")
con.execute("""
CREATE VIEW f AS
SELECT customer_unique_id AS person, uf, order_purchase_timestamp AS bought, price, freight,
    nota AS score, no_prazo, venda_valida AS sale, na_janela AS win, entregue
FROM fato_pedido
LEFT JOIN (
    SELECT order_id, sum(preco) AS price, sum(frete) AS freight
    FROM fato_item_pedido GROUP BY order_id
) USING (order_id)
LEFT JOIN (SELECT order_id, nota FROM fato_avaliacao WHERE avaliacao_valida) USING (order_id)
""")
# (query, decimals, text around the number in docs/definicoes.md)
FIGURES = [
    ("count(*) FROM f WHERE sale AND win", 0, "como venda | {} |"),
    ("sum(price) FROM f WHERE sale AND win", 2, "| Receita de itens | R$ {} |"),
    ("sum(freight) FROM f WHERE sale AND win", 2, "| Receita de frete | R$ {} |"),
    ("sum(price) / count(*) FROM f WHERE sale AND win", 2, "| Ticket médio | R$ {} |"),
    ("count(*) FROM f WHERE entregue AND win", 0, "| Pedidos entregues | {} |"),
    ("count(*) FROM f WHERE entregue AND win AND no_prazo", 0, "no prazo | {} ("),
    ("100 * avg(no_prazo::INT) FROM f WHERE entregue AND win", 1, "({}%) |"),
    ("count(score) FROM f WHERE win", 0, "| Pedidos avaliados | {} |"),
    ("avg(score) FROM f WHERE win", 2, "| Nota média | {} |"),
    ("sum(price) FROM f", 2, "itens da base | R$ {} |"),
    ("sum(price) FROM f WHERE win AND NOT sale", 2, "indisponíveis do período | R$ {} |"),
    ("sum(price) FROM f WHERE NOT win", 2, "fora do período | R$ {} |"),
    ("sum(price) FROM f WHERE sale AND win", 2, "itens oficial | R$ {} |"),
    ("count(*) FROM f WHERE win AND NOT sale", 0, "período oficial, {} pedidos"),
    (
        "count(*) FROM (SELECT uf <> arg_max(uf, bought) OVER (PARTITION BY person) moved FROM f) "
        "WHERE moved",
        0,
        "Só {} pedidos saíram",
    ),
    ("count(score) FROM f WHERE win AND NOT sale", 0, "período, {} dos pedidos avaliados"),
    ("avg(score) FROM f WHERE win AND sale", 2, "a média seria {} †"),
]
errors = []
for query, places, text in FIGURES:
    value = con.execute(f"SELECT {query}").fetchone()[0]
    expected = text.format(f"{value:,.{places}f}".translate(str.maketrans(",.", ".,")))
    if expected not in doc:
        errors.append(f"not found: {expected}")
totals = con.execute("""
    SELECT (SELECT sum(preco) FROM fato_item_pedido), (SELECT sum(frete) FROM fato_item_pedido),
        (SELECT sum(valor_pago) FROM fato_pagamento)
""").fetchone()
if [str(total) for total in totals] != ["13591643.70", "2251909.54", "16008872.12"]:
    errors.append(f"totals differ: {totals}")
print("\n".join(errors) or f"OK: {len(FIGURES)} figures and 3 totals")
sys.exit(bool(errors))
```

**Step 2:** Run `uv run python $CHECK_DIR/check_official.py`. Expect `OK: 17 figures and 3 totals`. A figure that differs: record a `deviation`, report both numbers to the pilot and stop. Do not edit `docs/definicoes.md` or silver to make them agree.

**Step 3:** Fill `## Execution evidence` with the commands, the results, the `step=quality` log lines and the output of both checks. In `## Execution notes`, write `No deviations from plan.` or the dated notes. Add an `out-of-scope` note: `system-patterns.md` and `tech-context.md` do not describe `pipeline/quality.py`, `data/quality` or the failure policy; editing `global/` needs the pilot's approval.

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

- 2026-12-28 — out-of-scope — `docs/memory/global/system-patterns.md` and `docs/memory/global/tech-context.md` do not describe `pipeline/quality.py`, `data/quality` or the failure policy (integrity failure stops the run, data finding is an alert). Editing `global/` needs the pilot's approval. → suggested task

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest tests/test_quality.py tests/test_bronze.py` (red step, before `pipeline/quality.py`)
- `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`

**Test results:**

- Red step: both files failed at collection with `cannot import name 'quality' from 'pipeline'`.
- Green: 70 passed; Ruff check `All checks passed!`; format check `14 files already formatted`.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-008-silver-quality-checks` (before commit)
  - Command: `rm -rf data/bronze data/profile data/silver data/quality`, `uv run python run.py`, then the check script of § Implementation Plan, Task 3, and `git status --porcelain --untracked-files=all`
  - Summary: exit 0, 9 silver tables, results `35 29 6 0`; alerts 303 (paid differs), 775 (no item), 1 (no payment), 8 (delivered without date), 610 (no category), 166 (prefix without coordinates), as in the contract. No `.parquet` or `.csv` file listed by Git; `docs/perfil-bronze.md` unchanged; `sha256sum -c` on the 9 raw files all OK.
  - Log lines: `step=quality table=fato_pagamento check="Valor pago difere de itens mais frete" records=303 result=alerta`; `table=fato_pedido check="Pedido sem item" records=775`; `table=fato_pedido check="Pedido sem pagamento" records=1`; `table=fato_pedido check="Pedido entregue sem data de entrega" records=8`; `table=dim_produto check="Produto sem categoria" records=610`; `table=dim_localizacao check="Prefixo de CEP sem coordenadas" records=166`; `step=quality rows=35 ok=29 alerta=6 falha=0 duration=1.38s`
  - Raw output: terminal of the session, not stored
- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-008-silver-quality-checks` (before commit)
  - Command: `uv run python check_official.py` (Task 4 script, kept outside the repository)
  - Summary: `OK: 17 figures and 3 totals`, exit 0. Silver price, freight and paid totals R$ 13,591,643.70 / 2,251,909.54 / 16,008,872.12, equal to a direct sum over bronze.
  - Raw output: terminal of the session, not stored

## Delivery summary

Every run of `run.py` now ends by checking the silver layer against bronze and itself (`pipeline/quality.py`): 29 integrity checks that stop the run after the results are written, and 6 data findings recorded as alerts. This closes epic fj-E02. Delivery entry: `ledger/deliveries/2026-12-28-fj-008-silver-quality-checks.md`.

- **Evidence (from `## Execution evidence`):** red step failed on the missing module; then `uv run pytest` 70 passed, Ruff check and format check clean. Real data run by the agent: exit 0, 9 silver tables, 35 results (29 `ok`, 6 `alerta` with the contract counts); documented figures and money totals match silver.
- **Notes promoted:** the `out-of-scope` note (global docs without the quality step) → suggested task, pending the pilot's approval.
- **Learnings and decisions:** none.
- **Idea Bank:** I2 → Done
