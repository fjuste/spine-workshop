"""Acceptance tests for the panel shell and the sales tab, on synthetic gold."""

import json
import logging
import re
import shutil
from decimal import Decimal as D
from functools import cache
from pathlib import Path
from urllib.parse import parse_qs
from xml.etree import ElementTree

import painel_dom
import pytest
from plotly.offline import get_plotlyjs

from pipeline import gold, painel

MONEY_COLUMNS = {
    "gold_vendas": {"receita_itens", "receita_frete"},
    "gold_receita_categoria_mes": {"receita_itens", "receita_frete"},
    "gold_vendas_cidade": {"receita_itens"},
    "gold_pagamentos": {"valor_pago"},
    "gold_conciliacao": {"receita_itens", "receita_frete", "valor_pago", "diferenca"},
}


@pytest.fixture(scope="module")
def gold_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gold built once from the panel rows."""
    return painel_dom.panel_gold(tmp_path_factory.mktemp("painel"))


@pytest.fixture(scope="module")
def page(gold_dir: Path) -> Path:
    """Panel written beside the synthetic gold, never over the versioned one."""
    output = gold_dir.parent / "painel" / "index.html"
    painel.run(gold_dir, output)
    return output


def embedded(page: Path) -> dict:
    """Return the data embedded in the page."""
    html = page.read_text(encoding="utf-8")
    found = re.search(r'<script type="application/json" id="dados">(.*?)</script>', html, re.DOTALL)
    assert found
    return json.loads(found[1])


def test_page_embeds_every_gold_table(gold_dir: Path, page: Path) -> None:
    """Every gold table travels with the page, money in integer cents, beside Plotly."""
    data = embedded(page)

    assert list(data) == list(gold.TABLES)
    for table in gold.TABLES:
        columns = data[table]["colunas"]
        names = [row[0] for row in painel_dom.query(gold_dir, f"DESCRIBE {table}")]
        assert list(columns) == names, table
        assert set(data[table]["dinheiro"]) == MONEY_COLUMNS.get(table, set()), table
        ((count,),) = painel_dom.query(gold_dir, f"SELECT count(*) FROM {table}")
        assert data[table]["linhas"] == count, table
        for column in data[table]["dinheiro"]:
            ((total,),) = painel_dom.query(gold_dir, f"SELECT sum({column}) FROM {table}")
            assert all(isinstance(cents, int) for cents in columns[column])
            assert D(sum(columns[column])) / 100 == total, (table, column)
    status = data["gold_vendas"]["colunas"]["status"]
    assert status["d"] == sorted(set(status["d"]))
    assert len(status["i"]) == data["gold_vendas"]["linhas"]
    assert get_plotlyjs() in page.read_text(encoding="utf-8")


def test_page_is_self_contained(page: Path) -> None:
    """No element of the page points outside it."""
    root = painel_dom.parse(page.read_text(encoding="utf-8"))

    links = [e.get(name) for e in root.iter() for name in ("src", "href") if e.get(name)]
    assert links == []
    assert root.find(".//body") is not None


def test_rerun_writes_the_same_page(gold_dir: Path, page: Path, tmp_path: Path) -> None:
    """The same gold gives the same bytes."""
    again = tmp_path / "new" / "index.html"

    size = painel.run(gold_dir, again)

    assert again.read_bytes() == page.read_bytes()
    assert size == again.stat().st_size


def test_logs_step_bytes_and_duration(
    gold_dir: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """One terminal log line with the step, the size and the duration."""
    caplog.set_level(logging.INFO, logger="pipeline.painel")

    size = painel.run(gold_dir, tmp_path / "index.html")

    messages = [r.getMessage() for r in caplog.records if r.name == "pipeline.painel"]
    assert len(messages) == 1
    assert re.fullmatch(rf"step=painel bytes={size} duration=\d+\.\d\ds", messages[0])


# ---- shell, filters and cards, read from the rendered page ----

HASHES = [
    "",
    "de=2017-02&ate=2017-03",
    "uf=SP",
    "status=canceled",
    "uf=RJ&status=delivered&de=2017-01&ate=2017-01",
]
CARDS = ("receita_itens", "receita_frete", "pedidos", "ticket_medio")
BASE = ("periodo", "uf", "status")
ALL = (*BASE, "categoria", "uf_vendedor")


@cache
def rendered(page: Path, fragment: str = "", dark: bool = False) -> ElementTree.Element:
    """Dump each state of the page once."""
    return painel_dom.dump(page, fragment, dark=dark)


def where(fragment: str, filters: tuple[str, ...] = BASE) -> str:
    """Return the SQL condition of the filters of a URL hash that a block answers."""
    state = {key: values[0] for key, values in parse_qs(fragment).items()}
    conditions = ["true"]
    if "periodo" in filters and "de" in state:
        conditions.append(f"ano_mes >= '{state['de']}'")
    if "periodo" in filters and "ate" in state:
        conditions.append(f"ano_mes <= '{state['ate']}'")
    if "status" in filters:
        status = state.get("status")
        conditions.append(f"status = '{status}'" if status else "venda_valida")
    for name in ("uf", "categoria", "uf_vendedor"):
        if name in filters and name in state:
            conditions.append(f"{name} = '{state[name]}'")
    return " AND ".join(conditions)


def card(root: ElementTree.Element, metric: str) -> ElementTree.Element:
    """Return one card of the page."""
    found = root.find(f".//article[@data-metric='{metric}']")
    assert found is not None, metric
    return found


def part(element: ElementTree.Element, css_class: str) -> ElementTree.Element | None:
    """Return the first descendant with a class."""
    return next((e for e in element.iter() if css_class in (e.get("class") or "").split()), None)


def control(root: ElementTree.Element, name: str) -> ElementTree.Element:
    """Return one filter control."""
    found = root.find(f".//select[@data-filtro='{name}']")
    assert found is not None, name
    return found


def sales(gold_dir: Path, condition: str) -> dict[str, D | float | None]:
    """Return the four card values of the sales tab straight from gold."""
    ((items, freight, orders),) = painel_dom.query(
        gold_dir,
        "SELECT coalesce(sum(receita_itens), 0), coalesce(sum(receita_frete), 0), "
        f"coalesce(sum(pedidos), 0) FROM gold_vendas WHERE {condition}",
    )
    return {
        "receita_itens": items,
        "receita_frete": freight,
        "pedidos": D(orders),
        "ticket_medio": float(items) / float(orders) if orders else None,
    }


def assert_value(element: ElementTree.Element, expected: D | float | None) -> None:
    """Compare a data-value with gold: exactly for sums, approximately for ratios."""
    value = element.get("data-value")
    if expected is None:
        assert value == ""
    elif isinstance(expected, float):
        assert float(value) == pytest.approx(expected)
    else:
        assert D(value) == expected


def brazilian(value: D | float, places: int = 2) -> str:
    """Format a number as pt-BR."""
    return f"{value:,.{places}f}".replace(",", "_").replace(".", ",").replace("_", ".")


@painel_dom.needs_chrome
@pytest.mark.parametrize("fragment", HASHES)
def test_cards_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Each card is the direct query on gold under the same filters."""
    expected = sales(gold_dir, where(fragment))

    root = rendered(page, fragment)

    assert expected["pedidos"] > 0
    assert [a.get("data-metric") for a in root.iter("article")] == list(CARDS)
    for metric in CARDS:
        assert_value(card(root, metric), expected[metric])


