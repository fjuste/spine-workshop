"""Acceptance tests for the gold layer, on synthetic CSV files."""

import csv
import logging
import re
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import duckdb
import pytest

from pipeline import gold, ingest, profile, quality, silver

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
    "gold_entrega_promessa": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("status", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("pedidos", "BIGINT"),
            ("pedidos_entregues", "BIGINT"),
            ("entregues_no_prazo", "BIGINT"),
            ("soma_dias_atraso", "BIGINT"),
            ("soma_prazo_prometido", "BIGINT"),
            ("soma_prazo_real", "BIGINT"),
        ],
        3,
    ),
    "gold_satisfacao_atraso": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("faixa_atraso", "VARCHAR"),
            ("pedidos_avaliados", "BIGINT"),
            ("soma_nota", "BIGINT"),
            ("qtd_nota_1", "BIGINT"),
            ("qtd_nota_2", "BIGINT"),
            ("qtd_nota_3", "BIGINT"),
            ("qtd_nota_4", "BIGINT"),
            ("qtd_nota_5", "BIGINT"),
        ],
        3,
    ),
    "gold_avaliacao_categoria": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("categoria", "VARCHAR"),
            ("pedidos_avaliados", "BIGINT"),
            ("soma_nota", "BIGINT"),
            ("notas_1_2", "BIGINT"),
            ("notas_4_5", "BIGINT"),
        ],
        3,
    ),
    "gold_termos_avaliacao": (
        [
            ("ano_mes", "VARCHAR"),
            ("uf", "VARCHAR"),
            ("termo", "VARCHAR"),
            ("ocorrencias", "BIGINT"),
        ],
        3,
    ),
    "gold_conciliacao": (
        [
            ("ano_mes", "VARCHAR"),
            ("status", "VARCHAR"),
            ("venda_valida", "BOOLEAN"),
            ("receita_itens", MONEY),
            ("receita_frete", MONEY),
            ("valor_pago", MONEY),
            ("diferenca", MONEY),
            ("pedidos_divergentes", "BIGINT"),
            ("pedidos_sem_item", "BIGINT"),
            ("pedidos_sem_pagamento", "BIGINT"),
        ],
        2,
    ),
    "gold_qualidade_dados": (
        [
            ("camada", "VARCHAR"),
            ("tabela", "VARCHAR"),
            ("verificacao", "VARCHAR"),
            ("registros_afetados", "BIGINT"),
            ("resultado", "VARCHAR"),
            ("executado_em", "VARCHAR"),
        ],
        3,
    ),
    "gold_perfil": (
        [
            ("camada", "VARCHAR"),
            ("tabela", "VARCHAR"),
            ("coluna", "VARCHAR"),
            ("linhas", "BIGINT"),
            ("nulos", "BIGINT"),
            ("pct_nulos", "DOUBLE"),
            ("distintos", "BIGINT"),
            ("duplicadas_na_chave", "BIGINT"),
            ("executado_em", "VARCHAR"),
        ],
        3,
    ),
}

# Orders for the delivery, review and reconciliation rules. Order aN is of person uN.
DELIVERY_ORDERS = [
    # (order, status, purchase date, delivery date or "", promised date)
    ("a1", "delivered", "2017-03-01", "2017-03-08", "2017-03-20"),
    ("a2", "delivered", "2017-03-02", "2017-03-20 18:00:00", "2017-03-20"),
    ("a3", "delivered", "2017-03-03", "2017-03-13", "2017-03-10"),
    ("a4", "delivered", "2017-03-04", "2017-03-19", "2017-03-14"),
    ("a5", "delivered", "2017-03-05", "2017-03-23", "2017-03-15"),
    ("a6", "delivered", "2017-03-06", "", "2017-03-20"),
    ("a7", "canceled", "2017-03-07", "2017-03-30", "2017-03-10"),
    ("a8", "shipped", "2017-03-08", "", "2017-03-20"),
    # Outside the window.
    ("a9", "delivered", "2018-09-02", "2018-09-20", "2018-09-10"),
]


def rows_of(*tables: tuple[str, list[str]]) -> dict[str, list[str]]:
    """Return the sample rows with the data rows of some tables replaced."""
    return SAMPLES | {table: [SAMPLES[table][0], *rows] for table, rows in tables}


def moment(day: str) -> str:
    """Add midnight to a date without a time."""
    return day if not day or " " in day else f"{day} 00:00:00"


