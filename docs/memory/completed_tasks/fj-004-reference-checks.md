---
task_id: fj-004
title: PRD reference checks in the profile report
goal: The profile report compares the 13 PRD reference items and the annex C hypotheses with bronze values and shows the counts behind the 6 open definitions.
status: DONE
tags:
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-004-reference-checks
base: develop
execution_skill: executing-plans
roadmap_idea: I1
epic: fj-E01
depends_on: [fj-003]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-004-reference-checks

## Discovery notes

- 13 reference items: 5 revenue totals (PRD 2.2) and 8 measures (annex G). Also report each annex C hypothesis as confirmed or refuted.
- A divergence shows both values and never fails the run (pilot, 2026-12-28).
- Annex G rules serve only to compare numbers; they decide no business definition (that is idea I2).
- Planning check (2026-12-28): a read-only, standard-library script over the CSVs in `datasets/` (not the code below) applied the rules of this plan. All 13 items matched the PRD and all 18 annex C hypotheses held. It also showed which readings of the ambiguous rules do not match (timestamp comparison, review picked by creation date).

## Objective

Close phase 1 (PRD 8; epic `fj-E01`): `docs/perfil-bronze.md` also compares 13 published numbers with values computed from bronze, gives a verdict on the 18 annex C hypotheses and shows the counts the pilot needs to decide the 6 open definitions of G2 (official revenue, delay basis, order statuses, analysis window, review grain, customer address). The report recommends and decides nothing.

The calculations live in a new `pipeline/reference.py`, apart from the structural profile. They run as temporary views on the DuckDB connection that `profile.run()` already holds, and `render_report` appends their sections after the table sections. No new Parquet file: `gold_perfil` does not use these numbers. A divergence is a `no` or `refuted` cell, never an error.

### Reference items

Universe **D**: orders with `order_status = 'delivered'` and a non-null `order_delivered_customer_date`. **Late**: delivery calendar date after estimated calendar date. **Latest score**: score of the review with the greatest `review_answer_timestamp` of the order (ties: `review_creation_date`, then `review_id`, both descending). Money is summed as `DECIMAL(18,2)`. **Tolerance:** an item matches when the computed value, rounded to the precision the PRD prints, is the same text as the PRD value; an item with several numbers matches only if all of them do. An empty universe gives `n/a` and `no`.

| ID | Source | Calculation rule | PRD value (tolerance) |
|---|---|---|---|
| R1 | 2.2 row 1 | Sum of item `price`, orders with status `delivered` | 13.22 (R$ millions, 2 decimals) |
| R2 | 2.2 row 2 | Sum of item `price`, every item, any status | 13.59 (R$ millions, 2 decimals) |
| R3 | 2.2 row 3 | Sum of `price + freight_value`, every item | 15.84 (R$ millions, 2 decimals) |
| R4 | 2.2 row 4 | Sum of `payment_value`, every payment | 16.01 (R$ millions, 2 decimals) |
| R5 | 2.2 row 5 | Sum of `payment_value` after an inner join of items and payments on `order_id` | 20.31 (R$ millions, 2 decimals) |
| G1 | annex G row 1 | Share of D that is not late, and size of D | 93.2% of 96,470 (1 decimal; count exact) |
| G2 | annex G row 2 | Over D, mean calendar days purchase to estimated date and purchase to delivery date | 24.4 vs 12.5 days (1 decimal) |
| G3 | annex G row 3 | Mean latest score over every order with a review, any status | 4.09 (2 decimals) |
| G4 | annex G row 4 | Mean latest score over D, not late and late | 4.29 vs 2.27 (2 decimals) |
| G5 | annex G row 5 | Share of latest score 1 or 2 over reviewed orders of D, not late and late | 9.3% vs 62.4% (1 decimal) |
| G6 | annex G row 6 | Among orders of D with latest score 1 or 2, share that is late | 32.5% (1 decimal) |
| G7 | annex G row 7 | Late share of D by customer state: top 3 in order, plus SP | AL 21.4, MA 17.4, SE 15.2; SP 4.5 (1 decimal) |
| G8 | annex G row 8 | The 3 purchase months with the highest late share of D, among months with at least 100 orders in D | 2017-11, 2018-02, 2018-03 (same set) |

### Annex C hypotheses

`confirmed` when the condition holds, else `refuted`. Counts are exact. Figures the PRD prints as "about" allow the printed precision: nearest ten for 160 and 610, the unit for 383, whole percent for 88 and 59.

| ID | Annex C row | Confirmed when |
|---|---|---|
| H1 | customers | 99,441 distinct `customer_id` and 96,096 distinct `customer_unique_id` |
| H2 | items joined to payments | R4 is 16.01 and R5 is 20.31 |
| H3 | paid vs items plus freight | 303 orders differ by more than 0.01 and 576 by 0.01 or more (orders with both sides); 775 orders without item, 1 without payment |
| H4 | delivery date | 2,965 null delivery dates, 8 of them with status `delivered` |
| H5 | approval date | null `order_approved_at` rounds to 160 |
| H6 | order status | exactly delivered 96,478, shipped 1,107, canceled 625, unavailable 609, invoiced 314, processing 301, created 5, approved 2 |
| H7 | period | purchase months from 2016-09 to 2018-10 and 2016 holds under 1% of orders |
| H8 | date fields | the 8 date columns of orders, items and reviews are profiled `TIMESTAMP` |
| H9 | promised vs real | mean promised days above mean real days over D (this shows the slack only; that it hides operational delay is not testable here) |
| H10 | product category | null `product_category_name` rounds to 610 |
| H11 | column names | `product_name_lenght` and `product_description_lenght` exist |
| H12 | product dimensions | 2 products with weight, length, height and width all null |
| H13 | translation | the untranslated categories are exactly `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`, with 13 products |
| H14 | freight | 383 items with `freight_value` = 0 |
| H15 | review comments | null title rounds to 88% and null message to 59% |
| H16 | geolocation | some prefix has more than one coordinate pair and some row lies outside latitude -33.76 to 5.28, longitude -73.99 to -28.84 |
| H17 | raw review file | some review has a line break in title or message, so the file has more lines than records |
| H18 | review grain | 99,224 review rows, 98,410 distinct `review_id`, 547 orders with several reviews |

### Rules chosen where the PRD is ambiguous

Closed for execution; the report prints them, and the pilot may revisit them.

1. Delivery and estimated dates are compared as calendar dates (the estimate is stored at midnight). Timestamps give 91.9%, not 93.2%.
2. The delivery universe is status `delivered` with a delivery date; canceled orders that carry one are left out.
3. The latest review is picked by answer timestamp. By creation date G6 gives 32.4%, not 32.5%.
4. G3 and the revenue items R2 to R5 count every order status.
5. G8 ranks purchase months by late share, ignoring months with fewer than 100 delivered orders.
6. G7 uses the customer state and has no minimum volume.
7. The Brazil bounding box includes the oceanic islands and is approximate.
8. "About" figures and "2016 almost empty" use the tolerances above.

## Inputs

- From fj-003 (must be `DONE`): `pipeline/profile.py` with `run(bronze_dir, profile_dir, report_path)`, `render_report(con)`, `_markdown_table`, and inside `run()` one connection with a view per bronze table, the tables `column_profile` (`tabela`, `coluna`, `tipo`, `linhas`, `nulos`) and `category_profile` (`tabela`, `coluna`, `valor`, `linhas`; no rows for a column above 100 distinct values); `tests/test_profile.py`.
- From fj-002: `pipeline/ingest.py` with `run`, `SOURCES`; `run.py` (unchanged here); `data/bronze/*.parquet`.
- PRD §2.2, §11, annexes C and G.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/reference.py` | new; public function `report_lines(con: duckdb.DuckDBPyConnection) -> list[str]` |
| `pipeline/markdown.py` | new; `markdown_table(headers, rows)`, moved from `profile._markdown_table` |
| `pipeline/profile.py` | imports both; `render_report` appends `reference.report_lines(con)` |
| `tests/test_reference.py` | new, synthetic CSVs only |
| `docs/perfil-bronze.md` | regenerated from the real data, with three new level-2 sections |

New report sections, in order: `## Reference items` (ID, measure, rule, PRD, computed, match; then the chosen rules), `## Annex C hypotheses` (ID, table, rule, PRD hypothesis, computed, verdict), `## Evidence for the open definitions` with one `###` subsection per definition:

