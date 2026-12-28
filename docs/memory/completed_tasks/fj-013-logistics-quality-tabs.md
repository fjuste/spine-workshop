---
task_id: fj-013
title: Logistics and quality tabs
goal: Operations reads how much of the delivery promise is kept and customer service how the score varies with delay, with the same numbers as a direct gold query.
status: DONE
tags:
  - area/ui
  - area/data
  - type/feature
branch: feature/fj-013-logistics-quality-tabs
base: develop
execution_skill: executing-plans
roadmap_idea: I3
epic: fj-E03
depends_on: [fj-010, fj-011]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-013-logistics-quality-tabs

## Discovery notes

- Scope: two new files, `pipeline/painel_assets/tab_logistica.js` and `tab_qualidade.js`, and their tests in new files; no edit to the shell or to another tab (contract of fj-011). Cards and blocks of PRD 5 for Logística and Qualidade. `docs/definicoes.md` is not edited here: the acceptance task writes the display rules of the whole epic.
- Decisions, defaults and the design contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28): display cutoff of 50 reviewed orders for the category ranking, stated on screen with the number of categories left out. Not asked again here.
- "Pedidos por status" shows every status: it does not apply the status filter, and its subtitle says so.
- Quality answers period and customer state only (PRD 5). Delay versus score is written as association, never as cause.
- Planning check (2026-12-28): table and column names match the fj-010 data contract and, for `gold_vendas` and `gold_vendas_cidade`, the fj-009 one. Expected figures are fj-010 Task 3 and its Discovery notes; atraso médio 10.6 days and folga 11.8 days are derived from the same sums with the annex D formulas. No spike.
- The fj-011 contract is enough. It does not say what `Vivalar.table` shows with no rows, so the tabs cover it (§ Objective).
- Only Logística reads `gold_entrega_promessa`. Qualidade has no status filter and its tables have no `status` column.
- Planning defaults: 10 best and 10 worst categories (as in the sales rankings); 20 most frequent terms; atraso médio and folga média (annex D formulas) as one line of text in the block they explain.
- Variation of a percentage card is in percentage points (pilot, 2026-12-28, epic decision 9): `data-variation = current - previous`, as the fj-011 card contract states.

## Objective

Add the Logística and Qualidade tabs (PRD 5, questions of Operações and Atendimento in PRD 2.3), one file each, on the `core.js` contract of fj-011 (§ Contract of `core.js`). The tabs only filter, sum, divide by the annex D formulas and list gold; no shared file changes. Screen text, ids and filter names are Portuguese; code and comments are English.

Common rules: ratios use `Vivalar.ratio` (`null` shows "—"); monthly values are aligned to `Vivalar.months(tab.state)`; a month without denominator is `null`, never 0. A chart with nothing to draw receives empty lists. For a table with no rows: if `Vivalar.table` does not already show "Sem dados para este filtro.", the tab appends that paragraph.

### `tab_logistica.js`

`registerTab({id: 'logistica', title: 'Logística', order: 30, filters: ['periodo', 'uf', 'status'], icon, render})`, `icon` = `<path d="M3 6h11v10H3zM14 10h4l3 3v3h-7"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/>`.

"E" = `gold_entrega_promessa`. Its status filter starts at "Vendas válidas" (`venda_valida`), while its delivery measures count only delivered orders with a date. So at the default they cover every delivered order, and picking any other status gives 0 and "—". Cards and delivery blocks say "Só pedidos entregues com data de entrega."

Cards: all `['periodo', 'uf', 'status']` over E, with that sentence as `note`.

| `data-metric`, label | Value | Format |
|---|---|---|
| `pedidos_entregues`, "Pedidos entregues" | `sum(pedidos_entregues)` | `int` |
| `taxa_no_prazo`, "Taxa no prazo" | `entregues_no_prazo / pedidos_entregues` | `percent` |
| `prazo_real`, "Prazo real médio" | `soma_prazo_real / pedidos_entregues` | `days` |
| `prazo_prometido`, "Prazo prometido médio" | `soma_prazo_prometido / pedidos_entregues` | `days` |

