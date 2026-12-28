"""Acceptance tests for the customers and sellers tab, on synthetic gold."""

import json
import math
from pathlib import Path
from xml.etree import ElementTree

import painel_dom
import pytest
import test_gold
from test_painel import assert_value, brazilian, card, control, part, rendered, where
from test_painel_confiabilidade import block, cells, subtitle
from test_painel_logistica import chart

from pipeline import painel

pytestmark = painel_dom.needs_chrome

TAB = "aba=clientes"
# MG is the first seller state of the map; only canceled orders reach MG buyers and AM sellers.
HASHES = [
    "",
    "de=2017-02&ate=2017-02",
    "uf=SP",
    "status=canceled",
    "uf_vendedor=MG",
    "uf=MG",
    "uf_vendedor=AM",
]
CARDS = ("clientes", "vendedores", "cidades", "estados")
BLOCKS = ("mapa_clientes", "mapa_vendedores", "estados_clientes", "estados_vendedores")
# metric -> (row type of gold_mapa, the only filter it answers)
PEOPLE = {"clientes": ("cliente", "uf"), "vendedores": ("vendedor", "uf_vendedor")}
NOTES = {
    "clientes": "Pessoas com venda válida em todo o período de análise.",
    "vendedores": "Vendedores com venda válida em todo o período de análise.",
    "cidades": "Cidades de entrega dos pedidos do filtro.",
    "estados": "Estados de entrega dos pedidos do filtro.",
}
IGNORED = "Não responde ao filtro: "
EMPTY = "Sem dados para este filtro."
# West, south, east and north ends of mainland Brazil, in degrees.
BRAZIL = (-73.99, -33.75, -34.79, 5.27)
# Makes each map about as wide as on a phone, in the 1366 px window of the dump.
NARROW = """
document.querySelector('main').style.maxWidth = '390px';
document.head.append(Vivalar.el('style', {}, '.grade > .bloco { grid-column: 1 / -1; }'));
window.dispatchEvent(new HashChangeEvent('hashchange'));
"""

# One canceled order: a new customer in MG buying from a new seller in AM.
EXTRA_ROWS = {
    "orders": ["x1|cx1|canceled|2017-02-05 10:00:00||||2017-02-28 00:00:00"],
    "customers": ["cx1|ux1|39000|city x|MG"],
    "order_items": ["x1|1|p00|sx|2017-02-20 00:00:00|10.00|1.00"],
    "order_payments": ["x1|1|boleto|1|11.00"],
    "sellers": ["sx|69000|town|AM"],
}
SAMPLES = painel_dom.PANEL_SAMPLES | {
    table: [*painel_dom.PANEL_SAMPLES[table], *rows] for table, rows in EXTRA_ROWS.items()
}