DELIVERY = rows_of(
    (
        "orders",
        [
            f"{order}|c{order[1]}|{status}|{bought} 10:00:00|||{moment(got)}|{moment(promised)}"
            for order, status, bought, got, promised in DELIVERY_ORDERS
        ],
    ),
    (
        "customers",
        [
            f"c{n}|u{n}|01000|city a|{'RJ' if n in (4, 5) else 'SP'}"
            for n in range(1, len(DELIVERY_ORDERS) + 1)
        ],
    ),
    (
        "products",
        [*SAMPLES["products"][1:], "p3|bebes|40|287|1|225|16|10|14"],
    ),
    (
        "order_items",
        [
            f"{order}|{item}|{product}|s1|2017-03-10 00:00:00|{price}|{freight}"
            for order, item, product, price, freight in (
                ("a1", 1, "p1", "10.00", "1.00"),
                ("a1", 2, "p1", "10.00", "1.00"),
                ("a1", 3, "p3", "5.00", "0.50"),
                ("a2", 1, "p1", "20.00", "2.00"),
                ("a3", 1, "p2", "30.00", "3.00"),
                ("a4", 1, "p3", "40.00", "4.00"),
                ("a5", 1, "p1", "50.00", "5.00"),
                ("a6", 1, "p1", "60.00", "6.00"),
                ("a8", 1, "p1", "80.00", "8.00"),
                ("a9", 1, "p1", "90.00", "9.00"),
            )
        ],
    ),
    (
        "order_payments",
        [
            "a1|1|credit_card|1|27.50",
            # One cent over: not divergent.
            "a2|1|boleto|1|22.01",
            "a3|1|boleto|1|33.02",
            "a4|1|credit_card|1|40.00",
            "a4|2|voucher|1|4.00",
            "a5|1|credit_card|1|50.00",
            "a6|1|boleto|1|66.00",
            "a7|1|voucher|1|12.00",
            "a9|1|boleto|1|99.00",
        ],
    ),
    (
        "order_reviews",
        [
            f"{review}|{order}|{score}|||2017-04-01 00:00:00|2017-04-0{review[1]} 12:00:00"
            for review, order, score in (
                ("r1", "a1", 1),
                ("r2", "a1", 5),
                ("r3", "a2", 4),
                ("r4", "a3", 3),
                ("r5", "a4", 2),
                ("r6", "a5", 1),
                ("r7", "a7", 1),
                ("r9", "a9", 1),
            )
        ],
    ),
)


def run_gold(root: Path) -> dict[str, int]:
    """Run gold over the layers under root, never over the local data."""
    return gold.run(root / "silver", root / "gold", root / "quality", root / "profile")


def build(root: Path, samples: dict[str, list[str]]) -> Path:
    """Run every layer over the sample rows and return the gold folder."""
    raw_dir = root / "raw"
    raw_dir.mkdir()
    for table, rows in samples.items():
        with (raw_dir / ingest.SOURCES[table]).open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(row.split("|") for row in rows)
    ingest.run(raw_dir, root / "bronze")
    profile.run(root / "bronze", root / "profile", root / "perfil-bronze.md")
    silver.run(root / "bronze", root / "silver")
    quality.run(root / "bronze", root / "silver", root / "quality")
    run_gold(root)
    return root / "gold"


@pytest.fixture
def gold_dir(tmp_path: Path) -> Path:
    """Gold folder built from the sample rows."""
    return build(tmp_path, SAMPLES)


@pytest.fixture
def delivery_dir(tmp_path: Path) -> Path:
    """Gold folder built from the delivery and review rows."""
    return build(tmp_path, DELIVERY)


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


def test_rerun_writes_the_same_rows(gold_dir: Path) -> None:
    """Gold is rebuilt from silver, so a second run changes nothing."""
    first = {table: read(gold_dir, table) for table in gold.TABLES}

    counts = run_gold(gold_dir.parent)

    assert {table: read(gold_dir, table) for table in gold.TABLES} == first
    assert counts == {table: len(rows) for table, (_, rows) in first.items()}