| Subsection | Counts shown |
|---|---|
| Official revenue | items plus freight vs paid, their differences and their sources; paid by payment type |
| Delay basis | late by promised date and by timestamp; handed to the carrier after the shipping limit; overlap of the two bases |
| Order statuses | per status: orders, with delivery date, with review, without items, without payment, price, freight, paid |
| Analysis window | per purchase month: orders, delivered, late, item price; totals inside and outside 2017-01 to 2018-08 |
| Review grain | repeated ids, multiple and differing reviews; score measures under four review rules |
| Customer address | persons with several orders, CEP prefixes, cities or states; records with no coordinate |

Outputs hold counts, aggregates and categorical values only; money is always in R$ millions.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] The report lists the 13 items with rule, PRD value, computed value and match, computed by the rules above and compared at the PRD precision.
  - Test: `test_reference_items`, `test_match_uses_prd_precision`, `test_month_peak_ignores_small_months`.
- [ ] The report gives a verdict and the computed counts for each of H1 to H18, and states the chosen rules.
  - Test: `test_annex_c_hypotheses`, `test_report_states_chosen_rules`.
- [ ] The six evidence subsections show the counts of the table above.
  - Test: `test_revenue_and_status_evidence`, `test_delay_review_window_and_address_evidence`.
- [ ] A divergence or an empty universe never fails the run (`no`, `refuted` or `n/a` is written), and a second run writes the same bytes.
  - Test: `test_reference_items` (all 13 diverge), `test_empty_universe_is_not_an_error`, `test_reference_report_is_identical_on_rerun`.
- [ ] The new sections hold no identifier, city, CEP prefix, comment text or date of a row, and the fj-003 tests still pass, including the one that keeps a status column above 100 values unlisted.
  - Test: `test_reference_sections_hold_no_row_values`, `tests/test_profile.py`.
- [ ] The terminal shows one line with step, items, matches, hypotheses, confirmed and duration.
  - Test: `test_logs_reference_step`.
- [ ] On the real data, `uv run python run.py` writes the report with 13 reference rows and 18 hypothesis rows, any divergence from the planning check is recorded, and the quality gate passes.
  - Test: checks of Task 3; `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: each rule on 9 small synthetic CSVs built so that the ambiguous readings give different numbers, read back from the generated report.
- Negative: every item diverging, empty universes, months below the minimum, row values searched for in the new sections.
- Regression: `tests/test_scaffold.py`, `tests/test_bronze.py`, `tests/test_profile.py` keep passing.
- Real data: one-off checks, not pytest, so the suite never depends on local data.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: check PRD reference numbers against bronze`). No UI, so no Playwright.

Before starting, check that `pipeline/profile.py` and `tests/test_profile.py` exist and `uv run pytest` passes. Otherwise fj-003 is incomplete: record an `incident` and a `resume` note and stop.

The code below was **not** run at planning time (the repository had no project or DuckDB). If DuckDB rejects a statement, or a test or Ruff fails on the listing itself, fix the code while keeping the contract above (rules, tolerances, sections, row labels) and record a `deviation` note. If a rule itself cannot be implemented, stop.

### Task 1: failing tests

**Files:**
- Create: `tests/test_reference.py`

**Step 1:** Write the file:

