"""Acceptance tests for the gold layer, on synthetic CSV files."""

import csv
import logging
import re
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import duckdb
import pytest

from pipeline import gold, ingest, silver

Cell = str | int | float | bool | D | date | None

# table -> rows, header first, fields split on "|".
SAMPLES: dict[str, list[str]] = {
    "orders": [
        "order_id|customer_id|order_status|order_purchase_timestamp|order_approved_at|"
        "order_delivered_carrier_date|order_delivered_customer_date|order_estimated_delivery_date",
        "o1|c1|delivered|2017-01-31 23:59:59|||2017-02-10 10:00:00|2017-02-20 00:00:00",
        # No item.
        "o2|c2|delivered|2017-01-10 10:00:00|||2017-01-20 10:00:00|2017-02-20 00:00:00",
        "o3|c3|canceled|2017-01-10 10:00:00||||2017-02-20 00:00:00",
        # Outside the window.
        "o4|c4|delivered|2018-09-01 00:00:00|||2018-09-10 10:00:00|2018-09-20 00:00:00",
        "o5|c5|shipped|2018-08-31 23:59:59||||2018-09-20 00:00:00",
        # No item.
        "o6|c6|unavailable|2017-01-05 10:00:00||||2017-02-20 00:00:00",
        "o7|c7|delivered|2017-01-20 10:00:00|||2017-01-30 10:00:00|2017-02-20 00:00:00",
    ],
    "order_items": [
        "order_id|order_item_id|product_id|seller_id|shipping_limit_date|price|freight_value",
        "o1|1|p1|s1|2017-02-05 00:00:00|10.10|1.05",
        "o1|2|p1|s1|2017-02-05 00:00:00|10.10|1.05",
        "o1|3|p2|s2|2017-02-05 00:00:00|20.20|0.00",
        "o3|1|p1|s3|2017-02-05 00:00:00|5.05|2.10",
        "o4|1|p1|s4|2018-09-05 00:00:00|99.00|9.00",
        "o5|1|p1|s2|2018-09-05 00:00:00|7.00|0.50",
        # One category, sellers of two states.
        "o7|1|p1|s1|2017-02-05 00:00:00|3.00|0.30",
        "o7|2|p1|s5|2017-02-05 00:00:00|4.00|0.40",
    ],
    "order_payments": [
        "order_id|payment_sequential|payment_type|payment_installments|payment_value",
        "o1|1|credit_card|3|20.00",
        "o1|2|voucher|1|10.00",
        "o1|3|voucher|1|12.50",
        "o2|1|boleto|1|9.00",
        "o3|1|boleto|1|7.15",
        "o4|1|credit_card|1|108.00",
        "o5|1|credit_card|2|7.50",
        "o6|1|voucher|1|4.00",
        "o7|1|credit_card|4|7.70",
    ],
    "order_reviews": [
        "review_id|order_id|review_score|review_comment_title|review_comment_message|"
        "review_creation_date|review_answer_timestamp",
        "r1|o1|5|||2017-02-11 00:00:00|2017-02-12 00:00:00",
    ],
    "customers": [
        "customer_id|customer_unique_id|customer_zip_code_prefix|customer_city|customer_state",
        "c1|u1|01000|city a|SP",
        "c2|u2|01000|city a|SP",
        "c3|u3|30000|city b|MG",
        "c4|u2|40000|city d|BA",
        "c5|u1|30000|city a|MG",
        "c6|u4|01000|city a|SP",
        "c7|u5|30000|city b|MG",
    ],
    "sellers": [
        "seller_id|seller_zip_code_prefix|seller_city|seller_state",
        "s1|01000|city a|SP",
        "s2|88000|city f|PR",
        "s3|30000|city b|MG",
        "s4|30000|city b|MG",
        "s5|88000|city f|SC",
    ],
    "products": [
        "product_id|product_category_name|product_name_lenght|product_description_lenght|"
        "product_photos_qty|product_weight_g|product_length_cm|product_height_cm|product_width_cm",
        "p1|perfumaria|40|287|1|225|16|10|14",
        "p2||||||||",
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
        # Outside Brazil.
        "40000|40.00|-3.00|city d|BA",
        # The record of s2 says PR.
        "88000|-27.60|-48.50|city f|SC",
    ],
}

MONEY = "DECIMAL(18,2)"

