"""Acceptance tests for the bronze profile, on synthetic CSV files."""

import logging
import re
from pathlib import Path

import duckdb
import pytest

from pipeline import ingest, profile

Cell = str | int | float | bool | None

# table -> CSV lines, header first. No value holds a comma.
SAMPLES: dict[str, list[str]] = {
    "orders": [
        "order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,"
        "order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date",
        "zz-o1,zz-c1,delivered,2017-10-02 10:56:33,2017-10-02 11:07:15,"
        "2017-10-04 19:55:00,2017-10-10 21:25:13,2017-10-18 00:00:00",
        "zz-o2,zz-c2,delivered,2017-11-02 10:56:33,2017-11-02 11:07:15,"
        "2017-11-04 19:55:00,2017-11-10 21:25:13,2017-11-18 00:00:00",
        "zz-o3,zz-c3,canceled,2018-01-01 00:00:00,,,,2018-01-20 00:00:00",
    ],
    "order_items": [
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value",
        "zz-o1,1,zz-p1,zz-s1,2017-10-06 11:07:15,1234.56,7.77",
        "zz-o1,2,zz-p2,zz-s1,2017-10-06 11:07:15,2345.67,15.10",
        "zz-o2,1,zz-p1,zz-s1,2017-11-06 11:07:15,1234.56,15.10",
    ],
    "order_payments": [
        "order_id,payment_sequential,payment_type,payment_installments,payment_value",
        "zz-o1,1,credit_card,3,3580.23",
        "zz-o1,2,voucher,1,15.10",
        "zz-o2,1,credit_card,1,1249.66",
    ],
    "order_reviews": [
        "review_id,order_id,review_score,review_comment_title,review_comment_message,"
        "review_creation_date,review_answer_timestamp",
        "zz-r1,zz-o1,5,,,2017-10-11 00:00:00,2017-10-12 03:43:48",
        "zz-r1,zz-o2,5,,zz-comment,2017-11-11 00:00:00,2017-11-12 03:43:48",
        "zz-r2,zz-o2,1,zz-title,zz-other comment,2017-11-12 00:00:00,2017-11-13 03:43:48",
    ],
    "customers": [
        "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state",
        "zz-c1,zz-u1,01037,zz-city,SP",
        "zz-c2,zz-u1,14409,zz-city,SP",
        "zz-c3,zz-u2,20040,zz-other city,RJ",
    ],
    "sellers": [
        "seller_id,seller_zip_code_prefix,seller_city,seller_state",
        "zz-s1,13023,zz-seller@example.com,SP",
    ],
    "products": [
        "product_id,product_category_name,product_name_lenght,product_description_lenght,"
        "product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm",
        "zz-p1,perfumaria,40,287,1,2250,16,,14",
        "zz-p2,,,,,,,,",
    ],
    "category_translation": [
        "product_category_name,product_category_name_english",
        "perfumaria,perfumery",
        "bebes,",
    ],
    "geolocation": [
        "geolocation_zip_code_prefix,geolocation_lat,geolocation_lng,"
        "geolocation_city,geolocation_state",
        "01037,-23.54562128115268,-46.63929204800168,zz-city,SP",
        "01037,-23.54562128115268,-46.63929204800168,zz-city,SP",
        "01037,-23.54608112703,-46.64482029,zz-city,SP",
    ],
}
# Identifiers and free text, timestamps, amounts or coordinates, CEP prefixes.
SENSITIVE = re.compile(r"zz|\d{4}-\d{2}-\d{2} |-?\d+\.\d+$|\d{5}$")