Blocks, in this order. "Base" = `['periodo', 'uf', 'status']`. Late = `pedidos_entregues - entregues_no_prazo`; late rate = late / `pedidos_entregues`.

| `data-block` (width, filters) | Title; content (`name` of chart or table) |
|---|---|
| `atraso_mensal` (wide, base) | "Taxa de atraso por mês"; line `atraso_mensal` (late rate, `percent`), delivered orders in the hover |
| `no_prazo` (narrow, base) | "No prazo contra atrasado"; donut `no_prazo`, labels "No prazo", "Atrasado", colors `['principal', 'alerta']`, center = on-time rate. Line below: "Atraso médio dos pedidos atrasados: X dias." (`soma_dias_atraso / late`), in `data-indicador="atraso_medio"` |
| `atraso_estados` (half, base) | "Atraso por estado"; table `atraso_estados`: `uf`, `taxa_atraso` (percent, bar), `atrasados`, `pedidos_entregues`; states with deliveries only, highest rate first, ties by `uf` |
| `prazos_mensal` (half, base) | "Prazo prometido contra real"; line `prazos_mensal` with series "Prometido" and "Real" (`days`). Line below: "Folga média: X dias." (prometido minus real), in `data-indicador="folga"` |
| `pedidos_status` (half, `['periodo', 'uf']`) | "Pedidos por status"; subtitle "Todos os status, inclusive cancelados e indisponíveis."; bars `pedidos_status` over `gold_vendas`, `labelFormat: 'status'`, `int`, most orders first |
| `cobertura` (half, base) | "Cidades e estados atendidos"; subtitle "Com ao menos um pedido no filtro escolhido."; over `gold_vendas_cidade`: `distinct(rows, ['uf', 'cidade'])` in `data-indicador="cidades"`, `distinct(rows, ['uf'])` in `data-indicador="estados"`, each with its label |

Every `data-indicador` element carries `data-value` (raw, `''` for none) and `Vivalar.format(value, kind)` as text. `pedidos_status` is the one block that ignores the status filter; with a status picked, the shell writes its note.

### `tab_qualidade.js`

`registerTab({id: 'qualidade', title: 'Qualidade', order: 40, filters: ['periodo', 'uf'], icon, render})`, `icon` = `<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>`. Every card and block declares `['periodo', 'uf']`. Status, category and seller state are not filters of this tab.

Cards over S = `gold_satisfacao_atraso`, with `note` "Uma nota por pedido, em qualquer status.": `nota_media` "Nota média" (`soma_nota / pedidos_avaliados`, `decimal`), `avaliacoes` "Pedidos avaliados" (`int`), `notas_1_2` "Notas 1 e 2" (`(qtd_nota_1 + qtd_nota_2) / pedidos_avaliados`, `percent`), `nota_5` "Nota 5" (`qtd_nota_5 / pedidos_avaliados`, `percent`).

| `data-block` (width) | Title; content |
|---|---|
| `nota_por_atraso` (wide) | "Nota por faixa de atraso"; subtitle "Associação, e não causa: atraso e nota andam juntos, mas os dados não provam que o atraso derruba a nota."; table `faixas` over S: `faixa_atraso` (`delay`), `nota_media` (bar), `notas_1_2` (percent), `pedidos_avaliados`; fixed order `adiantado`, `no_prazo`, `ate_3_dias`, `4_a_7_dias`, `mais_de_7_dias`, `sem_entrega`, only bands with rows |
| `distribuicao_notas` (narrow) | "Distribuição das notas"; bars `distribuicao`, `horizontal: false`, labels "1" to "5", sums of `qtd_nota_*`, share in the hover |
| `nota_mensal` (full) | "Nota média por mês"; line `nota_mensal` (`decimal`), reviewed orders in the hover |
| `categorias_melhores` (half) | "Categorias mais bem avaliadas"; table `categorias_melhores`, 10 highest mean score |
| `categorias_piores` (half) | "Categorias mais mal avaliadas"; table `categorias_piores`, 10 lowest |
| `termos` (full) | "Termos frequentes nas notas 1 e 2"; subtitle "Avaliações com o termo, uma vez cada. Só termos presentes em 50 ou mais avaliações do período de análise inteiro."; table `termos` over `gold_termos_avaliacao`: `termo` (text), `ocorrencias` (bar), 20 largest sums, ties by term |