@painel_dom.needs_chrome
def test_cards_show_brazilian_format(gold_dir: Path, page: Path) -> None:
    """Short from ten thousand up, the full value on hover."""
    expected = sales(gold_dir, where(""))
    root = rendered(page)

    revenue = part(card(root, "receita_itens"), "valor")
    assert expected["receita_itens"] >= 10_000
    assert painel_dom.text(revenue) == f"R$ {brazilian(expected['receita_itens'] / 1000, 1)} mil"
    full = f"R$ {brazilian(expected['receita_itens'])}"
    assert revenue.get("title").replace("\xa0", " ") == full
    freight = part(card(root, "receita_frete"), "valor")
    assert painel_dom.text(freight) == f"R$ {brazilian(expected['receita_frete'])}"
    assert painel_dom.text(part(card(root, "pedidos"), "valor")) == str(expected["pedidos"])
    assert "Receita de itens" in painel_dom.text(card(root, "receita_itens"))


@painel_dom.needs_chrome
def test_variation_uses_the_previous_period(gold_dir: Path, page: Path) -> None:
    """February against January, and one point per month in the line."""
    current = sales(gold_dir, where("de=2017-02&ate=2017-02"))
    previous = sales(gold_dir, where("de=2017-01&ate=2017-01"))
    root = rendered(page, "de=2017-02&ate=2017-02")

    for metric in CARDS:
        element = card(root, metric)
        change = float(current[metric]) / float(previous[metric]) - 1
        assert float(element.get("data-variation")) == pytest.approx(change)
        arrow = "▲" if change >= 0 else "▼"
        shown = painel_dom.text(part(element, "card-variation"))
        assert shown == f"{arrow} {brazilian(abs(change) * 100, 1)}% vs. período anterior"
        assert element.find(".//svg") is None

    monthly = painel_dom.query(
        gold_dir,
        "SELECT ano_mes, sum(receita_itens) FROM gold_vendas WHERE venda_valida GROUP BY 1",
    )
    by_month = dict(monthly)
    months = [f"{2017 + n // 12}-{n % 12 + 1:02d}" for n in range(20)]
    line = card(rendered(page), "receita_itens").find(".//svg")
    assert json.loads(line.get("data-points"), parse_float=D) == [
        by_month.get(month, 0) for month in months
    ]


@painel_dom.needs_chrome
@pytest.mark.parametrize(
    ("fragment", "reason"),
    [
        ("", "sem período anterior"),
        ("de=2017-01&ate=2017-02", "sem período anterior"),
        ("de=2017-05&ate=2017-05", "sem base para comparar"),
    ],
)
def test_no_previous_period_is_stated(page: Path, fragment: str, reason: str) -> None:
    """A card says why it has no variation."""
    root = rendered(page, fragment)

    for metric in CARDS:
        assert card(root, metric).get("data-variation") == ""
        assert painel_dom.text(part(card(root, metric), "card-variation")) == reason


