"""Gold layer: the sums and counts of PRD annex D, rebuilt from silver.

No business definition is created here: each query only filters, joins, sums and counts the
columns that silver marked. The tables cover the analysis window, except gold_conciliacao,
which covers the whole base, and gold_qualidade_dados and gold_perfil, which copy the quality
and profile results of the run. Every order status is kept; where a table has sales measures
by status, `venda_valida` is beside it.

`pedidos` counts distinct orders at the grain of its table. It does not add up over the
category or the seller state in gold_receita_categoria_mes, nor over the payment type in
gold_pagamentos. `pedidos_unicos` counts each order in only one seller state row, so it also
adds up over the seller state, though still not over the category. The counts of
gold_avaliacao_categoria do not add up over the category, nor those of gold_termos_avaliacao
over the term.
"""

import logging
import time
from pathlib import Path

import duckdb

from pipeline import profile, quality, silver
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

# CTE with the valid review of each order (definition 5, marked by silver).
NOTA = """
        nota AS (
            SELECT order_id, nota, review_comment_title, review_comment_message
            FROM fato_avaliacao WHERE avaliacao_valida
        )"""

# A term in fewer reviews of the window than this never reaches gold.
MIN_REVIEWS_PER_TERM = 50

# Names the source puts in the place of company names in the comments.
HOUSE_NAMES = ("baratheon", "lannister", "stark", "targaryen")

# Portuguese function words, without accents. Shorter words are dropped by length.
STOP_WORDS = tuple(
    """
    agora ainda alem antes aos apenas apos aquela aquelas aquele aqueles aquilo assim ate cada caso
    com como das dela delas dele deles depois desde dessa desse dos ela elas ele eles entao entre
    era eram eramos essa essas esse esses esta estamos estao estas estava estavam estavamos este
    esteja estejam estejamos estes esteve estive estivemos estiver estivera estiveram estiveramos
    estiverem estivermos estivesse estivessem estivessemos estou foi fomos for fora foram foramos
    forem formos fosse fossem fossemos fui haja hajam hajamos hao havemos havia hei houve houvemos
    houver houvera houveram houveramos houverao houverei houverem houveremos houveria houveriam
    houveriamos houvermos houvesse houvessem houvessemos isso isto lhe lhes mais mas mesma mesmo meu
    meus mim minha minhas muita muito nao nas nem nenhum nenhuma nessa nesse nos nossa nossas nosso
    nossos num numa onde outra outras outro outros para pela pelas pelo pelos pode pois por porem
    porque posso pra pro qual qualquer quando quanto quase que quem sao seja sejam sejamos sem
    sempre sendo ser sera serao serei seremos seria seriam seriamos seu seus sido sim sob sobre
    somente somos sou sua suas tambem tem temos tenha tenham tenhamos tenho ter tera terao terei
    teremos teria teriam teriamos teu teus teve tinha tinham tinhamos tive tivemos tiver tivera
    tiveram tiveramos tiverem tivermos tivesse tivessem tivessemos toda todas todo todos tua tuas
    tudo uma umas uns vai varias varios vcs voce voces vos vou
    """.split()
)

