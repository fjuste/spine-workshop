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
    return f"(SELECT valor FROM category_profile WHERE tabela = '{table}' AND coluna = '{column}')"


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
        "SELECT count(*) FROM ref_orders WHERE order_status = 'delivered' AND delivered IS NULL",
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
        *markdown_table(["Window", *headers], [(*row[:4], _millions(row[4])) for row in totals]),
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