# table -> ((column, type) in file order, number of grain columns).
CONTRACT: dict[str, tuple[list[tuple[str, str]], int]] = {
    "gold_vendas": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("status", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("pedidos", "BIGINT"),
            ("itens", "BIGINT"),
            ("receita_itens", MONEY),
            ("receita_frete", MONEY),
        ],
        3,
    ),
    "gold_receita_categoria_mes": (
        [
            ("ano_mes", "VARCHAR"),
            ("categoria", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("uf_vendedor", "VARCHAR"),
            ("status", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("pedidos", "BIGINT"),
            ("pedidos_unicos", "BIGINT"),
            ("itens", "BIGINT"),
            ("receita_itens", MONEY),
            ("receita_frete", MONEY),
        ],
        5,
    ),
    "gold_vendas_cidade": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("cidade", "VARCHAR"),
            ("status", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("pedidos", "BIGINT"),
            ("receita_itens", MONEY),
        ],
        4,
    ),
    "gold_pagamentos": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("status", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("tipo_pagamento", "VARCHAR"),
            ("transacoes", "BIGINT"),
            ("pedidos", "BIGINT"),
            ("valor_pago", MONEY),
            ("soma_parcelas", "BIGINT"),
        ],
        4,
    ),
    "gold_mapa": (
        [
            ("tipo", "VARCHAR"),
            ("prefixo_cep", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("latitude", "DOUBLE"),
            ("longitude", "DOUBLE"),
            ("quantidade", "BIGINT"),
        ],
        3,
    ),
}