@painel_dom.needs_chrome
def test_filter_options_come_from_gold(gold_dir: Path, page: Path) -> None:
    """Every option is a value of gold, after the default."""

    def distinct(column: str, table: str) -> list[str]:
        sql = f"SELECT DISTINCT {column} FROM {table} ORDER BY 1"
        return [row[0] for row in painel_dom.query(gold_dir, sql)]

    root = rendered(page)
    options = {
        name: [option.get("value") for option in control(root, name).iter("option")]
        for name in ("de", "ate", "uf", "status", "categoria", "uf_vendedor")
    }

    months = [f"{2017 + n // 12}-{n % 12 + 1:02d}" for n in range(20)]
    assert options["de"] == options["ate"] == months
    assert options["uf"] == ["", *distinct("uf", "gold_vendas")]
    assert options["status"] == ["", *distinct("status", "gold_vendas")]
    assert options["categoria"] == ["", *distinct("categoria", "gold_receita_categoria_mes")]
    assert options["uf_vendedor"] == [
        "",
        *distinct("uf_vendedor", "gold_receita_categoria_mes"),
    ]
    assert painel_dom.text(next(control(root, "status").iter("option"))) == "Vendas válidas"


@painel_dom.needs_chrome
def test_controls_write_the_hash(gold_dir: Path, page: Path) -> None:
    """A choice goes to the hash, a default value leaves it, and the page renders again."""
    script = """
        const choose = (name, value) => {
          const select = document.querySelector(`select[data-filtro="${name}"]`);
          select.value = value;
          select.dispatchEvent(new Event('change'));
        };
        choose('uf', 'SP');
        setTimeout(() => choose('de', '2017-02'), 100);
        setTimeout(() => choose('de', '2017-01'), 200);
        setTimeout(() => { document.body.dataset.hash = location.hash; }, 300);
    """

    root = painel_dom.dump(page, "aba=vendas", script)

    assert root.find(".//body").get("data-hash") == "#aba=vendas&uf=SP"
    assert control(root, "uf").get("data-value") == "SP"
    assert_value(card(root, "pedidos"), sales(gold_dir, where("uf=SP"))["pedidos"])


@painel_dom.needs_chrome
def test_clear_button_resets_the_filters(gold_dir: Path, page: Path) -> None:
    """Every filter goes back to default and the tab stays."""
    script = """
        document.getElementById('limpar').click();
        setTimeout(() => { document.body.dataset.hash = location.hash; }, 100);
    """

    root = painel_dom.dump(page, "aba=vendas&uf=SP&status=canceled&categoria=bebes", script)

    assert root.find(".//body").get("data-hash") == "#aba=vendas"
    for select in root.iter("select"):
        assert select.get("data-value") == ""
    assert_value(card(root, "pedidos"), sales(gold_dir, where(""))["pedidos"])


@painel_dom.needs_chrome
def test_invalid_hash_values_are_ignored(gold_dir: Path, page: Path) -> None:
    """Unknown values count as default, and an inverted period is swapped."""
    root = rendered(
        page, "aba=xyz&uf=ZZ&status=nope&de=1999-01&ate=banana&categoria=x&uf_vendedor=QQ"
    )

    assert root.find(".//body").get("data-aba") == "vendas"
    assert {select.get("data-value") for select in root.iter("select")} == {""}
    assert_value(card(root, "pedidos"), sales(gold_dir, where(""))["pedidos"])

    swapped = rendered(page, "de=2017-03&ate=2017-02")
    assert control(swapped, "de").get("data-value") == "2017-02"
    assert control(swapped, "ate").get("data-value") == "2017-03"
    expected = sales(gold_dir, where("de=2017-02&ate=2017-03"))
    assert_value(card(swapped, "pedidos"), expected["pedidos"])


@painel_dom.needs_chrome
def test_shell_shows_brand_load_date_and_tabs(gold_dir: Path, page: Path) -> None:
    """Brand, signature, load date of the run and a menu that keeps the filters."""
    ((stamp,),) = painel_dom.query(gold_dir, "SELECT max(executado_em) FROM gold_qualidade_dados")
    root = rendered(page, "uf=SP")

    top = painel_dom.text(root.find(".//header"))
    assert root.find(".//*[@aria-label='Vivalar']") is not None
    assert "Tudo para viver bem em casa" in top
    load = root.find(".//*[@id='carga']")
    assert load.get("data-value") == stamp
    day = f"{stamp[8:10]}/{stamp[5:7]}/{stamp[:4]}"
    assert painel_dom.text(load) == f"Carga de {day} {stamp[11:16]} UTC"
    links = root.find(".//nav").findall("a")
    assert painel_dom.text(links[0]) == "Vendas"
    assert links[0].get("aria-current") == "page"
    assert links[0].get("href") == "#aba=vendas&uf=SP"
    assert painel_dom.text(root.find(".//h1")) == "Vendas"


@painel_dom.needs_chrome
def test_theme_follows_the_system_and_the_button(page: Path) -> None:
    """The system decides first; the button flips and the choice is stored."""
    assert rendered(page).get("data-tema") == "claro"
    assert rendered(page, dark=True).get("data-tema") == "escuro"
    script = """
        document.getElementById('tema').click();
        document.body.dataset.guardado = localStorage.getItem('vivalar-tema');
    """

    root = painel_dom.dump(page, "", script, dark=True)

    assert root.get("data-tema") == "claro"
    assert root.find(".//body").get("data-guardado") == "claro"