def test_logs_step_rows_and_duration(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """There is one terminal log line per table and one total."""
    caplog.set_level(logging.INFO, logger="pipeline.gold")
    build(tmp_path, SAMPLES)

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
    # The whole base: it also holds the order outside the window.
    assert total(gold_dir, "gold_conciliacao", "receita_itens") == D("158.45")
    assert total(gold_dir, "gold_conciliacao", "receita_frete") == D("14.40")
    assert total(gold_dir, "gold_conciliacao", "valor_pago") == D("185.85")


def test_delivery_sums_only_delivered_orders(delivery_dir: Path) -> None:
    """Every order counts; days come from delivered orders with a date, the promised one on time."""
    assert read(delivery_dir, "gold_entrega_promessa")[1] == [
        ("2017-03", "RJ", "delivered", True, 2, 2, 0, 13, 20, 33),
        ("2017-03", "SP", "canceled", False, 1, 0, 0, 0, 0, 0),
        ("2017-03", "SP", "delivered", True, 4, 3, 2, 3, 44, 35),
        ("2017-03", "SP", "shipped", True, 1, 0, 0, 0, 0, 0),
    ]


def test_satisfaction_counts_the_valid_score_per_delay_band(delivery_dir: Path) -> None:
    """Reviewed orders of any status, each once with its latest score."""
    assert read(delivery_dir, "gold_satisfacao_atraso")[1] == [
        ("2017-03", "RJ", "4_a_7_dias", 1, 2, 0, 1, 0, 0, 0),
        ("2017-03", "RJ", "mais_de_7_dias", 1, 1, 1, 0, 0, 0, 0),
        ("2017-03", "SP", "adiantado", 1, 5, 0, 0, 0, 0, 1),
        ("2017-03", "SP", "ate_3_dias", 1, 3, 0, 0, 1, 0, 0),
        ("2017-03", "SP", "no_prazo", 1, 4, 0, 0, 0, 1, 0),
        ("2017-03", "SP", "sem_entrega", 1, 1, 1, 0, 0, 0, 0),
    ]


def test_category_score_counts_an_order_once_per_category(delivery_dir: Path) -> None:
    """Two items of one category are one order; two categories are one order in each."""
    assert read(delivery_dir, "gold_avaliacao_categoria")[1] == [
        ("2017-03", "RJ", "bebes", 1, 2, 1, 0),
        ("2017-03", "RJ", "perfumaria", 1, 1, 1, 0),
        ("2017-03", "SP", "bebes", 1, 5, 0, 1),
        ("2017-03", "SP", "nao_informado", 1, 3, 0, 0),
        ("2017-03", "SP", "perfumaria", 2, 9, 0, 2),
    ]


def test_terms_count_reviews_and_drop_rare_words(tmp_path: Path) -> None:
    """Low scores of the window, one count per review, without rare, stop or house words."""
    orders = [f"t{n:02d}" for n in range(50)]
    states = {order: "SP" if n < 30 else "RJ" for n, order in enumerate(orders)}
    message = "O produto não chegou. Produto RUIM da Lannister, ok"
    # (order, state, purchase date, score, title, message)
    reviews = [
        (
            order,
            states[order],
            "2017-05-01",
            1 + n % 2,
            "Péssimo",
            f"{message} quebrado" if n < 49 else message,
        )
        for n, order in enumerate(orders)
    ]
    reviews += [
        ("good", "SP", "2017-05-01", 5, "", "quebrado"),
        ("late", "SP", "2018-09-02", 1, "", "quebrado"),
    ]
    samples = rows_of(
        (
            "orders",
            [
                f"{order}|c{order}|delivered|{bought} 10:00:00|||"
                "2018-09-05 00:00:00|2018-09-20 00:00:00"
                for order, _, bought, *_ in reviews
            ],
        ),
        ("customers", [f"c{order}|u{order}|01000|city a|{uf}" for order, uf, *_ in reviews]),
        ("order_items", ["t00|1|p1|s1|2017-05-10 00:00:00|10.00|1.00"]),
        ("order_payments", ["t00|1|boleto|1|11.00"]),
        (
            "order_reviews",
            [
                f"r{order}|{order}|{score}|{title}|{text}|2018-09-06 00:00:00|2018-09-07 00:00:00"
                for order, _, _, score, title, text in reviews
            ],
        ),
    )

    rows = read(build(tmp_path, samples), "gold_termos_avaliacao")[1]

    assert rows == [
        ("2017-05", uf, term, count)
        for uf, count in (("RJ", 20), ("SP", 30))
        for term in ("chegou", "pessimo", "produto", "ruim")
    ]


def test_reconciliation_covers_the_whole_base(delivery_dir: Path) -> None:
    """Every month and order, with the orders without items or payment counted apart."""
    assert read(delivery_dir, "gold_conciliacao")[1] == [
        ("2017-03", "canceled", False, D("0.00"), D("0.00"), D("12.00"), D("12.00"), 0, 1, 0),
        ("2017-03", "delivered", True, D("225.00"), D("22.50"), D("242.53"), D("-4.97"), 2, 0, 0),
        ("2017-03", "shipped", True, D("80.00"), D("8.00"), D("0.00"), D("-88.00"), 0, 0, 1),
        ("2018-09", "delivered", True, D("90.00"), D("9.00"), D("99.00"), D("0.00"), 0, 0, 0),
    ]


def test_reconciliation_counts_match_the_quality_findings(delivery_dir: Path) -> None:
    """Gold and the quality checks find the same orders."""
    columns = ("pedidos_divergentes", "pedidos_sem_item", "pedidos_sem_pagamento")
    names = ("Valor pago difere de itens mais frete", "Pedido sem item", "Pedido sem pagamento")
    findings = {row[2]: row[3] for row in read(delivery_dir, "gold_qualidade_dados")[1]}

    assert [total(delivery_dir, "gold_conciliacao", column) for column in columns] == [2, 1, 1]
    assert [findings[name] for name in names] == [2, 1, 1]


@pytest.mark.parametrize(
    ("table", "source"),
    [("gold_qualidade_dados", "quality/silver"), ("gold_perfil", "profile/columns")],
)
def test_run_results_are_published_as_they_are(gold_dir: Path, table: str, source: str) -> None:
    """Gold copies the quality and profile results without changing a value."""
    columns, rows = read(gold_dir, table)
    names = ", ".join(name for name, _ in columns)
    path = str(gold_dir.parent / f"{source}.parquet")
    with duckdb.connect() as con:
        written = con.execute(f"SELECT {names} FROM read_parquet(?) ORDER BY ALL", [path])

        assert rows
        assert rows == written.fetchall()