Category tables read `gold_avaliacao_categoria`, grouped by `categoria` (never add across categories). `const MIN_AVALIACOES = 50` (epic decision 3): only categories with `pedidos_avaliados >= 50` under the current filter are ranked. Columns `categoria` (`category`), `nota_media` (bar), `notas_1_2` (share, percent), `pedidos_avaliados`; ties by name. Each of the two blocks shows "Só categorias com 50 ou mais pedidos avaliados no filtro; N ficaram de fora." with `<span data-indicador="categorias_fora" data-value="N">`, N = categories with rows under the filter and below 50.

## Inputs

- From fj-011: `pipeline/painel_assets/core.js` and `tab_vendas.js`, `pipeline/painel.py` (`run(gold_dir, output)`), `tests/painel_dom.py` (`needs_chrome`, `dump`, `dump_phone`, `query`).
- From fj-010: `tests/test_gold.py` (`build`, `rows_of`, `SAMPLES`, `DELIVERY`) and the gold data contract. If the `## Execution notes` of fj-010 or fj-011 record a deviation, follow the code.
- PRD §5, §5.1, annex D; epic `fj-E03` § Decomposition rationale; `docs/definicoes.md`.
- `data/raw` for `uv run python run.py`; Google Chrome.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/painel_assets/tab_logistica.js`, `tab_qualidade.js` | new |
| `tests/test_painel_logistica.py`, `tests/test_painel_qualidade.py` | new |
| `painel/index.html` | regenerated from the real data and versioned (epic decision 4) |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] Logística is in the menu, and its four cards equal a DuckDB query on gold with no filter and with period, state and status filters, with variation; a status without deliveries shows 0 and "—" without error.
  - Test: `test_logistics_cards_equal_gold` (one case per hash), `test_logistics_variation_uses_the_previous_period`, `test_status_without_deliveries_shows_no_rate`.
- [ ] The delivery blocks, average delay, slack and the cities and states served equal gold, with no filter and with filters.
  - Test: `test_delivery_blocks_equal_gold`, `test_delay_by_state_is_ranked`, `test_coverage_equals_gold`.
- [ ] "Pedidos por status" shows every status whatever the status filter, and says so.
  - Test: `test_orders_by_status_ignores_the_status_filter`.
- [ ] Qualidade is in the menu; cards, delay bands, distribution and monthly score equal gold under period and state filters, a status in the hash changes nothing, and delay versus score is stated as association.
  - Test: `test_quality_cards_equal_gold` (one case per hash), `test_score_blocks_equal_gold`, `test_delay_and_score_are_stated_as_association`.
- [ ] The category rankings include only categories with 50 or more reviewed orders under the current filter, state the cutoff and how many were left out, and say when none is left.
  - Test: `test_category_ranking_applies_the_cutoff_under_the_filter`, `test_category_ranking_without_enough_reviews_is_stated`.
- [ ] The terms block lists the 20 most frequent terms of the filter with the gold counts, or the empty message.
  - Test: `test_terms_equal_gold`, `test_terms_without_data_are_stated`.
- [ ] The versioned page shows the official figures, and both tabs follow PRD 5.1 in both themes at 1366 px and 390 px, without horizontal scroll.
  - Test: `test_logistics_fits_the_phone_width`, `test_quality_fits_the_phone_width`; the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: synthetic gold in a temporary folder, page written there (never over `painel/index.html`), DOM from headless Chrome against DuckDB on the same gold. Ratios with `pytest.approx`.
- Negative: canceled and shipped orders, a delivery without date, a period without previous one, a category with 49 reviews, a filter without data.
- Regression: the rest of the suite. No DOM test may be skipped here (Chrome is installed). No new dependency.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: add the logistics and quality tabs to the panel`). Besides this task file, do not touch `docs/`. If `core.js` or `style.css` lacks something these tabs need, do not edit it: record a `deviation` note and stop. Before writing assertions, read in `core.js` what `data-chart` holds in `x` when `labelFormat` is set.

