---
task_id: fj-016
title: Workshop slides, run sheet and speaker lines
goal: "A one-hour Spine workshop is ready to present: an offline HTML deck, and a Portuguese run sheet with speaker lines and a prepared live demo."
status: DONE
tags:
  - type/docs
  - area/ui
branch: feature/fj-016-workshop-slides
base: develop
execution_skill: executing-plans
roadmap_idea:
epic:
depends_on: []
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: [LEARN-001, LEARN-002]
---

# fj-016-workshop-slides

## Discovery notes

`@grill-me` ran on 2026-12-28 with two questions; the rest was already settled by the outline the pilot accepted in the same session.

- **Audience:** Selbetti developers. The talk shows files, terminal, tests and commits; agents, subagents and skills get 10 minutes.
- **Format:** one HTML file in the repository, presented from disk. Not PowerPoint, not a published page.
- **No hands-on:** the build took about 6 hours, mostly agent time. The talk follows one number (the official revenue) through the finished repository.
- **Live demo:** kept, as proposed: one small task, planned beforehand, executed in a copy of the repository while the talk goes on, with a second copy already finished as the fallback.
- **Session replays become slides:** instead of `claude --resume` on stage, the deck shows short verbatim excerpts. The excerpts needed are in § Data contract, so the executor does not open session logs.
- **Language:** slides and run sheet in pt-BR, because they are what the audience sees and what the pilot reads aloud (same reason as `docs/definicoes.md`). Test code, comments and this file stay English.
- **Speaker lines have one home:** `workshop/roteiro.md`. The deck has no presenter view and no copy of the lines, so they cannot drift.
- **Out of scope:** PDF or PowerPoint export, presenter view, timer, publishing the deck, take-home exercise, any change to `pipeline/` or `painel/`, preparing the demo copies (the pilot does it from the run sheet, because `/spine-plan` and `/spine-execute` are typed by a person).
- No glossary term and no ledger decision: nothing here is hard to reverse.

## Objective

Turn the finished project into a one-hour talk (50 minutes plus 10 of questions) that explains Spine to developers: the delivery cycle, the commands, project memory, rules, skills, scripts, agents and subagents. The thread is one question, "qual foi a receita da Vivalar?", followed from the vote on the first minutes to the decision, the epic, the task, the test and the number on the panel.

Two artifacts:

- `workshop/slides.html`: 20 slides in one self-contained file. Plain HTML, CSS and JavaScript, no dependency, no build step, no network.
- `workshop/roteiro.md`: the run sheet. Preparation checklist, demo, then one section per slide with time, what is on screen, the lines to say and the bridge to the next slide.

## Inputs

- `docs/definicoes.md` (revenue options, official numbers)
- `docs/memory/ledger/decisions/2026-12-28-official-revenue-item-price.md`
- `docs/memory/ledger/learnings/LEARN-003-short-sample-names-hid-phone-overflow.md`, `LEARN-004-unstubbed-steps-ran-in-entry-point-test.md`
- `docs/memory/epics/fj-E02-one-definition-per-number.md`, `docs/memory/completed_tasks/fj-007-silver-facts.md`
- `.spine/README.md` (§ How Spine works, § Commands), `.claude/skills/spine-*/SKILL.md` (`model:` line)
- `painel/index.html` (read only; source of the screenshot)
- `tests/painel_dom.py` (headless Chrome helpers to reuse; do not change)

## Expected Outputs

- `workshop/slides.html`
- `workshop/roteiro.md`
- `tests/test_workshop.py`

## Data contract

### Slides

The `id` is the slide's `<section id>` and its heading in the run sheet. Minutes are contiguous from 0 to 60.