```python
"""Acceptance tests for the PRD reference checks, on synthetic CSV files."""

import csv
import logging
import re
from pathlib import Path

import pytest

from pipeline import ingest, profile

# table -> rows, header first, fields split on "|".
SAMPLES: dict[str, list[str]] = {
    "orders": [
        "order_id|customer_id|order_status|order_purchase_timestamp|order_approved_at|"
        "order_delivered_carrier_date|order_delivered_customer_date|order_estimated_delivery_date",
        # On time by calendar date, late by timestamp.
        "o1|c1|delivered|2017-11-01 23:00:00|2017-11-02 00:00:00|2017-11-03 10:00:00|"
        "2017-11-11 15:00:00|2017-11-11 00:00:00",
        "o2|c2|delivered|2017-11-02 10:00:00|2017-11-02 11:00:00|2017-11-09 10:00:00|"
        "2017-11-25 10:00:00|2017-11-20 00:00:00",
        "o3|c3|delivered|2018-01-01 10:00:00|2018-01-01 11:00:00|2018-01-02 10:00:00|"
        "2018-01-05 10:00:00|2018-01-31 00:00:00",
        "o4|c4|delivered|2018-01-02 10:00:00||||2018-01-20 00:00:00",
        "o5|c5|canceled|2016-09-05 10:00:00|2016-09-05 11:00:00|2016-09-06 10:00:00|"
        "2016-09-10 10:00:00|2016-09-30 00:00:00",
        "o6|c6|shipped|2018-10-01 10:00:00|2018-10-01 11:00:00|2018-10-02 10:00:00||"
        "2018-10-20 00:00:00",
    ],
    "order_items": [
        "order_id|order_item_id|product_id|seller_id|shipping_limit_date|price|freight_value",
        "o1|1|p1|s1|2017-11-05 00:00:00|1000000.00|100000.00",
        "o1|2|p2|s1|2017-11-06 00:00:00|500000.00|50000.00",
        "o2|1|p3|s1|2017-11-06 00:00:00|2000000.00|200000.00",
        "o3|1|p1|s1|2018-01-10 00:00:00|3000000.00|0.00",
        "o4|1|p1|s1|2018-01-10 00:00:00|400000.00|40000.00",
        "o5|1|p1|s1|2016-09-10 00:00:00|600000.00|60000.00",
    ],
    "order_payments": [
        "order_id|payment_sequential|payment_type|payment_installments|payment_value",
        "o1|1|credit_card|1|1000000.00",
        "o1|2|voucher|1|650000.00",
        "o2|1|credit_card|1|2200000.01",
        "o3|1|boleto|1|3100000.00",
        "o4|1|credit_card|1|440000.00",
        "o6|1|credit_card|1|70000.00",
    ],
    "order_reviews": [
        "review_id|order_id|review_score|review_comment_title|review_comment_message|"
        "review_creation_date|review_answer_timestamp",
        "r1|o1|5|||2017-11-12 00:00:00|2017-11-13 00:00:00",
        # o2: r2 is the latest answer, r3 the latest creation date.
        "r2|o2|1|secret title||2017-11-26 00:00:00|2017-11-30 00:00:00",
        "r3|o2|4||secret line\nsecond line|2017-11-27 00:00:00|2017-11-28 00:00:00",
        "r1|o3|5|||2018-01-06 00:00:00|2018-01-07 00:00:00",
        "r4|o5|3|||2016-09-11 00:00:00|2016-09-12 00:00:00",
    ],
    "customers": [
        "customer_id|customer_unique_id|customer_zip_code_prefix|customer_city|customer_state",
        "c1|u1|01000|hidden city a|SP",
        "c2|u2|57000|hidden city c|AL",
        "c3|u1|02000|hidden city b|SP",
        "c4|u2|03000|hidden city d|SP",
        "c5|u3|04000|hidden city a|SP",
        "c6|u4|05000|hidden city a|RJ",
    ],
    "sellers": [
        "seller_id|seller_zip_code_prefix|seller_city|seller_state",
        "s1|13000|hidden city a|SP",
    ],
    "products": [
        "product_id|product_category_name|product_name_lenght|product_description_lenght|"
        "product_photos_qty|product_weight_g|product_length_cm|product_height_cm|product_width_cm",
        "p1|perfumaria|40|287|1|225|16|10|14",
        "p2||||||||",
        "p3|pc_gamer|40|287|1|225|16|10|14",
    ],
    "category_translation": [
        "product_category_name|product_category_name_english",
        "perfumaria|perfumery",
    ],
    "geolocation": [
        "geolocation_zip_code_prefix|geolocation_lat|geolocation_lng|"
        "geolocation_city|geolocation_state",
        "01000|-23.54|-46.63|hidden city a|SP",
        "01000|-23.55|-46.64|hidden city a|SP",
        "99000|40.00|-3.00|hidden city a|SP",
    ],
}


def build(tmp_path: Path, tables: dict[str, list[str]]) -> str:
    """Ingest and profile the rows; return the report."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for table, rows in tables.items():
        with (raw_dir / ingest.SOURCES[table]).open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(row.split("|") for row in rows)
    ingest.run(raw_dir, tmp_path / "bronze")
    report = tmp_path / "perfil-bronze.md"
    profile.run(tmp_path / "bronze", tmp_path / "profile", report)
    return report.read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    """Return the body under a heading, up to the next heading of the same level."""
    level = heading.split(" ")[0]
    return text.split(f"\n{heading}\n")[1].split(f"\n{level} ")[0]


def cells(text: str, heading: str, first: str) -> list[str]:
    """Return the cells of the only table row that starts with the given label."""
    lines = section(text, heading).splitlines()
    found = [line for line in lines if line.startswith(f"| {first} |")]
    assert len(found) == 1, (heading, first)
    return [cell.strip() for cell in found[0].strip("|").split("|")]


def test_reference_items(tmp_path: Path) -> None:
    """Each item follows its rule; a divergence is written, never raised."""
    text = build(tmp_path, SAMPLES)
    computed = {
        "R1": "6.90",
        "R2": "7.50",
        "R3": "7.95",
        "R4": "7.46",
        "R5": "9.04",
        "G1": "66.7% of 3",
        "G2": "19.3 vs 12.3 days",
        "G3": "3.50",
        "G4": "5.00 vs 1.00",
        "G5": "0.0% vs 100.0%",
        "G6": "100.0%",
        "G7": "AL 100.0, SP 0.0; SP 0.0",
        "G8": "n/a",
    }
    for code, value in computed.items():
        assert cells(text, "## Reference items", code)[-2:] == [value, "no"], code
    assert len(re.findall(r"(?m)^\| [RG]\d \|", text)) == 13


@pytest.mark.parametrize(
    ("price", "computed", "match"),
    [("13224999.00", "13.22", "yes"), ("13225001.00", "13.23", "no")],
)
def test_match_uses_prd_precision(tmp_path: Path, price: str, computed: str, match: str) -> None:
    """A value matches when it rounds to what the PRD prints."""
    items = [SAMPLES["order_items"][0], f"o1|1|p1|s1|2017-11-05 00:00:00|{price}|0.00"]
    text = build(tmp_path, {**SAMPLES, "order_items": items})

    assert cells(text, "## Reference items", "R1")[-2:] == [computed, match]


def test_month_peak_ignores_small_months(tmp_path: Path) -> None:
    """A month with one late order does not beat a month with enough volume."""
    dates = "2017-03-01 10:00:00|||2017-03-05 10:00:00|2017-03-20 00:00:00"
    orders = [SAMPLES["orders"][0]]
    orders += [f"m{n}|c1|delivered|{dates}" for n in range(100)]
    orders.append("late|c1|delivered|2016-09-01 10:00:00|||2016-09-30 10:00:00|2016-09-05 00:00:00")
    text = build(tmp_path, {**SAMPLES, "orders": orders})

    assert cells(text, "## Reference items", "G8")[-2] == "2017-03"


def test_annex_c_hypotheses(tmp_path: Path) -> None:
    """All 18 hypotheses have computed counts and a verdict."""
    text = build(tmp_path, SAMPLES)
    heading = "## Annex C hypotheses"
    confirmed = {"H8", "H9", "H11", "H16", "H17"}
    for number in range(1, 19):
        code = f"H{number}"
        expected = "confirmed" if code in confirmed else "refuted"
        assert cells(text, heading, code)[-1] == expected, code
    computed = {
        "H1": "6 customer_id, 4 persons",
        "H3": "1 above one cent, 2 from one cent, 1 without item, 1 without payment",
        "H4": "2 null, 1 delivered",
        "H6": "delivered 4, canceled 1, shipped 1",
        "H7": "2016-09 to 2018-10, 2016 holds 16.7% of orders",
        "H12": "1 with none, 1 missing any",
        "H13": "pc_gamer (1 products)",
        "H15": "title 80%, message 80%",
        "H16": "1 of 2 prefixes with several points, 1 rows outside Brazil",
        "H18": "5 rows, 4 review_id, 1 orders with several reviews",
    }
    for code, value in computed.items():
        assert cells(text, heading, code)[-2] == value, code


def test_report_states_chosen_rules(tmp_path: Path) -> None:
    """The ambiguous rules are written next to the numbers they affect."""
    part = section(build(tmp_path, SAMPLES), "## Reference items")

    for phrase in ("calendar dates", "answer timestamp", "at least 100 delivered orders"):
        assert phrase in part


def test_revenue_and_status_evidence(tmp_path: Path) -> None:
    """Revenue reconciliation and the per status table add up."""
    text = build(tmp_path, SAMPLES)
    revenue, statuses = "### Official revenue", "### Order statuses"

    assert cells(text, revenue, "Paid on orders without items")[1] == "0.07"
    assert cells(text, revenue, "Items plus freight on orders without payment")[1] == "0.66"
    assert cells(text, revenue, "Paid minus items plus freight, orders with both")[1] == "0.10"
    assert cells(text, revenue, "Orders paid above items plus freight by over one cent")[1] == "1"
    assert cells(text, revenue, "credit_card")[1:] == ["4", "3.71"]
    delivered = ["4", "3", "3", "0", "0", "6.90", "0.39", "7.39"]
    assert cells(text, statuses, "delivered")[1:] == delivered
    assert cells(text, statuses, "shipped")[1:] == ["1", "0", "0", "1", "0", "n/a", "n/a", "0.07"]


def test_delay_review_window_and_address_evidence(tmp_path: Path) -> None:
    """The alternatives of the open definitions are counted side by side."""
    text = build(tmp_path, SAMPLES)
    delay, review = "### Delay basis", "### Review grain"

    assert cells(text, delay, "Late against the promised date")[1] == "1"
    assert cells(text, delay, "Late against the promised timestamp")[1] == "2"
    assert cells(text, delay, "Handed to the carrier after the shipping limit")[1] == "1"
    assert cells(text, delay, "Late on both bases")[1] == "1"
    latest = ["4", "3.50", "100.0%", "100.0%"]
    assert cells(text, review, "Latest answer (used above)")[1:] == latest
    assert cells(text, review, "Latest creation date")[1:] == ["4", "4.25", "0.0%", "n/a"]
    assert cells(text, review, "Every review row")[1:] == ["5", "3.60", "50.0%", "100.0%"]
    window = "### Analysis window"
    assert cells(text, window, "2017-11")[1:] == ["2", "2", "1", "3.50"]
    assert cells(text, window, "Inside 2017-01 to 2018-08")[1:] == ["4", "4", "1", "6.90"]
    assert cells(text, window, "Outside the window")[1:] == ["2", "0", "0", "0.60"]
    address = "### Customer address"
    assert cells(text, address, "Persons")[1] == "4"
    assert cells(text, address, "Persons with more than one CEP prefix")[1] == "2"
    assert cells(text, address, "Persons with more than one state")[1] == "1"
    assert cells(text, address, "Customer records with no coordinate for the prefix")[1] == "5"


def test_empty_universe_is_not_an_error(tmp_path: Path) -> None:
    """With no delivered order the delivery items are n/a."""
    orders = [SAMPLES["orders"][0], SAMPLES["orders"][5]]
    text = build(tmp_path, {**SAMPLES, "orders": orders})

    for code in ("G2", "G4", "G5", "G6", "G8"):
        assert "n/a" in cells(text, "## Reference items", code)[-2], code


def test_reference_report_is_identical_on_rerun(tmp_path: Path) -> None:
    """The versioned report changes only when the data changes."""
    first = build(tmp_path, SAMPLES)
    report = tmp_path / "perfil-bronze.md"

    profile.run(tmp_path / "bronze", tmp_path / "profile", report)

    assert report.read_text(encoding="utf-8") == first


def test_reference_sections_hold_no_row_values(tmp_path: Path) -> None:
    """No city, comment, date or CEP prefix of a row is written."""
    text = build(tmp_path, SAMPLES).split("\n## Reference items\n")[1]

    assert not re.search(r"\d{4}-\d{2}-\d{2}|hidden|secret|57000|99000", text)


def test_logs_reference_step(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """One terminal line reports the reference step."""
    caplog.set_level(logging.INFO, logger="pipeline.reference")
    build(tmp_path, SAMPLES)

    [message] = [r.getMessage() for r in caplog.records if r.name == "pipeline.reference"]
    pattern = r"step=reference items=13 matches=0 hypotheses=18 confirmed=5 duration=\d+\.\d\ds"
    assert re.fullmatch(pattern, message)
```

