"""Acceptance tests for the bronze layer, on synthetic CSV files."""

import csv
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pytest

import run
from pipeline import gold, ingest, painel, profile, quality, silver

# table -> (header line, data lines), exactly as written to the CSV.
SAMPLES: dict[str, tuple[str, list[str]]] = {
    "orders": (
        "order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,"
        "order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date",
        [
            "o1,c1,delivered,2017-10-02 10:56:33,2017-10-02 11:07:15,,,2017-10-18 00:00:00",
            "o2,c2,canceled,2018-01-01 00:00:00,,,,2018-01-20 00:00:00",
        ],
    ),
    "order_items": (
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value",
        ["o1,1,p1,s1,2017-09-19 09:45:35,58.90,0.00"],
    ),
    "order_payments": (
        "order_id,payment_sequential,payment_type,payment_installments,payment_value",
        ["o1,1,credit_card,8,99.33", "o1,2,voucher,1,0.10"],
    ),
    "order_reviews": (
        "review_id,order_id,review_score,review_comment_title,review_comment_message,"
        "review_creation_date,review_answer_timestamp",
        [
            'r1,o1,1,,"atrasou, muito\r\n""péssimo""\r\n# nunca mais",'
            "2018-01-18 00:00:00,2018-01-18 21:46:59",
            "r2,o2,5,,,2018-02-01 00:00:00,2018-02-02 10:00:00",
        ],
    ),
    "customers": (
        "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state",
        ['"c1","u1","01037", sao paulo ,SP', '"c2","u1","14409",NULL,""'],
    ),
    "sellers": (
        "seller_id,seller_zip_code_prefix,seller_city,seller_state",
        ['"s1","13023",campinas,SP'],
    ),
    "products": (
        "product_id,product_category_name,product_name_lenght,product_description_lenght,"
        "product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm",
        ["p1,perfumaria,40,287,1,225,16,10,14", "p2,,,,,,,,"],
    ),
    "category_translation": (
        "product_category_name,product_category_name_english",
        ["perfumaria,perfumery"],
    ),
    "geolocation": (
        "geolocation_zip_code_prefix,geolocation_lat,geolocation_lng,"
        "geolocation_city,geolocation_state",
        ['"01037",-23.54562128115268,-46.63929204800168,são paulo,SP'],
    ),
}
BOM_TABLE = "category_translation"


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    """Write the 9 synthetic CSV files, with CRLF and the translation file's BOM."""
    folder = tmp_path / "raw"
    folder.mkdir()
    for table, (header, lines) in SAMPLES.items():
        encoding = "utf-8-sig" if table == BOM_TABLE else "utf-8"
        text = "\r\n".join([header, *lines]) + "\r\n"
        (folder / ingest.SOURCES[table]).write_bytes(text.encode(encoding))
    return folder


def read_table(bronze_dir: Path, table: str) -> tuple[list[str], list[str], list[tuple]]:
    """Return column names, column types and rows of one bronze table."""
    with duckdb.connect() as con:
        relation = con.read_parquet(str(bronze_dir / f"{table}.parquet"))
        return relation.columns, [str(kind) for kind in relation.types], relation.fetchall()