def contrast(first: str, second: str) -> float:
    """Return the WCAG contrast ratio of two #RRGGBB colors."""

    def luminance(color: str) -> float:
        channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    light, shade = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (shade + 0.05)


@pytest.mark.parametrize("theme", ["claro", "escuro"])
def test_text_tokens_have_enough_contrast(theme: str) -> None:
    """Text colors reach 4.5 to 1 on blocks and background."""
    css = (painel.ASSETS_DIR / "style.css").read_text(encoding="utf-8")
    rule = re.search(rf'\[data-tema="{theme}"\]\s*\{{([^}}]*)\}}', css)
    assert rule
    tokens = dict(re.findall(r"--([\w-]+):\s*(#[0-9A-Fa-f]{6})", rule[1]))

    for name in ("texto", "apoio", "principal"):
        for surface in ("bloco", "fundo"):
            assert contrast(tokens[name], tokens[surface]) >= 4.5, (name, surface)


@painel_dom.needs_chrome
def test_phone_width_has_one_column_and_no_horizontal_scroll(page: Path) -> None:
    """At 390 px the blocks stack and nothing overflows."""
    body = painel_dom.dump_phone(page, "aba=vendas")

    assert body.get("data-inner-width") == "390"
    assert int(body.get("data-scroll-width")) <= int(body.get("data-client-width"))
    assert body.get("data-columns") == "1"


@painel_dom.needs_chrome
def test_formats_follow_the_contract(page: Path) -> None:
    """Each kind of value has one Brazilian form."""
    script = """
        const cases = [
          [13449529.68, 'money'], [13449529.68, 'money', {short: true}], [97910, 'int'],
          [97910, 'int', {short: true}], [9999, 'int', {short: true}], [4.0912, 'decimal'],
          [0.932, 'percent'], [12.53, 'days'], ['2017-01', 'month'], ['processing', 'status'],
          ['not_defined', 'payment'], ['4_a_7_dias', 'delay'], ['cama_mesa_banho', 'category'],
          ['nao_informado', 'category'], ['rio de janeiro', 'city'], ['xyz', 'status'],
          [null, 'money'], ['abc', 'text'],
        ];
        document.body.dataset.formatos = JSON.stringify(cases.map(c => Vivalar.format(...c)));
    """

    root = painel_dom.dump(page, "", script)

    shown = json.loads(root.find(".//body").get("data-formatos"))
    assert [value.replace("\xa0", " ") for value in shown] == [
        "R$ 13.449.529,68",
        "R$ 13,4 mi",
        "97.910",
        "97,9 mil",
        "9.999",
        "4,09",
        "93,2%",
        "12,5 dias",
        "jan/2017",
        "Em processamento",
        "Não definido",
        "4 a 7 dias",
        "Cama mesa banho",
        "Não informado",
        "Rio De Janeiro",
        "xyz",
        "—",
        "abc",
    ]


# ---- vendas blocks ----

# Two categories of the sample have a delivered order from SP sellers to SP in 2017-02.
FILTERED = "de=2017-01&ate=2017-03&uf=SP&status=delivered&categoria=bebes&uf_vendedor=SP"
BLOCKS = (
    "evolucao_mensal",
    "formas_pagamento",
    "totais_ano",
    "categorias_maiores",
    "categorias_menores",
    "categoria_mensal",
    "estados_receita",
    "cidades_receita",
)
MONTH_NAMES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def block(root: ElementTree.Element, name: str) -> ElementTree.Element:
    """Return one block of the page."""
    found = root.find(f".//section[@data-block='{name}']")
    assert found is not None, name
    return found


def table(root: ElementTree.Element, name: str) -> list[dict[str, str]]:
    """Return the data-value of each cell of a table, row by row."""
    found = root.find(f".//table[@data-table='{name}']")
    assert found is not None, name
    return [
        {cell.get("data-col"): cell.get("data-value") for cell in row.findall("td")}
        for row in found.find("tbody").findall("tr")
    ]


def chart(root: ElementTree.Element, name: str) -> dict:
    """Return what a chart handed to Plotly, numbers with a decimal point as Decimal."""
    found = root.find(f".//div[@data-chart-name='{name}']")
    assert found is not None, name
    return json.loads(found.get("data-chart"), parse_float=D)


def assert_rows(shown: list[dict[str, str]], keys: tuple[str, ...], expected: list) -> None:
    """Compare table rows with query rows: text and sums exactly, floats approximately."""
    assert len(shown) == len(expected)
    for row, wanted in zip(shown, expected, strict=True):
        for key, value in zip(keys, wanted, strict=True):
            if value is None:
                assert row[key] == "", key
            elif isinstance(value, str):
                assert row[key] == value, key
            elif isinstance(value, float):
                assert float(row[key]) == pytest.approx(value), key
            else:
                assert D(row[key]) == value, key


def period(fragment: str) -> list[str]:
    """Return the months of the period of a URL hash, over the sample's 20 months."""
    state = {key: values[0] for key, values in parse_qs(fragment).items()}
    months = [f"{2017 + n // 12}-{n % 12 + 1:02d}" for n in range(20)]
    return [m for m in months if state.get("de", "") <= m <= state.get("ate", "9999")]


@painel_dom.needs_chrome
def test_blocks_come_in_order(page: Path) -> None:
    """The blocks of the sales tab, after the cards."""
    root = rendered(page)

    assert [s.get("data-block") for s in root.iter("section")] == list(BLOCKS)


