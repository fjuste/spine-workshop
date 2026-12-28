"""Acceptance tests for the quality tab, on synthetic gold."""

from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

import painel_dom
import pytest
import test_gold
from test_painel import assert_value, brazilian, card, control, part, rendered, where
from test_painel_confiabilidade import block, cells, subtitle
from test_painel_logistica import MONTH_LABELS, chart

from pipeline import painel

pytestmark = painel_dom.needs_chrome

TAB = "aba=qualidade"
HASHES = ["", "de=2017-03&ate=2017-03", "uf=SP", "uf=RJ", "status=canceled"]
FILTERS = ("periodo", "uf")
CARDS = ("nota_media", "avaliacoes", "notas_1_2", "nota_5")
MONTHS = ("2017-02", "2017-03")
BANDS = {
    "adiantado": "Adiantado",
    "no_prazo": "No prazo",
    "ate_3_dias": "Até 3 dias",
    "4_a_7_dias": "4 a 7 dias",
    "mais_de_7_dias": "Mais de 7 dias",
    "sem_entrega": "Sem entrega",
}
# Days from the promised date to the delivery of each band; None is a canceled order.
DELAYS = (-2, 0, 2, 5, 10, None)
# zip code prefix, city and coordinates of each customer state.
PLACES = {"SP": ("01000", "city a", "-23.50|-46.60"), "RJ": ("20000", "city b", "-22.90|-43.20")}
EMPTY = "Sem dados para este filtro."

# 12 categories of 55 reviewed orders in SP, one of 30 in SP and 30 in RJ, one of 49 in SP.
CATEGORIES = (*painel_dom.CATEGORIES, "jogos_consoles", "malas_acessorios")
SPLIT, SHORT = CATEGORIES[12:]
# Low scores of the category of each position: 2, 4, ... 24, so every mean is different.
ORDERS = [
    (category, "SP", (1 + n % 2) if n < 2 * position + 2 else 5)
    for position, category in enumerate(painel_dom.CATEGORIES)
    for n in range(55)
]
ORDERS += [(SPLIT, uf, 4 + n % 2) for uf in ("SP", "RJ") for n in range(30)]
ORDERS += [(SHORT, "SP", 3) for _ in range(49)]

# Made-up words and the low reviews that hold each one: 50 to 70, and a second one with 60.
TERMS = {f"qz{chr(ord('a') + n)}x": 50 + n for n in range(21)}
TERMS["qzzx"] = 60


