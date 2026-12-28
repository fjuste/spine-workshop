---
task_id: fj-006
title: Silver dimensions
goal: run.py builds the five silver dimensions from bronze, typed, at the declared grain, with the customer address and category rules applied.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-006-silver-dimensions
base: develop
execution_skill: executing-plans
roadmap_idea: I2
epic: fj-E02
depends_on: []
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-006-silver-dimensions

## Discovery notes

- Scope: `dim_cliente`, `dim_localizacao`, `dim_vendedor`, `dim_produto`, `dim_data` only, at the grains of PRD 7.2, plus the silver step in `run.py`. Facts belong to the next task; quality checks to the last one.
- Definition 6 and the defaults for product category and coordinates are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28).
- Persons with two records on their latest purchase timestamp never differ in prefix, city or state (checked at planning). The tie-break still has to be fixed so a rerun writes the same rows.
- Defaults from the PRD, not asked to the pilot: `dim_localizacao.uf` is the most frequent geolocation state of the prefix (8 prefixes have two), ties alphabetical, or the state of the customer or seller record when the prefix has no geolocation row; `dim_data` runs day by day from the first purchase to the latest purchase, delivery or estimated date; the `*_lenght` columns become `*_length`, with the mapping written in the module; seller city is not cleaned.
- Planning check (2026-12-28): the code of § Implementation Plan ran on a copy of the project outside the repository. The 50 tests and both Ruff checks passed, and seven deliberate rule changes each broke a test. Over the real `data/bronze`:
  - `dim_localizacao` has 19,177 prefixes: 19,015 from geolocation and 162 found only in customers or sellers, each with one state.
  - 166 prefixes have no coordinates: the 162 above and 4 with no point inside the Brazil box. 269 persons and 7 sellers use them.
  - No prefix has a tie on its most frequent geolocation state.
  - 35 sellers declare a state that differs from the state of their prefix. No person does.
  - `dim_data` has 800 days, 2016-09-04 to 2018-11-12.

## Objective

Build the first five tables of the silver layer (PRD 7.2): the dimensions. They live in a new `pipeline/silver.py`, run after the profile, and read bronze only. Definition 6 (the address of a person) and the defaults for category and coordinates are applied here.

### Module design

- One DuckDB query per table, in `TABLES: dict[str, str]` (silver table name to query).
- `run()` opens one in-memory connection, creates one view per bronze source (all 9, named as in `ingest.SOURCES`) and copies each query to `<silver_dir>/<table>.parquet`.
- No view exists for a silver table, so no query can read its own layer.
- Every query ends with `ORDER BY` its key, so a rerun writes the same rows.
- Types are set with `CAST`, never `TRY_CAST`: a bad value fails the run instead of becoming a null.
- One terminal line per table and one total, as in bronze.

Public interface:

```python
SILVER_DIR: Path                       # data/silver
TABLES: dict[str, str]                 # silver table -> query over the bronze views
def run(bronze_dir: Path = BRONZE_DIR, silver_dir: Path = SILVER_DIR) -> dict[str, int]: ...
```

### Data contract

Column names: keys and plain attributes keep the source names (PRD annex B). Columns that annex D or the definitions name are in Portuguese. The two `*_lenght` typos become `*_length`.

**`dim_cliente`**: one row per person. 96,096 rows.

| Column | Type | Rule |
|---|---|---|
| `customer_unique_id` | VARCHAR | Key, not null |
| `prefixo_cep` | VARCHAR | 5 digits, leading zeros kept |
| `cidade` | VARCHAR | As received |
| `uf` | VARCHAR | As received, 2 letters |

The three address columns come from one `customers` row: the one of the person's latest purchase (`order_purchase_timestamp`). On a tie, the greatest `order_id` wins.

**`dim_localizacao`**: one row per CEP prefix found in geolocation, customers or sellers. 19,177 rows.

| Column | Type | Rule |
|---|---|---|
| `prefixo_cep` | VARCHAR | Key, not null |
| `uf` | VARCHAR | Not null. Most frequent state of the geolocation rows of the prefix (all rows), ties alphabetical. A prefix with no geolocation row takes the most frequent state of its customer and seller records, same tie rule |
| `latitude` | DOUBLE | Median of the points inside the Brazil box, repeated points included. Null when there is none |
| `longitude` | DOUBLE | Same rule, same points |