### Task 1: Logística

**Files:**
- Create: `tests/test_painel_logistica.py`, `pipeline/painel_assets/tab_logistica.js`

**Step 1:** Module fixture: `test_gold.build(root, samples)`, then `painel.run(root / "gold", root / "index.html")`. `samples` = `test_gold.DELIVERY` (all of 2017-03) plus two delivered orders of 2017-02, one on time and one late, with their customers, items and payments. Mark the tests with `painel_dom.needs_chrome`.

**Step 2:** Write the tests of criteria 1 to 3 and the phone test (`dump_phone`, `scrollWidth <= clientWidth`), opening `aba=logistica` plus each of: nothing, `de=2017-03&ate=2017-03`, `uf=SP`, `status=delivered`, `status=canceled`. Expected values come from `painel_dom.query`, with `venda_valida` or `status` as the hash asks and without it for `pedidos_status`. Variation: March against February. Run `uv run pytest tests/test_painel_logistica.py`: they fail (no such tab, `aba` falls back to the first one).

**Step 3:** Write `tab_logistica.js` (§ Objective), following `tab_vendas.js`. Run the tests until green.

### Task 2: Qualidade

**Files:**
- Create: `tests/test_painel_qualidade.py`, `pipeline/painel_assets/tab_qualidade.js`

**Step 1:** Fixture as above, with rows generated in code (`test_gold.rows_of` over the headers of `SAMPLES`): 12 categories with 55 reviewed orders each in SP and different mean scores, one with 30 in SP and 30 in RJ, one with 49 in SP; months 2017-02 and 2017-03; delivery dates covering the six delay bands (canceled orders give `sem_entrega`). Comments on score 1 and 2 reviews must give at least 21 terms (made-up words of letters only) with different counts of 50 or more. So unfiltered 1 category is left out, `uf=SP` leaves 2 out and `uf=RJ` ranks none.

**Step 2:** Write the tests of criteria 4 to 6 and the phone test, opening `aba=qualidade` plus: nothing, `de=2017-03&ate=2017-03`, `uf=SP`, `uf=RJ`, `status=canceled`. For the empty terms use a period or state without score 1 or 2 rows (make all RJ scores 4 or 5). Run them: they fail.

**Step 3:** Write `tab_qualidade.js`. Run the command of § Test Strategy until it passes.

### Task 3: real data, screen check and evidence

**Step 1:** `uv run python run.py`, then dump `painel/index.html` with `PYTHONPATH=tests uv run python` and `painel_dom.dump`. Expected at `#aba=logistica`: 96203; on time 0.932 (89672 / 96203); 12.5 and 24.3 days; atraso médio 10.6; folga 11.8; highest late states AL 21.5%, MA 17.5%, SE 15.4% (SP 4.5%); peak months 2018-03, 2018-02, 2017-11; `pedidos_status` adds up to 99092. At `#aba=qualidade`: 4.09; 98330; notas 1 e 2 14.6% (14382); nota 5 57.8% (56852); 15 categories left out; 10 + 10 categories and 20 terms. Fix coding errors only, never a rule to force a number.

**Step 2:** Screenshots of both tabs with headless Chrome (`--screenshot`, into the scratch folder): 1366×2200 and the 390 px iframe wrapper, light and dark (`--blink-settings=preferredColorScheme=0` is dark). Read each: at most three chart blocks before scrolling, aligned grid, no clipped label, coral only on "Atrasado", one column on the phone.

**Step 3:** `git status --porcelain` lists `painel/index.html` and no `.parquet`. If a merge with another tab task conflicts on `painel/index.html`, regenerate it with `uv run python run.py`. Fill `## Execution evidence` and `## Execution notes`.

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

