"""Helpers of the panel tests: synthetic gold, headless Chrome and DuckDB on gold."""

import shutil
import subprocess
import tempfile
from decimal import Decimal as D
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

import duckdb
import pytest
import test_gold

from pipeline import gold

CHROME = shutil.which("google-chrome")
needs_chrome = pytest.mark.skipif(CHROME is None, reason="google-chrome not found")

CATEGORIES = (
    "perfumaria",
    "bebes",
    "cama_mesa_banho",
    "moveis_decoracao",
    "brinquedos",
    "esporte_lazer",
    "beleza_saude",
    "relogios_presentes",
    "utilidades_domesticas",
    "informatica_acessorios",
    "ferramentas_jardim",
    # As long as the longest source name, which widens the category control.
    "portateis_cozinha_e_preparadores_de_alimentos",
)
MONTHS = ("2017-01", "2017-02", "2017-03", "2018-08")
CITIES = 12
# The last city has a postal code prefix without coordinates.
NO_COORDINATES = CITIES - 1
# seller -> (postal code prefix, registered state)
SELLERS = {"s1": ("01000", "SP"), "s2": ("88000", "PR"), "s3": ("30000", "MG")}


def _state(city: int) -> str:
    return "SP" if city < 7 else "RJ"


def _samples() -> dict[str, list[str]]:
    """Return 24 orders over 4 months, 12 cities and 12 categories, as CSV rows."""
    rows: dict[str, list[str]] = {
        table: [test_gold.SAMPLES[table][0]] for table in test_gold.SAMPLES
    }
    for number in range(24):
        order, month, city = f"o{number:02d}", MONTHS[number % 4], number % CITIES
        status = "canceled" if number % 11 == 5 else "shipped" if number % 7 == 3 else "delivered"
        delivered = f"{month}-18 10:00:00" if status == "delivered" else ""
        category = number % len(CATEGORIES)
        price = D(1000 * (category + 1)) + D(number) / 100
        items = [(category, "s1" if number % 3 else "s3", price)]
        if number == 1:
            # One category bought from sellers of two states.
            items.append((category, "s2", D("15.50")))
        paid = sum((value + D("2.50") for _, _, value in items), D(0))
        payments = [("credit_card", 1, paid)]
        if number == 2:
            payments = [("credit_card", 3, paid - D("10.00")), ("voucher", 1, D("10.00"))]
        elif number % 5 == 0:
            payments = [("boleto", 1, paid)]

        rows["orders"].append(
            f"{order}|c{number:02d}|{status}|{month}-10 10:00:00|||{delivered}|{month}-28 00:00:00"
        )
        rows["customers"].append(
            f"c{number:02d}|u{number:02d}|{10001 + city}|city {city + 1:02d}|{_state(city)}"
        )
        for position, (product, seller, value) in enumerate(items, 1):
            rows["order_items"].append(
                f"{order}|{position}|p{product:02d}|{seller}|{month}-20 00:00:00|{value}|2.50"
            )
        for position, (kind, installments, value) in enumerate(payments, 1):
            rows["order_payments"].append(f"{order}|{position}|{kind}|{installments}|{value}")
        if status == "delivered" and number % 2 == 0:
            rows["order_reviews"].append(
                f"r{number:02d}|{order}|{1 + number % 5}|||{month}-19 00:00:00|{month}-20 00:00:00"
            )
    for index, category in enumerate(CATEGORIES):
        rows["products"].append(f"p{index:02d}|{category}|40|287|1|225|16|10|14")
        rows["category_translation"].append(f"{category}|{category}")
    for seller, (prefix, state) in SELLERS.items():
        rows["sellers"].append(f"{seller}|{prefix}|town|{state}")
        rows["geolocation"].append(f"{prefix}|-23.50|-46.60|town|{state}")
    for city in range(CITIES):
        if city != NO_COORDINATES:
            rows["geolocation"].append(
                f"{10001 + city}|{-20 - city / 10}|-45.00|city {city + 1:02d}|{_state(city)}"
            )
    return rows


PANEL_SAMPLES: dict[str, list[str]] = _samples()


def panel_gold(root: Path) -> Path:
    """Build every layer under root from the panel rows and return the gold folder."""
    return test_gold.build(root, PANEL_SAMPLES)


def query(gold_dir: Path, sql: str) -> list[tuple]:
    """Run a query with one view per gold table and return its rows."""
    with duckdb.connect() as con:
        for table in gold.TABLES:
            path = gold_dir / f"{table}.parquet"
            con.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{path}')")
        return con.execute(sql).fetchall()


