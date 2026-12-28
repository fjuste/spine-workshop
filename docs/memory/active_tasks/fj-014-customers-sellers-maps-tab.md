---
task_id: fj-014
title: Customers and sellers tab with maps
goal: The board reads who buys, from where and where the sellers are, with maps and state rankings that match a direct gold query.
status: PLANNING
tags:
  - area/ui
  - area/data
  - type/feature
branch: feature/fj-014-customers-sellers-maps-tab
base: develop
execution_skill: executing-plans
roadmap_idea: I3
epic: fj-E03
depends_on: [fj-011]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at:
related_learnings: []
---

# fj-014-customers-sellers-maps-tab

## Discovery notes

- Scope: one new file, `pipeline/painel_assets/tab_clientes.js`, and its tests in a new file; no edit to the shell or to another tab (contract of fj-011). Cards (customers, sellers, cities served, states served), customer map, seller map and state rankings of PRD 5 for Clientes e vendedores. This is the last tab in the cut order of PRD 10.
- Decisions, defaults and the design contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28): decisions 1 and 7 above all. Not asked again here.
- `gold_mapa` has no month nor status: the blocks and cards read from it say which filters they ignore. The customer state filter does not apply to seller rows, whose `uf` is the seller's state.
- Headless Chrome has no WebGL2: tests check the map data (`data-chart`), and the base map is looked at by a person in a normal browser. Seller points of one prefix in different states overlap.
- Planning check (2026-12-28): columns of `gold_mapa` and `gold_vendas_cidade` match the fj-009 data contract; 94,707, 3,029, 265 and 7 without coordinates and 4,296 state and city pairs come from its Discovery notes and Task 3. No spike.
- The fj-011 contract is enough. It does not say what `Vivalar.table` shows with no rows, so the tab covers it (§ Objective).
- Planning default: the tab shows "Estado do vendedor" for the seller card, map and ranking (the fj-011 `columns` example), although PRD 5 names that filter only for category blocks. A state ranking filtered to one state shows one row, as the one on the sales tab.

## Objective