@painel_dom.needs_chrome
@pytest.mark.parametrize("fragment", ["", FILTERED])
def test_monthly_and_year_blocks_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Revenue and orders by month and by year."""
    months = period(fragment)
    condition = where(fragment)
    by_month = {
        month: (revenue, orders)
        for month, revenue, orders in painel_dom.query(
            gold_dir,
            "SELECT ano_mes, sum(receita_itens), sum(pedidos) FROM gold_vendas "
            f"WHERE {condition} GROUP BY 1",
        )
    }
    assert by_month

    root = rendered(page, fragment)

    labels = [f"{MONTH_NAMES[int(m[5:]) - 1]}/{m[2:4]}" for m in months]
    for name, position in (("receita_mensal", 0), ("pedidos_mensais", 1)):
        shown = chart(root, name)
        assert shown["type"] == "line" and shown["x"] == labels
        assert shown["series"][0]["values"] == [by_month.get(m, (0, 0))[position] for m in months]

    expected = []
    for year in sorted({m[:4] for m in months}):
        ((orders, items, revenue, freight),) = painel_dom.query(
            gold_dir,
            "SELECT coalesce(sum(pedidos), 0), coalesce(sum(itens), 0), "
            "coalesce(sum(receita_itens), 0), coalesce(sum(receita_frete), 0) "
            f"FROM gold_vendas WHERE {condition} AND ano_mes LIKE '{year}%'",
        )
        ticket = float(revenue) / orders if orders else None
        count = sum(m.startswith(year) for m in months)
        expected.append((year, count, orders, items, revenue, freight, ticket))
    keys = ("ano", "meses", "pedidos", "itens", "receita_itens", "receita_frete", "ticket_medio")
    assert_rows(table(root, "totais_ano"), keys, expected)


def categories(gold_dir: Path, fragment: str) -> list[tuple]:
    """Return (category, revenue, orders, ticket) under the filters the rankings answer."""
    orders = "pedidos" if "uf_vendedor" in fragment else "pedidos_unicos"
    return [
        (name, revenue, count, float(revenue) / count)
        for name, revenue, count in painel_dom.query(
            gold_dir,
            f"SELECT categoria, sum(receita_itens), sum({orders}) "
            "FROM gold_receita_categoria_mes "
            f"WHERE {where(fragment, (*BASE, 'uf_vendedor'))} GROUP BY 1",
        )
    ]


RANKING = ("categoria", "receita_itens", "pedidos", "ticket_medio")


@painel_dom.needs_chrome
@pytest.mark.parametrize("fragment", ["", "de=2017-02&ate=2017-02", "uf_vendedor=SP", FILTERED])
def test_category_blocks_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Rankings and the monthly series of one category, with and without a seller state."""
    totals = categories(gold_dir, fragment)
    largest = sorted(totals, key=lambda row: (-row[1], row[0]))
    smallest = sorted(totals, key=lambda row: (row[1], row[0]))
    picked = parse_qs(fragment).get("categoria", [largest[0][0]])[0]

    root = rendered(page, fragment)

    assert_rows(table(root, "categorias_maiores"), RANKING, largest[:10])
    assert_rows(table(root, "categorias_menores"), RANKING, smallest[:10])
    orders = "pedidos" if "uf_vendedor" in fragment else "pedidos_unicos"
    condition = where(fragment, tuple(name for name in ALL if name != "categoria"))
    by_month = {
        month: (revenue, count)
        for month, revenue, count in painel_dom.query(
            gold_dir,
            f"SELECT ano_mes, sum(receita_itens), sum({orders}) FROM gold_receita_categoria_mes "
            f"WHERE {condition} AND categoria = '{picked}' GROUP BY 1",
        )
    }
    months = period(fragment)
    assert chart(root, "categoria_receita")["series"][0]["values"] == [
        by_month.get(m, (0, 0))[0] for m in months
    ]
    tickets = chart(root, "categoria_ticket")["series"][0]["values"]
    for month, ticket in zip(months, tickets, strict=True):
        if month in by_month:
            assert float(ticket) == pytest.approx(float(by_month[month][0]) / by_month[month][1])
        else:
            assert ticket is None
    subtitle = painel_dom.text(part(block(root, "categoria_mensal"), "subtitulo"))
    assert subtitle.lower().startswith(picked.replace("_", " "))
    assert "ticket médio: receita da categoria por pedido que a contém" in subtitle


@painel_dom.needs_chrome
def test_orders_of_a_category_count_once_over_seller_states(gold_dir: Path, page: Path) -> None:
    """The order bought from two seller states is one order without a seller state filter."""
    ((orders, unique),) = painel_dom.query(
        gold_dir,
        "SELECT sum(pedidos), sum(pedidos_unicos) FROM gold_receita_categoria_mes "
        "WHERE categoria = 'bebes' AND venda_valida",
    )
    assert orders == unique + 1

    shown = {row["categoria"]: row for row in table(rendered(page), "categorias_menores")}

    assert int(shown["bebes"]["pedidos"]) == unique


