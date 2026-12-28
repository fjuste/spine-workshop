"""Acceptance tests for the reliability tab, on synthetic gold."""

import shutil
from decimal import Decimal as D
from functools import cache
from pathlib import Path
from xml.etree import ElementTree

import duckdb
import painel_dom
import pytest
import test_gold

from pipeline import painel
from pipeline.ingest import sql_text

pytestmark = painel_dom.needs_chrome

TAB = "aba=confiabilidade"
# Filters of the other tabs: the reliability tab answers none of them.
FILTERED = f"{TAB}&uf=SP&status=canceled&de=2017-02&ate=2017-02"

# Orders that make every reconciliation figure differ from zero.
EXTRA_ROWS = {
    "orders": [
        # Outside the analysis window.
        "x1|c00|delivered|2018-09-05 10:00:00|||2018-09-08 10:00:00|2018-09-20 00:00:00",
        # Paid, without item.
        "x2|c01|delivered|2017-02-10 10:00:00|||2017-02-18 10:00:00|2017-02-28 00:00:00",
        # Item, without payment.
        "x3|c02|shipped|2017-02-10 10:00:00||||2017-02-28 00:00:00",
        # Paid R$ 1.00 above items plus freight.
        "x4|c03|delivered|2017-02-10 10:00:00|||2017-02-18 10:00:00|2017-02-28 00:00:00",
    ],
    "order_items": [
        "x1|1|p00|s1|2018-09-10 00:00:00|50.00|2.50",
        "x3|1|p00|s1|2017-02-20 00:00:00|40.00|2.50",
        "x4|1|p00|s1|2017-02-20 00:00:00|60.00|2.50",
    ],
    "order_payments": [
        "x1|1|boleto|1|52.50",
        "x2|1|boleto|1|30.00",
        "x4|1|boleto|1|63.50",
    ],
}
SAMPLES = painel_dom.PANEL_SAMPLES | {
    table: [*painel_dom.PANEL_SAMPLES[table], *rows] for table, rows in EXTRA_ROWS.items()
}

VALID = "FROM gold_vendas WHERE venda_valida"
DELIVERY = "FROM gold_entrega_promessa"
REVIEWS = "FROM gold_satisfacao_atraso"
# data-indicador -> query on gold.
INDICATORS = {
    "receita_itens": f"SELECT sum(receita_itens) {VALID}",
    "receita_frete": f"SELECT sum(receita_frete) {VALID}",
    "pedidos": f"SELECT sum(pedidos) {VALID}",
    "ticket_medio": f"SELECT sum(receita_itens) / sum(pedidos) {VALID}",
    "pedidos_entregues": f"SELECT sum(pedidos_entregues) {DELIVERY}",
    "taxa_no_prazo": f"SELECT sum(entregues_no_prazo) / sum(pedidos_entregues) {DELIVERY}",
    "prazo_prometido": f"SELECT sum(soma_prazo_prometido) / sum(pedidos_entregues) {DELIVERY}",
    "prazo_real": f"SELECT sum(soma_prazo_real) / sum(pedidos_entregues) {DELIVERY}",
    "pedidos_avaliados": f"SELECT sum(pedidos_avaliados) {REVIEWS}",
    "nota_media": f"SELECT sum(soma_nota) / sum(pedidos_avaliados) {REVIEWS}",
    "clientes": "SELECT sum(quantidade) FROM gold_mapa WHERE tipo = 'cliente'",
    "vendedores": "SELECT sum(quantidade) FROM gold_mapa WHERE tipo = 'vendedor'",
}
NAMES = [
    "Período de análise",
    "Receita de itens",
    "Receita de frete",
    "Pedidos",
    "Ticket médio",
    "Valor pago",
    "Pedidos entregues",
    "Entrega no prazo",
    "Atraso",
    "Prazo prometido",
    "Prazo real",
    "Pedidos avaliados",
    "Nota média",
    "Clientes",
    "Vendedores",
]
ORDER_OF_RESULTS = "CASE resultado WHEN 'falha' THEN 0 WHEN 'alerta' THEN 1 ELSE 2 END"