| # | id | Min | Title on screen | What the slide shows |
|---|---|---|---|---|
| 1 | `capa` | 0–1 | Spine: como um agente entrega sem se perder | Subtitle "A história de um número", Selbetti Tecnologia |
| 2 | `votacao` | 1–3 | Qual foi a receita da Vivalar? | Four options A–D (13,59 / 15,84 / 16,01 / 20,31 milhões). Next key reveals what each one is; D is marked "erro de junção" |
| 3 | `painel` | 3–5 | R$ 13.449.529,68 | Panel screenshot and a link that opens `../painel/index.html`. Note: "só o período de análise, sem cancelados e indisponíveis" |
| 4 | `problema` | 5–7 | O agente sabe programar. O que falta? | Three gaps: esquece entre sessões, decide sem avisar, diz que terminou sem provar |
| 5 | `tres-partes` | 7–10 | Spine em três partes | Regras, Memória, Comandos e scripts, one line and one path each. Footer: "O modelo escreve o texto. Os scripts fazem a mecânica." |
| 6 | `onde-estamos` | 10–13 | "Onde estamos?" | Live: new session, that question. The slide holds an excerpt of the `brief` output as fallback |
| 7 | `mapa-memoria` | 13–16 | A memória é uma pasta no Git | Tree of `docs/memory/`: `global/`, `ledger/`, `epics/`, `active_tasks/`, `completed_tasks/`, with one line each. "A sessão começa pelo resumo (`digest`), não por todos os arquivos" |
| 8 | `decisao-aprendizado` | 16–20 | O que ela guarda: porquês e tropeços | Two cards: the revenue decision (decision, why, rejected options) and LEARN-003 (symptom, cause, prevention) |
| 9 | `ciclo` | 20–23 | O ciclo de entrega | Diagram: bootstrap → roadmap → epic ou plan → execute → harvest → roadmap. The demo starts here |
| 10 | `meta-epico` | 23–26 | Da meta à tarefa | G2 → I2 → `fj-E02` → `fj-005`, `fj-006`, `fj-007`, `fj-008` |
| 11 | `pergunta` | 26–29 | O humano decide | The verbatim question on revenue with its 3 options, the chosen one marked. "34 rodadas de perguntas no planejamento e nas revisões. Nenhuma durante a execução" |
| 12 | `tarefa` | 29–32 | A tarefa fj-007: teste primeiro | Red: "11 failed, 12 passed". Green: "62 passed". Three facts of the task file: critérios, notas de execução, evidência |
| 13 | `harvest` | 32–35 | Colher: fechar, registrar, integrar | Task file moves to `completed_tasks/`, delivery entry, commit, merge in `develop`. "Nenhum script faz push" |
| 14 | `regras-skills-scripts` | 35–39 | Quem faz o quê | Table: regra (sempre carregada), skill (carregada quando chamada), comando (skill que uma pessoa digita), script (determinístico), subagente (contexto novo) with one real example each |
| 15 | `subagentes` | 39–42 | 30 subagentes, 15 tarefas | 15 squares "planejar" and 15 "executar". "Cada um recebe arquivos, não a conversa". Executions run one at a time |
| 16 | `tempo` | 42–45 | Para onde foram as 6 horas | One stacked bar: planejar 2h41, executar 2h26, demais 0h46. Opus: bootstrap, roadmap, epic, plan. Sonnet: execute, harvest, commit |
| 17 | `demo` | 45–47 | E a nossa tarefa? | Return to the demo copy: status, test, new column on the panel |
| 18 | `errado` | 47–49 | O que deu errado | LEARN-004 (the test rewrote the panel), the maps that needed a person to look, the definitions not confirmed by sales and operations |
| 19 | `comecar` | 49–50 | Comece no seu projeto | `spine.py install`, `/spine-bootstrap`, `/spine-roadmap`, `/spine-plan`, `/spine-execute`, `/spine-harvest` |
| 20 | `perguntas` | 50–60 | Perguntas | Repository path and three questions to start the talk if the room is quiet |

### Facts not found in repository files

Measured on 2026-12-28 from the session logs and the commit times. Use them as written; do not recompute.

| Fact | Value | Source |
|---|---|---|
| Working day | 09:19 to 15:12 | first session event, last commit |
| Planning time | 2h41 (09:19–09:57, 10:27–11:09, 11:28–12:49) | sessions and the three `docs: plan epic` commits. Includes bootstrap and roadmap |
| Execution time | 2h26 (09:57–10:10, 11:09–11:25, 12:49–14:46) | commit times, plan commit to `docs: update global memory` |
| Remaining time | 0h46: reviews, commits, intervals | difference |
| Subagents | 30: one planned and one executed each of the 15 tasks | session logs |
| Question rounds to the pilot | 34; none while an epic was executing | session logs |
| Time to answer the revenue question | about 30 seconds | session log, 10:28 |

All three times include the pilot's pauses: say "tempo de relógio", never "tempo do agente".

### Verbatim revenue question (slide `pergunta`)

> Definição 1 de 6, receita oficial. O perfil mostra: preço dos itens R$ 13,59 mi, itens mais frete R$ 15,84 mi, valor pago R$ 16,01 mi. O pago difere em 303 pedidos e inclui R$ 0,16 mi de 775 pedidos sem item. Qual é a receita oficial da Vivalar?

