---
task_id: fj-002
title: Bronze ingestion of the 9 sources
goal: run.py writes one all-text Parquet per CSV into data/bronze, covered by acceptance tests.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-002-bronze-ingestion
base: develop
execution_skill: executing-plans
roadmap_idea: I1
epic: fj-E01
depends_on: [fj-001]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-002-bronze-ingestion

## Discovery notes

- Bronze contract: PRD 7.1 and 8. All columns as text, plus `_ingested_at` and `_source_file`; no cleaning or filtering.
- Use a real CSV parser (review comments hold line breaks and commas). `product_category_name_translation.csv` starts with a UTF-8 BOM.
- Observability: terminal log with step, rows written and duration.

## Objective

Build the bronze layer (PRD 7.1 and 8, epic `fj-E01`): `pipeline/ingest.py` reads the 9 CSVs of `data/raw` through DuckDB with a fixed dialect and writes one Parquet per file, every column as text plus `_ingested_at` and `_source_file`, with no cleaning, typing or filtering. `run.py` is created as the single entry point and runs this step, logging step, rows and duration to the terminal.

Contract decisions (closed; do not reopen during execution):

- An empty CSV field, quoted or not, is stored as NULL. Every other value is kept character by character: leading zeros, surrounding spaces, the literal `NULL`, line breaks inside quotes. The UTF-8 BOM is not part of the first column name.
- `_ingested_at` is text too: one UTC ISO 8601 value per run (`2026-12-28T12:00:00+00:00`), the same in all 9 tables. `_source_file` is the file name without folder.
- A missing source stops the run before anything is written. A record with the wrong number of fields fails the run.
- Each run overwrites the 9 files (full rebuild).

Out of scope: profile and report (fj-003, fj-004), silver and later layers, edits to `docs/memory/global/`, new dependencies.

## Inputs

- From fj-001 (must be `DONE`): `pipeline/__init__.py`, `pyproject.toml` with pytest (`pythonpath = ["."]`, `testpaths = ["tests"]`) and Ruff, `uv.lock` with `duckdb`, `.gitignore` covering `/data/`, and the 9 CSVs in `data/raw`.
- `data/raw/*.csv`, with the approximate record counts of PRD annex A: orders 99,441; order_items 112,650; order_payments 103,886; order_reviews 99,224; customers 99,441; sellers 3,095; products 32,951; category translation 71; geolocation 1,000,163.
- File traits seen in the headers: `olist_order_reviews_dataset.csv` uses CRLF; `product_category_name_translation.csv` has a UTF-8 BOM and CRLF.

## Expected Outputs

| Path | Change | Contract for later tasks |
|---|---|---|
| `pipeline/ingest.py` | new | `run(raw_dir: Path = RAW_DIR, bronze_dir: Path = BRONZE_DIR) -> dict[str, int]` (records per table); constants `ROOT`, `RAW_DIR`, `BRONZE_DIR`, `SOURCES: dict[str, str]` (table → file name) |
| `run.py` | new | `main() -> None`: configures logging, calls `ingest.run()` |
| `tests/test_bronze.py` | new | Acceptance tests on synthetic CSVs; never reads `data/` |
| `data/bronze/<table>.parquet` | generated, not versioned | 9 files, all columns `VARCHAR`: source columns in CSV order (source spelling kept), then `_ingested_at`, `_source_file` |

Bronze tables (`SOURCES` keys, in run order): `orders`, `order_items`, `order_payments`, `order_reviews`, `customers`, `sellers`, `products`, `category_translation`, `geolocation`.

Terminal log (logger `pipeline.ingest`, level INFO, format `%(asctime)s %(levelname)s %(message)s` set in `run.py`), one line per table and one total:

```text
2026-12-28 12:00:00,000 INFO step=bronze table=orders rows=99441 duration=0.42s
2026-12-28 12:00:03,000 INFO step=bronze tables=9 rows=1550922 duration=3.10s
```

fj-003 adds `profile.run()` after `ingest.run()` in `main()` and must also stub it in `test_run_main_executes_bronze`, so tests never touch `data/`.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `ingest.run()` writes exactly one `<table>.parquet` per entry of `SOURCES`, each with the record count of its CSV (records, not lines), and returns those counts.
  - Test: `test_writes_one_parquet_per_source_with_all_records`.
