"""Acceptance tests for the logistics tab, on synthetic gold."""

import json
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree

import painel_dom
import pytest
import test_gold
from test_painel import assert_value, brazilian, card, control, part, rendered, where
from test_painel_confiabilidade import block, cells, indicator, subtitle

from pipeline import painel

pytestmark = painel_dom.needs_chrome

TAB = "aba=logistica"
HASHES = ["", "de=2017-03&ate=2017-03", "uf=SP", "status=delivered", "status=canceled"]
# Filters with deliveries, for the delivery blocks.
DELIVERED_HASHES = ["", "de=2017-03&ate=2017-03", "uf=SP", "status=delivered"]
CARDS = ("pedidos_entregues", "taxa_no_prazo", "prazo_real", "prazo_prometido")
MONTH_LABELS = {"2017-02": "fev/17", "2017-03": "mar/17"}
DELIVERED = "Só pedidos entregues com data de entrega."
DELIVERY_BLOCKS = ("atraso_mensal", "no_prazo", "atraso_estados", "prazos_mensal")

# Two delivered orders of February, one on time and one late, one more on time (a tie of
# states without delay) and a shipped one in a state without any delivery.
# (order, state, status, purchase date, delivery date or "", promised date)
EXTRA_ORDERS = [
    ("b1", "MG", "delivered", "2017-02-05", "2017-02-10 00:00:00", "2017-02-20"),
    ("b2", "SP", "delivered", "2017-02-06", "2017-02-25 00:00:00", "2017-02-15"),
    ("b3", "BA", "delivered", "2017-02-07", "2017-02-12 00:00:00", "2017-02-20"),
    ("b4", "GO", "shipped", "2017-02-08", "", "2017-02-20"),
]
EXTRA_ROWS = {
    "orders": [
        f"{order}|c{order}|{status}|{bought} 10:00:00|||{got}|{promised} 00:00:00"
        for order, _, status, bought, got, promised in EXTRA_ORDERS
    ],
    "customers": [f"c{order}|u{order}|01000|city {order}|{uf}" for order, uf, *_ in EXTRA_ORDERS],
    "order_items": [
        f"{order}|1|p1|s1|2017-02-20 00:00:00|10.00|1.00" for order, *_ in EXTRA_ORDERS
    ],
    "order_payments": [f"{order}|1|boleto|1|11.00" for order, *_ in EXTRA_ORDERS],
}
SAMPLES = test_gold.DELIVERY | {
    table: [*test_gold.DELIVERY[table], *rows] for table, rows in EXTRA_ROWS.items()
}


@pytest.fixture(scope="module")
def gold_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gold built once from the delivery rows."""
    return test_gold.build(tmp_path_factory.mktemp("logistica"), SAMPLES)


@pytest.fixture(scope="module")
def page(gold_dir: Path) -> Path:
    """Panel written beside the synthetic gold, never over the versioned one."""
    output = gold_dir.parent / "index.html"
    painel.run(gold_dir, output)
    return output


def opened(page: Path, fragment: str = "") -> ElementTree.Element:
    """Return the logistics tab under the filters of a hash."""
    return rendered(page, f"{TAB}&{fragment}" if fragment else TAB)


def delivery(gold_dir: Path, condition: str) -> dict[str, D | float | None]:
    """Return the delivery figures straight from gold."""
    ((delivered, on_time, days_late, promised, real),) = painel_dom.query(
        gold_dir,
        "SELECT coalesce(sum(pedidos_entregues), 0), coalesce(sum(entregues_no_prazo), 0), "
        "coalesce(sum(soma_dias_atraso), 0), coalesce(sum(soma_prazo_prometido), 0), "
        f"coalesce(sum(soma_prazo_real), 0) FROM gold_entrega_promessa WHERE {condition}",
    )
    late = delivered - on_time

    def over(dividend: int, divisor: int) -> float | None:
        return float(dividend) / float(divisor) if divisor else None

    return {
        "pedidos_entregues": D(delivered),
        "no_prazo": on_time,
        "atrasados": late,
        "taxa_no_prazo": over(on_time, delivered),
        "atraso_medio": over(days_late, late),
        "prazo_prometido": over(promised, delivered),
        "prazo_real": over(real, delivered),
        "folga": over(promised - real, delivered),
    }


def one_decimal(value: float) -> str:
    """Format with one decimal as the page does, halves away from zero."""
    return brazilian(D(str(value)).quantize(D("0.1"), ROUND_HALF_UP), 1)


def chart(root: ElementTree.Element, name: str) -> dict:
    """Return what one chart hands to Plotly."""
    found = root.find(f".//*[@data-chart-name='{name}']")
    assert found is not None, name
    return json.loads(found.get("data-chart"))


def test_logistics_is_in_the_menu_with_its_blocks(page: Path) -> None:
    """After sales and before reliability, with its filters, cards and blocks in order."""
    root = opened(page)

    titles = [painel_dom.text(link) for link in root.find(".//nav").findall("a")]
    assert titles.index("Vendas") < titles.index("Logística") < titles.index("Confiabilidade")
    assert painel_dom.text(root.find(".//h1")) == "Logística"
    for name in ("de", "ate", "uf", "status"):
        assert control(root, name).get("data-value") == ""
    hidden = [e for e in root.iter("label") if e.get("hidden") is not None]
    assert len(hidden) == 2
    assert [a.get("data-metric") for a in root.iter("article")] == list(CARDS)
    assert [
        (section.get("data-block"), section.get("class")) for section in root.iter("section")
    ] == [
        ("atraso_mensal", "bloco bloco-wide"),
        ("no_prazo", "bloco bloco-narrow"),
        ("atraso_estados", "bloco bloco-half"),
        ("prazos_mensal", "bloco bloco-half"),
        ("pedidos_status", "bloco bloco-half"),
        ("cobertura", "bloco bloco-half"),
    ]
    for metric in CARDS:
        assert DELIVERED in painel_dom.text(card(root, metric))
    for name in DELIVERY_BLOCKS:
        assert DELIVERED in subtitle(root, name)


@pytest.mark.parametrize("fragment", HASHES)
def test_logistics_cards_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Each card is the direct query on gold under the same filters."""
    expected = delivery(gold_dir, where(fragment))

    root = opened(page, fragment)

    for metric in CARDS:
        assert_value(card(root, metric), expected[metric])


