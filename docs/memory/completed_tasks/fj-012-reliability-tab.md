---
task_id: fj-012
title: Reliability tab
goal: "The panel shows where every number comes from: definitions, reconciliation, quality results, table profile and load date."
status: DONE
tags:
  - area/ui
  - area/data
  - type/feature
branch: feature/fj-012-reliability-tab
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

# fj-012-reliability-tab

## Discovery notes

- Scope: one new file, `pipeline/painel_assets/tab_confiabilidade.js`, and its tests in a new file; no edit to the shell or to another tab (contract of fj-011). Blocks of PRD 5 for Confiabilidade: the definition of each indicator in business language, the reconciliation between items, items plus freight and paid value, the quality check results, the profile of each table (rows, nulls, distinct values, duplicated keys) and the load date.
- Decisions, defaults and the design contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28). Not asked again here.
- The definitions on screen are the text of `docs/definicoes.md` in short form, static content of the tab: no new definition. Numbers next to them come from gold, never typed in the file.
- The reconciliation covers the whole base (epic default), so it differs from the sales cards on purpose: the screen says so.
- Tags of the quality results (PRD 5.1): grey, coral on failure, always with the status text.
- Planning check (2026-12-28): table and column names match the fj-010 data contract, `gold_vendas` and `gold_mapa` (`tipo` = `cliente` / `vendedor`) the fj-009 one, delivery terms `pipeline/silver.py`. Expected figures come from fj-010 Task 3 and `docs/definicoes.md`. No spike.
- The fj-011 contract is enough. It has no date-time format, so the tab formats `Vivalar.loadedAt` itself. Filters of other tabs stay in the hash, so the tab never reads `tab.state`.
- Planning default: the bridge from the whole base to the official revenue (`docs/definicoes.md`, § Números oficiais) is shown beside the PRD 2.2 totals.

## Objective

Add the Confiabilidade tab (PRD 5): what each number means, why totals differ, whether the load passed its checks, what arrived in each source table and when. One new file, `pipeline/painel_assets/tab_confiabilidade.js`, on the `core.js` contract of fj-011 (§ Contract of `core.js`). It only filters, sums, divides and lists gold; no shared file changes.

### Tab specification

`Vivalar.registerTab({id: 'confiabilidade', title: 'Confiabilidade', order: 50, filters: [], icon, render})`, `icon` = `<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>`. No cards. No filter controls: every block declares `filters: []` and reads all rows (`Vivalar.rows(table)`). Never use `tab.state`: it keeps the filters of the other tabs. Money is read only through `Vivalar.sum` / `group`; a sum of two money columns is rounded to cents (`Math.round(x * 100) / 100`).

| `data-block` (width) | Title; subtitle | Content |
|---|---|---|
| `definicoes` (full) | "O que cada número conta"; "Valores do período de análise inteiro; não mudam com os filtros." | a note and a `dl` in a `.texto` element (below) |
| `conciliacao` (half) | "Por que os totais diferem"; "Base inteira, todos os meses e status: difere dos cartões de Vendas de propósito. Não muda com os filtros." | tables `conciliacao_totais` and `conciliacao_divergencias`, then one line with the difference |
| `ponte` (half) | "Da base inteira à receita oficial"; "Preço dos itens, sem frete. Não muda com os filtros." | table `conciliacao_ponte` |
| `verificacoes` (full) | "Verificações de qualidade"; "N verificações na última carga: A ok, B em alerta, C com falha." | table `verificacoes` |
| `perfil` (full) | "Perfil das tabelas de origem"; "Os arquivos como chegaram (bronze), antes de qualquer regra." | tables `perfil_tabelas` and `perfil_colunas` |
| `carga` (full) | "Data da carga"; "Quando os dados desta página foram verificados." | `<p data-indicador="carga" data-value="<Vivalar.loadedAt>">Carga de dd/mm/aaaa hh:mm UTC</p>`, built from the ISO string |

**Definitions.** Note above the list: "Definições decididas pelo responsável do projeto, ainda não confirmadas pelas áreas comercial e de operações." Each entry is `<dt>` name and `<dd>` text; when it has a value, the `<dd>` ends with `<span data-indicador="<id>" data-value="<raw>">` holding `Vivalar.format(value, kind)`. The texts are `docs/definicoes.md` (and epic decision 1) in short form: copy them, add no rule. No figure is typed in the file.