@pytest.fixture(scope="module")
def gold_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Gold built once from the panel rows and the extra orders."""
    return test_gold.build(tmp_path_factory.mktemp("confiabilidade"), SAMPLES)


@pytest.fixture(scope="module")
def page(gold_dir: Path) -> Path:
    """Panel written beside the synthetic gold, never over the versioned one."""
    output = gold_dir.parent / "index.html"
    painel.run(gold_dir, output)
    return output


@cache
def rendered(page: Path, fragment: str = TAB) -> ElementTree.Element:
    """Dump each state of the page once."""
    return painel_dom.dump(page, fragment)


def block(root: ElementTree.Element, name: str) -> ElementTree.Element:
    """Return one block of the tab."""
    found = root.find(f".//section[@data-block='{name}']")
    assert found is not None, name
    return found


def subtitle(root: ElementTree.Element, name: str) -> str:
    """Return the subtitle of a block."""
    return painel_dom.text(block(root, name).find("p[@class='subtitulo']"))


def cells(root: ElementTree.Element, name: str) -> list[dict[str, str]]:
    """Return the raw values of each row of a table, by column."""
    table = root.find(f".//table[@data-table='{name}']")
    assert table is not None, name
    return [
        {cell.get("data-col"): cell.get("data-value") for cell in row.findall("td")}
        for row in table.find("tbody").findall("tr")
    ]


def indicator(root: ElementTree.Element, name: str) -> ElementTree.Element:
    """Return the element of one indicator."""
    found = root.findall(f".//*[@data-indicador='{name}']")
    assert len(found) == 1, name
    return found[0]


def value_of(gold_dir: Path, sql: str) -> object:
    """Return the single value of a query on gold."""
    ((value,),) = painel_dom.query(gold_dir, sql)
    return value


def test_tab_shows_its_blocks_without_cards_or_filters(page: Path) -> None:
    """Last tab of the menu, six blocks, no card, no filter control and no filter note."""
    root = rendered(page, FILTERED)

    assert root.find(".//body").get("data-aba") == "confiabilidade"
    links = root.find(".//nav").findall("a")
    assert painel_dom.text(links[-1]) == "Confiabilidade"
    assert links[-1].get("aria-current") == "page"
    assert painel_dom.text(root.find(".//h1")) == "Confiabilidade"
    assert root.findall(".//article") == []
    assert root.find(".//div[@class='filtros']").get("hidden") is not None
    assert root.findall(".//*[@class='nota-filtro']") == []
    assert [
        (section.get("data-block"), section.get("class")) for section in root.iter("section")
    ] == [
        ("definicoes", "bloco bloco-full"),
        ("conciliacao", "bloco bloco-half"),
        ("ponte", "bloco bloco-half"),
        ("verificacoes", "bloco bloco-full"),
        ("perfil", "bloco bloco-full"),
        ("carga", "bloco bloco-full"),
    ]


@pytest.mark.parametrize("fragment", [TAB, FILTERED])
def test_definitions_show_the_gold_values(gold_dir: Path, page: Path, fragment: str) -> None:
    """Every indicator has a definition and the value of gold, whatever the hash filters."""
    root = rendered(page, fragment)
    definitions = block(root, "definicoes")

    assert painel_dom.text(definitions.find(".//*[@class='texto']/p")) == (
        "Definições decididas pelo responsável do projeto, ainda não confirmadas pelas áreas "
        "comercial e de operações."
    )
    assert [painel_dom.text(term) for term in definitions.iter("dt")] == NAMES
    texts = [painel_dom.text(text) for text in definitions.iter("dd")]
    assert len(texts) == len(NAMES) and all(texts)
    assert texts[0] == "Compras de jan/2017 a ago/2018. O mês é sempre o da compra."
    shown = [e.get("data-indicador") for e in definitions.iter() if e.get("data-indicador")]
    assert shown == list(INDICATORS)
    for name, sql in INDICATORS.items():
        raw = indicator(definitions, name).get("data-value")
        assert float(raw) == pytest.approx(float(value_of(gold_dir, sql))), name
    for name in ("receita_itens", "receita_frete"):
        raw = indicator(definitions, name).get("data-value")
        assert D(raw) == value_of(gold_dir, INDICATORS[name])
    assert painel_dom.text(indicator(definitions, "receita_itens")).startswith("R$ ")
    assert painel_dom.text(indicator(definitions, "taxa_no_prazo")).endswith("%")
    assert painel_dom.text(indicator(definitions, "prazo_real")).endswith(" dias")


def test_reconciliation_equals_gold(gold_dir: Path, page: Path) -> None:
    """Totals, divergent orders, difference and bridge over the whole base."""
    root = rendered(page)
    base = "FROM gold_conciliacao"
    window = "ano_mes IN (SELECT ano_mes FROM gold_vendas)"
    total, canceled, outside, official = painel_dom.query(
        gold_dir,
        f"SELECT sum(receita_itens), sum(receita_itens) FILTER ({window} AND NOT venda_valida), "
        f"sum(receita_itens) FILTER (NOT ({window})), "
        f"sum(receita_itens) FILTER ({window} AND venda_valida) {base}",
    )[0]
    counts = painel_dom.query(
        gold_dir,
        "SELECT sum(pedidos_divergentes), sum(pedidos_sem_item), sum(pedidos_sem_pagamento) "
        f"{base}",
    )[0]
    assert canceled and outside and all(counts)

    ((delivered, items, with_freight, paid, difference),) = painel_dom.query(
        gold_dir,
        "SELECT sum(receita_itens) FILTER (status = 'delivered'), sum(receita_itens), "
        f"sum(receita_itens + receita_frete), sum(valor_pago), sum(diferenca) {base}",
    )
    totals = cells(root, "conciliacao_totais")
    assert [(row["conta"], D(row["total"])) for row in totals] == [
        ("Preço dos itens, só pedidos entregues", delivered),
        ("Preço dos itens, todos os pedidos", items),
        ("Preço dos itens mais frete", with_freight),
        ("Valor pago no gateway", paid),
    ]
    divergent = cells(root, "conciliacao_divergencias")
    assert [(row["caso"], int(row["pedidos"])) for row in divergent] == [
        ("Valor pago difere de itens mais frete em mais de um centavo", counts[0]),
        ("Pedidos sem nenhum item", counts[1]),
        ("Pedidos sem pagamento", counts[2]),
    ]
    assert D(indicator(root, "diferenca").get("data-value")) == difference
    line = painel_dom.text(block(root, "conciliacao"))
    assert "Valor pago menos itens mais frete: " in line
    assert "R$" in painel_dom.text(indicator(root, "diferenca"))

    bridge = cells(root, "conciliacao_ponte")
    assert [(row["passo"], D(row["valor"])) for row in bridge] == [
        ("Preço de todos os itens da base", total),
        ("Menos cancelados e indisponíveis do período", -canceled),
        ("Menos todos os pedidos fora do período", -outside),
        ("Receita de itens oficial", official),
    ]
    assert sum(D(row["valor"]) for row in bridge[:3]) == D(bridge[3]["valor"])
    assert official == value_of(gold_dir, INDICATORS["receita_itens"])
    assert "difere dos cartões de Vendas de propósito" in subtitle(root, "conciliacao")
    assert "Não muda com os filtros." in subtitle(root, "conciliacao")


def checks(gold_dir: Path) -> list[tuple]:
    """Return the quality results in screen order."""
    return painel_dom.query(
        gold_dir,
        "SELECT camada, tabela, verificacao, registros_afetados, resultado "
        f"FROM gold_qualidade_dados ORDER BY {ORDER_OF_RESULTS}, camada, tabela, verificacao",
    )


def tags(root: ElementTree.Element) -> list[tuple[str, str]]:
    """Return the class and text of the status tag of each check."""
    table = root.find(".//table[@data-table='verificacoes']")
    return [
        (span.get("class"), painel_dom.text(span))
        for span in table.iter("span")
        if "etiqueta" in span.get("class", "").split()
    ]


def test_every_check_is_listed_with_its_status(gold_dir: Path, page: Path) -> None:
    """One row per check, alerts first, the status as text in a grey tag."""
    root = rendered(page)
    expected = checks(gold_dir)

    listed = cells(root, "verificacoes")

    assert [
        (
            row["camada"],
            row["tabela"],
            row["verificacao"],
            int(row["registros_afetados"]),
            row["resultado"],
        )
        for row in listed
    ] == expected
    assert tags(root) == [("etiqueta", row[4]) for row in expected]
    results = [row[4] for row in expected]
    assert "alerta" in results and "ok" in results
    assert subtitle(root, "verificacoes") == (
        f"{len(results)} verificações na última carga: {results.count('ok')} ok, "
        f"{results.count('alerta')} em alerta, 0 com falha."
    )


def test_only_a_failure_is_coral(gold_dir: Path, tmp_path: Path) -> None:
    """A failed check comes first and is the only coral tag."""
    failed = tmp_path / "gold"
    shutil.copytree(gold_dir, failed)
    source = sql_text(str(gold_dir / "gold_qualidade_dados.parquet"))
    target = sql_text(str(failed / "gold_qualidade_dados.parquet"))
    # The last check in file order, so the screen order has to move it.
    last = painel_dom.query(
        gold_dir,
        "SELECT camada, tabela, verificacao FROM gold_qualidade_dados ORDER BY ALL DESC LIMIT 1",
    )[0]
    match = "camada = {} AND tabela = {} AND verificacao = {}".format(*map(sql_text, last))
    with duckdb.connect() as con:
        con.execute(
            "COPY (SELECT * REPLACE ("
            f"CASE WHEN {match} THEN 'falha' ELSE resultado END AS resultado) "
            f"FROM read_parquet({source})) TO {target} (FORMAT parquet)"
        )
    output = tmp_path / "index.html"
    painel.run(failed, output)

    root = painel_dom.dump(output, TAB)

    first = cells(root, "verificacoes")[0]
    assert (first["camada"], first["tabela"], first["verificacao"]) == last
    shown = tags(root)
    assert shown[0] == ("etiqueta etiqueta-alerta", "falha")
    assert [tag[0] for tag in shown[1:]] == ["etiqueta"] * (len(shown) - 1)
    assert "1 com falha." in subtitle(root, "verificacoes")


def test_table_profile_equals_gold(gold_dir: Path, page: Path) -> None:
    """Rows and duplicated keys per table, nulls and distinct values per column."""
    root = rendered(page)
    tables = painel_dom.query(
        gold_dir,
        "SELECT tabela, min(linhas), count(*), min(duplicadas_na_chave) FROM gold_perfil "
        "GROUP BY tabela ORDER BY tabela",
    )

    listed = cells(root, "perfil_tabelas")

    assert [
        (r["tabela"], int(r["linhas"]), int(r["colunas"]), int(r["duplicadas_na_chave"]))
        for r in listed
    ] == tables
    columns = painel_dom.query(
        gold_dir,
        "SELECT tabela, coluna, nulos, pct_nulos, distintos FROM gold_perfil "
        "ORDER BY camada, tabela, coluna",
    )
    listed = cells(root, "perfil_colunas")
    assert [(r["tabela"], r["coluna"], int(r["nulos"]), int(r["distintos"])) for r in listed] == [
        (table, column, nulls, distinct) for table, column, nulls, _, distinct in columns
    ]
    assert [float(r["pct_nulos"]) for r in listed] == pytest.approx(
        [row[3] / 100 for row in columns]
    )
    assert any(row[3] for row in columns)


def test_load_date_is_the_one_of_the_run(gold_dir: Path, page: Path) -> None:
    """The date of the quality results of the run, in Brazilian format."""
    stamp = value_of(gold_dir, "SELECT max(executado_em) FROM gold_qualidade_dados")

    shown = indicator(rendered(page), "carga")

    assert shown.get("data-value") == stamp
    day = f"{stamp[8:10]}/{stamp[5:7]}/{stamp[:4]}"
    assert painel_dom.text(shown) == f"Carga de {day} {stamp[11:16]} UTC"


def test_phone_width_has_no_horizontal_scroll(page: Path) -> None:
    """One column at 390 px, without horizontal scroll."""
    body = painel_dom.dump_phone(page, TAB)

    assert body.get("data-inner-width") == "390"
    assert int(body.get("data-scroll-width")) <= int(body.get("data-client-width"))
    assert body.get("data-columns") == "1"