def test_logistics_variation_uses_the_previous_period(gold_dir: Path, page: Path) -> None:
    """March against February: relative for counts and days, in points for the rate."""
    current = delivery(gold_dir, where("de=2017-03&ate=2017-03"))
    previous = delivery(gold_dir, where("de=2017-02&ate=2017-02"))

    root = opened(page, "de=2017-03&ate=2017-03")

    for metric in CARDS:
        now, before = float(current[metric]), float(previous[metric])
        element = card(root, metric)
        shown = painel_dom.text(part(element, "card-variation"))
        if metric == "taxa_no_prazo":
            change, unit = now - before, " p.p."
        else:
            change, unit = now / before - 1, "%"
        assert float(element.get("data-variation")) == pytest.approx(change)
        arrow = "▲" if change >= 0 else "▼"
        assert shown == f"{arrow} {brazilian(abs(change) * 100, 1)}{unit} vs. período anterior"


def test_status_without_deliveries_shows_no_rate(page: Path) -> None:
    """Zero orders, no rate, empty charts and tables, and no error."""
    root = opened(page, "status=canceled")

    assert card(root, "pedidos_entregues").get("data-value") == "0"
    assert painel_dom.text(part(card(root, "pedidos_entregues"), "valor")) == "0"
    for metric in ("taxa_no_prazo", "prazo_real", "prazo_prometido"):
        assert card(root, metric).get("data-value") == ""
        assert painel_dom.text(part(card(root, metric), "valor")) == "—"
    for name in ("atraso_mensal", "no_prazo", "prazos_mensal"):
        assert chart(root, name)["x"] == []
    for name in DELIVERY_BLOCKS:
        assert "Sem dados para este filtro." in painel_dom.text(block(root, name))
    assert root.find(".//table[@data-table='atraso_estados']") is None
    for name in ("atraso_medio", "folga"):
        assert indicator(root, name).get("data-value") == ""
        assert painel_dom.text(indicator(root, name)) == "—"


