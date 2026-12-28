"""Acceptance tests for the silver layer, on synthetic CSV files."""

import csv
import logging
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from pipeline import ingest, silver

Cell = str | int | float | Decimal | date | None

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
    first = {table: read(silver_dir, table) for table in silver.TABLES}

    silver.run(tmp_path / "bronze", silver_dir)

    assert {table: read(silver_dir, table) for table in silver.TABLES} == first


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
