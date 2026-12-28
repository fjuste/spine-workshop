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
