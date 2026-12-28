"""Silver layer: typed tables at their declared grain, rebuilt from bronze.

Each table is one query over the bronze views, so no query can read the silver layer.
Keys and plain attributes keep the source names. Columns that PRD annex D or the
business definitions name are in Portuguese. Source typos are fixed:

    product_name_lenght        -> product_name_length
    product_description_lenght -> product_description_length

Fact measures take the names of PRD annex D:

    price -> preco, freight_value -> frete, payment_value -> valor_pago,
    payment_installments -> parcelas, review_score -> nota

The business definitions of epic fj-E02 are applied here and nowhere else:

    1 official revenue   fato_item_pedido.preco, .frete; fato_pagamento.valor_pago
    2 order statuses     fato_pedido.venda_valida
    3 delay              fato_pedido.entregue, .no_prazo, .dias_atraso, .faixa_atraso
    4 analysis window    fato_pedido.na_janela
    5 review grain       fato_avaliacao.avaliacao_valida
    6 customer address   dim_cliente and fato_pedido: prefixo_cep, cidade, uf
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
    "fato_pedido": """
        WITH pedido AS (
            SELECT o.order_id, c.customer_unique_id, o.order_status,
                CAST(o.order_purchase_timestamp AS TIMESTAMP) AS order_purchase_timestamp,
                CAST(o.order_approved_at AS TIMESTAMP) AS order_approved_at,
                CAST(o.order_delivered_carrier_date AS TIMESTAMP) AS order_delivered_carrier_date,
                CAST(o.order_delivered_customer_date AS TIMESTAMP) AS order_delivered_customer_date,
                CAST(o.order_estimated_delivery_date AS TIMESTAMP) AS order_estimated_delivery_date,
                -- Definition 6: the order keeps its own address.
                c.customer_zip_code_prefix AS prefixo_cep, c.customer_city AS cidade,
                c.customer_state AS uf
            FROM orders o
            LEFT JOIN customers c USING (customer_id)
        ),
        calendario AS (
            SELECT *,
                CAST(order_purchase_timestamp AS DATE) AS data_compra,
                CAST(order_estimated_delivery_date AS DATE) AS prometido,
                CAST(order_delivered_customer_date AS DATE) AS recebido,
                -- Definition 3: the delivery universe, in calendar days.
                order_status = 'delivered' AND recebido IS NOT NULL AS entregue,
                CASE WHEN entregue THEN date_diff('day', prometido, recebido) END AS desvio
            FROM pedido
        )
        SELECT order_id, customer_unique_id, order_status, order_purchase_timestamp,
            order_approved_at, order_delivered_carrier_date, order_delivered_customer_date,
            order_estimated_delivery_date, data_compra, prefixo_cep, cidade, uf,
            -- Definition 2.
            order_status NOT IN ('canceled', 'unavailable') AS venda_valida,
            -- Definition 4.
            data_compra BETWEEN DATE '2017-01-01' AND DATE '2018-08-31' AS na_janela,
            entregue,
            desvio <= 0 AS no_prazo,
            -- greatest() skips nulls, so the CASE keeps an order without delivery null.
            CAST(CASE WHEN entregue THEN greatest(desvio, 0) END AS INTEGER) AS dias_atraso,
            CASE
                WHEN NOT entregue THEN 'sem_entrega'
                WHEN desvio < 0 THEN 'adiantado'
                WHEN desvio = 0 THEN 'no_prazo'
                WHEN desvio <= 3 THEN 'ate_3_dias'
                WHEN desvio <= 7 THEN '4_a_7_dias'
                ELSE 'mais_de_7_dias'
            END AS faixa_atraso,
            CAST(CASE WHEN entregue THEN date_diff('day', data_compra, prometido) END AS INTEGER)
                AS dias_prazo_prometido,
            CAST(CASE WHEN entregue THEN date_diff('day', data_compra, recebido) END AS INTEGER)
                AS dias_prazo_real
        FROM calendario
        ORDER BY order_id
    """,
    "fato_item_pedido": """
        SELECT order_id, CAST(order_item_id AS INTEGER) AS order_item_id, product_id, seller_id,
            CAST(shipping_limit_date AS TIMESTAMP) AS shipping_limit_date,
            -- Definition 1: item price is revenue; freight stays apart.
            CAST(price AS DECIMAL(18, 2)) AS preco,
            CAST(freight_value AS DECIMAL(18, 2)) AS frete
        FROM order_items
        ORDER BY order_id, order_item_id
    """,
    "fato_pagamento": """
        SELECT order_id, CAST(payment_sequential AS INTEGER) AS payment_sequential, payment_type,
            CAST(payment_installments AS INTEGER) AS parcelas,
            -- Definition 1: paid value is never prorated.
            CAST(payment_value AS DECIMAL(18, 2)) AS valor_pago
        FROM order_payments
        ORDER BY order_id, payment_sequential
    """,
    "fato_avaliacao": """
        SELECT review_id, order_id, CAST(review_score AS INTEGER) AS nota,
            review_comment_title, review_comment_message,
            CAST(review_creation_date AS TIMESTAMP) AS review_creation_date,
            CAST(review_answer_timestamp AS TIMESTAMP) AS review_answer_timestamp,
            -- Definition 5: the latest answer of the order.
            row_number() OVER (
                PARTITION BY order_id
                ORDER BY CAST(review_answer_timestamp AS TIMESTAMP) DESC,
                    CAST(review_creation_date AS TIMESTAMP) DESC,
                    review_id DESC
            ) = 1 AS avaliacao_valida
        FROM order_reviews
        ORDER BY review_id, order_id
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
