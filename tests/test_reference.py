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