A point is inside the box when latitude is -33.76 to 5.28 **and** longitude is -73.99 to -28.84.

**`dim_vendedor`**: one row per `seller_id`. 3,095 rows.

| Column | Type | Rule |
|---|---|---|
| `seller_id` | VARCHAR | Key, not null |
| `prefixo_cep` | VARCHAR | From `seller_zip_code_prefix` |
| `cidade` | VARCHAR | From `seller_city`, not cleaned |
| `uf` | VARCHAR | From `seller_state` |

**`dim_produto`**: one row per `product_id`. 32,951 rows.

| Column | Type | Rule |
|---|---|---|
| `product_id` | VARCHAR | Key, not null |
| `categoria` | VARCHAR | Not null. `product_category_name`; `nao_informado` when null |
| `categoria_ingles` | VARCHAR | From the translation table. Null without a translation or category |
| `product_name_length` | INTEGER | From `product_name_lenght` |
| `product_description_length` | INTEGER | From `product_description_lenght` |
| `product_photos_qty`, `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm` | INTEGER | Source names. Null stays null |

**`dim_data`**: one row per day. 800 rows.

| Column | Type | Rule |
|---|---|---|
| `data` | DATE | Key. Every day from the first purchase date to the latest purchase, delivery or estimated date. Carrier, approval, shipping limit and review dates do not count |
| `ano_mes` | VARCHAR | `YYYY-MM` |

### What `gold_mapa` takes from silver (PRD annex D)

| `gold_mapa` column | Silver source |
|---|---|
| `tipo`, `quantidade` | Rows of `dim_cliente` (cliente) or `dim_vendedor` (vendedor), counted by `prefixo_cep` |
| `prefixo_cep` | Same column in both dimensions |
| `uf`, `latitude`, `longitude` | `dim_localizacao`, joined on `prefixo_cep` |

- Every prefix of both dimensions exists in `dim_localizacao`, so the join loses no row.
- `uf` of the map comes from `dim_localizacao`, one value per prefix. It is not `dim_vendedor.uf`, which keeps the seller's own record (35 sellers differ).
- Rows without coordinates stay in the counts; a map cannot draw them.

### How the facts task plugs in

- Add `fato_pedido`, `fato_item_pedido`, `fato_pagamento` and `fato_avaliacao` to `TABLES`. `run()` does not change. Each query reads the bronze views only.
- Join keys to the dimensions: `customer_unique_id` (from `customers`, through `customer_id`), `product_id`, `seller_id`, and calendar dates against `dim_data.data`.
- `fato_pedido.prefixo_cep`, `.cidade`, `.uf` come from the order's own `customers` row, not from `dim_cliente`.
- Money is `DECIMAL(18,2)`. Dimensions hold no money.
- PRD annex C asks to convert date fields and keep the original column. No dimension has a source date, so that choice belongs to the facts task.
- Tests go in `tests/test_silver.py` and reuse `SAMPLES` and `build`. The existing dimension expectations must still hold. `DIMENSION_SCHEMAS` assumes a one-column key, so facts need their own grain test.

## Inputs