| Name | Text (Portuguese, on screen) | `data-indicador`: value (kind) |
|---|---|---|
| Período de análise | Compras de {primeiro mês} a {último mês} (`month`, min and max of `gold_vendas.ano_mes`). O mês é sempre o da compra. | none |
| Receita de itens | A receita oficial: a soma do preço dos itens, sem frete. | `receita_itens`: V (`money`) |
| Receita de frete | A soma do frete dos itens, mostrada à parte da receita. | `receita_frete`: V (`money`) |
| Pedidos | Todos os pedidos, menos os cancelados e os indisponíveis. | `pedidos`: V (`int`) |
| Ticket médio | Receita de itens dividida pelo número de pedidos que contam como venda. | `ticket_medio`: V `ratio(receita_itens, pedidos)` (`money`) |
| Valor pago | O valor registrado no pagamento. Serve só para conferência: não é receita nem se divide entre categorias. | none |
| Pedidos entregues | Pedidos com situação entregue e data de entrega. | `pedidos_entregues`: E (`int`) |
| Entrega no prazo | Entregue até a data prometida ao comprador, comparando datas, sem a hora: no próprio dia prometido está no prazo. | `taxa_no_prazo`: E `ratio(entregues_no_prazo, pedidos_entregues)` (`percent`) |
| Atraso | Entrega depois da data prometida, em dias corridos. Faixas: adiantado, no prazo, até 3 dias, de 4 a 7 dias e mais de 7 dias. | none |
| Prazo prometido | Média de dias da compra até a data prometida, nos pedidos entregues. | `prazo_prometido`: E `ratio(soma_prazo_prometido, pedidos_entregues)` (`days`) |
| Prazo real | Média de dias da compra até a entrega, nos pedidos entregues. | `prazo_real`: E `ratio(soma_prazo_real, pedidos_entregues)` (`days`) |
| Pedidos avaliados | Pedidos com avaliação, em qualquer situação. Vale a resposta mais recente do comprador. | `pedidos_avaliados`: A (`int`) |
| Nota média | Média da nota válida dos pedidos avaliados. Atraso e nota andam juntos: é associação, e não causa. | `nota_media`: A `ratio(soma_nota, pedidos_avaliados)` (`decimal`) |
| Clientes | Pessoas, e não o código criado a cada pedido, com ao menos uma venda válida no período. O endereço é o da última compra; cada pedido mantém o seu. | `clientes`: M `tipo='cliente'` (`int`) |
| Vendedores | Vendedores com ao menos uma venda válida no período. | `vendedores`: M `tipo='vendedor'` (`int`) |

V = `gold_vendas` rows with `venda_valida`; E = all `gold_entrega_promessa`; A = all `gold_satisfacao_atraso`; M = sum of `gold_mapa.quantidade`.

**Reconciliation**, all from `gold_conciliacao`. "Window" = the months present in `gold_vendas`.

- `conciliacao_totais`: `conta` ("Como a conta é feita", text), `total` (money). "Preço dos itens, só pedidos entregues" (`receita_itens`, `status = 'delivered'`); "Preço dos itens, todos os pedidos"; "Preço dos itens mais frete" (`receita_itens` + `receita_frete`); "Valor pago no gateway" (`valor_pago`).
- `conciliacao_divergencias`: `caso` (text), `pedidos` (int). "Valor pago difere de itens mais frete em mais de um centavo" (`pedidos_divergentes`); "Pedidos sem nenhum item" (`pedidos_sem_item`); "Pedidos sem pagamento" (`pedidos_sem_pagamento`).
- Line below: "Valor pago menos itens mais frete: " and `<span data-indicador="diferenca">` with the sum of `diferenca`.
- `conciliacao_ponte`: `passo` (text), `valor` (money), each a direct sum of `receita_itens` (deductions negated): "Preço de todos os itens da base"; "Menos cancelados e indisponíveis do período" (window, not `venda_valida`); "Menos todos os pedidos fora do período" (outside the window); "Receita de itens oficial" (window and `venda_valida`).

**Quality results** (`gold_qualidade_dados`): `verificacoes` with `camada`, `tabela`, `verificacao`, `registros_afetados` (int), `resultado` (`tag: v => v === 'falha' ? 'alert' : 'neutral'`), sorted `falha`, `alerta`, `ok`, then gold order. A `falha` stops the run before gold, so real pages never show one.

**Profile** (`gold_perfil`): `linhas` and `duplicadas_na_chave` repeat on each column of a table, so take them from one row per table, never `sum` or `group` them.

- `perfil_tabelas`: `tabela`, `linhas`, `colunas` (rows of the table in gold), `duplicadas_na_chave` ("Linhas a mais na chave"), all int.
- `perfil_colunas`: `tabela`, `coluna`, `nulos` (int), `pct_nulos` (`percent`, value `pct_nulos / 100`), `distintos` (int).

## Inputs