Options: "Receita de itens (Recomendado)" (chosen), "Itens mais frete", "Valor pago".

### Page contract

- `<main>` holds 20 `<section class="slide" id="…">`. The current one has the class `ativo`; only it is displayed.
- The stage is 1280×720 CSS px, scaled as a whole to the window with `transform: scale()`, centered.
- URL hash is the slide number (`#3`). An invalid or empty hash opens slide 1.
- Keys: ArrowRight, PageDown and Space go forward; ArrowLeft and PageUp go back; Home and End jump. PageDown and PageUp are what a clicker sends.
- On `votacao`, forward first adds the class `revelado` to the section; the next forward leaves the slide. `.resposta` elements have `visibility: hidden` until then.
- After the first render, `document.body.dataset.pronto = '1'`; a script error sets `data-erro` (same contract as the panel, so `painel_dom.dump` works).
- A number or quote taken from a repository file sits in an element with `data-fonte="<path from the root>"`, and its text appears in that file as written.
- Text is never smaller than 22 px on the stage. Colors: green `#00764B`, orange `#EE8744`, navy `#0E2841`, text `#1A1A1A`, white background. Orange is for marks and borders only, never for text on white (contrast is too low). Font: `"Segoe UI", system-ui, sans-serif`; code in `Consolas, ui-monospace, monospace`.
- Style by class; no bare `svg` selector (LEARN-002).

### Run sheet contract

```markdown
# Roteiro do workshop Spine

## Preparação
## Demo ao vivo
## Se algo falhar

## capa · 0–1 min
**Na tela:** …
**Fala:** …
**Passagem:** …
```

One `## <id> · <start>–<end> min` heading per slide, in deck order. `**Fala:**` is written to be spoken: first person, short sentences, no reading of the slide. At most 130 words per minute of the slot, fewer on slides with a live action. Each concept is defined in one sentence the first time it appears.

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] The deck and the run sheet have the same 20 slides in the same order, and the minutes run from 0 to 60 without gap or overlap.
  - Test: `test_run_sheet_follows_the_deck`
- [ ] Every section of the run sheet has the three fields, and its lines fit the slot at 130 words per minute.
  - Test: `test_lines_fit_their_slot`
- [ ] The deck opens from disk with no network: no external file, font, script or image.
  - Test: `test_deck_is_self_contained`
- [ ] No slide overflows the 1280×720 stage and no text is under 22 px, with the vote answers revealed.
  - Test: `test_slides_fit_the_stage`
- [ ] The keys move through the deck, an invalid hash opens slide 1, and the vote hides its answers until the next key.
  - Test: `test_keys_and_vote`
- [ ] Every number quoted from the repository exists, as written, in the file it cites.
  - Test: `test_quoted_facts_match_their_source`
- [ ] The run sheet lets a person prepare and run the demo without this file: preparation checklist, commands, demo prompt, launch and return minutes, fallback for each live action.
  - Test: `test_run_sheet_has_the_demo` for the headings and commands; the pilot reads the text at `REVIEW`.

## Test Strategy

- Positive: the seven tests above, in `tests/test_workshop.py`, on the real files. Chrome tests reuse `painel_dom.dump` and `needs_chrome`.
- Negative: invalid hash; answers hidden before the reveal; a quote that is not in its source fails by name.
- Regression: the full suite takes about 2min35 in one process, mostly Chrome. Run it as parallel groups (Task 5). This task changes nothing that the other tests cover, so one full run at the end is enough.
- Visual: screenshots of the 20 slides, looked at one by one. LEARN-002: DOM tests do not see how a page looks.
- Command: `uv run pytest tests/test_workshop.py`

## Implementation Plan

### Task 1: Tests

**Files:**
- Test: `tests/test_workshop.py`

**Step 1:** Write the tests.

```python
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
```

**Step 2:** Run `uv run pytest tests/test_workshop.py`. Expect every test to fail with `FileNotFoundError` for the two missing files.

### Task 2: Deck

**Files:**
- Create: `workshop/slides.html`

**Step 1:** Write the page: tokens and layout in one `<style>`, the 20 sections from § Data contract, one `<script>` with navigation. Layouts to share between slides: title only, title plus cards, title plus terminal block, title plus diagram. Draw the cycle, the 30 squares and the time bar in HTML and CSS (inline SVG only for arrows).