- `data/bronze/*.parquet`: all columns text. If missing, run `uv run python run.py`.
- `pipeline/ingest.py`: `BRONZE_DIR`, `ROOT`, `SOURCES`, `sql_text`, `run(raw_dir, bronze_dir)`.
- `run.py` and `tests/test_bronze.py`: the current step order and its test.
- Epic `fj-E02`, § Definitions (6) and § Consequences and defaults.
- PRD §7.1, §7.2, annexes B, C and D.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/silver.py` | new |
| `tests/test_silver.py` | new, synthetic CSVs only |
| `run.py` | calls `silver.run()` after `profile.run()` |
| `tests/test_bronze.py` | the `run.main` test expects the silver step |
| `data/silver/dim_*.parquet` | five files, ignored by Git |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `silver.run()` writes the five dimensions with exactly the columns and types of the contract, one row per non-null key, and a rerun writes the same rows.
  - Test: `test_dimensions_are_typed_at_their_grain`, `test_rerun_writes_the_same_rows`.
- [ ] A person has the whole address of the latest purchase, with the greatest `order_id` on a tie.
  - Test: `test_person_has_the_address_of_the_latest_purchase`.
- [ ] `dim_localizacao` follows the state and median rules, keeps prefixes without a valid point with null coordinates and covers every customer and seller prefix.
  - Test: `test_location_state_and_median_coordinates`, `test_every_customer_and_seller_prefix_is_located`.
- [ ] A product without category is `nao_informado`, an untranslated one has a null English name, the `*_length` columns are renamed, sellers are kept as received, and a value that does not fit its type fails the run.
  - Test: `test_product_category_and_attributes`, `test_seller_is_kept_as_received`, `test_value_that_does_not_fit_its_type_fails_the_run`.
- [ ] `dim_data` has every day from the first purchase to the latest purchase, delivery or estimated date.
  - Test: `test_one_row_per_day_of_the_period` (two cases).
- [ ] `run.py` runs ingestion, profile and silver in this order, and silver logs one line per table and one total.
  - Test: `test_run_main_executes_the_steps_in_order`, `test_logs_step_rows_and_duration`.
- [ ] On the real data the five tables have 96,096, 19,177, 3,095, 32,951 and 800 rows, each equal to its distinct keys, and the quality gate passes.
  - Test: the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: 9 synthetic CSVs built so that a wrong reading gives a different result (latest purchase is not the last row, mean differs from median, state from geolocation differs from the alphabetical one).
- Negative: points outside the box, a prefix with no valid point, missing category and translation, a value that does not fit its type, dates that must not stretch the calendar.
- Regression: the current suite. `tests/test_bronze.py` must patch `silver.run`, or its `run.main` test would rebuild silver from local data.
- Real data: a one-off check, not pytest, so the suite never depends on local data.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: build the silver dimensions`). This task does not touch `docs/`, except this task file, so it can run beside fj-005.

The listings below ran at planning time (see § Discovery notes).

### Task 1: failing tests

**Files:**
- Create: `tests/test_silver.py`
- Modify: `tests/test_bronze.py`

**Step 1:** Create `tests/test_silver.py`:

```python
"""Acceptance tests for the silver layer, on synthetic CSV files."""

import csv
import logging
import re
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pytest

from pipeline import ingest, silver

Cell = str | int | float | date | None

# table -> rows, header first, fields split on "|".
SAMPLES: dict[str, list[str]] = {
    "orders": [
        "order_id|customer_id|order_status|order_purchase_timestamp|order_approved_at|"
        "order_delivered_carrier_date|order_delivered_customer_date|order_estimated_delivery_date",
        # u1: the latest purchase is not the last row nor the greatest customer_id.
        "o1|c1|delivered|2017-03-10 23:00:00|||2017-03-15 10:00:00|2017-03-30 00:00:00",
        "o2|c2|delivered|2017-01-30 10:00:00|||2017-02-05 10:00:00|2017-02-20 00:00:00",
        # u2: same purchase time; the greatest order_id wins.
        "o3|c4|canceled|2017-02-01 09:00:00||||2017-02-20 00:00:00",
        "o4|c3|shipped|2017-02-01 09:00:00||2017-06-01 10:00:00||2017-02-21 00:00:00",
        "o5|c5|delivered|2017-02-28 10:00:00|||2017-04-02 12:00:00|2017-03-20 00:00:00",
    ],
    "order_items": [
        "order_id|order_item_id|product_id|seller_id|shipping_limit_date|price|freight_value",
        "o1|1|p1|s1|2020-04-09 00:00:00|10.00|1.00",
    ],
    "order_payments": [
        "order_id|payment_sequential|payment_type|payment_installments|payment_value",
        "o1|1|credit_card|1|11.00",
    ],
    "order_reviews": [
        "review_id|order_id|review_score|review_comment_title|review_comment_message|"
        "review_creation_date|review_answer_timestamp",
        "r1|o1|5|||2017-03-16 00:00:00|2017-03-17 00:00:00",
    ],
    "customers": [
        "customer_id|customer_unique_id|customer_zip_code_prefix|customer_city|customer_state",
        "c1|u1|20000|city b|RJ",
        "c2|u1|01000|city a|SP",
        "c3|u2|30000|city c|MG",
        "c4|u2|40000|city d|BA",
        "c5|u3|99999|city e|RR",
    ],
    "sellers": [
        "seller_id|seller_zip_code_prefix|seller_city|seller_state",
        "s1|01000|city a|SP",
        "s2|88000|seller@example.com|SC",
        "s3|88000|city f|SC",
        "s4|88000|city f|PR",
    ],
    "products": [
        "product_id|product_category_name|product_name_lenght|product_description_lenght|"
        "product_photos_qty|product_weight_g|product_length_cm|product_height_cm|product_width_cm",
        "p1|perfumaria|40|287|1|225|16|10|14",
        "p2||||||||",
        "p3|pc_gamer|50|300|2|900|30|20|25",
    ],
    "category_translation": [
        "product_category_name|product_category_name_english",
        "perfumaria|perfumery",
        "bebes|baby",
    ],
    "geolocation": [
        "geolocation_zip_code_prefix|geolocation_lat|geolocation_lng|"
        "geolocation_city|geolocation_state",
        "01000|-23.50|-46.60|city a|SP",
        "01000|-23.52|-46.62|city a|SP",
        "01000|-23.90|-46.90|city a|SP",
        "01000|40.00|-46.00|city a|SP",
        "01000|-23.00|10.00|city a|SP",
        "20000|-22.90|-43.20|city b|RJ",
        "20000|-22.90|-43.20|city b|RJ",
        "20000|-22.96|-43.26|city b|ES",
        "30000|-19.90|-43.90|city c|MG",
        "30000|-19.92|-43.92|city c|ES",
        "40000|40.00|-3.00|city d|BA",
    ],
}

# dimension -> (column, type) in file order; the first column is the key.
DIMENSION_SCHEMAS: dict[str, list[tuple[str, str]]] = {
    "dim_cliente": [
        ("customer_unique_id", "VARCHAR"),
        ("prefixo_cep", "VARCHAR"),
        ("cidade", "VARCHAR"),
        ("uf", "VARCHAR"),
    ],
    "dim_localizacao": [
        ("prefixo_cep", "VARCHAR"),
        ("uf", "VARCHAR"),
        ("latitude", "DOUBLE"),
        ("longitude", "DOUBLE"),
    ],
    "dim_vendedor": [
        ("seller_id", "VARCHAR"),
        ("prefixo_cep", "VARCHAR"),
        ("cidade", "VARCHAR"),
        ("uf", "VARCHAR"),
    ],
    "dim_produto": [
        ("product_id", "VARCHAR"),
        ("categoria", "VARCHAR"),
        ("categoria_ingles", "VARCHAR"),
        ("product_name_length", "INTEGER"),
        ("product_description_length", "INTEGER"),
        ("product_photos_qty", "INTEGER"),
        ("product_weight_g", "INTEGER"),
        ("product_length_cm", "INTEGER"),
        ("product_height_cm", "INTEGER"),
        ("product_width_cm", "INTEGER"),
    ],
    "dim_data": [("data", "DATE"), ("ano_mes", "VARCHAR")],
}


def build(tmp_path: Path, tables: dict[str, list[str]]) -> Path:
    """Ingest the rows into bronze, build silver and return the silver folder."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for table, rows in tables.items():
        with (raw_dir / ingest.SOURCES[table]).open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(row.split("|") for row in rows)
    ingest.run(raw_dir, tmp_path / "bronze")
    silver.run(tmp_path / "bronze", tmp_path / "silver")
    return tmp_path / "silver"


def read(silver_dir: Path, table: str) -> tuple[list[tuple[str, str]], list[tuple[Cell, ...]]]:
    """Return the (column, type) pairs and the rows of one silver table."""
    with duckdb.connect() as con:
        relation = con.read_parquet(str(silver_dir / f"{table}.parquet"))
        types = [str(kind) for kind in relation.types]
        schema = list(zip(relation.columns, types, strict=True))
        return schema, relation.fetchall()


def by_key(silver_dir: Path, table: str) -> dict[Cell, tuple[Cell, ...]]:
    """Return the rows of a silver table indexed by its first column."""
    return {row[0]: row[1:] for row in read(silver_dir, table)[1]}


def test_dimensions_are_typed_at_their_grain(tmp_path: Path) -> None:
    """Each dimension has the contract columns and one row per key."""
    silver_dir = build(tmp_path, SAMPLES)
    rows = {"dim_cliente": 3, "dim_localizacao": 6, "dim_vendedor": 4, "dim_produto": 3}

    for table, schema in DIMENSION_SCHEMAS.items():
        columns, found = read(silver_dir, table)
        keys = [row[0] for row in found]
        assert columns == schema, table
        assert None not in keys, table
        assert keys == sorted(set(keys)), table
        assert len(found) == rows.get(table, len(found)), table


def test_person_has_the_address_of_the_latest_purchase(tmp_path: Path) -> None:
    """A tie on the purchase time goes to the greatest order_id."""
    customers = by_key(build(tmp_path, SAMPLES), "dim_cliente")

    assert customers == {
        "u1": ("20000", "city b", "RJ"),
        "u2": ("30000", "city c", "MG"),
        "u3": ("99999", "city e", "RR"),
    }


def test_location_state_and_median_coordinates(tmp_path: Path) -> None:
    """Median of the points inside Brazil; main state of the prefix, ties alphabetical."""
    locations = by_key(build(tmp_path, SAMPLES), "dim_localizacao")

    assert locations == {
        "01000": ("SP", pytest.approx(-23.52), pytest.approx(-46.62)),
        "20000": ("RJ", pytest.approx(-22.90), pytest.approx(-43.20)),
        "30000": ("ES", pytest.approx(-19.91), pytest.approx(-43.91)),
        "40000": ("BA", None, None),
        "88000": ("SC", None, None),
        "99999": ("RR", None, None),
    }


def test_every_customer_and_seller_prefix_is_located(tmp_path: Path) -> None:
    """gold_mapa can join both dimensions to a location without losing a row."""
    silver_dir = build(tmp_path, SAMPLES)
    locations = by_key(silver_dir, "dim_localizacao")

    for table in ("dim_cliente", "dim_vendedor"):
        assert {row[1] for row in read(silver_dir, table)[1]} <= set(locations), table


def test_seller_is_kept_as_received(tmp_path: Path) -> None:
    """One row per seller; the city is not cleaned."""
    sellers = by_key(build(tmp_path, SAMPLES), "dim_vendedor")

    assert sellers["s2"] == ("88000", "seller@example.com", "SC")


def test_product_category_and_attributes(tmp_path: Path) -> None:
    """A missing category is explicit; an untranslated one has no English name."""
    products = by_key(build(tmp_path, SAMPLES), "dim_produto")

    assert products == {
        "p1": ("perfumaria", "perfumery", 40, 287, 1, 225, 16, 10, 14),
        "p2": ("nao_informado", None, *[None] * 7),
        "p3": ("pc_gamer", None, 50, 300, 2, 900, 30, 20, 25),
    }


@pytest.mark.parametrize(
    ("estimated", "last"),
    [("2017-03-20", date(2017, 4, 2)), ("2017-05-01", date(2017, 5, 1))],
)
def test_one_row_per_day_of_the_period(tmp_path: Path, estimated: str, last: date) -> None:
    """From the first purchase to the latest purchase, delivery or estimated date."""
    orders = [row.replace("2017-03-20", estimated) for row in SAMPLES["orders"]]
    days = read(build(tmp_path, {**SAMPLES, "orders": orders}), "dim_data")[1]

    first = date(2017, 1, 30)
    expected = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    assert days == [(day, f"{day:%Y-%m}") for day in expected]


def test_value_that_does_not_fit_its_type_fails_the_run(tmp_path: Path) -> None:
    """A bad value is never silently turned into a null."""
    products = [SAMPLES["products"][0], "p1|perfumaria|40|287|1|heavy|16|10|14"]

    with pytest.raises(duckdb.ConversionException):
        build(tmp_path, {**SAMPLES, "products": products})


def test_rerun_writes_the_same_rows(tmp_path: Path) -> None:
    """A second run replaces the layer with the same content."""
    silver_dir = build(tmp_path, SAMPLES)
    first = {table: read(silver_dir, table) for table in DIMENSION_SCHEMAS}

    silver.run(tmp_path / "bronze", silver_dir)

    assert {table: read(silver_dir, table) for table in DIMENSION_SCHEMAS} == first


def test_logs_step_rows_and_duration(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """There is one terminal log line per table and one total."""
    caplog.set_level(logging.INFO, logger="pipeline.silver")
    build(tmp_path, SAMPLES)

    messages = [r.getMessage() for r in caplog.records if r.name == "pipeline.silver"]
    assert len(messages) == len(silver.TABLES) + 1
    for message, table in zip(messages, silver.TABLES, strict=False):
        assert re.fullmatch(rf"step=silver table={table} rows=\d+ duration=\d+\.\d\ds", message)
    total = rf"step=silver tables={len(silver.TABLES)} rows=\d+ duration=\d+\.\d\ds"
    assert re.fullmatch(total, messages[-1])
```

