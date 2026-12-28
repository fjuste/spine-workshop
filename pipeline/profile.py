"""Bronze profile: counts and category values per table, never row values."""

import logging
import time
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from pipeline.ingest import BRONZE_DIR, ROOT, SOURCES, sql_text

PROFILE_DIR = ROOT / "data" / "profile"
REPORT_PATH = ROOT / "docs" / "perfil-bronze.md"
METADATA_COLUMNS = ("_ingested_at", "_source_file")

# The first key of each table is the one PRD annex B declares.
CANDIDATE_KEYS: dict[str, tuple[tuple[str, ...], ...]] = {
    "orders": (("order_id",), ("customer_id",)),
    "order_items": (("order_id", "order_item_id"), ("order_id",)),
    "order_payments": (("order_id", "payment_sequential"), ("order_id",)),
    "order_reviews": (("review_id",), ("review_id", "order_id"), ("order_id",)),
    "customers": (("customer_id",), ("customer_unique_id",)),
    "sellers": (("seller_id",),),
    "products": (("product_id",),),
    "category_translation": (("product_category_name",), ("product_category_name_english",)),
    "geolocation": (
        ("geolocation_zip_code_prefix",),
        (
            "geolocation_zip_code_prefix",
            "geolocation_lat",
            "geolocation_lng",
            "geolocation_city",
            "geolocation_state",
        ),
    ),
}

# Only these columns have their values written. Cities and free text stay out:
# they can hold personal data typed into the wrong field.
CATEGORICAL_COLUMNS: dict[str, tuple[str, ...]] = {
    "orders": ("order_status",),
    "order_payments": ("payment_type", "payment_installments"),
    "order_reviews": ("review_score",),
    "customers": ("customer_state",),
    "sellers": ("seller_state",),
    "products": ("product_category_name",),
    "category_translation": ("product_category_name", "product_category_name_english"),
    "geolocation": ("geolocation_state",),
}
MAX_CATEGORIES = 100

INTEGER_PATTERN = "-?(0|[1-9][0-9]*)"
NUMBER_PATTERN = "-?(0|[1-9][0-9]*)([.][0-9]+)?([eE][-+]?[0-9]+)?"
TIMESTAMP_PATTERN = "[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}"

SCHEMA = (
    "CREATE TABLE column_profile (camada VARCHAR, tabela VARCHAR, coluna VARCHAR, "
    "posicao INTEGER, tipo VARCHAR, linhas BIGINT, nulos BIGINT, pct_nulos DOUBLE, "
    "distintos BIGINT, duplicadas_na_chave BIGINT, executado_em VARCHAR)",
    "CREATE TABLE key_counts (camada VARCHAR, tabela VARCHAR, chave VARCHAR, ordem INTEGER, "
    "linhas BIGINT, distintos BIGINT, chaves_duplicadas BIGINT, linhas_excedentes BIGINT, "
    "linhas_com_nulo BIGINT, unica BOOLEAN, executado_em VARCHAR)",
    "CREATE TABLE category_profile (camada VARCHAR, tabela VARCHAR, coluna VARCHAR, "
    "valor VARCHAR, linhas BIGINT, executado_em VARCHAR)",
    "CREATE VIEW key_profile AS SELECT *, coalesce(unica AND ordem = "
    "min(CASE WHEN unica THEN ordem END) OVER (PARTITION BY tabela), false) AS grao "
    "FROM key_counts",
)

# Parquet file name -> query that fills it.
EXPORTS: dict[str, str] = {
    "columns": "SELECT * FROM column_profile ORDER BY tabela, posicao",
    "keys": "SELECT * FROM key_profile ORDER BY tabela, ordem",
    "categories": "SELECT * FROM category_profile ORDER BY tabela, coluna, linhas DESC, valor",
}

logger = logging.getLogger(__name__)


def _ident(name: str) -> str:
    """Quote a table or column name."""
    return f'"{name}"'


def _profile_keys(con: duckdb.DuckDBPyConnection, table: str, stamp: str) -> None:
    """Count duplicates and nulls on each candidate key of a table."""
    for order, key in enumerate(CANDIDATE_KEYS[table], start=1):
        group = ", ".join(map(_ident, key))
        has_null = " OR ".join(f"{_ident(column)} IS NULL" for column in key)
        con.execute(
            "INSERT INTO key_counts "
            f"SELECT 'bronze', {sql_text(table)}, {sql_text(', '.join(key))}, {order}, "
            "coalesce(sum(n), 0), count(*), count(*) FILTER (WHERE n > 1), "
            "coalesce(sum(n) - count(*), 0), coalesce(sum(n) FILTER (WHERE has_null), 0), "
            f"count(*) FILTER (WHERE n > 1 OR has_null) = 0, {sql_text(stamp)} "
            f"FROM (SELECT count(*) AS n, bool_or({has_null}) AS has_null "
            f"FROM {_ident(table)} GROUP BY {group})"
        )