**Step 2:** Put the short on-screen text in Portuguese. One idea per slide; at most about 40 words outside terminal blocks and tables. Details belong to the run sheet.

**Step 3:** Mark repository quotes with `data-fonte`. At least: the four vote values and the official revenue (`docs/definicoes.md`), the red and green test results (`docs/memory/completed_tasks/fj-007-silver-facts.md`), and one phrase of each learning and decision shown (their ledger files are in English: quote a short phrase in a `<q>` and explain it in Portuguese, or leave the translated text without `data-fonte`).

**Step 4:** Take the panel screenshot into the session scratchpad and embed it. Never print the base64.

```bash
google-chrome --headless=new --disable-gpu --no-first-run --user-data-dir=<scratchpad>/prof \
  --window-size=1280,720 --virtual-time-budget=10000 \
  --screenshot=<scratchpad>/painel.png "file://$PWD/painel/index.html"
```

The PNG has about 96 KB. A short Python script replaces a `__CAPTURA__` marker in a last `<style>` before `</body>` (`.captura { background-image: url(data:image/png;base64,…) }`), so the long line stays away from the text people edit. The element has `role="img"` and an `aria-label`.

**Step 5:** Run the deck tests: `uv run pytest tests/test_workshop.py -k "stage or keys or contained or quoted"`. Expect PASS.

### Task 3: Run sheet

**Files:**
- Create: `workshop/roteiro.md`

**Step 1:** Write `## Preparação`, for the day before and for the 15 minutes before the talk:

- Run after this task is merged into `develop`, so the copies contain the deck.
- First copy, planned and not executed. Second copy, executed and harvested; time it, because that is the rehearsal.

```bash
git clone -b develop ~/Workspace/infra/selbetti/spine-workshop ~/Workspace/demo/spine-demo
cp -r data ~/Workspace/demo/spine-demo/          # from the project root; data/ is not in Git
cd ~/Workspace/demo/spine-demo && uv sync
# in Claude Code: the demo prompt, approve the plan, then /spine-commit
cd ~/Workspace/demo && cp -r spine-demo spine-demo-pronta
cd spine-demo-pronta && rm -rf .venv && uv sync
# in Claude Code: /spine-execute <task file>, then /spine-harvest <task file>, then uv run python run.py
```

- The copies have the local project as `origin`, and no Spine script pushes, so nothing reaches GitHub.
- Checklist: terminal font size, notifications off, permission prompts already accepted in the demo copy, deck, panel and editor open, mouse pointer away from the slide.

**Step 2:** Write `## Demo ao vivo`. The demo adds one column to the panel, small, visible and with no new business definition. Prompt to put in the run sheet:

```text
/spine-plan skip discovery. Na aba Vendas, no bloco "Estados: receita e receita média por pedido", acrescente a coluna "Participação": receita de itens do estado dividida pela receita de itens do filtro, em percentual. Mude só pipeline/painel_assets/tab_vendas.js e tests/test_painel.py. No ciclo de teste rode só tests/test_painel.py; a suíte completa roda uma vez, no fim, com os arquivos de teste em paralelo.
```

- Launch `/spine-execute` at "minuto 20" (slide `ciclo`), return at "minuto 45" (slide `demo`). The full suite alone takes about 2min35, so the rehearsed time decides: over 20 minutes, show the finished copy and leave the live one running.
- What to show on return: the task file status, the new test, the column on the panel.

**Step 3:** Write `## Se algo falhar`: a table with each live action (new session with "onde estamos?", demo execution, panel link, network) and what to do instead (slide excerpt, `spine-demo-pronta`, screenshot, deck works offline; only the maps of the panel need internet). Add which slides to cut if the talk runs late: `meta-epico`, then `tempo`.

**Step 4:** Write the 20 slide sections. Use the facts of § Data contract; add none from memory. On `tempo`, say that the times are clock time with pauses. On `votacao`, say that A, B and C cover the whole base while the official number covers only the analysis period, so the room does not take A for a wrong answer.

**Step 5:** Run `uv run pytest tests/test_workshop.py`. Expect PASS on every test.

### Task 4: Look at it

**Step 1:** Take the 20 screenshots at 1920×1080 into the session scratchpad, in batches of 5 Chrome processes, each with its own `--user-data-dir`. Join them in contact sheets of 4 slides if a tool is at hand; otherwise open them one by one.