- What fj-011 leaves: `pipeline/painel.py` (`run`, `ASSETS_DIR`, `PAINEL_PATH`), `pipeline/painel_assets/core.js`, `tests/painel_dom.py` (`PANEL_SAMPLES`, `needs_chrome`, `dump`, `dump_phone`, `query`). From fj-010: `tests/test_gold.py` (`build`, `SAMPLES`) and the data contract of the gold tables. If their `## Execution notes` record a deviation, follow the code.
- `docs/definicoes.md`, PRD §5 and §5.1, epic `fj-E03` § Decomposition rationale.
- `data/raw` for `uv run python run.py`; Google Chrome.

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/painel_assets/tab_confiabilidade.js` | new |
| `tests/test_painel_confiabilidade.py` | new |
| `painel/index.html` | regenerated from the real data and versioned (epic decision 4) |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] The menu lists Confiabilidade last; the tab has no cards and no filter controls, shows the six blocks in the order of the table, and needs no change to another file.
  - Test: `test_tab_shows_its_blocks_without_cards_or_filters`.
- [ ] Every indicator has its definition, each value equals a DuckDB query on gold, and filters in the hash change nothing.
  - Test: `test_definitions_show_the_gold_values` (two hashes).
- [ ] The four totals, the three order counts, the difference and the bridge to the official revenue equal gold over the whole base, the bridge adds up, and the screen says why they differ from the cards.
  - Test: `test_reconciliation_equals_gold`.
- [ ] Every quality check of the run is listed with its status as text in a grey tag, coral only on `falha`.
  - Test: `test_every_check_is_listed_with_its_status`, `test_only_a_failure_is_coral`.
- [ ] The profile shows rows and duplicated keys per table and nulls and distinct values per column as gold holds them, and the load date is the one of the run.
  - Test: `test_table_profile_equals_gold`, `test_load_date_is_the_one_of_the_run`.
- [ ] The versioned page shows the official figures and the PRD 2.2 totals, and the tab follows PRD 5.1 in both themes at 1366 px and 390 px, without horizontal scroll.
  - Test: `test_phone_width_has_no_horizontal_scroll`; the check of Task 3; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: synthetic gold in a temporary folder, page written there (never over `painel/index.html`), DOM from headless Chrome against DuckDB on the same gold. Money as `Decimal`, ratios with `pytest.approx`.
- Negative: filters in the hash, orders outside the window, divergent, without items or payment, a `falha` result.
- Regression: the rest of the suite. No DOM test may be skipped here (Chrome is installed). No Playwright: `--dump-dom` is enough.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: add the reliability tab to the panel`). Besides this task file, do not touch `docs/`. If `core.js` or `style.css` lacks something this needs, do not edit it: record a `deviation` note and stop.

### Task 1: failing tests

**Files:**
- Create: `tests/test_painel_confiabilidade.py`

**Step 1:** Module fixture: `test_gold.build(root, samples)`, then `painel.run(root / "gold", root / "index.html")`. `samples` is `painel_dom.PANEL_SAMPLES` plus four orders (rows in the CSV headers of `test_gold.SAMPLES`; customers, product and seller already in the sample): a delivered one of 2018-09 with item and payment; one with payment and no item; one with item and no payment; one paying R$ 1.00 above items plus freight. Mark every test with `painel_dom.needs_chrome`.

**Step 2:** Write the tests of the criteria, opening `aba=confiabilidade`. Second hash of the definitions test: `aba=confiabilidade&uf=SP&status=canceled&de=2017-02&ate=2017-02`. Read values from `data-indicador` / `data-value` and from `table[data-table]` cells (`data-col`, `data-value`). In the reconciliation test assert first that the deductions and the three counts are not zero. For the coral test, copy the gold folder, rewrite `gold_qualidade_dados.parquet` with DuckDB setting one row to `falha`, build a page from the copy and check that only that `.etiqueta` span has the class `etiqueta-alerta`. Phone: `dump_phone` and assert `scrollWidth <= clientWidth`.

**Step 3:** `uv run pytest tests/test_painel_confiabilidade.py`: the tab tests fail (no such tab yet, so `aba` falls back to the first one).

### Task 2: the tab

**Files:**
- Create: `pipeline/painel_assets/tab_confiabilidade.js`

**Step 1:** Read `core.js` (signatures of `el`, `block`, `table`, `format`, `loadedAt`) and `tab_vendas.js` (style). Register the tab and write `definicoes` and `carga`; run their tests until green.

**Step 2:** Add `conciliacao`, `ponte`, `verificacoes` and `perfil`; run the command of § Test Strategy until it passes.

### Task 3: real data, screen check and evidence

**Step 1:** `uv run python run.py`, then dump `painel/index.html#aba=confiabilidade` with `PYTHONPATH=tests uv run python` and `painel_dom.dump`. Expected: totals 13221498.11, 13591643.70, 15843553.24, 16008872.12; counts 303, 775, 1; difference 165318.88; bridge 13591643.70, -92183.10, -49930.92, 13449529.68; 35 checks (29 ok, 6 alerta); 9 tables and 52 columns; indicators 13449529.68, 2234177.06, 97910, ticket 137.37, 96203 delivered, 93.2% on time, 24.3 and 12.5 days, 98330 reviewed, 4.09, 94707 customers, 3029 sellers. Fix coding errors only, never a rule to force a number.