**Step 2:** In `tests/test_bronze.py`, change the import to `from pipeline import ingest, profile, silver` and replace `test_run_main_executes_bronze_then_profile` with:

```python
def test_run_main_executes_the_steps_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """The single entry point runs ingestion, profile and silver."""
    calls: list[str] = []
    monkeypatch.setattr(ingest, "run", lambda: calls.append("bronze"))
    monkeypatch.setattr(profile, "run", lambda: calls.append("profile"))
    monkeypatch.setattr(silver, "run", lambda: calls.append("silver"))

    run.main()

    assert calls == ["bronze", "profile", "silver"]
```

**Step 3:** Run `uv run pytest tests/test_silver.py tests/test_bronze.py`. Expect collection errors: `cannot import name 'silver' from 'pipeline'`.

### Task 2: silver module and entry point

**Files:**
- Create: `pipeline/silver.py`
- Modify: `run.py`

**Step 1:** Create `pipeline/silver.py`:

```python
"""Silver layer: typed tables at their declared grain, rebuilt from bronze.

Each table is one query over the bronze views, so no query can read the silver layer.
Keys and plain attributes keep the source names. Columns that PRD annex D or the
business definitions name are in Portuguese. Source typos are fixed:

    product_name_lenght        -> product_name_length
    product_description_lenght -> product_description_length
"""

import logging
import time
from pathlib import Path

import duckdb

from pipeline.ingest import BRONZE_DIR, ROOT, SOURCES, sql_text

SILVER_DIR = ROOT / "data" / "silver"

# Approximate Brazil box. A point outside it is a geocoding error.
IN_BRAZIL = "latitude BETWEEN -33.76 AND 5.28 AND longitude BETWEEN -73.99 AND -28.84"

# Silver table name -> query over the bronze views.
TABLES: dict[str, str] = {
    "dim_cliente": """
        SELECT c.customer_unique_id, c.customer_zip_code_prefix AS prefixo_cep,
            c.customer_city AS cidade, c.customer_state AS uf
        FROM customers c
        LEFT JOIN orders o USING (customer_id)
        QUALIFY row_number() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY CAST(o.order_purchase_timestamp AS TIMESTAMP) DESC NULLS LAST,
                o.order_id DESC
        ) = 1
        ORDER BY c.customer_unique_id
    """,
    "dim_localizacao": f"""
        WITH geo AS (
            SELECT geolocation_zip_code_prefix AS prefixo_cep, geolocation_state AS uf,
                CAST(geolocation_lat AS DOUBLE) AS latitude,
                CAST(geolocation_lng AS DOUBLE) AS longitude
            FROM geolocation
        ),
        points AS (
            SELECT prefixo_cep, median(latitude) AS latitude, median(longitude) AS longitude
            FROM geo WHERE {IN_BRAZIL} GROUP BY prefixo_cep
        ),
        records AS (
            SELECT customer_zip_code_prefix AS prefixo_cep, customer_state AS uf FROM customers
            UNION ALL
            SELECT seller_zip_code_prefix, seller_state FROM sellers
        ),
        states AS (
            SELECT prefixo_cep, uf FROM geo
            UNION ALL
            SELECT prefixo_cep, uf FROM records
            WHERE prefixo_cep NOT IN (SELECT prefixo_cep FROM geo)
        ),
        main_state AS (
            SELECT prefixo_cep, uf FROM states GROUP BY prefixo_cep, uf
            QUALIFY row_number() OVER (PARTITION BY prefixo_cep ORDER BY count(*) DESC, uf) = 1
        )
        SELECT prefixo_cep, uf, latitude, longitude
        FROM main_state LEFT JOIN points USING (prefixo_cep)
        ORDER BY prefixo_cep
    """,
    "dim_vendedor": """
        SELECT seller_id, seller_zip_code_prefix AS prefixo_cep, seller_city AS cidade,
            seller_state AS uf
        FROM sellers
        ORDER BY seller_id
    """,
    "dim_produto": """
        SELECT p.product_id,
            coalesce(p.product_category_name, 'nao_informado') AS categoria,
            t.product_category_name_english AS categoria_ingles,
            CAST(p.product_name_lenght AS INTEGER) AS product_name_length,
            CAST(p.product_description_lenght AS INTEGER) AS product_description_length,
            CAST(p.product_photos_qty AS INTEGER) AS product_photos_qty,
            CAST(p.product_weight_g AS INTEGER) AS product_weight_g,
            CAST(p.product_length_cm AS INTEGER) AS product_length_cm,
            CAST(p.product_height_cm AS INTEGER) AS product_height_cm,
            CAST(p.product_width_cm AS INTEGER) AS product_width_cm
        FROM products p
        LEFT JOIN category_translation t USING (product_category_name)
        ORDER BY p.product_id
    """,
    "dim_data": """
        SELECT CAST(day AS DATE) AS data, strftime(day, '%Y-%m') AS ano_mes
        FROM (
            SELECT unnest(generate_series(
                CAST(min(CAST(order_purchase_timestamp AS TIMESTAMP)) AS DATE),
                CAST(greatest(
                    max(CAST(order_purchase_timestamp AS TIMESTAMP)),
                    max(CAST(order_delivered_customer_date AS TIMESTAMP)),
                    max(CAST(order_estimated_delivery_date AS TIMESTAMP))
                ) AS DATE),
                INTERVAL 1 DAY
            )) AS day
            FROM orders
        )
        ORDER BY data
    """,
}

logger = logging.getLogger(__name__)


def run(bronze_dir: Path = BRONZE_DIR, silver_dir: Path = SILVER_DIR) -> dict[str, int]:
    """Rebuild the silver layer from the bronze Parquet files.

    Args:
        bronze_dir: Folder with one `<table>.parquet` per source.
        silver_dir: Folder that receives one `<table>.parquet` per entry of TABLES.

    Returns:
        Rows written per silver table.

    Raises:
        duckdb.ConversionException: A bronze value does not fit its silver type.
    """
    started = time.perf_counter()
    silver_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect() as con:
        for source in SOURCES:
            path = sql_text(str(bronze_dir / f"{source}.parquet"))
            con.execute(f"CREATE VIEW {source} AS SELECT * FROM read_parquet({path})")
        for table, query in TABLES.items():
            table_started = time.perf_counter()
            target = sql_text(str(silver_dir / f"{table}.parquet"))
            result = con.execute(f"COPY ({query}) TO {target} (FORMAT parquet)").fetchone()
            counts[table] = int(result[0])
            logger.info(
                "step=silver table=%s rows=%d duration=%.2fs",
                table,
                counts[table],
                time.perf_counter() - table_started,
            )
    logger.info(
        "step=silver tables=%d rows=%d duration=%.2fs",
        len(counts),
        sum(counts.values()),
        time.perf_counter() - started,
    )
    return counts
```