SKIPPED_TERMS = ", ".join(sql_text(word) for word in STOP_WORDS + HOUSE_NAMES)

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
    "gold_entrega_promessa": f"""
        WITH {PEDIDO}
        SELECT ano_mes, uf, status, venda_valida, count(*) AS pedidos,
            count(*) FILTER (entregue) AS pedidos_entregues,
            count(*) FILTER (no_prazo) AS entregues_no_prazo,
            CAST(coalesce(sum(dias_atraso), 0) AS BIGINT) AS soma_dias_atraso,
            CAST(coalesce(sum(dias_prazo_prometido), 0) AS BIGINT) AS soma_prazo_prometido,
            CAST(coalesce(sum(dias_prazo_real), 0) AS BIGINT) AS soma_prazo_real
        FROM pedido GROUP BY ALL ORDER BY ALL
    """,
    "gold_satisfacao_atraso": f"""
        WITH {PEDIDO}, {NOTA}
        SELECT ano_mes, uf, faixa_atraso, count(*) AS pedidos_avaliados,
            CAST(sum(nota) AS BIGINT) AS soma_nota,
            count(*) FILTER (nota = 1) AS qtd_nota_1, count(*) FILTER (nota = 2) AS qtd_nota_2,
            count(*) FILTER (nota = 3) AS qtd_nota_3, count(*) FILTER (nota = 4) AS qtd_nota_4,
            count(*) FILTER (nota = 5) AS qtd_nota_5
        FROM pedido JOIN nota USING (order_id) GROUP BY ALL ORDER BY ALL
    """,
    "gold_avaliacao_categoria": f"""
        WITH {PEDIDO}, {NOTA},
        categoria_pedido AS (
            SELECT DISTINCT i.order_id, d.categoria
            FROM fato_item_pedido i JOIN dim_produto d USING (product_id)
        )
        SELECT ano_mes, uf, categoria, count(*) AS pedidos_avaliados,
            CAST(sum(nota) AS BIGINT) AS soma_nota,
            count(*) FILTER (nota <= 2) AS notas_1_2, count(*) FILTER (nota >= 4) AS notas_4_5
        FROM pedido JOIN nota USING (order_id) JOIN categoria_pedido USING (order_id)
        GROUP BY ALL ORDER BY ALL
    """,
    "gold_termos_avaliacao": f"""
        WITH {PEDIDO}, {NOTA},
        -- One row per order and word of its comment, title and message together.
        palavra AS (
            SELECT order_id, unnest(list_distinct(regexp_extract_all(strip_accents(lower(
                concat_ws(' ', review_comment_title, review_comment_message))), '[a-z]+'))) AS termo
            FROM nota WHERE nota <= 2
        ),
        termo_pedido AS (
            SELECT ano_mes, uf, termo FROM palavra JOIN pedido USING (order_id)
            WHERE length(termo) >= 3 AND termo NOT IN ({SKIPPED_TERMS})
            QUALIFY count(*) OVER (PARTITION BY termo) >= {MIN_REVIEWS_PER_TERM}
        )
        SELECT ano_mes, uf, termo, count(*) AS ocorrencias
        FROM termo_pedido GROUP BY ALL ORDER BY ALL
    """,
    "gold_conciliacao": f"""
        WITH {ITENS},
        pago_pedido AS (
            SELECT order_id, sum(valor_pago) AS valor_pago FROM fato_pagamento GROUP BY order_id
        ),
        -- The whole base, not only the analysis window (definition 4).
        base AS (
            SELECT d.ano_mes, p.order_status AS status, p.venda_valida, i.receita_itens,
                i.receita_frete, g.valor_pago, i.receita_itens + i.receita_frete AS devido
            FROM fato_pedido p
            JOIN dim_data d ON d.data = p.data_compra
            LEFT JOIN itens_pedido i USING (order_id)
            LEFT JOIN pago_pedido g USING (order_id)
        )
        SELECT ano_mes, status, venda_valida,
            CAST(coalesce(sum(receita_itens), 0) AS DECIMAL(18, 2)) AS receita_itens,
            CAST(coalesce(sum(receita_frete), 0) AS DECIMAL(18, 2)) AS receita_frete,
            CAST(coalesce(sum(valor_pago), 0) AS DECIMAL(18, 2)) AS valor_pago,
            CAST(coalesce(sum(valor_pago), 0) - coalesce(sum(devido), 0) AS DECIMAL(18, 2))
                AS diferenca,
            -- Same tolerance as the quality finding: more than one cent.
            count(*) FILTER (abs(valor_pago - devido) > 0.01) AS pedidos_divergentes,
            count(*) FILTER (devido IS NULL) AS pedidos_sem_item,
            count(*) FILTER (valor_pago IS NULL) AS pedidos_sem_pagamento
        FROM base GROUP BY ALL ORDER BY ALL
    """,
    "gold_qualidade_dados": """
        SELECT camada, tabela, verificacao, registros_afetados, resultado, executado_em
        FROM quality_results ORDER BY ALL
    """,
    "gold_perfil": """
        SELECT camada, tabela, coluna, linhas, nulos, pct_nulos, distintos,
            duplicadas_na_chave, executado_em
        FROM profile_columns ORDER BY ALL
    """,
}

logger = logging.getLogger(__name__)


def run(
    silver_dir: Path = silver.SILVER_DIR,
    gold_dir: Path = GOLD_DIR,
    quality_dir: Path = quality.QUALITY_DIR,
    profile_dir: Path = profile.PROFILE_DIR,
) -> dict[str, int]:
    """Rebuild the gold layer from silver and the quality and profile results of the run.

    Args:
        silver_dir: Folder with one `<table>.parquet` per entry of silver.TABLES.
        gold_dir: Folder that receives one `<table>.parquet` per entry of TABLES.
        quality_dir: Folder with the `silver.parquet` that quality.run wrote.
        profile_dir: Folder with the `columns.parquet` that profile.run wrote.

    Returns:
        Rows written per gold table.

    Raises:
        duckdb.IOException: An input file is missing.
    """
    started = time.perf_counter()
    gold_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect() as con:
        for source in silver.TABLES:
            path = sql_text(str(silver_dir / f"{source}.parquet"))
            con.execute(f"CREATE VIEW {source} AS SELECT * FROM read_parquet({path})")
        for view, file in (
            ("quality_results", quality_dir / "silver.parquet"),
            ("profile_columns", profile_dir / "columns.parquet"),
        ):
            path = sql_text(str(file))
            con.execute(f"CREATE VIEW {view} AS SELECT * FROM read_parquet({path})")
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