**Step 2:** Run `uv run pytest tests/test_reference.py`: every test fails, because the report has no reference section.

### Task 2: reference module

**Files:**
- Create: `pipeline/markdown.py`, `pipeline/reference.py`
- Modify: `pipeline/profile.py`

**Step 1:** Create `pipeline/markdown.py`:

```python
"""Markdown helpers shared by the report modules."""


def markdown_table(headers: list[str], rows: list[tuple[str | int, ...]]) -> list[str]:
    """Return the lines of a Markdown table, followed by a blank line.

    Args:
        headers: Column titles.
        rows: One tuple of cells per row.

    Returns:
        Markdown lines.
    """
    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    return [*lines, ""]
```

**Step 2:** Create `pipeline/reference.py`:

```python
"""Reference checks of PRD 2.2, annex C and annex G against the bronze layer.

The rules here only reproduce published numbers. They are not business definitions:
silver decides those after the pilot reads the report (PRD 8).
"""

import logging
import time
from decimal import Decimal
from typing import Any, NamedTuple

import duckdb

from pipeline.markdown import markdown_table

Number = int | float | Decimal
Row = tuple[Any, ...]  # DuckDB rows are heterogeneous

# Temporary views over the bronze views, created in this order.
VIEWS: dict[str, str] = {
    "ref_orders": """
        SELECT order_id, customer_id, order_status, order_approved_at AS approved,
            TRY_CAST(order_purchase_timestamp AS TIMESTAMP) AS purchased,
            TRY_CAST(order_delivered_carrier_date AS TIMESTAMP) AS carrier,
            TRY_CAST(order_delivered_customer_date AS TIMESTAMP) AS delivered,
            TRY_CAST(order_estimated_delivery_date AS TIMESTAMP) AS estimated
        FROM orders
    """,
    "ref_items": """
        SELECT order_id, TRY_CAST(price AS DECIMAL(18, 2)) AS price,
            TRY_CAST(freight_value AS DECIMAL(18, 2)) AS freight,
            TRY_CAST(shipping_limit_date AS TIMESTAMP) AS shipping_limit
        FROM order_items
    """,
    "ref_payments": """
        SELECT order_id, payment_type, TRY_CAST(payment_value AS DECIMAL(18, 2)) AS paid
        FROM order_payments
    """,
    "ref_reviews": """
        SELECT order_id, review_id, TRY_CAST(review_score AS INTEGER) AS score,
            TRY_CAST(review_creation_date AS TIMESTAMP) AS created,
            TRY_CAST(review_answer_timestamp AS TIMESTAMP) AS answered,
            review_comment_title AS title, review_comment_message AS message
        FROM order_reviews
    """,
    "order_totals": """
        SELECT o.order_id, o.order_status, i.items, i.price, i.freight,
            i.shipping_limit, i.limits, p.paid
        FROM ref_orders o
        LEFT JOIN (
            SELECT order_id, count(*) AS items, sum(price) AS price, sum(freight) AS freight,
                max(shipping_limit) AS shipping_limit,
                count(DISTINCT shipping_limit) AS limits
            FROM ref_items GROUP BY order_id
        ) i USING (order_id)
        LEFT JOIN (
            SELECT order_id, sum(paid) AS paid FROM ref_payments GROUP BY order_id
        ) p USING (order_id)
    """,
    "review_rules": """
        SELECT order_id,
            first(score ORDER BY answered DESC, created DESC, review_id DESC) AS latest_answer,
            first(score ORDER BY created DESC, answered DESC, review_id DESC) AS latest_creation,
            first(score ORDER BY answered, created, review_id) AS earliest_answer
        FROM ref_reviews GROUP BY order_id
    """,
    "delivered_orders": """
        SELECT o.order_id, c.customer_state,
            strftime(o.purchased, '%Y-%m') AS purchase_month,
            CAST(o.delivered AS DATE) > CAST(o.estimated AS DATE) AS late,
            o.delivered > o.estimated AS late_by_time,
            date_diff('day', CAST(o.purchased AS DATE), CAST(o.estimated AS DATE))
                AS promised_days,
            date_diff('day', CAST(o.purchased AS DATE), CAST(o.delivered AS DATE)) AS real_days,
            o.carrier > t.shipping_limit AS late_shipping,
            t.limits,
            r.latest_answer AS score
        FROM ref_orders o
        JOIN order_totals t USING (order_id)
        LEFT JOIN customers c USING (customer_id)
        LEFT JOIN review_rules r USING (order_id)
        WHERE o.order_status = 'delivered' AND o.delivered IS NOT NULL
    """,
}

# Printed under the reference table.
RULES_CHOSEN = (
    "Delivery and estimated dates are compared as calendar dates, not timestamps.",
    "The delivery universe is status delivered with a delivery date.",
    "The latest review of an order is the one with the greatest answer timestamp.",
    "G3 and R2 to R5 count every order status.",
    "G8 ranks purchase months by late share, among months with at least 100 delivered orders.",
    "G7 uses the customer state, with no minimum volume.",
    "Brazil is latitude -33.76 to 5.28 and longitude -73.99 to -28.84, an approximate box.",
    "An item matches when it rounds to the precision the PRD prints.",
)

STATUS_PRD = (
    "delivered 96,478, shipped 1,107, canceled 625, unavailable 609, invoiced 314, "
    "processing 301, created 5, approved 2"
)
UNTRANSLATED_PRD = "pc_gamer, portateis_cozinha_e_preparadores_de_alimentos (13 products)"

logger = logging.getLogger(__name__)


class Check(NamedTuple):
    """One published figure compared with bronze."""

    code: str
    subject: str
    rule: str
    expected: str
    computed: str
    holds: bool


def _all(con: duckdb.DuckDBPyConnection, query: str) -> list[Row]:
    """Return every row of a query."""
    return con.execute(query).fetchall()


def _one(con: duckdb.DuckDBPyConnection, query: str) -> Row:
    """Return the first row of a query that always has one."""
    return _all(con, query)[0]


def _listed(table: str, column: str) -> str:
    """Return a subquery with the values the profile is allowed to write."""
    return (
        "(SELECT valor FROM category_profile "
        f"WHERE tabela = '{table}' AND coluna = '{column}')"
    )


def _fixed(value: Number | None, decimals: int, suffix: str = "") -> str:
    """Format a number with fixed decimals, or n/a when there is none."""
    return "n/a" if value is None else f"{value:.{decimals}f}{suffix}"


def _percent(part: int, whole: int) -> str:
    """Format part of whole as a percentage with one decimal."""
    return _fixed(100 * part / whole if whole else None, 1, "%")


def _millions(value: Decimal | None) -> str:
    """Format an amount in millions of reais."""
    return _fixed(None if value is None else value / 1_000_000, 2)


def _equal(code: str, subject: str, rule: str, expected: str, computed: str) -> Check:
    """Build a check that holds when both texts are the same."""
    return Check(code, subject, rule, expected, computed, expected == computed)


def _mean_days(con: duckdb.DuckDBPyConnection) -> tuple[float | None, float | None]:
    """Return mean promised and real delivery days."""
    return _one(con, "SELECT avg(promised_days), avg(real_days) FROM delivered_orders")


def _revenue_checks(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return the five revenue totals of PRD 2.2."""
    totals = _one(
        con,
        """
        SELECT
            (SELECT sum(price) FROM order_totals WHERE order_status = 'delivered'),
            (SELECT sum(price) FROM ref_items),
            (SELECT sum(price + freight) FROM ref_items),
            (SELECT sum(paid) FROM ref_payments),
            (SELECT sum(paid) FROM ref_items JOIN ref_payments USING (order_id))
        """,
    )
    specs = (
        ("R1", "Item price, delivered orders", "Item price, status delivered", "13.22"),
        ("R2", "Item price, all orders", "Item price, every item", "13.59"),
        ("R3", "Item price plus freight", "Price plus freight, every item", "15.84"),
        ("R4", "Paid at the gateway", "Payment value, every payment", "16.01"),
        ("R5", "Items joined to payments", "Payment value after the direct join", "20.31"),
    )
    return [
        _equal(code, f"{name} (R$ millions)", rule, prd, _millions(total))
        for (code, name, rule, prd), total in zip(specs, totals, strict=True)
    ]


def _delivery_checks(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return G1 and G2."""
    total, on_time = _one(
        con, "SELECT count(*), count(*) FILTER (WHERE NOT late) FROM delivered_orders"
    )
    promised, real = _mean_days(con)
    return [
        _equal(
            "G1",
            "Delivered by the promised date",
            "Delivery date not after the estimated date, delivered orders with a date",
            "93.2% of 96,470",
            f"{_percent(on_time, total)} of {total:,}",
        ),
        _equal(
            "G2",
            "Mean promised vs real days",
            "Calendar days from purchase to estimated and to delivery date",
            "24.4 vs 12.5 days",
            f"{_fixed(promised, 1)} vs {_fixed(real, 1)} days",
        ),
    ]


def _score_checks(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return G3 to G6, on the latest score of each order."""
    overall = _one(con, "SELECT avg(latest_answer) FROM review_rules")[0]
    on_avg, late_avg, on_count, late_count, on_low, late_low = _one(
        con,
        """
        SELECT avg(score) FILTER (WHERE NOT late), avg(score) FILTER (WHERE late),
            count(score) FILTER (WHERE NOT late), count(score) FILTER (WHERE late),
            count(*) FILTER (WHERE NOT late AND score <= 2),
            count(*) FILTER (WHERE late AND score <= 2)
        FROM delivered_orders
        """,
    )
    return [
        _equal(
            "G3",
            "Mean score",
            "Latest score of every reviewed order",
            "4.09",
            _fixed(overall, 2),
        ),
        _equal(
            "G4",
            "Mean score, on time vs late",
            "Latest score, delivered orders",
            "4.29 vs 2.27",
            f"{_fixed(on_avg, 2)} vs {_fixed(late_avg, 2)}",
        ),
        _equal(
            "G5",
            "Score 1 or 2, on time vs late",
            "Share of reviewed delivered orders",
            "9.3% vs 62.4%",
            f"{_percent(on_low, on_count)} vs {_percent(late_low, late_count)}",
        ),
        _equal(
            "G6",
            "Score 1 or 2 coming from late orders",
            "Late share of delivered orders scored 1 or 2",
            "32.5%",
            _percent(late_low, on_low + late_low),
        ),
    ]


def _ranking_checks(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return G7 and G8."""
    states = _all(
        con,
        f"""
        SELECT customer_state, 100.0 * count(*) FILTER (WHERE late) / count(*) AS rate
        FROM delivered_orders
        WHERE customer_state IN {_listed("customers", "customer_state")}
        GROUP BY customer_state ORDER BY rate DESC, customer_state
        """,
    )
    months = _all(
        con,
        """
        SELECT purchase_month FROM delivered_orders
        GROUP BY purchase_month HAVING count(*) >= 100
        ORDER BY count(*) FILTER (WHERE late) / count(*) DESC, purchase_month
        LIMIT 3
        """,
    )
    top = ", ".join(f"{state} {_fixed(rate, 1)}" for state, rate in states[:3]) or "n/a"
    return [
        _equal(
            "G7",
            "States with the highest late share",
            "Top 3 by customer state, then SP",
            "AL 21.4, MA 17.4, SE 15.2; SP 4.5",
            f"{top}; SP {_fixed(dict(states).get('SP'), 1)}",
        ),
        _equal(
            "G8",
            "Peak months of delay",
            "3 purchase months with the highest late share",
            "2017-11, 2018-02, 2018-03",
            ", ".join(sorted(month for (month,) in months)) or "n/a",
        ),
    ]


def _money_hypotheses(con: duckdb.DuckDBPyConnection, revenue: list[Check]) -> list[Check]:
    """Return H1 to H3: person key, join explosion and paid vs items."""
    ids, persons = _one(
        con,
        "SELECT count(DISTINCT customer_id), count(DISTINCT customer_unique_id) FROM customers",
    )
    above, from_cent, no_item, no_payment = _one(
        con,
        """
        SELECT count(*) FILTER (WHERE abs(paid - price - freight) > 0.01),
            count(*) FILTER (WHERE abs(paid - price - freight) >= 0.01),
            count(*) FILTER (WHERE items IS NULL),
            count(*) FILTER (WHERE paid IS NULL)
        FROM order_totals
        """,
    )
    paid, joined = revenue[3].computed, revenue[4].computed
    return [
        _equal(
            "H1",
            "customers",
            "Distinct ids and persons",
            "99,441 customer_id, 96,096 persons",
            f"{ids:,} customer_id, {persons:,} persons",
        ),
        _equal(
            "H2",
            "items and payments",
            "R4 and R5",
            "16.01 becomes 20.31",
            f"{paid} becomes {joined}",
        ),
        _equal(
            "H3",
            "paid vs items",
            "Per order difference, missing sides",
            "303 above one cent, 576 from one cent, 775 without item, 1 without payment",
            f"{above:,} above one cent, {from_cent:,} from one cent, "
            f"{no_item:,} without item, {no_payment:,} without payment",
        ),
    ]


def _order_hypotheses(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return H4 to H9: order dates, statuses, period and promise."""
    nulls = {
        column: count
        for column, count in _all(
            con, "SELECT coluna, nulos FROM column_profile WHERE tabela = 'orders'"
        )
    }
    no_date = nulls["order_delivered_customer_date"]
    approved = nulls["order_approved_at"]
    delivered_no_date = _one(
        con,
        "SELECT count(*) FROM ref_orders "
        "WHERE order_status = 'delivered' AND delivered IS NULL",
    )[0]
    statuses = _all(
        con,
        "SELECT valor, linhas FROM category_profile "
        "WHERE tabela = 'orders' AND coluna = 'order_status' ORDER BY linhas DESC, valor",
    )
    first, last, in_2016, total = _one(
        con,
        """
        SELECT strftime(min(purchased), '%Y-%m'), strftime(max(purchased), '%Y-%m'),
            count(*) FILTER (WHERE year(purchased) = 2016), count(*)
        FROM ref_orders
        """,
    )
    dates = _one(
        con,
        """
        SELECT count(*) FROM column_profile
        WHERE tipo = 'TIMESTAMP' AND tabela IN ('orders', 'order_items', 'order_reviews')
            AND coluna IN ('order_purchase_timestamp', 'order_approved_at',
                'order_delivered_carrier_date', 'order_delivered_customer_date',
                'order_estimated_delivery_date', 'shipping_limit_date',
                'review_creation_date', 'review_answer_timestamp')
        """,
    )[0]
    promised, real = _mean_days(con)
    loose = promised is not None and real is not None and promised > real
    slack = None if promised is None or real is None else promised - real
    return [
        _equal(
            "H4",
            "orders delivery date",
            "Null dates, and those of delivered orders",
            "2,965 null, 8 delivered",
            f"{no_date:,} null, {delivered_no_date:,} delivered",
        ),
        Check(
            "H5",
            "orders approval date",
            "Null dates, to the nearest ten",
            "about 160",
            f"{approved:,}",
            round(approved, -1) == 160,
        ),
        _equal(
            "H6",
            "orders status",
            "Orders per status",
            STATUS_PRD,
            ", ".join(f"{name} {count:,}" for name, count in statuses) or "not listed",
        ),
        Check(
            "H7",
            "orders period",
            "First and last month, 2016 under 1%",
            "2016-09 to 2018-10, 2016 almost empty",
            f"{first} to {last}, 2016 holds {_percent(in_2016, total)} of orders",
            first == "2016-09" and last == "2018-10" and in_2016 * 100 < total,
        ),
        _equal(
            "H8",
            "date fields",
            "Date columns profiled as TIMESTAMP",
            "8 of 8",
            f"{dates} of 8",
        ),
        Check(
            "H9",
            "promised vs real",
            "Mean promised days above mean real days",
            "promise possibly loose",
            f"slack {_fixed(slack, 1)} days",
            loose,
        ),
    ]


def _catalog_hypotheses(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return H10 to H15: products, translation, freight and comments."""
    stats = {
        (table, column): (rows, nulls)
        for table, column, rows, nulls in _all(
            con, "SELECT tabela, coluna, linhas, nulos FROM column_profile"
        )
    }
    no_category = stats["products", "product_category_name"][1]
    typos = [
        name
        for name in ("product_name_lenght", "product_description_lenght")
        if ("products", name) in stats
    ]
    no_dims, some_dims = _one(
        con,
        """
        SELECT count(*) FILTER (WHERE product_weight_g IS NULL AND product_length_cm IS NULL
                AND product_height_cm IS NULL AND product_width_cm IS NULL),
            count(*) FILTER (WHERE product_weight_g IS NULL OR product_length_cm IS NULL
                OR product_height_cm IS NULL OR product_width_cm IS NULL)
        FROM products
        """,
    )
    untranslated = _all(
        con,
        f"""
        SELECT product_category_name, count(*) FROM products
        WHERE product_category_name IN {_listed("products", "product_category_name")}
            AND product_category_name NOT IN (
                SELECT product_category_name FROM category_translation
                WHERE product_category_name IS NOT NULL
            )
        GROUP BY 1 ORDER BY 1
        """,
    )
    names = ", ".join(name for name, _ in untranslated) or "none"
    free = _one(con, "SELECT count(*) FILTER (WHERE freight = 0) FROM ref_items")[0]
    title, message = (
        100 * nulls / rows if rows else None
        for rows, nulls in (
            stats["order_reviews", "review_comment_title"],
            stats["order_reviews", "review_comment_message"],
        )
    )
    return [
        Check(
            "H10",
            "products category",
            "Null category, to the nearest ten",
            "about 610",
            f"{no_category:,}",
            round(no_category, -1) == 610,
        ),
        _equal(
            "H11",
            "products column names",
            "Misspelled columns present",
            "2 of 2",
            f"{len(typos)} of 2",
        ),
        Check(
            "H12",
            "products dimensions",
            "All four of weight, length, height, width null",
            "2 products",
            f"{no_dims:,} with none, {some_dims:,} missing any",
            no_dims == 2,
        ),
        _equal(
            "H13",
            "category translation",
            "Categories without translation and their products",
            UNTRANSLATED_PRD,
            f"{names} ({sum(count for _, count in untranslated)} products)",
        ),
        _equal("H14", "items freight", "Items with freight zero", "383", f"{free:,}"),
        _equal(
            "H15",
            "review comments",
            "Null share, whole percent",
            "title 88%, message 59%",
            f"title {_fixed(title, 0, '%')}, message {_fixed(message, 0, '%')}",
        ),
    ]


def _source_hypotheses(con: duckdb.DuckDBPyConnection) -> list[Check]:
    """Return H16 to H18: coordinates, multiline comments and review grain."""
    several, prefixes = _one(
        con,
        """
        SELECT count(*) FILTER (WHERE points > 1), count(*)
        FROM (
            SELECT count(DISTINCT concat_ws(' ', geolocation_lat, geolocation_lng)) AS points
            FROM geolocation GROUP BY geolocation_zip_code_prefix
        )
        """,
    )
    outside = _one(
        con,
        """
        SELECT count(*) FILTER (
            WHERE NOT (lat BETWEEN -33.76 AND 5.28 AND lng BETWEEN -73.99 AND -28.84)
        )
        FROM (
            SELECT TRY_CAST(geolocation_lat AS DOUBLE) AS lat,
                TRY_CAST(geolocation_lng AS DOUBLE) AS lng
            FROM geolocation
        )
        """,
    )[0]
    multiline = _one(
        con,
        r"""
        SELECT count(*) FILTER (WHERE regexp_matches(concat_ws(' ', title, message), '[\r\n]'))
        FROM ref_reviews
        """,
    )[0]
    rows, ids, repeated = _one(
        con,
        """
        SELECT count(*), count(DISTINCT review_id),
            (SELECT count(*) FROM (
                SELECT order_id FROM ref_reviews GROUP BY order_id HAVING count(*) > 1
            ))
        FROM ref_reviews
        """,
    )
    return [
        Check(
            "H16",
            "geolocation",
            "Several points per prefix and points outside Brazil",
            "both exist",
            f"{several:,} of {prefixes:,} prefixes with several points, "
            f"{outside:,} rows outside Brazil",
            several > 0 and outside > 0,
        ),
        Check(
            "H17",
            "review file",
            "Reviews with a line break inside the text",
            "more lines than records",
            f"{multiline:,} reviews with line breaks",
            multiline > 0,
        ),
        _equal(
            "H18",
            "review grain",
            "Rows, distinct review_id, orders with several",
            "99,224 rows, 98,410 review_id, 547 orders with several reviews",
            f"{rows:,} rows, {ids:,} review_id, {repeated:,} orders with several reviews",
        ),
    ]


def _revenue_evidence(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return the reconciliation of items, freight and payments."""
    values = _one(
        con,
        """
        SELECT sum(price + freight), sum(paid),
            sum(paid) FILTER (WHERE items IS NULL),
            sum(price + freight) FILTER (WHERE paid IS NULL),
            sum(paid - price - freight),
            count(*) FILTER (WHERE paid - price - freight > 0.01),
            count(*) FILTER (WHERE price + freight - paid > 0.01)
        FROM order_totals
        """,
    )
    labels = (
        "Items plus freight",
        "Paid",
        "Paid on orders without items",
        "Items plus freight on orders without payment",
        "Paid minus items plus freight, orders with both",
        "Orders paid above items plus freight by over one cent",
        "Orders paid below items plus freight by over one cent",
    )
    cells = [*map(_millions, values[:5]), *values[5:]]
    types = _all(
        con,
        f"""
        SELECT payment_type, count(*), sum(paid) FROM ref_payments
        WHERE payment_type IN {_listed("order_payments", "payment_type")}
        GROUP BY payment_type ORDER BY count(*) DESC, payment_type
        """,
    )
    return [
        "### Official revenue",
        "",
        "Amounts in R$ millions. Revenue by status is under Order statuses.",
        "",
        *markdown_table(["Measure", "Value"], list(zip(labels, cells, strict=True))),
        *markdown_table(
            ["Payment type", "Transactions", "Paid"],
            [(name, count, _millions(paid)) for name, count, paid in types],
        ),
    ]


def _delay_evidence(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return the counts of the two delay bases."""
    values = _one(
        con,
        """
        SELECT count(*), count(*) FILTER (WHERE late), count(*) FILTER (WHERE late_by_time),
            count(late_shipping), count(*) FILTER (WHERE late_shipping),
            count(*) FILTER (WHERE late AND late_shipping),
            count(*) FILTER (WHERE late AND NOT late_shipping),
            count(*) FILTER (WHERE NOT late AND late_shipping),
            count(*) FILTER (WHERE limits > 1)
        FROM delivered_orders
        """,
    )
    labels = (
        "Delivered orders with a delivery date",
        "Late against the promised date",
        "Late against the promised timestamp",
        "With carrier date and shipping limit",
        "Handed to the carrier after the shipping limit",
        "Late on both bases",
        "Late on the promise only",
        "Late on the shipping limit only",
        "With more than one shipping limit",
    )
    return [
        "### Delay basis",
        "",
        "The shipping limit of an order is the latest limit among its items.",
        "",
        *markdown_table(["Measure", "Orders"], list(zip(labels, values, strict=True))),
    ]


def _status_evidence(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return volumes and amounts per order status."""
    rows = _all(
        con,
        f"""
        SELECT t.order_status, count(*), count(o.delivered), count(r.latest_answer),
            count(*) FILTER (WHERE t.items IS NULL), count(*) FILTER (WHERE t.paid IS NULL),
            sum(t.price), sum(t.freight), sum(t.paid)
        FROM order_totals t
        JOIN ref_orders o USING (order_id)
        LEFT JOIN review_rules r USING (order_id)
        WHERE t.order_status IN {_listed("orders", "order_status")}
        GROUP BY t.order_status ORDER BY count(*) DESC, t.order_status
        """,
    )
    headers = [
        "Status",
        "Orders",
        "With delivery date",
        "With review",
        "Without items",
        "Without payment",
        "Price",
        "Freight",
        "Paid",
    ]
    cells = [(*row[:6], *map(_millions, row[6:])) for row in rows]
    body = markdown_table(headers, cells) if rows else ["Not listed.", ""]
    return ["### Order statuses", "", "Amounts in R$ millions.", "", *body]


def _window_evidence(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return volumes per purchase month and around the suggested window."""
    measures = """
        count(*), count(*) FILTER (WHERE o.order_status = 'delivered'),
        count(*) FILTER (WHERE d.late), sum(t.price)
    """
    source = """
        FROM ref_orders o
        JOIN order_totals t USING (order_id)
        LEFT JOIN delivered_orders d USING (order_id)
    """
    month = "strftime(o.purchased, '%Y-%m')"
    months = _all(con, f"SELECT {month}, {measures} {source} GROUP BY 1 ORDER BY 1")
    totals = _all(
        con,
        f"""
        SELECT CASE WHEN {month} BETWEEN '2017-01' AND '2018-08'
                THEN 'Inside 2017-01 to 2018-08' ELSE 'Outside the window' END,
            {measures} {source} GROUP BY 1 ORDER BY 1
        """,
    )
    headers = ["Orders", "Delivered", "Late", "Price (R$ millions)"]
    return [
        "### Analysis window",
        "",
        *markdown_table(
            ["Window", *headers], [(*row[:4], _millions(row[4])) for row in totals]
        ),
        *markdown_table(["Month", *headers], [(*row[:4], _millions(row[4])) for row in months]),
    ]


def _review_evidence(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return review duplication and the score measures under each review rule."""
    values = _one(
        con,
        """
        SELECT
            (SELECT count(*) FROM (
                SELECT review_id FROM ref_reviews
                GROUP BY review_id HAVING count(DISTINCT order_id) > 1)),
            (SELECT count(*) FROM (
                SELECT order_id FROM ref_reviews GROUP BY order_id HAVING count(*) > 1)),
            (SELECT count(*) FROM (
                SELECT order_id FROM ref_reviews
                GROUP BY order_id HAVING count(DISTINCT score) > 1)),
            (SELECT count(*) FROM (
                SELECT order_id FROM (
                    SELECT order_id, created,
                        max(created) OVER (PARTITION BY order_id) AS newest
                    FROM ref_reviews)
                WHERE created = newest GROUP BY order_id HAVING count(*) > 1)),
            (SELECT count(*) FROM ref_orders
                WHERE order_id NOT IN (
                    SELECT order_id FROM ref_reviews WHERE order_id IS NOT NULL))
        """,
    )
    labels = (
        "Review ids used on more than one order",
        "Orders with several reviews",
        "Orders whose reviews disagree on the score",
        "Orders with a tie on the latest creation date",
        "Orders without review",
    )
    rules = (
        ("Latest answer (used above)", "SELECT order_id, latest_answer AS s FROM review_rules"),
        ("Latest creation date", "SELECT order_id, latest_creation AS s FROM review_rules"),
        ("Earliest answer", "SELECT order_id, earliest_answer AS s FROM review_rules"),
        ("Every review row", "SELECT order_id, score AS s FROM ref_reviews"),
    )
    scores: list[tuple[str | int, ...]] = []
    for label, source in rules:
        total, mean, late_low, late_total, low = _one(
            con,
            f"""
            SELECT count(r.s), avg(r.s),
                count(*) FILTER (WHERE d.late AND r.s <= 2),
                count(r.s) FILTER (WHERE d.late),
                count(*) FILTER (WHERE d.late IS NOT NULL AND r.s <= 2)
            FROM ({source}) r LEFT JOIN delivered_orders d USING (order_id)
            """,
        )
        shares = (_percent(late_low, late_total), _percent(late_low, low))
        scores.append((label, total, _fixed(mean, 2), *shares))
    headers = ["Rule", "Scores", "Mean", "1 or 2 among late", "1 or 2 coming from late"]
    return [
        "### Review grain",
        "",
        *markdown_table(["Measure", "Count"], list(zip(labels, values, strict=True))),
        *markdown_table(headers, scores),
    ]


def _address_evidence(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return how many persons have more than one address."""
    values = _one(
        con,
        """
        SELECT count(*), count(*) FILTER (WHERE orders > 1),
            count(*) FILTER (WHERE prefixes > 1), count(*) FILTER (WHERE cities > 1),
            count(*) FILTER (WHERE states > 1)
        FROM (
            SELECT count(*) AS orders,
                count(DISTINCT customer_zip_code_prefix) AS prefixes,
                count(DISTINCT customer_city) AS cities,
                count(DISTINCT customer_state) AS states
            FROM customers GROUP BY customer_unique_id
        )
        """,
    )
    unmatched = _one(
        con,
        """
        SELECT count(*) FROM customers
        WHERE customer_zip_code_prefix NOT IN (
            SELECT geolocation_zip_code_prefix FROM geolocation
            WHERE geolocation_zip_code_prefix IS NOT NULL
        )
        """,
    )[0]
    labels = (
        "Persons",
        "Persons with more than one customer record",
        "Persons with more than one CEP prefix",
        "Persons with more than one city",
        "Persons with more than one state",
        "Customer records with no coordinate for the prefix",
    )
    rows = list(zip(labels, (*values, unmatched), strict=True))
    return ["### Customer address", "", *markdown_table(["Measure", "Count"], rows)]


def _check_section(
    title: str, headers: list[str], checks: list[Check], verdicts: tuple[str, str]
) -> list[str]:
    """Return one comparison table; verdicts are the texts for true and false."""
    rows: list[tuple[str | int, ...]] = [
        (c.code, c.subject, c.rule, c.expected, c.computed, verdicts[0 if c.holds else 1])
        for c in checks
    ]
    return [f"## {title}", "", *markdown_table(headers, rows)]


def report_lines(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Compare the PRD figures with bronze and return the report sections.

    Args:
        con: Connection with the bronze views, `column_profile` and `category_profile`.

    Returns:
        Markdown lines. A divergence is written in the tables and never raised.
    """
    started = time.perf_counter()
    for name, query in VIEWS.items():
        con.execute(f"CREATE OR REPLACE TEMP VIEW {name} AS {query}")
    revenue = _revenue_checks(con)
    items = [*revenue, *_delivery_checks(con), *_score_checks(con), *_ranking_checks(con)]
    hypotheses = [
        *_money_hypotheses(con, revenue),
        *_order_hypotheses(con),
        *_catalog_hypotheses(con),
        *_source_hypotheses(con),
    ]
    lines = _check_section(
        "Reference items",
        ["ID", "Measure", "Rule", "PRD", "Computed", "Match"],
        items,
        ("yes", "no"),
    )
    lines += ["Rules chosen where the PRD leaves room. They are not business definitions:", ""]
    lines += [*(f"- {rule}" for rule in RULES_CHOSEN), ""]
    lines += _check_section(
        "Annex C hypotheses",
        ["ID", "Table", "Rule", "PRD hypothesis", "Computed", "Verdict"],
        hypotheses,
        ("confirmed", "refuted"),
    )
    lines += ["## Evidence for the open definitions", ""]
    for evidence in (
        _revenue_evidence,
        _delay_evidence,
        _status_evidence,
        _window_evidence,
        _review_evidence,
        _address_evidence,
    ):
        lines += evidence(con)
    logger.info(
        "step=reference items=%d matches=%d hypotheses=%d confirmed=%d duration=%.2fs",
        len(items),
        sum(check.holds for check in items),
        len(hypotheses),
        sum(check.holds for check in hypotheses),
        time.perf_counter() - started,
    )
    return lines
```