**Step 2:** In `run.py`, import `silver` next to `ingest` and `profile`, and call `silver.run()` after `profile.run()`.

**Step 3:** Run `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`. All pass (50 tests, if nothing else was merged).

### Task 3: real data and evidence

**Step 1:** Run `uv run python run.py`. Then run this check:

```bash
uv run python - <<'EOF'
import duckdb

con = duckdb.connect()
keys = {
    "dim_cliente": "customer_unique_id",
    "dim_localizacao": "prefixo_cep",
    "dim_vendedor": "seller_id",
    "dim_produto": "product_id",
    "dim_data": "data",
}
for table, key in keys.items():
    con.execute(f"CREATE VIEW {table} AS SELECT * FROM 'data/silver/{table}.parquet'")
    rows, distinct = con.execute(f"SELECT count(*), count(DISTINCT {key}) FROM {table}").fetchone()
    print(table, rows, distinct)
for label, query in {
    "prefixes without coordinates": "SELECT count(*) FROM dim_localizacao WHERE latitude IS NULL",
    "customers without location": (
        "SELECT count(*) FROM dim_cliente "
        "WHERE prefixo_cep NOT IN (SELECT prefixo_cep FROM dim_localizacao)"
    ),
    "sellers without location": (
        "SELECT count(*) FROM dim_vendedor "
        "WHERE prefixo_cep NOT IN (SELECT prefixo_cep FROM dim_localizacao)"
    ),
    "products without category": (
        "SELECT count(*) FROM dim_produto WHERE categoria = 'nao_informado'"
    ),
    "untranslated products": (
        "SELECT count(*) FROM dim_produto "
        "WHERE categoria <> 'nao_informado' AND categoria_ingles IS NULL"
    ),
}.items():
    print(label, con.execute(query).fetchone()[0])
print("period", *con.execute("SELECT min(data), max(data) FROM dim_data").fetchone())
EOF
```