@pytest.fixture(scope="module")
def gold_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gold built once from the panel rows and the canceled order."""
    return test_gold.build(tmp_path_factory.mktemp("clientes"), SAMPLES)


@pytest.fixture(scope="module")
def page(gold_dir: Path) -> Path:
    """Panel written beside the synthetic gold, never over the versioned one."""
    output = gold_dir.parent / "index.html"
    painel.run(gold_dir, output)
    return output


def opened(page: Path, fragment: str = "") -> ElementTree.Element:
    """Return the customers tab under the filters of a hash."""
    return rendered(page, f"{TAB}&{fragment}" if fragment else TAB)


def mapped(fragment: str, metric: str) -> str:
    """Return the gold_mapa condition of the people of one card under a hash."""
    kind, name = PEOPLE[metric]
    # The state of a seller row is the seller's own.
    return f"tipo = '{kind}' AND {where(fragment, (name,)).replace('uf_vendedor', 'uf')}"


def people(gold_dir: Path, fragment: str, metric: str) -> int:
    """Return the number of customers or sellers straight from gold."""
    ((total,),) = painel_dom.query(
        gold_dir,
        f"SELECT coalesce(sum(quantidade), 0) FROM gold_mapa WHERE {mapped(fragment, metric)}",
    )
    return total


def coverage(gold_dir: Path, fragment: str) -> dict[str, int]:
    """Return the cities and states served straight from gold."""
    ((cities, states),) = painel_dom.query(
        gold_dir,
        "SELECT count(DISTINCT (uf, cidade)), count(DISTINCT uf) FROM gold_vendas_cidade "
        f"WHERE {where(fragment)}",
    )
    return {"cidades": cities, "estados": states}


def notes(element: ElementTree.Element) -> list[str]:
    """Return the filter notes of a card or block."""
    return [painel_dom.text(note) for note in element.findall("p[@class='nota-filtro']")]


def test_customers_is_in_the_menu_with_its_blocks(page: Path) -> None:
    """After sales and before logistics, with its filters, cards and blocks in order."""
    root = opened(page)

    titles = [painel_dom.text(link) for link in root.find(".//nav").findall("a")]
    order = [titles.index(name) for name in ("Vendas", "Clientes e vendedores", "Logística")]
    assert order == sorted(order)
    assert painel_dom.text(root.find(".//h1")) == "Clientes e vendedores"
    for name in ("de", "ate", "uf", "status", "uf_vendedor"):
        assert control(root, name).get("data-value") == ""
    assert len([e for e in root.iter("label") if e.get("hidden") is not None]) == 1
    assert [a.get("data-metric") for a in root.iter("article")] == list(CARDS)
    assert [
        (section.get("data-block"), section.get("class")) for section in root.iter("section")
    ] == [(name, "bloco bloco-half") for name in BLOCKS]
    points = "Um ponto por prefixo de CEP, todo o período, vendas válidas."
    for name in BLOCKS[:2]:
        assert subtitle(root, name) == points
    assert subtitle(root, "estados_clientes") == "Estado do endereço da última compra."
    assert subtitle(root, "estados_vendedores") == "Estado do cadastro do vendedor."
    for metric, note in NOTES.items():
        assert note in painel_dom.text(card(root, metric))


@pytest.mark.parametrize("fragment", HASHES)
def test_people_cards_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Customers and sellers answer their own state filter only, without variation."""
    root = opened(page, fragment)

    for metric in PEOPLE:
        element = card(root, metric)
        expected = people(gold_dir, fragment, metric)
        assert element.get("data-value") == str(expected)
        assert painel_dom.text(part(element, "valor")) == str(expected)
        assert element.get("data-variation") == ""
        assert part(element, "card-variation") is None
        assert part(element, "sparkline") is None


def test_people_cards_say_what_they_ignore(page: Path) -> None:
    """Each card names the active filters it cannot answer."""
    root = opened(page, "de=2017-02&ate=2017-02&uf=SP&status=canceled&uf_vendedor=PR")

    assert notes(card(root, "clientes")) == [f"{IGNORED}Período, Status, Estado do vendedor."]
    assert notes(card(root, "vendedores")) == [f"{IGNORED}Período, Estado do cliente, Status."]
    for metric in ("cidades", "estados"):
        assert notes(card(root, metric)) == [f"{IGNORED}Estado do vendedor."]
    for name in ("mapa_clientes", "estados_clientes"):
        assert notes(block(root, name)) == [f"{IGNORED}Período, Status, Estado do vendedor."]
    for name in ("mapa_vendedores", "estados_vendedores"):
        assert notes(block(root, name)) == [f"{IGNORED}Período, Estado do cliente, Status."]


