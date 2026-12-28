"""Acceptance tests for the workshop deck and its run sheet."""

import json
import re
from pathlib import Path
from xml.etree import ElementTree

import painel_dom
import pytest

ROOT = Path(__file__).parent.parent
DECK = ROOT / "workshop" / "slides.html"
RUN_SHEET = ROOT / "workshop" / "roteiro.md"
HEADING = re.compile(r"^## (\S+) · (\d+)–(\d+) min$", re.MULTILINE)
WORDS_PER_MINUTE = 130
MIN_FONT_PX = 22

MEASURE = """
const slides = [...document.querySelectorAll('.slide')];
document.body.dataset.medidas = JSON.stringify(slides.map(slide => {
  slides.forEach(other => other.classList.toggle('ativo', other === slide));
  slide.classList.add('revelado');
  const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
  const sizes = [];
  while (walker.nextNode()) {
    if (walker.currentNode.data.trim()) {
      sizes.push(parseFloat(getComputedStyle(walker.currentNode.parentElement).fontSize));
    }
  }
  return {
    id: slide.id, font: Math.min(...sizes),
    width: slide.clientWidth, height: slide.clientHeight,
    scrollWidth: slide.scrollWidth, scrollHeight: slide.scrollHeight,
  };
}));
"""


def press(*keys: str) -> str:
    """Return a script that presses the keys and records the state after each one."""
    return f"""
const states = [];
for (const key of {json.dumps(keys)}) {{
  document.dispatchEvent(new KeyboardEvent('keydown', {{ key, bubbles: true }}));
  const slide = document.querySelector('.slide.ativo');
  const answer = slide.querySelector('.resposta');
  states.push([slide.id, answer ? getComputedStyle(answer).visibility : null]);
}}
document.body.dataset.estados = JSON.stringify(states);
"""


def body(fragment: str = "", script: str = "") -> ElementTree.Element:
    """Return the body of the deck after it rendered."""
    found = painel_dom.dump(DECK, fragment, script).find(".//body")
    assert found is not None
    return found


def slides() -> list[ElementTree.Element]:
    """Return the slides as written in the file."""
    root = painel_dom.parse(DECK.read_text(encoding="utf-8"))
    return [node for node in root.iter("section") if "slide" in node.get("class", "").split()]


def sections() -> dict[str, tuple[int, int, str]]:
    """Return start, end and text of each slide section of the run sheet."""
    parts = HEADING.split(RUN_SHEET.read_text(encoding="utf-8"))[1:]
    return {
        parts[at]: (int(parts[at + 1]), int(parts[at + 2]), parts[at + 3])
        for at in range(0, len(parts), 4)
    }


def test_run_sheet_follows_the_deck() -> None:
    """Same slides, same order, contiguous minutes from 0 to 60."""
    planned = sections()
    assert list(planned) == [slide.get("id") for slide in slides()]
    assert len(planned) == 20
    clock = 0
    for name, (start, end, _) in planned.items():
        assert start == clock and end > start, name
        clock = end
    assert clock == 60


def test_lines_fit_their_slot() -> None:
    """Each section has its three fields and lines that fit the time."""
    for name, (start, end, content) in sections().items():
        found = re.search(r"\*\*Na tela:\*\*.+\*\*Fala:\*\*(.+)\*\*Passagem:\*\*.+", content, re.S)
        assert found, name
        assert 0 < len(found[1].split()) <= (end - start) * WORDS_PER_MINUTE, name


def test_deck_is_self_contained() -> None:
    """Nothing is loaded from the network or from another file."""
    html = DECK.read_text(encoding="utf-8")
    assert not re.findall(r"(?:src|href)=[\"'](?!#|data:|\.\./painel/index\.html)[^\"']*", html)
    assert not re.findall(r"url\((?![\"']?data:)[^)]*\)|@import|fetch\(", html)


def test_quoted_facts_match_their_source() -> None:
    """Every element with data-fonte repeats text of that file."""
    quotes = [
        (node.get("data-fonte", ""), painel_dom.text(node))
        for slide in slides()
        for node in slide.iter()
        if node.get("data-fonte")
    ]
    assert len(quotes) >= 8
    for source, quote in quotes:
        content = " ".join((ROOT / source).read_text(encoding="utf-8").split())
        assert quote and quote in content, (source, quote)


def test_run_sheet_has_the_demo() -> None:
    """The preparation, the demo and the fallbacks are written down."""
    before = HEADING.split(RUN_SHEET.read_text(encoding="utf-8"))[0]
    for expected in (
        "## Preparação",
        "## Demo ao vivo",
        "## Se algo falhar",
        "git clone -b develop",
        "cp -r data",
        "uv sync",
        "/spine-plan skip discovery",
        "/spine-execute",
        "minuto 20",
        "minuto 45",
    ):
        assert expected in before, expected


@painel_dom.needs_chrome
def test_slides_fit_the_stage() -> None:
    """No slide overflows the stage and no text is too small for the room."""
    measured = json.loads(body(script=MEASURE).get("data-medidas", "[]"))
    assert len(measured) == 20
    for slide in measured:
        assert (slide["width"], slide["height"]) == (1280, 720), slide
        assert slide["scrollWidth"] <= 1280 and slide["scrollHeight"] <= 720, slide
        assert slide["font"] >= MIN_FONT_PX, slide


@painel_dom.needs_chrome
@pytest.mark.parametrize(
    ("fragment", "keys", "expected"),
    [
        (
            "",
            ("ArrowRight", "ArrowRight", "ArrowRight", "ArrowLeft"),
            [
                ["votacao", "hidden"],
                ["votacao", "visible"],
                ["painel", None],
                ["votacao", "visible"],
            ],
        ),
        ("99", ("PageDown",), [["votacao", "hidden"]]),
        (
            "abc",
            ("End", "PageUp", "Home"),
            [["perguntas", None], ["comecar", None], ["capa", None]],
        ),
    ],
)
def test_keys_and_vote(fragment: str, keys: tuple[str, ...], expected: list) -> None:
    """Keys move through the deck and the vote reveals before it leaves."""
    assert json.loads(body(fragment, press(*keys)).get("data-estados", "[]")) == expected