def build(tmp_path: Path) -> Path:
    """Ingest the sample rows, build silver and gold, and return the gold folder."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for table, rows in SAMPLES.items():
        with (raw_dir / ingest.SOURCES[table]).open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(row.split("|") for row in rows)
    ingest.run(raw_dir, tmp_path / "bronze")
    silver.run(tmp_path / "bronze", tmp_path / "silver")
    gold.run(tmp_path / "silver", tmp_path / "gold")
    return tmp_path / "gold"


@pytest.fixture
def gold_dir(tmp_path: Path) -> Path:
    """Gold folder built from the sample rows."""
    return build(tmp_path)


def read(gold_dir: Path, table: str) -> tuple[list[tuple[str, str]], list[tuple[Cell, ...]]]:
    """Return the (column, type) pairs and the rows of one gold table."""
    with duckdb.connect() as con:
        relation = con.read_parquet(str(gold_dir / f"{table}.parquet"))
        types = [str(kind) for kind in relation.types]
        schema = list(zip(relation.columns, types, strict=True))
        return schema, relation.fetchall()


def total(gold_dir: Path, table: str, column: str) -> Cell:
    """Return the sum of one column of a gold table."""
    path = str(gold_dir / f"{table}.parquet")
    with duckdb.connect() as con:
        return con.execute(f"SELECT sum({column}) FROM read_parquet(?)", [path]).fetchone()[0]


@pytest.mark.parametrize("table", CONTRACT)
def test_table_is_typed_at_its_grain(gold_dir: Path, table: str) -> None:
    """Contract columns, one row per grain key, nulls only in the coordinates."""
    schema, grain = CONTRACT[table]
    columns, rows = read(gold_dir, table)
    # venda_valida sits after status and is not part of the grain.
    positions = [index for index, (name, _) in enumerate(schema) if name != "venda_valida"]
    keys = [tuple(row[index] for index in positions[:grain]) for row in rows]

    assert columns == schema
    assert keys == sorted(set(keys))
    for row in rows:
        for (name, _), value in zip(schema, row, strict=True):
            assert value is not None or name in {"latitude", "longitude"}, name


def test_rerun_writes_the_same_rows(tmp_path: Path, gold_dir: Path) -> None:
    """Gold is rebuilt from silver, so a second run changes nothing."""
    first = {table: read(gold_dir, table) for table in gold.TABLES}

    counts = gold.run(tmp_path / "silver", gold_dir)

    assert {table: read(gold_dir, table) for table in gold.TABLES} == first
    assert counts == {table: len(rows) for table, (_, rows) in first.items()}


def test_logs_step_rows_and_duration(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """There is one terminal log line per table and one total."""
    caplog.set_level(logging.INFO, logger="pipeline.gold")
    build(tmp_path)

    messages = [r.getMessage() for r in caplog.records if r.name == "pipeline.gold"]
    assert len(messages) == len(gold.TABLES) + 1
    for message, table in zip(messages, gold.TABLES, strict=False):
        assert re.fullmatch(rf"step=gold table={table} rows=\d+ duration=\d+\.\d\ds", message)
    total_line = rf"step=gold tables={len(gold.TABLES)} rows=\d+ duration=\d+\.\d\ds"
    assert re.fullmatch(total_line, messages[-1])


def test_sales_count_every_order_of_the_window(gold_dir: Path) -> None:
    """Every status is kept; an order without items counts with zero."""
    assert read(gold_dir, "gold_vendas")[1] == [
        ("2017-01", "MG", "canceled", False, 1, 1, D("5.05"), D("2.10")),
        ("2017-01", "MG", "delivered", True, 1, 2, D("7.00"), D("0.70")),
        ("2017-01", "SP", "delivered", True, 2, 3, D("40.40"), D("2.10")),
        ("2017-01", "SP", "unavailable", False, 1, 0, D("0.00"), D("0.00")),
        ("2018-08", "MG", "shipped", True, 1, 1, D("7.00"), D("0.50")),
    ]


def test_city_is_kept_apart_per_state(gold_dir: Path) -> None:
    """The same city name in two states is two cities."""
    assert read(gold_dir, "gold_vendas_cidade")[1] == [
        ("2017-01", "MG", "city b", "canceled", False, 1, D("5.05")),
        ("2017-01", "MG", "city b", "delivered", True, 1, D("7.00")),
        ("2017-01", "SP", "city a", "delivered", True, 2, D("40.40")),
        ("2017-01", "SP", "city a", "unavailable", False, 1, D("0.00")),
        ("2018-08", "MG", "city a", "shipped", True, 1, D("7.00")),
    ]


def test_category_counts_an_order_once(gold_dir: Path) -> None:
    """Items of one order and category add up to one order; no category is named."""
    delivered = ("delivered", True)
    assert read(gold_dir, "gold_receita_categoria_mes")[1] == [
        ("2017-01", "nao_informado", "SP", "PR", *delivered, 1, 1, 1, D("20.20"), D("0.00")),
        ("2017-01", "perfumaria", "MG", "MG", "canceled", False, 1, 1, 1, D("5.05"), D("2.10")),
        ("2017-01", "perfumaria", "MG", "SC", *delivered, 1, 1, 1, D("4.00"), D("0.40")),
        ("2017-01", "perfumaria", "MG", "SP", *delivered, 1, 0, 1, D("3.00"), D("0.30")),
        ("2017-01", "perfumaria", "SP", "SP", *delivered, 1, 1, 2, D("20.20"), D("2.10")),
        ("2018-08", "perfumaria", "MG", "PR", "shipped", True, 1, 1, 1, D("7.00"), D("0.50")),
    ]


def test_unique_orders_add_up_over_the_seller_states(gold_dir: Path) -> None:
    """An order bought from two seller states counts once in pedidos_unicos."""
    columns, rows = read(gold_dir, "gold_receita_categoria_mes")
    records = [dict(zip([name for name, _ in columns], row, strict=True)) for row in rows]
    chosen = [
        record
        for record in records
        if (record["ano_mes"], record["categoria"], record["uf"]) == ("2017-01", "perfumaria", "MG")
        and record["venda_valida"]
    ]

    assert sum(record["pedidos"] for record in chosen) == 2
    assert sum(record["pedidos_unicos"] for record in chosen) == 1


def test_payments_count_transactions_and_orders(gold_dir: Path) -> None:
    """Two vouchers of one order are two transactions and one order."""
    assert read(gold_dir, "gold_pagamentos")[1] == [
        ("2017-01", "MG", "canceled", False, "boleto", 1, 1, D("7.15"), 1),
        ("2017-01", "MG", "delivered", True, "credit_card", 1, 1, D("7.70"), 4),
        ("2017-01", "SP", "delivered", True, "boleto", 1, 1, D("9.00"), 1),
        ("2017-01", "SP", "delivered", True, "credit_card", 1, 1, D("20.00"), 3),
        ("2017-01", "SP", "delivered", True, "voucher", 2, 1, D("22.50"), 2),
        ("2017-01", "SP", "unavailable", False, "voucher", 1, 1, D("4.00"), 1),
        ("2018-08", "MG", "shipped", True, "credit_card", 1, 1, D("7.50"), 2),
    ]


def test_map_counts_people_and_sellers_with_a_valid_sale(gold_dir: Path) -> None:
    """One per person and seller, under the registered state, even without coordinates."""
    sp = (pytest.approx(-23.50), pytest.approx(-46.60))
    mg = (pytest.approx(-19.90), pytest.approx(-43.90))
    sc = (pytest.approx(-27.60), pytest.approx(-48.50))

    assert read(gold_dir, "gold_mapa")[1] == [
        ("cliente", "30000", "MG", *mg, 2),
        ("cliente", "40000", "BA", None, None, 1),
        ("vendedor", "01000", "SP", *sp, 1),
        ("vendedor", "88000", "PR", *sc, 1),
        ("vendedor", "88000", "SC", *sc, 1),
    ]


def test_no_monetary_value_is_duplicated_by_a_join(gold_dir: Path) -> None:
    """The totals of each table equal the fact rows of the orders in the window."""
    for table in ("gold_vendas", "gold_receita_categoria_mes", "gold_vendas_cidade"):
        assert total(gold_dir, table, "receita_itens") == D("59.45"), table
    for table in ("gold_vendas", "gold_receita_categoria_mes"):
        assert total(gold_dir, table, "receita_frete") == D("5.40"), table
    assert total(gold_dir, "gold_pagamentos", "valor_pago") == D("77.85")