**Step 2:** Check each one: text cut or crowded, orange text on white, diagram arrows, empty areas, the vote before and after the reveal. Fix and repeat for the slides that changed.

**Step 3:** Read `workshop/roteiro.md` from start to end as the speaker: every claim is on a slide, in § Data contract or in a file named here.

### Task 5: Evidence

**Step 1:** Run the full suite as parallel groups in one command, then the linters.

```bash
uv run pytest -q -p no:cacheprovider tests/test_painel.py & a=$!
uv run pytest -q -p no:cacheprovider tests/test_painel_clientes.py tests/test_painel_confiabilidade.py & b=$!
uv run pytest -q -p no:cacheprovider tests/test_painel_logistica.py tests/test_painel_qualidade.py & c=$!
uv run pytest -q -p no:cacheprovider tests --ignore-glob='*test_painel*' & d=$!
fail=0; for job in $a $b $c $d; do wait $job || fail=1; done; echo "fail=$fail"
uv run ruff check . && uv run ruff format --check .
git status --short
```

Expect `fail=0`, 234 earlier tests plus the new ones, and only the three expected files plus this task file in `git status`.

**Step 2:** Fill the two execution sections of this file with exact-match edits (LEARN-001) and run the completion gate.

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

- 2026-12-28 — incident — The first screenshots showed the answer of vote option D outside its card, the task nodes of `meta-epico` wrapping and spilling over their borders (a `.cadeia .no` descendant selector also sized the nested nodes) and content stuck to the top of several slides. All 9 tests passed: the stage test measures the slide box only, not text inside an inner box. Fixed in `workshop/slides.html` and checked with new screenshots (same family as LEARN-002). → LEARN-002 recurrence
- 2026-12-28 — decision — The terminal block of slide `demo` also shows `uv run python run.py`, and the run sheet asks for it, because the new column of the demo only appears after the panel is rebuilt. → no promotion
- 2026-12-28 — deviation — Three slides are over the "about 40 words" of Task 2: `pergunta` (75, the verbatim question the contract requires), `decisao-aprendizado` (53, two cards) and `errado` (43). Cutting more left quotes without context. No criterion or scope changes. → no promotion
- 2026-12-28 — environment — Slide `perguntas` shows `github.com/fjuste/spine-workshop` and `github.com/fjuste/spine`. Whether the audience can open them was not checked; the run sheet asks the pilot to confirm. → no promotion

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest tests/test_workshop.py` (red step, before the deck and the run sheet; then green)
- Full suite as the four parallel groups of § Implementation Plan, Task 5
- `uv run ruff check .`, `uv run ruff format --check .`

**Test results:**

- Red step: 9 failed, all `FileNotFoundError`.
- Green: 9 passed in `tests/test_workshop.py`, run again after the last slide edit.
- Full suite: `fail=0`; 41 + 45 + 49 + 108 = 243 passed (234 earlier and 9 new). It ran before the last text trims in `workshop/`, which only `tests/test_workshop.py` reads.
- Ruff check `All checks passed!`; format check `25 files already formatted`.
- `git status --short`: only this task file, `tests/test_workshop.py` and `workshop/`.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-016-workshop-slides` (before commit)
  - Command: headless Chrome screenshots of the 20 slides at 1920×1080, plus the revealed vote; `workshop/roteiro.md` read from start to end
  - Summary: layout defects found and fixed (see § Execution notes); changed slides captured again. One sentence of the run sheet about the order of the epic tasks was corrected.
  - Raw output: session scratch folder, temporary
- Not run: the demo copies and the live demo (out of scope; the pilot prepares and rehearses them from the run sheet), and the deck with a real projector or clicker.

## Delivery summary

The one-hour workshop is ready to rehearse: a 20-slide offline deck, a Portuguese run sheet with speaker lines and the demo plan, and 9 acceptance tests. Delivery entry: `ledger/deliveries/2026-12-28-fj-016-workshop-slides.md`.

- **Evidence (from `## Execution evidence`):** red step 9 failed, then 9 passed; full suite 243 passed and both Ruff checks clean, repeated at harvest. Screenshots of the 20 slides by the agent. The demo copies, the live demo, the projector and the clicker were not tried.
- **Notes promoted:** the layout incident is a recurrence of LEARN-002; the decision, the deviation (three slides over the word target) and the environment note stay in this task.
- **Learnings and decisions:** one recurrence in LEARN-002; no new learning or decision.
- **Idea Bank:** no roadmap_idea