- [ ] Each Parquet has the source columns plus `_ingested_at` and `_source_file`, all `VARCHAR`, with one UTC timestamp per run and the source file name.
  - Test: `test_columns_are_source_columns_plus_metadata_as_text`.
- [ ] Values are stored as received (leading zeros, spaces, literal `NULL`, embedded line breaks, commas and quotes); only empty fields become NULL.
  - Test: `test_values_are_kept_as_received`.
- [ ] No record is lost silently: a missing file raises `FileNotFoundError` naming every missing file before any write, and a record with too few or too many fields raises `duckdb.InvalidInputException`.
  - Test: `test_missing_sources_stop_before_writing`, `test_malformed_record_fails_the_run` (two cases).
- [ ] A second run replaces the bronze files and yields the same counts.
  - Test: `test_rerun_replaces_the_bronze_files`.
- [ ] `run.main()` runs the ingestion and the terminal shows step, rows written and duration per table and in total.
  - Test: `test_run_main_executes_bronze`, `test_logs_step_rows_and_duration`.
- [ ] On the real data, `uv run python run.py` writes the 9 Parquet files with counts equal to those of an independent CSV parser, and the quality gate passes.
  - Test: verification script of Task 4; `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: files, counts, columns, types, preserved values, log lines and the entry point, in `tests/test_bronze.py` on 9 synthetic CSVs written to `tmp_path` (CRLF, BOM, multiline comment). No real data row goes into the repository.
- Negative: missing sources; short and long records.
- Regression: `tests/test_scaffold.py` (fj-001) keeps passing.
- Real data: one-off script, not pytest, so the suite never depends on local data.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: ingest the 9 sources into bronze`). No UI, so no Playwright.

Before starting, check that `pipeline/__init__.py` exists and `ls data/raw/*.csv | wc -l` prints 9. If not, fj-001 is incomplete: record an `incident` and a `resume` note and stop. Never download or recreate data.

The code below was run at planning time on synthetic files with DuckDB 2.0.1 (9 tests pass, Ruff clean). It was not run on the real data.

### Task 1: failing tests

**Files:**
- Create: `tests/test_bronze.py`

**Step 1:** Write the file:

```python
"""Acceptance tests for the bronze layer, on synthetic CSV files."""

import csv
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pytest

import run
from pipeline import ingest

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


def test_run_main_executes_bronze(monkeypatch: pytest.MonkeyPatch) -> None:
    """The single entry point runs the bronze step."""
    calls: list[str] = []
    monkeypatch.setattr(ingest, "run", lambda: calls.append("bronze"))

    run.main()

    assert calls == ["bronze"]
```

**Step 2:** Run `uv run pytest tests/test_bronze.py`. Expect a collection error: `run` and `pipeline.ingest` do not exist.

### Task 2: bronze step

**Files:**
- Create: `pipeline/ingest.py`

**Step 1:** Write the file:

```python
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
```

### Task 3: entry point

**Files:**
- Create: `run.py`

**Step 1:** Write the file:

```python
"""Single entry point of the pipeline."""

import logging

from pipeline import ingest


def main() -> None:
    """Run the pipeline steps in order, logging to the terminal."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ingest.run()


if __name__ == "__main__":
    main()
```

**Step 2:** Run `uv run pytest`: all pass. Then `uv run ruff check .` and `uv run ruff format --check .`.

### Task 4: real data and evidence

**Step 1:** Run `uv run python run.py`. Expect 10 log lines (9 tables and the total).

If DuckDB rejects a real file, do not add `ignore_errors`, `null_padding=true` or `strict_mode=false`, and do not edit the CSV: record an `incident` (file, error type and line number, no row content) and a `resume` note, then stop.

**Step 2:** Check the output against a parser independent of DuckDB. DuckDB relations may lack `fetchone()` (2.x), hence `fetchall()`.

