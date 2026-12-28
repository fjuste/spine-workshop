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
