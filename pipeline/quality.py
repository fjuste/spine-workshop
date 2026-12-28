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