**Step 3:** In `pipeline/profile.py`: add `from pipeline import reference` and `from pipeline.markdown import markdown_table`; delete `_markdown_table` and call `markdown_table` in its three places; in `render_report`, after the loop over `SOURCES`, add `lines += reference.report_lines(con)`, and extend its docstring with "and the PRD reference checks".

**Step 4:** Run `uv run pytest`, `uv run ruff format .`, `uv run ruff check .`, `uv run ruff format --check .`: all pass.

### Task 3: real data and evidence

**Step 1:** Run the pipeline twice and compare the report:

```bash
set -e
uv run python run.py
first=$(sha256sum docs/perfil-bronze.md)
uv run python run.py
test "$first" = "$(sha256sum docs/perfil-bronze.md)"
test "$(grep -cE '^\| [RG][0-9] \|' docs/perfil-bronze.md)" -eq 13
test "$(grep -cE '^\| H[0-9]+ \|' docs/perfil-bronze.md)" -eq 18
```

**Step 2:** Compare with the planning check. Expected: `step=reference items=13 matches=13 hypotheses=18 confirmed=18`, and in the evidence: 8,711 of 96,469 orders handed to the carrier after the shipping limit; 768 orders without review; 202 orders whose reviews disagree; 156 ties on the creation date; 2,997 persons with several records, 250 with several CEP prefixes, 39 with several states; 278 customer records with no coordinate.