Add the Clientes e vendedores tab (PRD 5; the board's "quem compra, de onde e onde estão os vendedores" of PRD 2.3) as one file on the `core.js` contract of fj-011 (§ Contract of `core.js`). The tab only filters, sums, counts distinct combinations and lists gold; no shared file changes. Screen text, ids and filter names are Portuguese; code and comments are English.

### `tab_clientes.js`

`Vivalar.registerTab({id: 'clientes', title: 'Clientes e vendedores', order: 20, filters: ['periodo', 'uf', 'status', 'uf_vendedor'], icon, render})`, `icon` = `<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-6 7-6s7 2 7 6M16 4a4 4 0 0 1 0 8M18 15c2.5.5 4 2.5 4 6"/>`.

Two sources, two universes:

- `gold_mapa` (no month, no status): people and sellers with a valid sale in the whole analysis window. Customer rows are `tipo === 'cliente'` and `uf` is the person's state (address of the last purchase). Seller rows are `tipo === 'vendedor'` and `uf` is the registered seller state, so they declare `['uf_vendedor']` with `columns: {uf_vendedor: 'uf'}`.
- `gold_vendas_cidade`: order addresses; answers `['periodo', 'uf', 'status']`.

The shell writes "Não responde ao filtro: …" for every filter of the tab that a card or block does not declare; the tab never writes it. `note` and `subtitle` state the universe at the default.

| Card `data-metric`, label | Value (`format: 'int'`) | Filters | `note` |
|---|---|---|---|
| `clientes`, "Clientes" | `sum(customer rows of gold_mapa, 'quantidade')` | `['uf']` | "Pessoas com venda válida em todo o período de análise." |
| `vendedores`, "Vendedores" | `sum(seller rows of gold_mapa, 'quantidade')` | `['uf_vendedor']`, `columns` | "Vendedores com venda válida em todo o período de análise." |
| `cidades`, "Cidades atendidas" | `distinct(get('gold_vendas_cidade'), ['uf', 'cidade'])` | `['periodo', 'uf', 'status']` | "Cidades de entrega dos pedidos do filtro." |
| `estados`, "Estados atendidos" | `distinct(get('gold_vendas_cidade'), ['uf'])` | `['periodo', 'uf', 'status']` | "Estados de entrega dos pedidos do filtro." |

`clientes` and `vendedores` declare no `periodo`, so they have no variation and no mini line. `cidades` and `estados` get both from the shell (distinct counts are recomputed per period, never added up).

Blocks, in this order, all `width: 'half'`. "C" = customer rows with `['uf']`; "V" = seller rows with `['uf_vendedor']` and `columns`.

| `data-block` (rows) | Title; subtitle; content |
|---|---|
| `mapa_clientes` (C) | "Onde estão os clientes"; "Um ponto por prefixo de CEP, todo o período, vendas válidas."; map `mapa_clientes` |
| `mapa_vendedores` (V) | "Onde estão os vendedores"; same sentence; map `mapa_vendedores` |
| `estados_clientes` (C) | "Clientes por estado"; "Estado do endereço da última compra."; table `estados_clientes`: `uf` (text), `clientes` (int, bar) |
| `estados_vendedores` (V) | "Vendedores por estado"; "Estado do cadastro do vendedor."; table `estados_vendedores`: `uf`, `vendedores` (int, bar) |

- Map points: one per gold row, `{lat: latitude, lon: longitude, value: quantidade, label: 'CEP <prefixo_cep> · <uf>'}`, `format: 'int'`. Pass rows with null coordinates too: the helper leaves them out and returns `missing`. When `missing > 0`, append a line in `data-indicador="fora_do_mapa"` with `data-value="<missing>"`: "Sem coordenada, fora do mapa: N." (N via `Vivalar.format(missing, 'int')`).
- Rankings: `Vivalar.group(rows, ['uf'], ['quantidade'])`, largest first, ties by `uf`. If `Vivalar.table` with no rows does not already show "Sem dados para este filtro.", the tab appends that paragraph.

## Inputs

- From fj-011: `pipeline/painel_assets/core.js` and `tab_vendas.js`, `pipeline/painel.py` (`run(gold_dir, output)`), `tests/painel_dom.py` (`needs_chrome`, `PANEL_SAMPLES`, `dump`, `dump_phone`, `query`).
- From fj-009: `gold_mapa` (`tipo`, `prefixo_cep`, `uf`, `latitude`, `longitude`, `quantidade`) and `gold_vendas_cidade` (`ano_mes`, `uf`, `cidade`, `status`, `venda_valida`, `pedidos`, `receita_itens`); `tests/test_gold.py` (`build(root, samples)`). If the `## Execution notes` of fj-009 or fj-011 record a deviation, follow the code.
- PRD §5, §5.1; epic `fj-E03` § Decomposition rationale (decisions 1, 4, 5, 7); `docs/definicoes.md` §6.
- `data/raw` for `uv run python run.py`; Google Chrome.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/painel_assets/tab_clientes.js` | new |
| `tests/test_painel_clientes.py` | new |
| `painel/index.html` | regenerated from the real data and versioned (epic decision 4) |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] Clientes e vendedores is in the menu; the customers and sellers cards equal a DuckDB query on `gold_mapa`, each answers only its own state filter, has no variation, and says which filters it ignores.
  - Test: `test_people_cards_equal_gold` (one case per hash), `test_people_cards_say_what_they_ignore`.
- [ ] The cities and states cards equal gold under period, customer state and status filters, with variation and mini line, and say that the seller state does not apply.
  - Test: `test_coverage_cards_equal_gold` (one case per hash), `test_coverage_variation_uses_the_previous_period`.
- [ ] The customer and seller maps carry the points, total and left-out quantity of `gold_mapa` under their own state filter, and the screen states how many have no coordinates.
  - Test: `test_maps_equal_gold` (one case per hash).
- [ ] The two state rankings equal gold, largest first, under their own state filter.
  - Test: `test_state_rankings_equal_gold`.
- [ ] A filter that leaves no customer or no seller shows 0 and the empty message in the map and the ranking, without error.
  - Test: `test_filters_without_people_are_stated`.
- [ ] The versioned page shows the official figures, and the tab follows PRD 5.1 in both themes at 1366 px and 390 px without horizontal scroll, with both base maps looked at in a normal browser.
  - Test: `test_customers_fits_the_phone_width`; the check of Task 2; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: synthetic gold in a temporary folder, page written there (never over `painel/index.html`), DOM from headless Chrome against DuckDB on the same gold. Maps are checked through `data-chart` (`points`, `total`, `missing`).
- Negative: customer prefix without coordinates, a customer state and a seller state with only canceled orders, a period without previous one, filters that do not apply.
- Regression: the rest of the suite. No DOM test may be skipped here (Chrome is installed). No new dependency.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: add the customers and sellers tab with maps to the panel`). Besides this task file, do not touch `docs/`. If `core.js` or `style.css` lacks something this tab needs, do not edit it: record a `deviation` note and stop.