@pytest.mark.parametrize("fragment", DELIVERED_HASHES)
def test_delivery_blocks_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Late rate by month, on time against late, average delay, both deadlines and slack."""
    expected = delivery(gold_dir, where(fragment))
    months = [
        month
        for (month,) in painel_dom.query(
            gold_dir,
            f"SELECT DISTINCT ano_mes FROM gold_vendas WHERE {where(fragment, ('periodo',))} "
            "ORDER BY 1",
        )
    ]
    by_month = [
        delivery(gold_dir, f"{where(fragment)} AND ano_mes = '{month}'") for month in months
    ]

    root = opened(page, fragment)

    labels = [MONTH_LABELS[month] for month in months]
    late = chart(root, "atraso_mensal")
    assert late["x"] == labels
    assert late["series"][0]["values"] == [
        None if row["taxa_no_prazo"] is None else pytest.approx(1 - row["taxa_no_prazo"])
        for row in by_month
    ]
    donut = chart(root, "no_prazo")
    assert donut["x"] == ["No prazo", "Atrasado"]
    assert donut["series"][0]["values"] == [expected["no_prazo"], expected["atrasados"]]
    deadlines = chart(root, "prazos_mensal")
    assert deadlines["x"] == labels
    assert [series["name"] for series in deadlines["series"]] == ["Prometido", "Real"]
    for series, column in zip(deadlines["series"], ("prazo_prometido", "prazo_real"), strict=True):
        assert series["values"] == [
            None if row[column] is None else pytest.approx(row[column]) for row in by_month
        ]
    for name, sentence in (
        ("atraso_medio", "Atraso médio dos pedidos atrasados: "),
        ("folga", "Folga média: "),
    ):
        element = indicator(root, name)
        assert_value(element, expected[name])
        shown = "—" if expected[name] is None else f"{one_decimal(expected[name])} dias"
        assert painel_dom.text(element) == shown
        holder = "no_prazo" if name == "atraso_medio" else "prazos_mensal"
        assert f"{sentence}{shown}." in painel_dom.text(block(root, holder))


@pytest.mark.parametrize("fragment", DELIVERED_HASHES)
def test_delay_by_state_is_ranked(gold_dir: Path, page: Path, fragment: str) -> None:
    """States with deliveries only, highest late rate first, ties by state."""
    expected = painel_dom.query(
        gold_dir,
        "SELECT uf, sum(pedidos_entregues - entregues_no_prazo) / sum(pedidos_entregues) "
        "AS taxa, sum(pedidos_entregues - entregues_no_prazo), sum(pedidos_entregues) "
        f"FROM gold_entrega_promessa WHERE {where(fragment)} "
        "GROUP BY uf HAVING sum(pedidos_entregues) > 0 ORDER BY taxa DESC, uf",
    )

    rows = cells(opened(page, fragment), "atraso_estados")

    assert expected
    assert [
        (row["uf"], float(row["taxa_atraso"]), int(row["atrasados"]), int(row["pedidos_entregues"]))
        for row in rows
    ] == [(uf, pytest.approx(rate), late, total) for uf, rate, late, total in expected]


@pytest.mark.parametrize("fragment", HASHES)
def test_orders_by_status_ignores_the_status_filter(
    gold_dir: Path, page: Path, fragment: str
) -> None:
    """Every status, most orders first, with the block saying so."""
    expected = painel_dom.query(
        gold_dir,
        "SELECT status, sum(pedidos) AS total FROM gold_vendas "
        f"WHERE {where(fragment, ('periodo', 'uf'))} GROUP BY status ORDER BY total DESC, status",
    )
    names = {"delivered": "Entregue", "shipped": "Enviado", "canceled": "Cancelado"}

    root = opened(page, fragment)

    bars = chart(root, "pedidos_status")
    assert len(expected) > 1
    assert bars["x"] == [names[status] for status, _ in expected]
    assert bars["series"][0]["values"] == [total for _, total in expected]
    assert subtitle(root, "pedidos_status") == (
        "Todos os status, inclusive cancelados e indisponíveis."
    )
    notes = block(root, "pedidos_status").findall("p[@class='nota-filtro']")
    assert [painel_dom.text(note) for note in notes] == (
        ["Não responde ao filtro: Status."] if "status=" in fragment else []
    )


@pytest.mark.parametrize("fragment", HASHES)
def test_coverage_equals_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Cities, told apart by state, and states with at least one order of the filter."""
    ((cities, states),) = painel_dom.query(
        gold_dir,
        "SELECT count(DISTINCT (uf, cidade)), count(DISTINCT uf) FROM gold_vendas_cidade "
        f"WHERE {where(fragment)}",
    )

    root = opened(page, fragment)

    assert cities > 0
    for name, value in (("cidades", cities), ("estados", states)):
        assert indicator(root, name).get("data-value") == str(value)
        assert painel_dom.text(indicator(root, name)) == str(value)
    shown = painel_dom.text(block(root, "cobertura"))
    assert "Cidades atendidas" in shown and "Estados atendidos" in shown
    assert subtitle(root, "cobertura") == "Com ao menos um pedido no filtro escolhido."


def test_logistics_fits_the_phone_width(page: Path) -> None:
    """One column and no horizontal scroll at 390 px."""
    body = painel_dom.dump_phone(page, TAB)

    assert int(body.get("data-scroll-width")) <= int(body.get("data-client-width"))
    assert body.get("data-columns") == "1"