A different number is not a run failure. Check the code against the rule table in Objective and fix only a coding error. **Never change a rule or a tolerance to force a match.** If the code follows the rule, leave the `no` or `refuted` in the report and record an `environment` note with both numbers.

**Step 3:** Check the report for row values: `grep -nE '[0-9a-f]{32}|@|[0-9]{4}-[0-9]{2}-[0-9]{2}' docs/perfil-bronze.md` prints nothing (grep exit 1). If it prints, record an `incident` (section and kind of value, never the value) and a `resume` note and stop: the report must not be committed.

**Step 4:** `git status --porcelain --untracked-files=all` lists no `.parquet` or `.csv` file.

**Step 5:** Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Fill `## Execution evidence` with the results, the `step=reference` log line and the outcome of Step 2. In `## Execution notes` add a `decision` entry (reference rules live in `pipeline/reference.py`, apart from the profile and from silver; `reference.py` and `markdown.py` are not in the PRD 7.3 layout; the eight chosen rules of Objective) and an `out-of-scope` entry (`docs/memory/global/system-patterns.md` does not list the two modules; updating `global/` needs the pilot's approval).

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

- 2026-12-28 — deviation — `ruff format` rejoined three wrapped expressions in the planned `pipeline/reference.py` listing (no behaviour change), and `test_reference_report_is_identical_on_rerun` already passed before the implementation, so the red step was 11 of 12 new tests, not all. Rules, tolerances, sections and row labels are as planned. → no promotion
- 2026-12-28 — environment — Two tests of `tests/test_scaffold.py` use Git ignore rules, so a copy of the project without a repository fails them; after `git init` the clean copy passed all 39. → no promotion
- 2026-12-28 — decision — The reference rules live in `pipeline/reference.py`, apart from the structural profile and from silver: they only reproduce published numbers. `reference.py` and `markdown.py` are not in the PRD 7.3 layout. The eight rules chosen where the PRD is ambiguous are those of § Objective and are printed in the report. → no promotion
- 2026-12-28 — out-of-scope — `docs/memory/global/system-patterns.md` does not list `pipeline/reference.py` and `pipeline/markdown.py`; updating `global/` needs the pilot's approval. → suggested task

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest tests/test_reference.py` (red) and `uv run pytest`
- `uv run ruff format .`, `uv run ruff check .`, `uv run ruff format --check .`
- `uv run python run.py` twice on the real data, with the row counts of Task 3 Step 1
- `grep -nE '[0-9a-f]{32}|@|[0-9]{4}-[0-9]{2}-[0-9]{2}' docs/perfil-bronze.md` and `git status --porcelain --untracked-files=all`
- Epic check on a clean copy of the project: `uv sync`, `uv run python run.py`, an independent record count with the standard `csv` module, `uv run pytest`

**Test results:**

- pytest: 39 passed, 0 failed (9 bronze, 9 profile, 12 reference, 9 scaffold). Red first: 11 new tests failed because the report had no reference section.
- Ruff check and format check: clean.
- The planned code ran on DuckDB 2.0.1 without changes to any statement.
- Real data: same report bytes on the second run; 13 reference rows and 18 hypothesis rows; step=reference items=13 matches=13 hypotheses=18 confirmed=18 duration=3.30s. Planning check reproduced: 13 of 13 match, 18 of 18 confirmed, and in the evidence 8,711 of 96,469 orders handed to the carrier late, 768 orders without review, 202 with disagreeing reviews, 156 creation date ties, 2,997 persons with several records, 250 with several CEP prefixes, 39 with several states, 278 customer records without coordinate.
- Leak checks: pattern grep found nothing (exit 1); the new sections were read once and hold counts, totals, months and category values only. Git sees no `.parquet` or `.csv` file.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: feature/fj-004-reference-checks (uncommitted)
  - Command: `uv run python run.py` (DuckDB 2.0.1), clean copy check, `sha256sum -c` on `data/raw`
  - Summary: the clean copy wrote 9 bronze Parquet files, all source columns text plus `_ingested_at` and `_source_file`, 1,550,922 records equal to the `csv` module count per file; 52 columns, 17 keys and 334 category values profiled; its report is byte identical to the versioned one. Raw files unchanged (9 checksums OK).
  - Raw output: session scratchpad only (temporary); the versioned result is `docs/perfil-bronze.md`.

## Delivery summary

Phase 1 is closed. `pipeline/reference.py` (`report_lines(con)`) appends to `docs/perfil-bronze.md` the 13 reference items, the 18 annex C hypotheses with a verdict and six subsections of counts for the open definitions, without recommending or deciding any. All 13 items match the PRD and all 18 hypotheses are confirmed. H9 is confirmed only as slack (promised minus real days); that the slack hides operational delay is not testable from this check. The six acceptance criteria of epic fj-E01 are met on the real data. Delivery entry: `ledger/deliveries/2026-12-28-fj-004-reference-checks.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 39 passed; `uv run ruff check .` and `uv run ruff format --check .` clean. Real-data run by the agent on 2026-12-28: 13 of 13 match, 18 of 18 confirmed, same report bytes on rerun, leak grep empty; clean copy run gave 9 bronze files, 1,550,922 records and the same report; raw checksums unchanged.
- **Notes promoted:** deviation (format-only change, one test not red) → no promotion; environment (scaffold tests need a repository) → no promotion; decision (reference rules apart from the profile) → no promotion (easy to reverse); out-of-scope (`system-patterns.md` does not list the two modules) → suggested task, needs pilot approval.
- **Learnings and decisions:** none.
- **Idea Bank:** I1 → Done