@pytest.mark.parametrize("fragment", HASHES)
def test_coverage_cards_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Cities, told apart by state, and states of the orders of the filter."""
    expected = coverage(gold_dir, fragment)

    root = opened(page, fragment)

    for metric, value in expected.items():
        assert_value(card(root, metric), value)
    if "uf=MG" in fragment:
        assert expected == {"cidades": 0, "estados": 0}


def test_coverage_variation_uses_the_previous_period(gold_dir: Path, page: Path) -> None:
    """February against January, with the mini line over the whole window."""
    current = coverage(gold_dir, "de=2017-02&ate=2017-02")
    previous = coverage(gold_dir, "de=2017-01&ate=2017-01")

    root = opened(page, "de=2017-02&ate=2017-02")
    whole = opened(page)

    for metric in current:
        change = current[metric] / previous[metric] - 1
        element = card(root, metric)
        assert float(element.get("data-variation")) == pytest.approx(change)
        arrow = "▲" if change >= 0 else "▼"
        assert painel_dom.text(part(element, "card-variation")) == (
            f"{arrow} {brazilian(abs(change) * 100, 1)}% vs. período anterior"
        )
        assert part(card(whole, metric), "sparkline") is not None


@pytest.mark.parametrize("fragment", HASHES)
def test_maps_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Points, people on the map and people left out for lack of coordinates."""
    root = opened(page, fragment)

    for name, metric in (("mapa_clientes", "clientes"), ("mapa_vendedores", "vendedores")):
        ((points, total, missing),) = painel_dom.query(
            gold_dir,
            "SELECT count(*) FILTER (latitude IS NOT NULL), "
            "coalesce(sum(quantidade) FILTER (latitude IS NOT NULL), 0), "
            "coalesce(sum(quantidade) FILTER (latitude IS NULL), 0) "
            f"FROM gold_mapa WHERE {mapped(fragment, metric)}",
        )
        assert chart(root, name) == {
            "type": "map",
            "points": points,
            "total": total,
            "missing": missing,
        }
        lines = block(root, name).findall(".//*[@data-indicador='fora_do_mapa']")
        assert [(e.get("data-value"), painel_dom.text(e)) for e in lines] == (
            [(str(missing), f"Sem coordenada, fora do mapa: {missing}.")] if missing else []
        )
    if not fragment:
        assert chart(root, "mapa_clientes")["missing"] > 0


@pytest.mark.parametrize("fragment", HASHES)
def test_state_rankings_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Most people first, ties by state, under the own state filter."""
    root = opened(page, fragment)

    for metric in PEOPLE:
        expected = painel_dom.query(
            gold_dir,
            "SELECT uf, sum(quantidade) AS total FROM gold_mapa "
            f"WHERE {mapped(fragment, metric)} GROUP BY uf ORDER BY total DESC, uf",
        )
        name = f"estados_{metric}"
        if not expected:
            assert root.find(f".//table[@data-table='{name}']") is None
            continue
        assert [(row["uf"], int(row[metric])) for row in cells(root, name)] == expected


@pytest.mark.parametrize(
    ("fragment", "metric", "map_name"),
    [
        ("uf=MG", "clientes", "mapa_clientes"),
        ("uf_vendedor=AM", "vendedores", "mapa_vendedores"),
    ],
)
def test_filters_without_people_are_stated(
    page: Path, fragment: str, metric: str, map_name: str
) -> None:
    """Zero on the card and the empty message, once, in the map and in the ranking."""
    root = opened(page, fragment)

    assert card(root, metric).get("data-value") == "0"
    for name in (map_name, f"estados_{metric}"):
        assert painel_dom.text(block(root, name)).count(EMPTY) == 1


def test_customers_fits_the_phone_width(page: Path) -> None:
    """One column and no horizontal scroll at 390 px."""
    body = painel_dom.dump_phone(page, TAB)

    assert int(body.get("data-scroll-width")) <= int(body.get("data-client-width"))
    assert body.get("data-columns") == "1"


def mercator(latitude: float) -> float:
    """Return the vertical Web Mercator position of a latitude, in radians."""
    return math.log(math.tan(math.pi / 4 + math.radians(latitude) / 2))


@pytest.mark.parametrize("script", ["", NARROW], ids=["notebook", "phone"])
def test_maps_open_with_the_whole_of_brazil(page: Path, script: str) -> None:
    """The first view holds all of Brazil, which fills most of one side of the map."""
    root = painel_dom.dump(page, TAB, script=script)

    west, south, east, north = BRAZIL
    for name in ("mapa_clientes", "mapa_vendedores"):
        view = json.loads(root.find(f".//div[@data-chart-name='{name}']").get("data-view"))
        world = 512 * 2 ** view["zoom"]  # Width of the whole globe, in pixels.
        half_lon = view["width"] / world * 180
        half_y = view["height"] / world * math.pi
        middle = mercator(view["lat"])
        assert view["lon"] - half_lon <= west and east <= view["lon"] + half_lon
        assert middle - half_y <= mercator(south) and mercator(north) <= middle + half_y
        filled = max(
            (east - west) / (2 * half_lon), (mercator(north) - mercator(south)) / (2 * half_y)
        )
        assert filled > 0.8
        assert (view["width"] < 340) == bool(script)