Expected output:

```text
dim_cliente 96096 96096
dim_localizacao 19177 19177
dim_vendedor 3095 3095
dim_produto 32951 32951
dim_data 800 800
prefixes without coordinates 166
customers without location 0
sellers without location 0
products without category 610
untranslated products 13
period 2016-09-04 2018-11-12
```

A different number: check the code against the data contract and fix only a coding error. Never change a rule to force a number. If the code follows the contract, record an `environment` note with both numbers.

**Step 2:** `git status --porcelain --untracked-files=all` lists no `.parquet` or `.csv` file, and `docs/perfil-bronze.md` is unchanged.

**Step 3:** Fill `## Execution evidence` with the commands, the results, the `step=silver` log lines and the check output. In `## Execution notes`, write `No deviations from plan.` or the dated notes. Add an `out-of-scope` note: `system-patterns.md` and `tech-context.md` still describe `run.py` without silver; editing `global/` needs the pilot's approval.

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

- 2026-12-28 — out-of-scope — `docs/memory/global/system-patterns.md` ("Built: bronze, profile", the `run.py` steps and test list) and `docs/memory/global/tech-context.md` (the Run command) still describe the pipeline without silver. Editing `global/` needs the pilot's approval. → suggested task

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest tests/test_silver.py tests/test_bronze.py` (red step, before `pipeline/silver.py`)
- `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`

**Test results:**

- Red step: both files failed at collection with `cannot import name 'silver' from 'pipeline'`.
- Green: 50 passed; Ruff check `All checks passed!`; format check `12 files already formatted`.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-006-silver-dimensions` (before commit)
  - Command: `uv run python run.py`, then the check script of § Implementation Plan, Task 3, and `git status --porcelain --untracked-files=all`
  - Summary: the output matches the expected values of Task 3 in every line. Rows (= distinct keys): `dim_cliente` 96,096, `dim_localizacao` 19,177, `dim_vendedor` 3,095, `dim_produto` 32,951, `dim_data` 800. 166 prefixes without coordinates; no customer or seller without location; 610 products without category, 13 untranslated; period 2016-09-04 to 2018-11-12. No `.parquet` or `.csv` file listed by Git; `docs/perfil-bronze.md` unchanged.
  - Log lines: `step=silver table=dim_cliente rows=96096 duration=0.35s`; `table=dim_localizacao rows=19177 duration=0.19s`; `table=dim_vendedor rows=3095 duration=0.01s`; `table=dim_produto rows=32951 duration=0.08s`; `table=dim_data rows=800 duration=0.04s`; `step=silver tables=5 rows=152119 duration=0.75s`
  - Raw output: terminal of the session, not stored

## Delivery summary

The silver layer exists with its five dimensions, typed and at the declared grain, built by `pipeline/silver.py` from bronze only and run by `run.py`. Facts (fj-007) and quality checks (fj-008) remain. Delivery entry: `ledger/deliveries/2026-12-28-fj-006-silver-dimensions.md`.

- **Evidence (from `## Execution evidence`):** red step failed on the missing module; then `uv run pytest` 50 passed, Ruff check and format check clean. Real data run by the agent: the five row counts and the side checks match the plan; no data file listed by Git.
- **Notes promoted:** the `out-of-scope` note (global docs without silver) → suggested task, pending the pilot's approval.
- **Learnings and decisions:** none.
- **Idea Bank:** I2 stays In Progress (open tasks remain)