def build(tmp_path: Path, tables: dict[str, list[str]]) -> tuple[Path, Path]:
    """Ingest and profile the CSVs; return the profile folder and the report path."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for table, lines in tables.items():
        (raw_dir / ingest.SOURCES[table]).write_text("\n".join(lines) + "\n", encoding="utf-8")
    ingest.run(raw_dir, tmp_path / "bronze")
    profile_dir, report = tmp_path / "profile", tmp_path / "docs" / "perfil-bronze.md"
    profile.run(tmp_path / "bronze", profile_dir, report)
    return profile_dir, report


def records(profile_dir: Path, name: str) -> list[dict[str, Cell]]:
    """Return the rows of one profile Parquet file."""
    with duckdb.connect() as con:
        cursor = con.execute(f"SELECT * FROM read_parquet('{profile_dir / name}.parquet')")
        names = [item[0] for item in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def find(rows: list[dict[str, Cell]], **match: str) -> dict[str, Cell]:
    """Return the only row whose columns equal the given values."""
    found = [row for row in rows if all(row[key] == value for key, value in match.items())]
    assert len(found) == 1, match
    return found[0]


def test_column_profile_counts(tmp_path: Path) -> None:
    """Every source column has its counts; metadata columns are not profiled."""
    rows = records(build(tmp_path, SAMPLES)[0], "columns")

    expected = [(table, col) for table, lines in SAMPLES.items() for col in lines[0].split(",")]
    assert sorted((str(r["tabela"]), str(r["coluna"])) for r in rows) == sorted(expected)
    assert {r["camada"] for r in rows} == {"bronze"}
    approved = find(rows, tabela="orders", coluna="order_approved_at")
    counts = [approved[name] for name in ("linhas", "nulos", "pct_nulos", "distintos")]
    assert counts == [3, 1, 33.33, 2]
    assert find(rows, tabela="order_reviews", coluna="order_id")["duplicadas_na_chave"] == 1
    assert find(rows, tabela="geolocation", coluna="geolocation_lat")["duplicadas_na_chave"] == 2


def test_infers_real_types(tmp_path: Path) -> None:
    """Types come from the values; leading zeros and empty columns stay text."""
    rows = records(build(tmp_path, SAMPLES)[0], "columns")

    expected = {
        ("orders", "order_approved_at"): "TIMESTAMP",
        ("order_items", "order_item_id"): "BIGINT",
        ("order_items", "price"): "DOUBLE",
        ("customers", "customer_zip_code_prefix"): "VARCHAR",
        ("geolocation", "geolocation_lat"): "DOUBLE",
        ("products", "product_weight_g"): "BIGINT",
        ("products", "product_height_cm"): "VARCHAR",
    }
    actual = {key: find(rows, tabela=key[0], coluna=key[1])["tipo"] for key in expected}
    assert actual == expected


def test_candidate_keys_and_effective_grain(tmp_path: Path) -> None:
    """Each candidate key is counted and the first unique one is the grain."""
    rows = records(build(tmp_path, SAMPLES)[0], "keys")
    full_row = SAMPLES["geolocation"][0].replace(",", ", ")

    # (table, key) -> distinct, duplicated keys, excess rows, rows with null, unique, grain
    expected = {
        ("orders", "order_id"): [3, 0, 0, 0, True, True],
        ("orders", "customer_id"): [3, 0, 0, 0, True, False],
        ("order_items", "order_id, order_item_id"): [3, 0, 0, 0, True, True],
        ("order_reviews", "review_id"): [2, 1, 1, 0, False, False],
        ("order_reviews", "review_id, order_id"): [3, 0, 0, 0, True, True],
        ("order_reviews", "order_id"): [2, 1, 1, 0, False, False],
        ("customers", "customer_unique_id"): [2, 1, 1, 0, False, False],
        ("category_translation", "product_category_name_english"): [2, 0, 0, 1, False, False],
        ("geolocation", "geolocation_zip_code_prefix"): [1, 1, 2, 0, False, False],
        ("geolocation", full_row): [2, 1, 1, 0, False, False],
    }
    names = "distintos chaves_duplicadas linhas_excedentes linhas_com_nulo unica grao".split()
    for (table, key), values in expected.items():
        row = find(rows, tabela=table, chave=key)
        assert [row[name] for name in names] == values, (table, key)
    assert len(rows) == 17
    assert not [r for r in rows if r["tabela"] == "geolocation" and r["grao"]]


def test_category_values_only_for_categorical_columns(tmp_path: Path) -> None:
    """Values are listed for the chosen categorical columns and no other."""
    rows = records(build(tmp_path, SAMPLES)[0], "categories")

    assert {(r["tabela"], r["coluna"]) for r in rows} == {
        ("orders", "order_status"),
        ("order_payments", "payment_type"),
        ("order_payments", "payment_installments"),
        ("order_reviews", "review_score"),
        ("customers", "customer_state"),
        ("sellers", "seller_state"),
        ("products", "product_category_name"),
        ("category_translation", "product_category_name"),
        ("category_translation", "product_category_name_english"),
        ("geolocation", "geolocation_state"),
    }
    status = {r["valor"]: r["linhas"] for r in rows if r["coluna"] == "order_status"}
    assert status == {"delivered": 2, "canceled": 1}


def test_too_many_categories_are_not_listed(tmp_path: Path) -> None:
    """A column with more than 100 distinct values is counted but not listed."""
    header = SAMPLES["orders"][0]
    lines = [
        f"zz-o{n},zz-c{n},status_{n},2017-10-02 10:56:33,,,,2017-10-18 00:00:00" for n in range(101)
    ]
    profile_dir, report = build(tmp_path, {**SAMPLES, "orders": [header, *lines]})

    assert not [r for r in records(profile_dir, "categories") if r["tabela"] == "orders"]
    text = report.read_text(encoding="utf-8")
    assert "Not listed: 101 distinct values (limit 100)." in text
    assert "status_1" not in text


def test_report_lists_every_table_and_column(tmp_path: Path) -> None:
    """The report has a summary and one complete section per table."""
    text = build(tmp_path, SAMPLES)[1].read_text(encoding="utf-8")

    assert text.startswith("# Bronze profile\n")
    assert "\n## Summary\n" in text
    for table, lines in SAMPLES.items():
        section = text.split(f"\n## {table}\n")[1].split("\n## ")[0]
        for part in ("Effective grain:", "### Columns", "### Candidate keys"):
            assert part in section
        for column in lines[0].split(","):
            assert f"\n| {column} | " in section
    summary = "| order_reviews | 3 | 7 | one row per `review_id, order_id` | `review_id` | 1 |"
    assert summary in text
    assert "no unique candidate key (one row per source record)" in text
    assert "| delivered | 2 |" in text


def test_report_is_identical_on_rerun(tmp_path: Path) -> None:
    """The versioned report changes only when the data changes."""
    profile_dir, report = build(tmp_path, SAMPLES)
    first = report.read_bytes()

    profile.run(tmp_path / "bronze", profile_dir, report)

    assert report.read_bytes() == first


def test_outputs_hold_no_row_values(tmp_path: Path) -> None:
    """No identifier, city, comment, date, amount or CEP prefix is written."""
    profile_dir, report = build(tmp_path, SAMPLES)
    cells = {c for lines in SAMPLES.values() for line in lines[1:] for c in line.split(",")}
    sensitive = {cell for cell in cells if SENSITIVE.match(cell)}
    assert len(sensitive) > 20

    outputs = report.read_text(encoding="utf-8")
    for name in ("columns", "keys", "categories"):
        outputs += " ".join(str(v) for row in records(profile_dir, name) for v in row.values())

    assert not [value for value in sensitive if value in outputs]


def test_logs_step_rows_and_duration(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """There is one terminal log line per table and one for the files written."""
    caplog.set_level(logging.INFO, logger="pipeline.profile")
    build(tmp_path, SAMPLES)

    messages = [r.getMessage() for r in caplog.records if r.name == "pipeline.profile"]
    assert len(messages) == len(ingest.SOURCES) + 1
    first = r"step=profile table=orders source_rows=3 columns=8 duration=\d+\.\d\ds"
    last = r"step=profile tables=9 rows_written=\d+ report=perfil-bronze\.md duration=\d+\.\d\ds"
    assert re.fullmatch(first, messages[0])
    assert re.fullmatch(last, messages[-1])
