"""Gold layer: the sums and counts of PRD annex D, rebuilt from silver.

No business definition is created here: each query only filters, joins, sums and counts the
columns that silver marked. All tables cover the analysis window. Every order status is kept,
with `venda_valida` beside it.

`pedidos` counts distinct orders at the grain of its table. It does not add up over the
category or the seller state in gold_receita_categoria_mes, nor over the payment type in
gold_pagamentos. `pedidos_unicos` counts each order in only one seller state row, so it also
adds up over the seller state, though still not over the category.
"""

import logging
import time
from pathlib import Path

import duckdb

from pipeline import silver
from pipeline.ingest import ROOT, sql_text

GOLD_DIR = ROOT / "data" / "gold"

# CTE with one row per order of the analysis window, whatever its status.
PEDIDO = """
        pedido AS (
            SELECT p.*, p.order_status AS status, d.ano_mes
            FROM fato_pedido p
            JOIN dim_data d ON d.data = p.data_compra
            WHERE p.na_janela
        )"""

# CTE with the items added up to the order, so a join never repeats an order.
ITENS = """
        itens_pedido AS (
            SELECT order_id, count(*) AS itens, sum(preco) AS receita_itens,
                sum(frete) AS receita_frete
            FROM fato_item_pedido
            GROUP BY order_id
        )"""

# Gold table name -> query over the silver views.
TABLES: dict[str, str] = {
    "gold_vendas": f"""
        WITH {PEDIDO}, {ITENS}
        SELECT ano_mes, uf, status, venda_valida,
            count(*) AS pedidos,
            CAST(coalesce(sum(itens), 0) AS BIGINT) AS itens,
            CAST(coalesce(sum(receita_itens), 0) AS DECIMAL(18, 2)) AS receita_itens,
            CAST(coalesce(sum(receita_frete), 0) AS DECIMAL(18, 2)) AS receita_frete
        FROM pedido
        LEFT JOIN itens_pedido USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_receita_categoria_mes": f"""
        WITH {PEDIDO},
        venda AS (
            SELECT i.order_id, d.categoria, v.uf AS uf_vendedor, count(*) AS itens,
                sum(i.preco) AS receita_itens, sum(i.frete) AS receita_frete,
                -- One seller state per order and category, the first in alphabetical order.
                v.uf = min(v.uf) OVER (PARTITION BY i.order_id, d.categoria) AS linha_unica
            FROM fato_item_pedido i
            JOIN dim_produto d USING (product_id)
            JOIN dim_vendedor v USING (seller_id)
            GROUP BY i.order_id, d.categoria, v.uf
        )
        SELECT ano_mes, categoria, uf, uf_vendedor, status, venda_valida,
            count(*) AS pedidos,
            count(*) FILTER (linha_unica) AS pedidos_unicos,
            CAST(sum(itens) AS BIGINT) AS itens,
            CAST(sum(receita_itens) AS DECIMAL(18, 2)) AS receita_itens,
            CAST(sum(receita_frete) AS DECIMAL(18, 2)) AS receita_frete
        FROM venda
        JOIN pedido USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_vendas_cidade": f"""
        WITH {PEDIDO}, {ITENS}
        SELECT ano_mes, uf, cidade, status, venda_valida,
            count(*) AS pedidos,
            CAST(coalesce(sum(receita_itens), 0) AS DECIMAL(18, 2)) AS receita_itens
        FROM pedido
        LEFT JOIN itens_pedido USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_pagamentos": f"""
        WITH {PEDIDO}
        SELECT p.ano_mes, p.uf, p.status, p.venda_valida, f.payment_type AS tipo_pagamento,
            count(*) AS transacoes,
            count(DISTINCT f.order_id) AS pedidos,
            CAST(sum(f.valor_pago) AS DECIMAL(18, 2)) AS valor_pago,
            CAST(sum(f.parcelas) AS BIGINT) AS soma_parcelas
        FROM fato_pagamento f
        JOIN pedido p USING (order_id)
        GROUP BY ALL
        ORDER BY ALL
    """,
    "gold_mapa": f"""
        WITH {PEDIDO},
        venda AS (SELECT order_id, customer_unique_id FROM pedido WHERE venda_valida),
        ponto AS (
            SELECT 'cliente' AS tipo, prefixo_cep, uf
            FROM dim_cliente
            WHERE customer_unique_id IN (SELECT customer_unique_id FROM venda)
            UNION ALL
            SELECT 'vendedor', prefixo_cep, uf
            FROM dim_vendedor
            WHERE seller_id IN (SELECT seller_id FROM fato_item_pedido JOIN venda USING (order_id))
        )
        SELECT tipo, prefixo_cep, p.uf, l.latitude, l.longitude, count(*) AS quantidade
        FROM ponto p
        JOIN dim_localizacao l USING (prefixo_cep)
        GROUP BY ALL
        ORDER BY ALL
    """,
}

logger = logging.getLogger(__name__)


def run(silver_dir: Path = silver.SILVER_DIR, gold_dir: Path = GOLD_DIR) -> dict[str, int]:
    """Rebuild the gold layer from the silver Parquet files.

    Args:
        silver_dir: Folder with one `<table>.parquet` per entry of silver.TABLES.
        gold_dir: Folder that receives one `<table>.parquet` per entry of TABLES.

    Returns:
        Rows written per gold table.

    Raises:
        duckdb.IOException: A silver file is missing.
    """
    started = time.perf_counter()
    gold_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect() as con:
        for source in silver.TABLES:
            path = sql_text(str(silver_dir / f"{source}.parquet"))
            con.execute(f"CREATE VIEW {source} AS SELECT * FROM read_parquet({path})")
        for table, query in TABLES.items():
            table_started = time.perf_counter()
            target = sql_text(str(gold_dir / f"{table}.parquet"))
            result = con.execute(f"COPY ({query}) TO {target} (FORMAT parquet)").fetchone()
            counts[table] = int(result[0])
            logger.info(
                "step=gold table=%s rows=%d duration=%.2fs",
                table,
                counts[table],
                time.perf_counter() - table_started,
            )
    logger.info(
        "step=gold tables=%d rows=%d duration=%.2fs",
        len(counts),
        sum(counts.values()),
        time.perf_counter() - started,
    )
    return counts