def count_records(path: Path) -> int:
    """Count CSV records with a parser that is independent of DuckDB."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return sum(1 for _ in csv.reader(handle)) - 1


def test_writes_one_parquet_per_source_with_all_records(raw_dir: Path, tmp_path: Path) -> None:
    """Each source becomes one Parquet with the record count of its CSV."""
    bronze_dir = tmp_path / "bronze"
    counts = ingest.run(raw_dir, bronze_dir)

    expected = {table: count_records(raw_dir / name) for table, name in ingest.SOURCES.items()}
    assert counts == expected
    assert sorted(path.name for path in bronze_dir.iterdir()) == sorted(
        f"{table}.parquet" for table in ingest.SOURCES
    )
    assert {table: len(read_table(bronze_dir, table)[2]) for table in ingest.SOURCES} == expected


def test_columns_are_source_columns_plus_metadata_as_text(raw_dir: Path, tmp_path: Path) -> None:
    """Every column is VARCHAR and the metadata identifies the run and the file."""
    bronze_dir = tmp_path / "bronze"
    ingest.run(raw_dir, bronze_dir)

    stamps: set[str] = set()
    for table, name in ingest.SOURCES.items():
        columns, types, rows = read_table(bronze_dir, table)
        header = SAMPLES[table][0].split(",")
        assert columns == [*header, "_ingested_at", "_source_file"]
        assert set(types) == {"VARCHAR"}
        assert {row[-1] for row in rows} == {name}
        stamps |= {row[-2] for row in rows}
    assert len(stamps) == 1
    assert datetime.fromisoformat(stamps.pop()).utcoffset() == timedelta(0)


def test_values_are_kept_as_received(raw_dir: Path, tmp_path: Path) -> None:
    """Nothing is trimmed, typed or dropped; only empty fields become NULL."""
    bronze_dir = tmp_path / "bronze"
    ingest.run(raw_dir, bronze_dir)

    customers = read_table(bronze_dir, "customers")[2]
    assert customers[0][:5] == ("c1", "u1", "01037", " sao paulo ", "SP")
    assert customers[1][:5] == ("c2", "u1", "14409", "NULL", None)
    reviews = read_table(bronze_dir, "order_reviews")[2]
    assert reviews[0][3] is None
    assert reviews[0][4] == 'atrasou, muito\r\n"péssimo"\r\n# nunca mais'
    assert read_table(bronze_dir, "order_items")[2][0][6] == "0.00"


def test_missing_sources_stop_before_writing(raw_dir: Path, tmp_path: Path) -> None:
    """All missing files are named and no bronze file is created."""
    absent = [ingest.SOURCES["sellers"], ingest.SOURCES["geolocation"]]
    for name in absent:
        (raw_dir / name).unlink()

    with pytest.raises(FileNotFoundError, match=".*".join(map(re.escape, absent))):
        ingest.run(raw_dir, tmp_path / "bronze")

    assert not (tmp_path / "bronze").exists()


@pytest.mark.parametrize("bad_line", ["o9,1,credit_card", "o9,1,credit_card,1,5.00,extra"])
def test_malformed_record_fails_the_run(raw_dir: Path, tmp_path: Path, bad_line: str) -> None:
    """A record with the wrong number of fields is never skipped or padded."""
    source = raw_dir / ingest.SOURCES["order_payments"]
    source.write_bytes(source.read_bytes() + f"{bad_line}\r\n".encode())

    with pytest.raises(duckdb.InvalidInputException):
        ingest.run(raw_dir, tmp_path / "bronze")


def test_rerun_replaces_the_bronze_files(raw_dir: Path, tmp_path: Path) -> None:
    """A second run rebuilds the layer instead of appending to it."""
    bronze_dir = tmp_path / "bronze"
    first = ingest.run(raw_dir, bronze_dir)

    assert ingest.run(raw_dir, bronze_dir) == first
    assert len(read_table(bronze_dir, "order_payments")[2]) == first["order_payments"]


def test_logs_step_rows_and_duration(
    raw_dir: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """There is one terminal log line per table and one total."""
    caplog.set_level(logging.INFO, logger="pipeline.ingest")
    counts = ingest.run(raw_dir, tmp_path / "bronze")

    messages = [record.getMessage() for record in caplog.records]
    assert len(messages) == len(ingest.SOURCES) + 1
    for message, (table, rows) in zip(messages, counts.items(), strict=False):
        assert re.fullmatch(rf"step=bronze table={table} rows={rows} duration=\d+\.\d\ds", message)
    total = sum(counts.values())
    assert re.fullmatch(rf"step=bronze tables=9 rows={total} duration=\d+\.\d\ds", messages[-1])


def test_run_main_executes_the_steps_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """The single entry point runs every step, and none of the real ones runs here."""
    calls: list[str] = []
    monkeypatch.setattr(ingest, "run", lambda: calls.append("bronze"))
    monkeypatch.setattr(profile, "run", lambda: calls.append("profile"))
    monkeypatch.setattr(silver, "run", lambda: calls.append("silver"))
    monkeypatch.setattr(quality, "run", lambda: calls.append("quality"))
    monkeypatch.setattr(gold, "run", lambda: calls.append("gold"))
    monkeypatch.setattr(painel, "run", lambda: calls.append("painel"))

    run.main()

    assert calls == ["bronze", "profile", "silver", "quality", "gold", "painel"]