def _profile_column(
    con: duckdb.DuckDBPyConnection, table: str, column: str, position: int, stamp: str
) -> None:
    """Infer the type of one column and count its rows, nulls and distinct values."""
    con.execute(f"""
        INSERT INTO column_profile
        WITH stats AS (
            SELECT
                count(*) AS n_total,
                count(c) AS n_filled,
                count(DISTINCT c) AS n_distinct,
                count(*) FILTER (
                    WHERE regexp_full_match(c, {sql_text(INTEGER_PATTERN)})
                    AND TRY_CAST(c AS BIGINT) IS NOT NULL
                ) AS n_integer,
                count(*) FILTER (
                    WHERE regexp_full_match(c, {sql_text(NUMBER_PATTERN)})
                ) AS n_number,
                count(*) FILTER (
                    WHERE regexp_full_match(c, {sql_text(TIMESTAMP_PATTERN)})
                    AND TRY_CAST(c AS TIMESTAMP) IS NOT NULL
                ) AS n_timestamp
            FROM (SELECT {_ident(column)} AS c FROM {_ident(table)})
        )
        SELECT
            'bronze', {sql_text(table)}, {sql_text(column)}, {position},
            CASE
                WHEN n_filled = 0 THEN 'VARCHAR'
                WHEN n_integer = n_filled THEN 'BIGINT'
                WHEN n_number = n_filled THEN 'DOUBLE'
                WHEN n_timestamp = n_filled THEN 'TIMESTAMP'
                ELSE 'VARCHAR'
            END,
            n_total,
            n_total - n_filled,
            round(100.0 * (n_total - n_filled) / nullif(n_total, 0), 2),
            n_distinct,
            (SELECT linhas_excedentes FROM key_counts
             WHERE tabela = {sql_text(table)} AND ordem = 1),
            {sql_text(stamp)}
        FROM stats
    """)


def _profile_categories(con: duckdb.DuckDBPyConnection, table: str, stamp: str) -> None:
    """Count the values of the categorical columns that stay under the limit."""
    for column in CATEGORICAL_COLUMNS.get(table, ()):
        name, view = _ident(column), _ident(table)
        con.execute(
            "INSERT INTO category_profile "
            f"SELECT 'bronze', {sql_text(table)}, {sql_text(column)}, {name}, count(*), "
            f"{sql_text(stamp)} FROM {view} WHERE {name} IS NOT NULL "
            f"AND (SELECT count(DISTINCT {name}) FROM {view}) <= {MAX_CATEGORIES} "
            f"GROUP BY {name}"
        )


def _profile_table(con: duckdb.DuckDBPyConnection, table: str, stamp: str) -> int:
    """Profile one bronze view and return how many source columns it has."""
    cursor = con.execute(f"SELECT * FROM {_ident(table)} LIMIT 0")
    columns = [item[0] for item in cursor.description if item[0] not in METADATA_COLUMNS]
    _profile_keys(con, table, stamp)
    for position, column in enumerate(columns, start=1):
        _profile_column(con, table, column, position, stamp)
    _profile_categories(con, table, stamp)
    return len(columns)


def _markdown_table(headers: list[str], rows: list[tuple[str | int, ...]]) -> list[str]:
    """Return the lines of a Markdown table, followed by a blank line."""
    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    return [*lines, ""]


def _grain(con: duckdb.DuckDBPyConnection, table: str) -> str:
    """Describe the effective grain of a table."""
    query = "SELECT chave FROM key_profile WHERE tabela = ? AND grao"
    row = con.execute(query, [table]).fetchone()
    if row is None:
        return "no unique candidate key (one row per source record)"
    return f"one row per `{row[0]}`"