```bash
uv run python - <<'PY'
import csv

import duckdb

from pipeline.ingest import BRONZE_DIR, RAW_DIR, SOURCES

csv.field_size_limit(10_000_000)
for table, name in SOURCES.items():
    with (RAW_DIR / name).open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.reader(handle)
        header = next(rows)
        expected = sum(1 for _ in rows)
    bronze = duckdb.read_parquet(str(BRONZE_DIR / f"{table}.parquet"))
    assert bronze.columns == [*header, "_ingested_at", "_source_file"], table
    assert {str(kind) for kind in bronze.types} == {"VARCHAR"}, table
    count = bronze.count("*").fetchall()[0][0]
    assert count == expected, (table, count, expected)
    print(table, count)
PY
```

It must print 9 lines and exit 0. Compare the counts with PRD annex A (in Inputs). Annex A is approximate: a difference where the script still passes is not a failure; record both numbers in an `environment` note.

**Step 3:** Run `git status --porcelain --untracked-files=all | grep -E '\.(csv|parquet)$'`: no output (grep exit 1).

**Step 4:** Fill `## Execution evidence` with the test results, the log lines of Step 1 and the counts of Step 2 (counts only, no row values).

## Execution notes

(Written by `/spine-execute` at the moment each fact happens — not in a batch at the end. Append-only: add new entries, never rewrite or delete earlier ones. `/spine-harvest` reads this section as its primary source, possibly in a new session, and appends the destination to each entry, e.g. `→ LEARN-023`, `→ DEC 2026-11-11-short-slug`, `→ no promotion`.)

Entry format: `- YYYY-MM-DD — <type> — <what happened>`. Types:

- `deviation` — what changed relative to the plan and why. If the change contradicts the plan, record it and stop for the human before continuing.
- `incident` — symptom, root cause, fix.
- `rework` — what was redone and why.
- `decision` — choice made during execution and its reason (candidate for a `ledger/decisions/` entry).
- `out-of-scope` — improvement found and not done.
- `environment` — fact discovered about infrastructure or an external service.
- `resume` — resume point when execution stops midway (see below). Temporary state; harvest does not promote it.

If execution stops midway (blocker, end of session), append a `resume` entry with the resume point: last completed step, next step, open blocker. Record the blocker itself as a separate `incident` or `environment` entry when it is worth learning from.

When nothing deviated, keep a single line: `No deviations from plan.`

No deviations from plan.

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
- `uv sync --locked`
- One-off check of a short and a long record after 100,000 good rows
- `uv run python run.py` on the real data, then the verification script of Task 4
- `git status --porcelain --untracked-files=all | grep -E '\.(csv|parquet)$'`

**Test results:**

- pytest: 18 passed, 0 failed (9 bronze, 9 scaffold). Red first: collection of `tests/test_bronze.py` failed on the missing `run` module.
- Ruff check and format check: clean. `uv sync --locked` exit 0.
- Late malformed records: both rejected with `duckdb.InvalidInputException`.
- Verification script exit 0: 9 tables, source columns in CSV order plus the 2 metadata columns, all `VARCHAR`, counts equal to Python `csv`.
- Git data check: no output (grep exit 1).

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: feature/fj-002-bronze-ingestion (uncommitted)
  - Command: `uv run python run.py` (DuckDB 2.0.1), then the verification script and `sha256sum -c` on `data/raw`
  - Summary: orders 99,441; order_items 112,650; order_payments 103,886; order_reviews 99,224; customers 99,441; sellers 3,095; products 32,951; category_translation 71; geolocation 1,000,163; total 1,550,922 in 1.73s. All equal PRD annex A. Raw files unchanged (9 checksums OK).
  - Raw output: terminal only (not stored); summarized here.

## Delivery summary

The bronze layer: `pipeline/ingest.py` turns the 9 CSVs of `data/raw` into all-text Parquet files in `data/bronze`, `run.py` runs it and logs step, rows and duration, and `tests/test_bronze.py` covers the contract on synthetic files. Delivery entry: `ledger/deliveries/2026-12-28-fj-002-bronze-ingestion.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 18 passed; `uv run ruff check .`, `uv run ruff format --check .` and `uv sync --locked` exit 0; late short and long records rejected. Real-data run by the agent on 2026-12-28: 9 tables, 1,550,922 records, equal to an independent CSV parser and PRD annex A; raw checksums unchanged.
- **Notes promoted:** none; the record is `No deviations from plan.`
- **Learnings and decisions:** none.
- **Idea Bank:** I1 stays In Progress (open tasks remain)