@painel_dom.needs_chrome
def test_picked_category_is_highlighted_and_does_not_cut_the_rankings(
    gold_dir: Path, page: Path
) -> None:
    """Both rankings keep every category; only the picked row is marked."""
    totals = categories(gold_dir, "")

    root = rendered(page, "categoria=perfumaria")

    smallest = sorted(totals, key=lambda row: (row[1], row[0]))[:10]
    assert smallest[0][0] == "perfumaria"
    assert_rows(table(root, "categorias_menores"), RANKING, smallest)
    largest = sorted(totals, key=lambda row: (-row[1], row[0]))[:10]
    assert_rows(table(root, "categorias_maiores"), RANKING, largest)
    marked = [row for row in root.iter("tr") if row.get("data-destaque") == "1"]
    assert len(marked) == 1
    assert marked[0].find("td").get("data-value") == "perfumaria"
    for name in ("categorias_maiores", "categorias_menores"):
        note = painel_dom.text(part(block(root, name), "nota-filtro"))
        assert note == "Não responde ao filtro: Categoria."


@painel_dom.needs_chrome
@pytest.mark.parametrize("fragment", ["", FILTERED])
def test_state_city_and_payment_blocks_equal_gold(
    gold_dir: Path, page: Path, fragment: str
) -> None:
    """Every state, the ten largest cities and the payment types."""
    condition = where(fragment)
    by_state = painel_dom.query(
        gold_dir,
        "SELECT uf, sum(receita_itens), sum(pedidos) FROM gold_vendas "
        f"WHERE {condition} GROUP BY 1 ORDER BY 2 DESC, 1",
    )
    total = sum(revenue for _, revenue, _ in by_state)
    states = [
        (uf, revenue, orders, float(revenue) / orders, float(revenue) / float(total))
        for uf, revenue, orders in by_state
    ]
    cities = [
        (city, uf, revenue, orders, float(revenue) / orders)
        for city, uf, revenue, orders in painel_dom.query(
            gold_dir,
            "SELECT cidade, uf, sum(receita_itens), sum(pedidos) FROM gold_vendas_cidade "
            f"WHERE {condition} GROUP BY 1, 2 ORDER BY 3 DESC, 1, 2 LIMIT 10",
        )
    ]
    payments = [
        (kind, paid, count, orders, installments / count)
        for kind, paid, count, orders, installments in painel_dom.query(
            gold_dir,
            "SELECT tipo_pagamento, sum(valor_pago), sum(transacoes), sum(pedidos), "
            f"sum(soma_parcelas) FROM gold_pagamentos WHERE {condition} "
            "GROUP BY 1 ORDER BY 2 DESC, 1",
        )
    ]

    root = rendered(page, fragment)

    keys = ("uf", "receita_itens", "pedidos", "ticket_medio", "participacao")
    assert_rows(table(root, "estados"), keys, states)
    assert_rows(
        table(root, "cidades"),
        ("cidade", "uf", "receita_itens", "pedidos", "ticket_medio"),
        cities,
    )
    keys = ("tipo_pagamento", "valor_pago", "transacoes", "pedidos", "parcelas_media")
    assert_rows(table(root, "pagamentos"), keys, payments)
    donut = chart(root, "pagamento_valor")
    assert donut["type"] == "donut"
    assert len(donut["x"]) == len(payments)
    assert donut["series"][0]["values"] == [row[1] for row in payments]


@painel_dom.needs_chrome
def test_state_share_is_the_last_column_and_a_percentage(page: Path) -> None:
    """Only the state table has the share, as its last column."""
    root = rendered(page)

    states = root.find(".//table[@data-table='estados']")
    assert painel_dom.text(states.findall("thead/tr/th")[-1]) == "Participação"
    for row in states.findall("tbody/tr"):
        cell = row.findall("td")[-1]
        assert cell.get("data-col") == "participacao"
        share = float(cell.get("data-value")) * 100
        assert painel_dom.text(cell) == f"{brazilian(share, 1)}%"
    for name in ("cidades", "categorias_maiores", "categorias_menores"):
        assert "participacao" not in table(root, name)[0], name


@painel_dom.needs_chrome
def test_blocks_say_which_filters_they_ignore(page: Path) -> None:
    """A card or block that cannot answer an active filter says so."""
    both = "Não responde ao filtro: Categoria, Estado do vendedor."
    root = rendered(page, "categoria=bebes&uf_vendedor=SP")

    for metric in CARDS:
        assert painel_dom.text(part(card(root, metric), "nota-filtro")) == both
    notes = {name: part(block(root, name), "nota-filtro") for name in BLOCKS}
    shown = {name: painel_dom.text(note) for name, note in notes.items() if note is not None}
    assert shown == {
        "evolucao_mensal": both,
        "formas_pagamento": both,
        "totais_ano": both,
        "categorias_maiores": "Não responde ao filtro: Categoria.",
        "categorias_menores": "Não responde ao filtro: Categoria.",
        "estados_receita": both,
        "cidades_receita": both,
    }
    assert part(rendered(page).find(".//main"), "nota-filtro") is None


@painel_dom.needs_chrome
def test_empty_result_is_stated(page: Path) -> None:
    """A filter without rows shows zeros and the empty message, without error."""
    root = rendered(page, "uf=RJ&status=shipped&de=2017-01&ate=2017-01")

    for metric in ("receita_itens", "receita_frete", "pedidos"):
        assert card(root, metric).get("data-value") == "0"
    assert card(root, "ticket_medio").get("data-value") == ""
    assert painel_dom.text(part(card(root, "ticket_medio"), "valor")) == "—"
    for name in BLOCKS:
        assert "Sem dados para este filtro." in painel_dom.text(block(root, name)), name
    assert root.find(".//main//table") is None