def _samples() -> dict[str, list[str]]:
    """Return one reviewed order, with one item, per entry of ORDERS."""
    rows: dict[str, list[str]] = {
        table: []
        for table in ("orders", "customers", "order_items", "order_payments", "order_reviews")
    }
    low = 0
    for number, (category, uf, score) in enumerate(ORDERS):
        # Each month holds every delay band.
        order, month = f"q{number:04d}", MONTHS[number // len(DELAYS) % 2]
        delay = DELAYS[number % len(DELAYS)]
        promised = date.fromisoformat(f"{month}-15")
        delivered = "" if delay is None else f"{promised + timedelta(delay)} 00:00:00"
        status = "canceled" if delay is None else "delivered"
        prefix, city, _ = PLACES[uf]
        message = ""
        if score <= 2:
            message = " ".join(term for term, count in TERMS.items() if low < count)
            low += 1
        rows["orders"].append(
            f"{order}|c{order}|{status}|{month}-05 10:00:00|||{delivered}|{promised} 00:00:00"
        )
        rows["customers"].append(f"c{order}|u{order}|{prefix}|{city}|{uf}")
        rows["order_items"].append(
            f"{order}|1|p{CATEGORIES.index(category):02d}|s1|{month}-10 00:00:00|10.00|1.00"
        )
        rows["order_payments"].append(f"{order}|1|boleto|1|11.00")
        rows["order_reviews"].append(
            f"r{order}|{order}|{score}||{message}|{month}-26 00:00:00|{month}-27 00:00:00"
        )
    rows["products"] = [
        f"p{index:02d}|{category}|40|287|1|225|16|10|14"
        for index, category in enumerate(CATEGORIES)
    ]
    rows["category_translation"] = [f"{category}|{category}" for category in CATEGORIES]
    rows["sellers"] = ["s1|01000|city a|SP"]
    rows["geolocation"] = [
        f"{prefix}|{place}|{city}|{uf}" for uf, (prefix, city, place) in PLACES.items()
    ]
    return test_gold.rows_of(*rows.items())


@pytest.fixture(scope="module")
def gold_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gold built once from the review rows."""
    return test_gold.build(tmp_path_factory.mktemp("qualidade"), _samples())


@pytest.fixture(scope="module")
def page(gold_dir: Path) -> Path:
    """Panel written beside the synthetic gold, never over the versioned one."""
    output = gold_dir.parent / "index.html"
    painel.run(gold_dir, output)
    return output


def opened(page: Path, fragment: str = "") -> ElementTree.Element:
    """Return the quality tab under the filters of a hash."""
    return rendered(page, f"{TAB}&{fragment}" if fragment else TAB)


def scores(gold_dir: Path, condition: str) -> dict[str, float | int | None]:
    """Return the four card values straight from gold."""
    ((total, reviewed, low, five),) = painel_dom.query(
        gold_dir,
        "SELECT sum(soma_nota), coalesce(sum(pedidos_avaliados), 0), "
        "sum(qtd_nota_1 + qtd_nota_2), sum(qtd_nota_5) "
        f"FROM gold_satisfacao_atraso WHERE {condition}",
    )
    return {
        "nota_media": float(total) / float(reviewed) if reviewed else None,
        "avaliacoes": int(reviewed),
        "notas_1_2": float(low) / float(reviewed) if reviewed else None,
        "nota_5": float(five) / float(reviewed) if reviewed else None,
    }


def test_quality_is_in_the_menu_with_its_blocks(page: Path) -> None:
    """After sales and before reliability, period and state only, cards and blocks in order."""
    root = opened(page)

    titles = [painel_dom.text(link) for link in root.find(".//nav").findall("a")]
    assert titles.index("Vendas") < titles.index("Qualidade") < titles.index("Confiabilidade")
    assert painel_dom.text(root.find(".//h1")) == "Qualidade"
    shown = [
        label.find("select").get("data-filtro")
        for label in root.iter("label")
        if label.get("hidden") is None
    ]
    assert shown == ["de", "ate", "uf"]
    assert [a.get("data-metric") for a in root.iter("article")] == list(CARDS)
    for metric in CARDS:
        assert "Uma nota por pedido, em qualquer status." in painel_dom.text(card(root, metric))
    assert [
        (section.get("data-block"), section.get("class")) for section in root.iter("section")
    ] == [
        ("nota_por_atraso", "bloco bloco-wide"),
        ("distribuicao_notas", "bloco bloco-narrow"),
        ("nota_mensal", "bloco bloco-full"),
        ("categorias_melhores", "bloco bloco-half"),
        ("categorias_piores", "bloco bloco-half"),
        ("termos", "bloco bloco-full"),
    ]


@pytest.mark.parametrize("fragment", HASHES)
def test_quality_cards_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Each card is the direct query on gold; a status in the hash changes nothing."""
    expected = scores(gold_dir, where(fragment, FILTERS))

    root = opened(page, fragment)

    assert expected["avaliacoes"] > 0
    for metric in CARDS:
        assert_value(card(root, metric), expected[metric])
    assert control(root, "uf").get("data-value") == ("" if "uf=" not in fragment else fragment[3:])
    assert root.findall(".//*[@class='nota-filtro']") == []


def test_quality_variation_uses_the_previous_period(gold_dir: Path, page: Path) -> None:
    """March against February, shares in percentage points."""
    current = scores(gold_dir, where("de=2017-03&ate=2017-03", FILTERS))
    previous = scores(gold_dir, where("de=2017-02&ate=2017-02", FILTERS))

    root = opened(page, "de=2017-03&ate=2017-03")

    for metric in CARDS:
        element = card(root, metric)
        if metric in ("notas_1_2", "nota_5"):
            change, unit = current[metric] - previous[metric], " p.p."
        else:
            change, unit = current[metric] / previous[metric] - 1, "%"
        assert float(element.get("data-variation")) == pytest.approx(change)
        assert painel_dom.text(part(element, "card-variation")).endswith(
            f"{brazilian(abs(change) * 100, 1)}{unit} vs. período anterior"
        )


@pytest.mark.parametrize("fragment", HASHES)
def test_score_blocks_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """Delay bands in their order, the five scores and the mean score of each month."""
    condition = where(fragment, FILTERS)
    bands = {
        band: values
        for band, *values in painel_dom.query(
            gold_dir,
            "SELECT faixa_atraso, sum(soma_nota) / sum(pedidos_avaliados), "
            "sum(qtd_nota_1 + qtd_nota_2) / sum(pedidos_avaliados), sum(pedidos_avaliados) "
            f"FROM gold_satisfacao_atraso WHERE {condition} GROUP BY 1",
        )
    }
    ((*by_score,),) = painel_dom.query(
        gold_dir,
        f"SELECT {', '.join(f'sum(qtd_nota_{score})' for score in range(1, 6))} "
        f"FROM gold_satisfacao_atraso WHERE {condition}",
    )
    monthly = painel_dom.query(
        gold_dir,
        "SELECT ano_mes, sum(soma_nota) / sum(pedidos_avaliados) "
        f"FROM gold_satisfacao_atraso WHERE {condition} GROUP BY 1 ORDER BY 1",
    )

    root = opened(page, fragment)

    assert len(bands) == len(BANDS)
    rows = cells(root, "faixas")
    assert [row["faixa_atraso"] for row in rows] == list(BANDS)
    for row in rows:
        mean, low, reviewed = bands[row["faixa_atraso"]]
        assert float(row["nota_media"]) == pytest.approx(mean)
        assert float(row["notas_1_2"]) == pytest.approx(low)
        assert int(row["pedidos_avaliados"]) == reviewed
    shown = painel_dom.text(block(root, "nota_por_atraso"))
    assert all(label in shown for label in BANDS.values())
    distribution = chart(root, "distribuicao")
    assert distribution["x"] == ["1", "2", "3", "4", "5"]
    assert distribution["series"][0]["values"] == by_score
    line = chart(root, "nota_mensal")
    assert line["x"] == [MONTH_LABELS[month] for month, _ in monthly]
    assert line["series"][0]["values"] == [pytest.approx(mean) for _, mean in monthly]


def test_delay_and_score_are_stated_as_association(page: Path) -> None:
    """The block of the delay bands never reads as cause."""
    assert subtitle(opened(page), "nota_por_atraso") == (
        "Associação, e não causa: atraso e nota andam juntos, mas os dados não provam que o "
        "atraso derruba a nota."
    )


def ranking(gold_dir: Path, condition: str, order: str) -> list[tuple]:
    """Return the ten categories of one end of the ranking, straight from gold."""
    return painel_dom.query(
        gold_dir,
        "SELECT categoria, sum(soma_nota) / sum(pedidos_avaliados) AS media, "
        "sum(notas_1_2) / sum(pedidos_avaliados), sum(pedidos_avaliados) "
        f"FROM gold_avaliacao_categoria WHERE {condition} GROUP BY categoria "
        f"HAVING sum(pedidos_avaliados) >= 50 ORDER BY media {order}, categoria LIMIT 10",
    )


def left_out(root: ElementTree.Element, name: str, number: int) -> None:
    """Check the cutoff and the number of categories that a ranking block states."""
    found = block(root, name)
    element = found.find(".//*[@data-indicador='categorias_fora']")
    assert element.get("data-value") == str(number)
    verb = "ficou" if number == 1 else "ficaram"
    assert (
        f"Só categorias com 50 ou mais pedidos avaliados no filtro; {number} {verb} de fora."
        in painel_dom.text(found)
    )


@pytest.mark.parametrize(("fragment", "excluded"), [("", 1), ("uf=SP", 2)])
def test_category_ranking_applies_the_cutoff_under_the_filter(
    gold_dir: Path, page: Path, fragment: str, excluded: int
) -> None:
    """Ten best and ten worst among the categories with 50 or more reviews of the filter."""
    root = opened(page, fragment)

    for name, order in (("categorias_melhores", "DESC"), ("categorias_piores", "ASC")):
        expected = ranking(gold_dir, where(fragment, FILTERS), order)
        rows = cells(root, name)
        assert len(expected) == 10
        assert [
            (
                row["categoria"],
                float(row["nota_media"]),
                float(row["notas_1_2"]),
                int(row["pedidos_avaliados"]),
            )
            for row in rows
        ] == [
            (category, pytest.approx(mean), pytest.approx(low), reviewed)
            for category, mean, low, reviewed in expected
        ]
        assert SHORT not in [row["categoria"] for row in rows]
        left_out(root, name, excluded)


@pytest.mark.parametrize(("fragment", "excluded"), [("uf=RJ", 1), ("de=2017-03&ate=2017-03", 14)])
def test_category_ranking_without_enough_reviews_is_stated(
    page: Path, fragment: str, excluded: int
) -> None:
    """No category reaches the cutoff: an empty message and the number left out."""
    root = opened(page, fragment)

    for name in ("categorias_melhores", "categorias_piores"):
        assert block(root, name).find(".//table") is None
        assert EMPTY in painel_dom.text(block(root, name))
        left_out(root, name, excluded)


@pytest.mark.parametrize("fragment", ["", "de=2017-03&ate=2017-03", "uf=SP"])
def test_terms_equal_gold(gold_dir: Path, page: Path, fragment: str) -> None:
    """The twenty most frequent terms of the filter, ties by term."""
    expected = painel_dom.query(
        gold_dir,
        "SELECT termo, sum(ocorrencias) AS total FROM gold_termos_avaliacao "
        f"WHERE {where(fragment, FILTERS)} GROUP BY termo ORDER BY total DESC, termo",
    )
    assert len(expected) == len(TERMS)

    root = opened(page, fragment)

    rows = cells(root, "termos")
    assert [(row["termo"], int(row["ocorrencias"])) for row in rows] == expected[:20]
    assert subtitle(root, "termos") == (
        "Avaliações com o termo, uma vez cada. Só termos presentes em 50 ou mais avaliações "
        "do período de análise inteiro."
    )


def test_terms_without_data_are_stated(page: Path) -> None:
    """A state without low scores shows the empty message."""
    root = opened(page, "uf=RJ")

    assert block(root, "termos").find(".//table") is None
    assert EMPTY in painel_dom.text(block(root, "termos"))


def test_quality_fits_the_phone_width(page: Path) -> None:
    """One column and no horizontal scroll at 390 px."""
    body = painel_dom.dump_phone(page, TAB)

    assert int(body.get("data-scroll-width")) <= int(body.get("data-client-width"))
    assert body.get("data-columns") == "1"