def _summary_section(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return the one-line-per-table overview."""
    rows: list[tuple[str | int, ...]] = []
    for table in SOURCES:
        key, total, excess = con.execute(
            "SELECT chave, linhas, linhas_excedentes FROM key_profile "
            "WHERE tabela = ? AND ordem = 1",
            [table],
        ).fetchone()
        columns = con.execute(
            "SELECT count(*) FROM column_profile WHERE tabela = ?", [table]
        ).fetchone()[0]
        rows.append((table, total, columns, _grain(con, table), f"`{key}`", excess))
    headers = ["Table", "Rows", "Columns", "Effective grain", "Declared key", "Excess rows"]
    return ["## Summary", "", *_markdown_table(headers, rows)]


def _table_section(con: duckdb.DuckDBPyConnection, table: str) -> list[str]:
    """Return the columns, candidate keys and category values of one table."""
    columns = con.execute(
        "SELECT coluna, tipo, nulos, pct_nulos, distintos FROM column_profile "
        "WHERE tabela = ? ORDER BY posicao",
        [table],
    ).fetchall()
    keys = con.execute(
        "SELECT chave, distintos, chaves_duplicadas, linhas_excedentes, linhas_com_nulo, unica "
        "FROM key_profile WHERE tabela = ? ORDER BY ordem",
        [table],
    ).fetchall()

    lines = [f"## {table}", "", f"Effective grain: {_grain(con, table)}.", "", "### Columns", ""]
    lines += _markdown_table(
        ["Column", "Type", "Nulls", "Null %", "Distinct"],
        [(name, kind, nulls, f"{pct:.2f}", uniques) for name, kind, nulls, pct, uniques in columns],
    )
    lines += ["### Candidate keys", ""]
    lines += _markdown_table(
        ["Key", "Distinct", "Duplicated keys", "Excess rows", "Rows with null", "Unique"],
        [(f"`{key}`", *counts, "yes" if unique else "no") for key, *counts, unique in keys],
    )

    distinct = {name: uniques for name, _, _, _, uniques in columns}
    for column in CATEGORICAL_COLUMNS.get(table, ()):
        lines += [f"### Values of `{column}`", ""]
        if distinct[column] > MAX_CATEGORIES:
            note = f"Not listed: {distinct[column]} distinct values (limit {MAX_CATEGORIES})."
            lines += [note, ""]
            continue
        values = con.execute(
            "SELECT valor, linhas FROM category_profile "
            "WHERE tabela = ? AND coluna = ? ORDER BY linhas DESC, valor",
            [table, column],
        ).fetchall()
        lines += _markdown_table(["Value", "Rows"], values)
    return lines


def render_report(con: duckdb.DuckDBPyConnection) -> str:
    """Render the profile report from the tables built by run().

    Args:
        con: Connection holding the profile tables.

    Returns:
        The report as Markdown, without timestamps.
    """
    lines = [
        "# Bronze profile",
        "",
        "Generated by `pipeline/profile.py` from `data/bronze`; do not edit by hand.",
        "Counts and category values only. The ingestion metadata columns are not profiled.",
        "",
        *_summary_section(con),
    ]
    for table in SOURCES:
        lines += _table_section(con, table)
    return "\n".join(lines)


def run(
    bronze_dir: Path = BRONZE_DIR,
    profile_dir: Path = PROFILE_DIR,
    report_path: Path = REPORT_PATH,
) -> dict[str, int]:
    """Profile every bronze table into Parquet files and a Markdown report.

    Args:
        bronze_dir: Folder with one `<table>.parquet` per source.
        profile_dir: Folder that receives the profile Parquet files.
        report_path: Markdown report to write.

    Returns:
        Source rows per bronze table.
    """
    started = time.perf_counter()
    stamp = datetime.now(UTC).isoformat(timespec="seconds")
    source_rows: dict[str, int] = {}
    profile_dir.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as con:
        for statement in SCHEMA:
            con.execute(statement)
        for table in SOURCES:
            table_started = time.perf_counter()
            path = sql_text(str(bronze_dir / f"{table}.parquet"))
            con.execute(f"CREATE VIEW {_ident(table)} AS SELECT * FROM read_parquet({path})")
            columns = _profile_table(con, table, stamp)
            count = con.execute(f"SELECT count(*) FROM {_ident(table)}").fetchone()[0]
            source_rows[table] = count
            logger.info(
                "step=profile table=%s source_rows=%d columns=%d duration=%.2fs",
                table,
                count,
                columns,
                time.perf_counter() - table_started,
            )
        written = 0
        for name, query in EXPORTS.items():
            target = sql_text(str(profile_dir / f"{name}.parquet"))
            written += con.execute(f"COPY ({query}) TO {target} (FORMAT parquet)").fetchone()[0]
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(render_report(con), encoding="utf-8")
    logger.info(
        "step=profile tables=%d rows_written=%d report=%s duration=%.2fs",
        len(source_rows),
        written,
        report_path.name,
        time.perf_counter() - started,
    )
    return source_rows