- 2026-12-28 — deviation — Refresh check against fj-010 and fj-011: column names, the `core.js` contract and the files match. One mismatch: § Discovery notes says the fj-011 contract does not say what `Vivalar.table` shows with no rows, but fj-011 settled it and the code shows "Sem dados para este filtro." with no `<table>`. The tabs append nothing (§ Objective already makes that conditional). No change to criteria, scope or approach. → no promotion
- 2026-12-28 — deviation — Beyond the plan, with no change to criteria: every block has a subtitle (PRD 5.1 asks for one line per block; the plan names it for only some); the logistics rows add two more orders than planned (a tie of states without delay and a state without any delivery). → no promotion
- 2026-12-28 — environment — The page rounds with `Intl.NumberFormat`, halves away from zero; a Python f-string rounds halves to even. A synthetic slack of -0.25 days failed a text assertion (-0,3 on screen, -0,2 expected); the test now rounds half up. → no promotion
- 2026-12-28 — out-of-scope — `tab_qualidade.js`: with one category left out the cutoff sentence reads "1 ficaram de fora." It follows the text of § Objective as written; a singular form would read better. → suggested task
- 2026-12-28 — out-of-scope — `core.js` `chart.bars`: at 390 px Plotly draws no label on a near-zero bar ("Aprovado", 2 orders, in "Pedidos por status"); the value stays in the hover. Shared helper, not edited here. → suggested task

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest -rs`
- `uv run ruff check .` and `uv run ruff format --check .`
- `uv run python run.py`

**Test results:**

- 197 passed, none skipped (27 in `tests/test_painel_logistica.py`, 22 in `tests/test_painel_qualidade.py`, all new). Ruff: all checks passed, 22 files formatted.
- Test-first: each test file failed before its tab (26 of 27 and 21 of 22; the phone test passes on the fallback tab).
- `run.py`: `step=painel bytes=7923742`, run after `pytest` so the versioned page comes from the real data.

**Manual / external evidence:** (one entry per run; omit when none)

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-013-logistics-quality-tabs`, before the delivery commit
  - Command: `painel_dom.dump` of `painel/index.html` at `#aba=logistica` and `#aba=qualidade`, plus both tabs with `uf=RR&de=2017-01&ate=2017-01`
  - Summary: every expected figure of Task 3 Step 1 matched (96203 delivered, on time 89672, 12.5 / 24.3 days, delay 10.6, slack 11.8, AL 21.5% / MA 17.5% / SE 15.4% / SP 4.5%, peaks 2018-03, 2018-02, 2017-11, 99092 orders by status; 4.09, 98330, 14.6% of 14382, 57.8% of 56852, 15 categories left out, 10 + 10 categories, 20 terms). The empty filter shows 0 and no rate, without error.
  - Raw output: terminal of the execution session, not kept
- Who ran it: agent | When: 2026-12-28 | Commit/branch: same
  - Command: `google-chrome --headless=new --screenshot`, 1366×2200 and a 390 px iframe wrapper, light and dark, plus the bottom of the pages
  - Summary: looked at by the agent. At 1366 px two chart blocks before scrolling, aligned grid, no clipped label, coral only on "Atrasado"; one column on the phone, where Plotly shrinks the labels inside the narrow score bars to a small size. The top of all eight shots was looked at, and the bottom of three combinations; mouse hover was not looked at, and no person has opened the page in a normal browser.
  - Raw output: `/tmp/claude-1000/s/422951711902/scratchpad/fj013/` (temporary)

## Delivery summary

The panel has the Logística tab (four delivery cards, late rate by month, on time against late, delay by state, promised against real time, orders by status, cities and states served) and the Qualidade tab (four score cards, delay bands, distribution, monthly score, best and worst categories with the 50-review cutoff, frequent terms of scores 1 and 2). Each is one `tab_<name>.js`; no shared file changed. Delivery entry: `ledger/deliveries/2026-12-28-fj-013-logistics-quality-tabs.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 197 passed, none skipped (49 new); `ruff check` and `ruff format --check` clean; `run.py` wrote 7,923,742 bytes. Agent, 2026-12-28: every expected figure of Task 3 matched on the real page; screenshots at 1366 px and 390 px in both themes. No person has opened the page in a normal browser.
- **Notes promoted:** the two `deviation` notes and the `environment` note stay in the task (no promotion); the two `out-of-scope` notes are suggested as tasks to the pilot, none created.
- **Learnings and decisions:** none; no incident or rework, and the choices made were already decided in epic fj-E03.
- **Idea Bank:** I3 stays In Progress (open tasks remain)