**Step 2:** Screenshots with headless Chrome (`--screenshot`, into the scratch folder): 1366×2400 and the 390 px iframe wrapper, light and dark (`--blink-settings=preferredColorScheme=0` is dark). Read each: aligned grid, numbers right-aligned, no clipped text, readable tags, one column on the phone.

**Step 3:** `git status --porcelain` lists `painel/index.html` and no `.parquet`. If merging with another tab task conflicts on `painel/index.html`, regenerate it with `uv run python run.py` instead of editing it. Fill `## Execution evidence` and `## Execution notes`.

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

- 2026-12-28 — deviation — Refresh check against fj-010 and fj-011: names, signatures and data contract match the plan. One gap: two assertions of `tests/test_painel.py` (fj-011) listed the whole menu, so any new tab broke them, against the plan's "one new file and its tests". They now check that Vendas is first and the relative order of Vendas, Teste and Outra. The tab itself needs no change to another file; criteria, scope and approach unchanged. → no promotion
- 2026-12-28 — out-of-scope — `test_run_main_executes_the_steps_in_order` (`tests/test_bronze.py`) stubs four of the six steps of `run.main`, so every `uv run pytest` runs the real `gold.run()` and `painel.run()` over the local data and rewrites the versioned `painel/index.html`, against epic decision 4 (and it needs `data/silver` on disk). Predates this task. Fix: also stub `gold.run` and `painel.run`. Not done here. → suggested task

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest tests/test_painel_confiabilidade.py` (before the tab existed)
- `uv run pytest -rs`
- `uv run ruff check .` and `uv run ruff format --check .`
- `uv run python run.py`

**Test results:**

- Red first: 8 failed, 1 passed (the phone test, because an unknown `aba` opens Vendas).
- With the tab: 3 failed. One was a wrong assertion in the new test (the difference is negative on the synthetic data); two were the menu lists of `tests/test_painel.py` (see the `deviation` note).
- Final: 148 passed, none skipped (9 in `tests/test_painel_confiabilidade.py`, all new). Ruff: all checks passed, 20 files formatted.
- `run.py`: quality 35 checks, 29 ok, 6 alerta, 0 falha; `step=painel bytes=7910355`.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-012-reliability-tab`, before the delivery commit
  - Command: `painel_dom.dump` of `painel/index.html#aba=confiabilidade` on the real data, and `painel_dom.dump_phone`
  - Summary: totals 13221498.11, 13591643.70, 15843553.24, 16008872.12; counts 303, 775, 1; difference 165318.88; bridge 13591643.70, -92183.10, -49930.92, 13449529.68; 35 checks (29 ok, 6 alerta); 9 tables and 52 columns; indicators 13449529.68, 2234177.06, 97910, ticket 137.37, 96203, 93.2%, 24.3 and 12.5 days, 98330, 4.09, 94707 and 3029. All as expected by Task 3. Phone: scroll width 375, client width 375, one column.
  - Raw output: terminal of the execution session, not kept
- Who ran it: agent | When: 2026-12-28 | Commit/branch: same
  - Command: `google-chrome --headless=new --screenshot`, top and bottom of the page at 1366 px and in a 390 px iframe, light and dark
  - Summary: looked at by the agent: aligned grid, numbers to the right on the desktop, no clipped text, readable grey tags, one column on the phone. The phone captures sample the page, not every row. No person has opened the page in a normal browser.
  - Raw output: `/tmp/claude-1000/s/422951711902/scratchpad/shots012/` (temporary)

## Delivery summary

The panel now has the Confiabilidade tab: the definition of each indicator with its value on gold, why the totals differ (four totals, divergent orders and the bridge to the official revenue), the 35 quality checks, the profile of the source tables and the load date. It is one new file, `pipeline/painel_assets/tab_confiabilidade.js`, with its tests; `painel/index.html` was regenerated from the real data. Delivery entry: `ledger/deliveries/2026-12-28-fj-012-reliability-tab.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 148 passed (9 new, none skipped); `ruff check` and `ruff format --check` clean; `run.py` with 35 checks (29 ok, 6 alerta). Agent, 2026-12-28: every figure on the real page equals the expected one of Task 3; screenshots at 1366 px and 390 px in both themes. No person has opened the page in a normal browser.
- **Notes promoted:** the `deviation` note (menu assertions of fj-011) stays in the task; the `out-of-scope` note (`pytest` rewrites the versioned page) is a suggested task.
- **Learnings and decisions:** none; the choices were already decided in epic fj-E03.
- **Idea Bank:** I3 stays In Progress (open tasks remain)
