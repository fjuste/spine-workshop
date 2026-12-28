"""Bronze layer: each raw CSV becomes one all-text Parquet file, without cleaning."""

import logging
import time
from datetime import UTC, datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
BRONZE_DIR = ROOT / "data" / "bronze"

# Bronze table name -> raw file name.
SOURCES: dict[str, str] = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

# Fixed dialect: nothing is typed, skipped, padded or read as a comment.
CSV_OPTIONS = (
    "header=true, delim=',', quote='\"', escape='\"', all_varchar=true, "
    "skip=0, comment='', strict_mode=true, null_padding=false"
)

logger = logging.getLogger(__name__)


def _sql_text(value: str) -> str:
    """Quote a value as a SQL string literal."""
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def _write_parquet(
    con: duckdb.DuckDBPyConnection, source: Path, target: Path, ingested_at: str
) -> int:
    """Copy one CSV into a Parquet file and return the number of records written."""
    query = (
        f"SELECT *, {_sql_text(ingested_at)} AS _ingested_at, "
        f"{_sql_text(source.name)} AS _source_file "
        f"FROM read_csv({_sql_text(str(source))}, {CSV_OPTIONS})"
    )
    result = con.execute(f"COPY ({query}) TO {_sql_text(str(target))} (FORMAT parquet)").fetchone()
    return int(result[0])


def run(raw_dir: Path = RAW_DIR, bronze_dir: Path = BRONZE_DIR) -> dict[str, int]:
    """Rebuild the bronze layer from the raw CSV files.

    Args:
        raw_dir: Folder holding the files listed in SOURCES.
        bronze_dir: Folder that receives one `<table>.parquet` per source.

    Returns:
        Records written per bronze table.

    Raises:
        FileNotFoundError: A source file is missing; nothing is written.
        duckdb.InvalidInputException: A CSV cannot be parsed without losing rows.
    """
    missing = [name for name in SOURCES.values() if not (raw_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing raw files in {raw_dir}: {', '.join(missing)}")

    bronze_dir.mkdir(parents=True, exist_ok=True)
    ingested_at = datetime.now(UTC).isoformat(timespec="seconds")
    counts: dict[str, int] = {}
    started = time.perf_counter()
    with duckdb.connect() as con:
        for table, name in SOURCES.items():
            table_started = time.perf_counter()
            target = bronze_dir / f"{table}.parquet"
            counts[table] = _write_parquet(con, raw_dir / name, target, ingested_at)
            logger.info(
                "step=bronze table=%s rows=%d duration=%.2fs",
                table,
                counts[table],
                time.perf_counter() - table_started,
            )
    logger.info(
        "step=bronze tables=%d rows=%d duration=%.2fs",
        len(counts),
        sum(counts.values()),
        time.perf_counter() - started,
    )
    return counts