# ---- the contract the later tabs use ----

# A tab that touches every part of the contract, as a later task would write it.
TEST_TAB = """
const ICON = '<circle cx="12" cy="12" r="8"/>';
Vivalar.registerTab({
  id: 'teste', title: 'Teste', icon: ICON, order: 90, filters: ['periodo', 'uf', 'uf_vendedor'],
  render(tab) {
    tab.card({
      metric: 'cidades', label: 'Cidades', format: 'int', filters: ['uf'], note: 'Todo o período.',
      value: get => Vivalar.distinct(get('gold_vendas_cidade'), ['uf', 'cidade']),
    });
    tab.card({
      metric: 'frete_sobre_itens', label: 'Frete sobre itens', format: 'percent',
      filters: ['periodo', 'uf'],
      value: get => Vivalar.ratio(Vivalar.sum(get('gold_vendas'), 'receita_frete'),
        Vivalar.sum(get('gold_vendas'), 'receita_itens')),
    });

    const status = tab.block({ id: 'status', title: 'Status', width: 'half', filters: ['uf'] });
    const orders = Vivalar.group(Vivalar.rows('gold_vendas', {
      filters: ['uf'], state: tab.state,
    }), ['status'], ['pedidos']);
    const returned = Vivalar.chart.bars(status.body, {
      name: 'barras', format: 'int', labelFormat: 'status',
      labels: orders.map(row => row.status), values: orders.map(row => row.pedidos),
    });
    document.body.dataset.devolvido = JSON.stringify(returned);

    for (const [name, tipo, filters, columns] of [
      ['clientes', 'cliente', ['uf'], {}],
      ['vendedores', 'vendedor', ['uf_vendedor'], { uf_vendedor: 'uf' }],
    ]) {
      const block = tab.block({ id: name, title: name, width: 'half', filters, columns });
      Vivalar.chart.map(block.body, {
        name, format: 'int',
        points: block.rows('gold_mapa').filter(row => row.tipo === tipo).map(row => ({
          lat: row.latitude, lon: row.longitude, value: row.quantidade, label: row.prefixo_cep,
        })),
      });
    }

    const checks = tab.block({ id: 'verificacoes', title: 'Verificações' });
    Vivalar.table(checks.body, {
      name: 'verificacoes', rows: Vivalar.rows('gold_qualidade_dados'), columns: [
        { key: 'verificacao', label: 'Verificação' },
        { key: 'resultado', label: 'Resultado', tag: v => (v === 'alerta' ? 'alert' : 'neutral') },
      ],
    });

    const text = tab.block({ id: 'definicoes', title: 'Definições', width: 'narrow' });
    text.body.append(Vivalar.el('div', { class: 'texto' },
      Vivalar.el('h3', {}, 'Pedido'),
      Vivalar.el('p', {}, '<b>texto</b>'),
      Vivalar.el('dl', {}, Vivalar.el('dt', {}, 'Venda'), Vivalar.el('dd', {}, 'Válida'))));
  },
});
"""