### Task 1: the tab, test first

**Files:**
- Create: `tests/test_painel_clientes.py`, `pipeline/painel_assets/tab_clientes.js`

**Step 1:** Read `core.js` for what `chart.map` returns, what an empty table shows and the label the filter note uses for `periodo`.

**Step 2:** Module fixture: `test_gold.build(root, samples)`, then `painel.run(root / "gold", root / "index.html")`. `samples` = a copy of `painel_dom.PANEL_SAMPLES` (same format), plus one canceled order in 2017-02 from a new customer in MG, with one item sold by a new seller in a state no sample seller has (AM). So `uf=MG` has no customer in `gold_mapa` and `uf_vendedor=AM` no seller. Mark the tests with `painel_dom.needs_chrome`.

**Step 3:** Write the tests of criteria 1 to 5 and the phone test (`dump_phone`, `scrollWidth <= clientWidth`), opening `aba=clientes` plus each of: nothing, `de=2017-02&ate=2017-02`, `uf=SP`, `status=canceled`, `uf_vendedor=<first seller uf of gold_mapa>`, `uf=MG`, `uf_vendedor=AM`. Expected values come from `painel_dom.query`:

```text
people    SELECT coalesce(sum(quantidade), 0) FROM gold_mapa WHERE tipo = ? [AND uf = ?]
coverage  SELECT count(DISTINCT (uf, cidade)), count(DISTINCT uf) FROM gold_vendas_cidade
          WHERE venda_valida | status = ? [AND uf = ?] [AND ano_mes BETWEEN ? AND ?]
map       SELECT count(*) FILTER (latitude IS NOT NULL),
              coalesce(sum(quantidade) FILTER (latitude IS NOT NULL), 0),
              coalesce(sum(quantidade) FILTER (latitude IS NULL), 0)
          FROM gold_mapa WHERE tipo = ? [AND uf = ?]        -- points, total, missing
ranking   SELECT uf, sum(quantidade) FROM gold_mapa WHERE tipo = ? [AND uf = ?]
          GROUP BY uf ORDER BY 2 DESC, uf
```

`uf` filters customer rows and coverage only; `uf_vendedor` filters seller rows only. Variation: February against January.

**Step 4:** `uv run pytest tests/test_painel_clientes.py`: the tests fail (no such tab, `aba` falls back to Vendas).

**Step 5:** Write `tab_clientes.js` (§ Objective), following `tab_vendas.js`. Run the command of § Test Strategy until it passes.

### Task 2: real data, screen check and evidence

**Step 1:** `uv run python run.py`, then dump `painel/index.html` at `#aba=clientes` with `PYTHONPATH=tests uv run python` and `painel_dom.dump`. Expected: clientes 94707, vendedores 3029, cidades 4296; estados equal to the direct query; customer map `total + missing = 94707` with `missing` 265; seller map `total + missing = 3029` with `missing` 7. Fix coding errors only, never a rule to force a number.

**Step 2:** Screenshots with headless Chrome (`--screenshot`, into the scratch folder): 1366×1800 and the 390 px iframe wrapper, light and dark (`--blink-settings=preferredColorScheme=0` is dark). Read each: cards and both maps aligned, no clipped label, one column on the phone. Headless shows "Mapa indisponível neste navegador." in place of the maps.

**Step 3:** Ask the pilot to open `painel/index.html` in a normal browser with internet, tab Clientes e vendedores, both themes: base map drawn, points over Brazil, hover with prefix and quantity. Record who and when in `## Execution evidence`; if not done, say it is pending, never assume it.

**Step 4:** `git status --porcelain` lists `painel/index.html` and no `.parquet`. If a merge with another tab task conflicts on `painel/index.html`, regenerate it with `uv run python run.py`. Fill `## Execution evidence` and `## Execution notes`.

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

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `[command]`

**Test results:**

- [passed/failed counts, notable failures and how they were resolved]

**Manual / external evidence:** (one entry per run; omit when none)

- Who ran it: [person or agent] | When: YYYY-MM-DD | Commit/branch: [sha or branch]
  - Command: `[command or procedure]`
  - Summary: [observed result]
  - Raw output: [path, CI link, or ticket — not pasted inline]