class _TreeParser(HTMLParser):
    """Turn a dumped DOM into an ElementTree."""

    VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())

    def __init__(self) -> None:
        super().__init__()
        self.builder = ElementTree.TreeBuilder()
        self.open: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.builder.start(tag, {name: value or "" for name, value in attrs})
        if tag in self.VOID:
            self.builder.end(tag)
        else:
            self.open.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag not in self.open:
            return
        while True:
            last = self.open.pop()
            self.builder.end(last)
            if last == tag:
                return

    def handle_data(self, data: str) -> None:
        if self.open:
            self.builder.data(data)


def parse(html: str) -> ElementTree.Element:
    """Parse HTML text into an element tree."""
    parser = _TreeParser()
    parser.feed(html)
    parser.close()
    while parser.open:
        parser.builder.end(parser.open.pop())
    return parser.builder.close()


def text(element: ElementTree.Element) -> str:
    """Return the text of an element, with plain spaces."""
    return " ".join("".join(element.itertext()).replace("\xa0", " ").split())


def chrome(url: str, profile: Path, dark: bool = False, extra: tuple[str, ...] = ()) -> str:
    """Open a URL in headless Chrome and return the DOM after the scripts ran."""
    command = [
        str(CHROME),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        f"--user-data-dir={profile}",
        "--window-size=1366,768",
        "--virtual-time-budget=10000",
        "--host-resolver-rules=MAP * ~NOTFOUND",
        f"--blink-settings=preferredColorScheme={0 if dark else 1}",
        *extra,
        "--dump-dom",
        url,
    ]
    done = subprocess.run(command, capture_output=True, text=True, timeout=60, check=True)
    return done.stdout


def dump(
    page: Path, fragment: str = "", script: str = "", dark: bool = False
) -> ElementTree.Element:
    """Return the DOM of the panel opened at a URL hash.

    Args:
        page: The panel file.
        fragment: URL hash without "#".
        script: JavaScript run on a copy of the page after it rendered.
        dark: Emulate a system that prefers the dark theme.
    """
    with tempfile.TemporaryDirectory() as folder:
        if script:
            before, end, after = page.read_text(encoding="utf-8").rpartition("</body>")
            page = Path(folder) / "page.html"
            injected = f"<script>setTimeout(() => {{{script}}}, 100)</script>"
            page.write_text(before + injected + end + after, encoding="utf-8")
        url = f"{page.resolve().as_uri()}#{fragment}"
        root = parse(chrome(url, Path(folder) / "profile", dark))
    body = root.find(".//body")
    assert body is not None and body.get("data-erro") is None, body.get("data-erro")
    assert body.get("data-pronto") == "1", "the page did not render"
    return root


def dump_phone(page: Path, fragment: str = "") -> ElementTree.Element:
    """Return the body of a wrapper that measures the panel inside a 390 px iframe.

    Headless Chrome opens no window under 500 px, hence the iframe. The body holds
    data-inner-width, data-scroll-width, data-client-width and data-columns (distinct
    left positions of the blocks), beside data-pronto and data-erro of the panel.
    """
    source = f"{page.resolve().as_uri()}#{fragment}"
    wrapper = f"""<!doctype html><body>
<iframe id="panel" src="{source}" width="390" height="800" style="border:0"></iframe>
<script>
const panel = document.getElementById('panel');
panel.addEventListener('load', () => setTimeout(() => {{
  const view = panel.contentWindow, inner = view.document;
  const lefts = new Set([...inner.querySelectorAll('.bloco')].map(block => block.offsetLeft));
  Object.assign(document.body.dataset, {{
    innerWidth: view.innerWidth,
    scrollWidth: inner.documentElement.scrollWidth,
    clientWidth: inner.documentElement.clientWidth,
    columns: lefts.size,
    pronto: inner.body.dataset.pronto || '',
  }});
  if (inner.body.dataset.erro) document.body.dataset.erro = inner.body.dataset.erro;
}}, 500));
</script></body>"""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "phone.html"
        path.write_text(wrapper, encoding="utf-8")
        dom = chrome(
            path.as_uri(), Path(folder) / "profile", extra=("--allow-file-access-from-files",)
        )
    body = parse(dom).find(".//body")
    assert body is not None and body.get("data-erro") is None, body.get("data-erro")
    assert body.get("data-pronto") == "1", "the panel did not render"
    return body