@pytest.fixture(scope="module")
def extended_page(gold_dir: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Panel built from a copy of the assets with two more tab files."""
    assets = tmp_path_factory.mktemp("assets") / "painel_assets"
    shutil.copytree(painel.ASSETS_DIR, assets)
    (assets / "tab_teste.js").write_text(TEST_TAB, encoding="utf-8")
    # Two files written apart may pick the same top level name.
    (assets / "tab_outra.js").write_text(
        "const ICON = '<path d=\"M4 4h16\"/>';\n"
        "Vivalar.registerTab({ id: 'outra', title: 'Outra', icon: ICON, order: 95,"
        " filters: [], render() {} });\n",
        encoding="utf-8",
    )
    output = assets.parent / "index.html"
    painel.run(gold_dir, output, assets_dir=assets)
    return output


def map_counts(gold_dir: Path, condition: str) -> dict:
    """Return points, total and left out quantity of gold_mapa."""
    ((points, total, missing),) = painel_dom.query(
        gold_dir,
        "SELECT count(*) FILTER (latitude IS NOT NULL), "
        "coalesce(sum(quantidade) FILTER (latitude IS NOT NULL), 0), "
        "coalesce(sum(quantidade) FILTER (latitude IS NULL), 0) "
        f"FROM gold_mapa WHERE {condition}",
    )
    return {"type": "map", "points": points, "total": total, "missing": missing}


@painel_dom.needs_chrome
def test_new_tab_file_uses_the_contract(gold_dir: Path, extended_page: Path) -> None:
    """A new file is a new tab, with no change to another file."""
    root = painel_dom.dump(extended_page, "aba=teste&uf=SP&uf_vendedor=PR")

    links = root.find(".//nav").findall("a")
    titles = [painel_dom.text(link) for link in links]
    # The real tabs sit between these; only the relative order is checked here.
    assert [t for t in titles if t in ("Vendas", "Teste", "Outra")] == ["Vendas", "Teste", "Outra"]
    assert [s.get("data-filtro") for s in root.iter("select")] == [
        "de",
        "ate",
        "uf",
        "status",
        "categoria",
        "uf_vendedor",
    ]
    shown = [
        label.find("select").get("data-filtro")
        for label in root.iter("label")
        if label.get("hidden") is None
    ]
    assert shown == ["de", "ate", "uf", "uf_vendedor"]

    cities = card(root, "cidades")
    ((expected,),) = painel_dom.query(
        gold_dir, "SELECT count(DISTINCT (uf, cidade)) FROM gold_vendas_cidade WHERE uf = 'SP'"
    )
    assert int(cities.get("data-value")) == expected
    assert cities.get("data-variation") == ""
    assert part(cities, "card-variation") is None and cities.find(".//svg") is None
    assert painel_dom.text(part(cities, "nota")) == "Todo o período."
    assert painel_dom.text(part(cities, "nota-filtro")) == (
        "Não responde ao filtro: Estado do vendedor."
    )

    bars = chart(root, "barras")
    orders = painel_dom.query(
        gold_dir,
        "SELECT status, sum(pedidos) FROM gold_vendas WHERE uf = 'SP' GROUP BY 1 ORDER BY 1",
    )
    names = {"canceled": "Cancelado", "delivered": "Entregue", "shipped": "Enviado"}
    assert bars["type"] == "bars"
    assert bars["x"] == [names[status] for status, _ in orders]
    assert bars["series"][0]["values"] == [count for _, count in orders]
    assert json.loads(root.find(".//body").get("data-devolvido"), parse_float=D) == bars

    assert chart(root, "clientes") == map_counts(gold_dir, "tipo = 'cliente' AND uf = 'SP'")
    assert chart(root, "vendedores") == map_counts(gold_dir, "tipo = 'vendedor' AND uf = 'PR'")
    assert "Mapa indisponível neste navegador." in painel_dom.text(block(root, "clientes"))

    checks = painel_dom.query(
        gold_dir, "SELECT verificacao, resultado FROM gold_qualidade_dados ORDER BY ALL"
    )
    assert len(table(root, "verificacoes")) == len(checks)
    tags = [e for e in root.iter("span") if "etiqueta" in (e.get("class") or "").split()]
    assert sorted(painel_dom.text(tag) for tag in tags) == sorted(row[1] for row in checks)
    for tag in tags:
        alert = "etiqueta-alerta" in tag.get("class").split()
        assert alert == (painel_dom.text(tag) == "alerta")

    definitions = block(root, "definicoes")
    assert painel_dom.text(definitions.find(".//div/div/p")) == "<b>texto</b>"
    assert definitions.find(".//b") is None


@painel_dom.needs_chrome
def test_map_states_what_has_no_coordinates(gold_dir: Path, extended_page: Path) -> None:
    """A point without coordinates is left out and counted apart."""
    expected = map_counts(gold_dir, "tipo = 'cliente'")
    assert expected["missing"] > 0

    root = painel_dom.dump(extended_page, "aba=teste")

    assert chart(root, "clientes") == expected


@painel_dom.needs_chrome
def test_percent_card_compares_in_points(gold_dir: Path, extended_page: Path) -> None:
    """A percentage varies by difference, and the card without period says it ignores it."""

    def share(month: str) -> float:
        # The card declares no status filter, so it covers every status.
        ((value,),) = painel_dom.query(
            gold_dir,
            "SELECT sum(receita_frete) / sum(receita_itens) FROM gold_vendas "
            f"WHERE ano_mes = '{month}'",
        )
        return float(value)

    root = painel_dom.dump(extended_page, "aba=teste&de=2017-02&ate=2017-02")

    element = card(root, "frete_sobre_itens")
    change = share("2017-02") - share("2017-01")
    assert change != 0
    assert float(element.get("data-value")) == pytest.approx(share("2017-02"))
    assert float(element.get("data-variation")) == pytest.approx(change)
    shown = painel_dom.text(part(element, "card-variation"))
    points = brazilian(abs(change) * 100, 1)
    assert shown == f"{'▲' if change > 0 else '▼'} {points} p.p. vs. período anterior"
    note = painel_dom.text(part(card(root, "cidades"), "nota-filtro"))
    assert note == "Não responde ao filtro: Período."


SHORT_BAR_TAB = """
Vivalar.registerTab({
  id: 'barra', title: 'Barra', icon: '', order: 90, filters: [],
  render(tab) {
    const { body } = tab.block({ id: 'barra', title: 'Barra', filters: [] });
    Vivalar.chart.bars(body, {
      name: 'barra', format: 'int', labels: ['cheia', 'curta', 'vazia'], values: [1000000, 2, 0],
    });
  },
});
"""


@painel_dom.needs_chrome
def test_a_bar_too_short_to_see_keeps_its_label(gold_dir: Path, tmp_path: Path) -> None:
    """A value far below the largest one is still written beside its bar."""
    assets = tmp_path / "painel_assets"
    shutil.copytree(painel.ASSETS_DIR, assets)
    (assets / "tab_barra.js").write_text(SHORT_BAR_TAB, encoding="utf-8")
    output = tmp_path / "index.html"
    painel.run(gold_dir, output, assets_dir=assets)

    root = painel_dom.dump(output, "aba=barra")

    box = root.find(".//div[@data-chart-name='barra']")
    points = [e for e in box.iter("g") if e.get("class") == "point"]
    assert [painel_dom.text(point) for point in points][:2] == ["1,0 mi", "2"]
