---
task_id: fj-011
title: Panel shell and sales tab
goal: run.py writes painel/index.html with the Vivalar shell, filters, themes and the sales tab, showing the same numbers as a direct gold query.
status: DONE
tags:
  - area/ui
  - area/data
  - stack/python
  - type/feature
branch: feature/fj-011-panel-shell-sales-tab
base: develop
execution_skill: executing-plans
roadmap_idea: I3
epic: fj-E03
depends_on: [fj-009, fj-010]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: [LEARN-002, LEARN-003]
---

# fj-011-panel-shell-sales-tab

## Discovery notes

- Scope: `pipeline/painel.py`, `pipeline/painel_assets/` (`base.html`, `style.css`, `core.js`, `tab_vendas.js`), `tests/test_painel.py`, `painel.run()` in `run.py`. The shell (top bar with brand and load date, tab menu, filter row with a clear button, cards, blocks, themes, one column on small screens) and the Vendas tab, with every block of PRD 5 for it. The other tabs are later tasks, each adding one `tab_<name>.js` without touching a shared file, so this task defines that contract.
- Decisions, defaults and the design contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28). Not asked again here.
- The load date comes from the gold tables of fj-010 that hold `executado_em`.
- "Parcelas" (PRD 5): the grain of `gold_pagamentos` allows the average number of installments per transaction (`soma_parcelas / transacoes`), not a distribution. Planning default.
- Test data is synthetic gold in a temporary folder, as in the rest of the suite; the comparison over the real `data/gold` is a one-off check.
- Found at planning (2026-12-28): Python `plotly` 7.3.0 ships plotly.js 4.4.0, which holds no `</script` sequence; it has `scattermap`, not `scattermapbox`. Google Chrome 159 is at `/usr/bin/google-chrome`. Headless `--dump-dom` with `--virtual-time-budget` reads the DOM of a page with Plotly embedded and keeps the URL hash. A window under 500 px is widened to 500: a 390 px iframe gives the phone width.
- Spike over the real `data/silver` (2026-12-28, scratch folder, nothing in the repo): the 12 queries of fj-009 and fj-010 give 105,705 rows. Columnar JSON with money in cents is 5.5 MB plain and 3.1 MB with dictionary-encoded strings (0.78 MB gzip). Plotly is 4.7 MB, so the page is about 7.9 MB with dictionary encoding. Headless Chrome decodes it into row objects in about 0.1 s and sums R$ 13,449,529.68 exactly from integer cents; one `--dump-dom` takes about 2.5 s.
- With `--disable-gpu`, `canvas.getContext('webgl2')` is null and `scattermap` rejects ("WebGL2 is required"), also as an unhandled rejection besides the rejected promise: the map helper checks WebGL2 before calling Plotly. With SwiftShader and no network it rejects with "Map error.".
- `--blink-settings=preferredColorScheme=0` emulates a dark system, `=1` a light one. `localStorage` works on `file://`. A script that clicks and changes `location.hash` shows in the dumped DOM. The parent of an iframe reads its width and scroll width only with `--allow-file-access-from-files`. `--screenshot` renders the 390 px iframe.
- Contrast computed: every text token of the plan passes 4.5:1 on block and background in both themes; coral on white is 3.44:1, as the epic says.
- Pilot (2026-12-28): a picked category highlights its row in the two category rankings and does not cut them (epic decision 8).

## Objective

`run.py` ends by writing `painel/index.html`: one file with the data of the 12 gold tables and Plotly inside, the Vivalar shell of PRD 5.1 and the Vendas tab of PRD 5. The page only filters, sums and divides what gold declares.

This task also fixes the contract that the three later tabs use. Each of them adds one `tab_<name>.js` (and its own test file) and edits no shared file, so everything they need is built here.

- `pipeline/painel.py` turns gold into JSON and glues the assets into the page.
- `pipeline/painel_assets/` holds `base.html`, `style.css`, `core.js` (global `Vivalar`) and `tab_vendas.js`. No build step, no library besides Plotly, no web font, no external URL (the map base style is fetched by Plotly).
- Code, API names and comments are English. Screen text, gold column names, filter ids and hash keys are Portuguese.

### Page generator

```python
ASSETS_DIR = ROOT / "pipeline" / "painel_assets"
PAINEL_PATH = ROOT / "painel" / "index.html"

def run(gold_dir: Path = gold.GOLD_DIR, output: Path = PAINEL_PATH,
        assets_dir: Path = ASSETS_DIR) -> int:  # bytes written
```

- Reads `<gold_dir>/<name>.parquet` for every name in `gold.TABLES`, with `SELECT *` in file order.
- JSON: `{"<table>": {"linhas": n, "dinheiro": [cols], "colunas": {"<col>": values}}}`. DECIMAL columns are listed in `dinheiro` and stored as integer cents (`CAST(col * 100 AS BIGINT)`). VARCHAR columns are `{"d": [distinct values, sorted], "i": [index per row]}`. Other types are plain arrays. `ensure_ascii=False`, compact separators, every `<` written as `\u003c`.
- `base.html` has the placeholders `{{style}}`, `{{plotly}}` (`plotly.offline.get_plotlyjs()`), `{{dados}}` (inside `<script type="application/json" id="dados">`) and `{{scripts}}`. Replace them in a single pass over the template (`re.sub` with a function), so inserted text is never scanned.
- `{{scripts}}` is one `<script>` per file: `core.js`, then every `tab_*.js` of `assets_dir` sorted by name. `base.html` then calls `Vivalar.start()`.
- Creates the parent folder, writes UTF-8, logs `step=painel bytes=<n> duration=<s>s`.

### Contract of `core.js`

**Tab registration.**

```js
Vivalar.registerTab({
  id: 'vendas',          // value of `aba` in the hash
  title: 'Vendas',       // menu label and page heading
  icon: '<path d="…"/>', // inner SVG, viewBox 0 0 24 24, stroke currentColor
  order: 10,             // 10 vendas, 20 clientes, 30 logistica, 40 qualidade, 50 confiabilidade
  filters: ['periodo', 'uf', 'status', 'categoria', 'uf_vendedor'], // controls shown; [] hides the row
  render(tab) {}         // runs on every activation, filter change and theme change, on an empty tab
});
```

The menu lists registered tabs only, in `order`, as links that keep the filters. Without a valid `aba`, the first tab opens.

**Filter state.** The URL hash is the only store: `#aba=vendas&de=2017-01&ate=2017-06&uf=SP&status=delivered&categoria=perfumaria&uf_vendedor=PR`. Controls write it; `hashchange` renders. Default values are omitted. `tab.state` is `{de, ate, uf, status, categoria, uf_vendedor}`, `''` meaning default. A value that is not among the options is ignored; `de` after `ate` swaps them.

| Filter id | Control (label) | Options from | Column(s) filtered |
|---|---|---|---|
| `periodo` | "De", "Até" (`de`, `ate`) | every calendar month between min and max `gold_vendas.ano_mes` | `ano_mes` |
| `uf` | "Estado do cliente", "Todos" | `gold_vendas.uf` | `uf` |
| `status` | "Status", default "Vendas válidas" | `gold_vendas.status` | default: `venda_valida` true; picked: `status` |
| `categoria` | "Categoria", "Todas" | `gold_receita_categoria_mes.categoria` | `categoria` |
| `uf_vendedor` | "Estado do vendedor", "Todos" | `gold_receita_categoria_mes.uf_vendedor` | `uf_vendedor` |

All are single choice. Controls a tab does not list are hidden and keep their value. "Limpar filtros" returns every filter to default.

**Which filters a block answers.** Each card and block declares `filters`, a subset of the tab's list; only those are applied to its rows. `columns` renames the target column, e.g. `{uf_vendedor: 'uf'}` for seller rows of `gold_mapa`. A declared filter assumes the table has the column. For every filter of the tab that is not declared and is not at its default, the card or block shows `<p class="nota-filtro">Não responde ao filtro: <labels>.</p>`. The tab never writes this note. A difference of universe that exists at the default (such as "Todos os status") goes in `subtitle` or `note`.

**Data access.**

| Call | Returns |
|---|---|
| `block.rows(table)`, and `get(table)` inside a card | row objects filtered by the declared filters |
| `Vivalar.rows(table, {filters, state, columns})` | the same outside a block; with no options, every row |
| `Vivalar.sum(rows, col)` | the sum; a money column comes back in reais |
| `Vivalar.group(rows, keys, cols)` | `[{...keys, ...sums}]`, sorted by `keys`, money in reais |
| `Vivalar.series(rows, months, col)` | one sum per month, aligned to `months`, 0 where there is no row |
| `Vivalar.distinct(rows, keys)` | count of distinct key combinations |
| `Vivalar.ratio(a, b)` | `a / b`, or `null` when `b` is 0 |
| `Vivalar.months(state)` | `'YYYY-MM'` list of the period |
| `Vivalar.loadedAt` | greatest `gold_qualidade_dados.executado_em` |

Money is integer cents inside rows: read it only through `sum`, `group` or `series`, never from the row.

**Card.** At most four per tab. Cards go in the row at the top, whatever the call order.

```js
tab.card({
  metric: 'receita_itens', label: 'Receita de itens', format: 'money',
  filters: ['periodo', 'uf', 'status'], columns: {}, note: '',
  value: get => Vivalar.sum(get('gold_vendas'), 'receita_itens'),  // number or null
});
```

- DOM: `<article class="card" data-metric="receita_itens" data-value="13449529.68" data-variation="">` with the label, the short value (full value in `title`), `.card-variation`, `svg.sparkline[data-points]`, `note` and the filter note. `data-value` and `data-variation` are raw numbers (reais, ratios), `''` for none.
- With `periodo` declared, `value` is also called for the previous period and for each month. Previous period: the same number of months right before `de`, only if it starts inside the data. Text: "▲ 12,3% vs. período anterior" or "▼ …" with `data-variation = current / previous - 1`; "sem período anterior" when there is none; "sem base para comparar" when the previous value is `null` or 0. A card with `format: 'percent'` compares in percentage points instead (epic decision 9): "▲ 3,0 p.p. vs. período anterior", `data-variation = current - previous` (ratio units), and "sem base para comparar" only when either value is `null`. The mini line (inline SVG, `data-points` = JSON of the monthly values) appears with two months or more.
- Without `periodo` declared (a map card, for instance) there is no variation element and no mini line; `note` says what it covers.

**Block.**

```js
const block = tab.block({ id: 'evolucao_mensal', title: '…', subtitle: '…',
  width: 'wide',          // 'full' 12/12, 'wide' 8/12, 'half' 6/12, 'narrow' 4/12
  filters: ['periodo', 'uf', 'status'], columns: {} });
block.body; block.rows('gold_vendas'); block.state;
```

It renders as `<section class="bloco bloco-wide" data-block="evolucao_mensal">`. `subtitle` is the one line saying what is shown. Free content (reliability definitions) goes in `body` with `Vivalar.el(tag, attrs, ...children)` (strings become text nodes) and the class `texto`, styled for headings, paragraphs and `dl`.

**Table and ranking.**

```js
Vivalar.table(block.body, { name: 'estados', rows, columns: [
  { key: 'uf', label: 'Estado', format: 'text' },
  { key: 'receita_itens', label: 'Receita de itens', format: 'money', bar: true },
  { key: 'resultado', label: 'Resultado', tag: v => v === 'falha' ? 'alert' : 'neutral' }]});
```

- DOM: `<table data-table="estados">`, each cell `<td data-col="uf" data-value="SP" data-label="Estado">`; `data-value` is raw (`''` for `null`). Numeric formats align right.
- `bar: true` draws a bar behind the value, proportional to the column maximum: this is the ordered horizontal ranking (rows arrive sorted). `tag` renders `<span class="etiqueta">` (`etiqueta-alerta`: coral border, normal text color), always with the text.
- `highlight: row => boolean` (table option) marks the row with `<tr class="destaque" data-destaque="1">` (bold, `--borda` background).
- Under 720 px the rows stack, one `label: value` line per cell.

**Charts.** Each helper appends its own element to the given one, so a block may hold several. Every one sets `data-chart-name="<name>"` and `data-chart` = JSON of exactly what it hands to Plotly, before drawing; returns that object; shows "Sem dados para este filtro." when there is nothing to draw.

| Helper | Spec | `data-chart` |
|---|---|---|
| `Vivalar.chart.line(el, …)` | `{name, x: months, series: [{name, values}], format, hover?: [text per x], colors?}` | `{type:'line', x, series}` |
| `Vivalar.chart.bars(el, …)` | `{name, labels, values, format, labelFormat?, horizontal = true, hover?, colors?}`; keeps the given order | `{type:'bars', x: labels, series:[{name, values}]}` |
| `Vivalar.chart.donut(el, …)` | `{name, labels, values, format, labelFormat?, center?, colors?}`; also the one-number ring | `{type:'donut', x: labels, series:[{name, values}]}` |
| `Vivalar.chart.map(el, …)` | `{name, points: [{lat, lon, value, label}], format}` | `{type:'map', points, total, missing}` |

- `colors` are token names. Plotly: `separators: ',.'`, no mode bar, `responsive: true`, transparent background, light grid, month labels as "jan/17" categories. Line charts with two series or more label each line at its end, without a legend.
- Map: `scattermap`, style `carto-positron` (light) or `carto-darkmatter` (dark), center `{lat: -14.5, lon: -52}`, zoom 3, scroll zoom, marker area proportional to `value`. Points with a null coordinate are not plotted: `points` and `total` are the count and value plotted, `missing` the value left out, which the tab states in text. Without WebGL2, do not call Plotly: show "Mapa indisponível neste navegador."

**Formats.** `Vivalar.format(value, kind, {short})`, with `Intl.NumberFormat('pt-BR')`; `null` gives "—".

| kind | Full | kind | Result |
|---|---|---|---|
| `money` | R$ 13.449.529,68 | `month` | jan/2017 |
| `int` | 97.910 | `status` | Entregue, Enviado, Cancelado, Indisponível, Faturado, Em processamento, Criado, Aprovado |
| `decimal` | 4,09 | `payment` | Cartão de crédito, Boleto, Vale, Cartão de débito, Não definido |
| `percent` (from a ratio) | 93,2% | `delay` | Adiantado, No prazo, Até 3 dias, 4 a 7 dias, Mais de 7 dias, Sem entrega |
| `days` | 12,5 dias | `category` | `_` to space, first letter upper; `nao_informado` is "Não informado" |
| `text` | as is | `city` | words capitalized |

`short` applies from 10,000 up: compact notation with one decimal ("R$ 13,4 mi", "97,9 mil"). An unknown code is shown as is.

**Theme.** `<html data-tema="claro|escuro">`. First open follows `prefers-color-scheme`; the `#tema` button toggles, stores `vivalar-tema` in `localStorage` (inside `try`) and renders again. Tabs do nothing for it. `Vivalar.color(token)` reads the CSS variable. Before each render, `Plotly.purge` the old plots.

**Page state for tests.** After a render: `body[data-pronto="1"]`, `body[data-aba]`, each filter control `[data-filtro][data-value]`, `#carga[data-value]`. Window `error` and `unhandledrejection` write `body[data-erro]`.

### Shell and visual tokens (`base.html`, `style.css`)

- Top bar `#0F4C5C` in both themes: an inline SVG house icon, "Vivalar" drawn as inline SVG strokes with round caps (rounded letters without a font; `aria-label="Vivalar"`), the line "Tudo para viver bem em casa", "Carga de dd/mm/aaaa hh:mm UTC" (`#carga`) and the theme button. Below it, the menu (icon and name, `aria-current="page"` on the active one). Then the heading with the filter row, the card row and a 12-column block grid.
- Tokens, light / dark: `--fundo` #F2F2F2 / #0E1417, `--bloco` #FFFFFF / #172126, `--texto` #1F2933 / #E6EDF0, `--apoio` #52606D / #A7B4BB, `--principal` #0F4C5C / #5FB3C4, `--alerta` #E36414 / #F28C4B, `--borda` #D9DEE2 / #2A383F, `--barra` #CFE0E4 / #24505A, `--tom-2` #3B7A8A / #3B7F8C, `--tom-3` #7FAAB5 / #8FCBD7, `--tom-4` #BFD4DA / #BFE2E9. Colors are written only here.
- System font, `tabular-nums`, three sizes (title, value, support) and two weights, spacing in multiples of 8, 24 px inside blocks, thin border, no shadow or gradient, visible focus, targets of 40 px or more. Coral only for alerts, never as text color. Under 720 px one column, no horizontal scroll.

### Vendas tab (`tab_vendas.js`)

Cards, all with `['periodo', 'uf', 'status']` over `gold_vendas`: `receita_itens` ("Receita de itens"), `receita_frete` ("Receita de frete"), `pedidos` ("Pedidos"), `ticket_medio` ("Ticket médio", `ratio(receita_itens, pedidos)`).

Blocks, in this order. "Base" means `['periodo', 'uf', 'status']`; "all" adds `categoria` and `uf_vendedor`.

| `data-block` (width, filters) | Content, `name` of the table or chart |
|---|---|
| `evolucao_mensal` (wide, base) | two line charts over `months(state)`: `receita_mensal` and `pedidos_mensais`; the ticket of the month in the hover |
| `formas_pagamento` (narrow, base) | donut `pagamento_valor` (`valor_pago` by type, largest first) and table `pagamentos`: `tipo_pagamento`, `valor_pago`, `transacoes`, `pedidos`, `parcelas_media` = `soma_parcelas / transacoes`. No total row. Subtitle: "Valor pago no gateway, para conferência; não é receita." |
| `totais_ano` (full, base) | table `totais_ano`: `ano`, `meses` (months of the period in that year), `pedidos`, `itens`, `receita_itens`, `receita_frete`, `ticket_medio` |
| `categorias_maiores` (half, base + `uf_vendedor`) | table `categorias_maiores`: 10 categories with most `receita_itens`: `categoria`, `receita_itens` (bar), `pedidos`, `ticket_medio` |
| `categorias_menores` (half, base + `uf_vendedor`) | table `categorias_menores`: the 10 with least, smallest first |
| `categoria_mensal` (full, all) | line charts `categoria_receita` and `categoria_ticket` by month of the picked category or, without one, of the largest under the filters; the subtitle names it and says "ticket médio: receita da categoria por pedido que a contém" |
| `estados_receita` (half, base) | table `estados`: every state by revenue: `uf`, `receita_itens` (bar), `pedidos`, `ticket_medio`. Title: "Estados: receita e receita média por pedido" |
| `cidades_receita` (half, base) | table `cidades`: 10 cities (`uf`, `cidade` pairs of `gold_vendas_cidade`) by revenue: `cidade`, `uf`, `receita_itens` (bar), `pedidos`, `ticket_medio` |

- Category blocks read `gold_receita_categoria_mes`. `pedidos` of a category is the sum of `pedidos_unicos` without `uf_vendedor` and of `pedidos` with one picked (epic decision 6). Never add order counts across categories.
- The two category rankings keep every category when one is picked (epic decision 8): the picked row is highlighted if it is among the 10, and the filter note says that `categoria` does not apply to them.
- Ties in a ranking are broken by name. Ticket columns are `ratio(receita_itens, pedidos)`.

## Inputs

- What fj-009 and fj-010 leave: `pipeline/gold.py` (`GOLD_DIR`, `TABLES`, 12 entries), `tests/test_gold.py` (`build(root, samples)`, `SAMPLES`, `rows_of`), `run.py`. Their data contracts give every column. If their `## Execution notes` record a deviation, follow the code.
- `data/gold/*.parquet` for the real-data check (`uv run python run.py` builds it).
- PRD §5, §5.1, annex D; `docs/definicoes.md`; epic `fj-E03` § Decomposition rationale.
- Google Chrome (`google-chrome` on `PATH`).

## Expected Outputs

| Path | Change |
|---|---|
| `pipeline/painel.py` | new: `ASSETS_DIR`, `PAINEL_PATH`, `run()` |
| `pipeline/painel_assets/{base.html,style.css,core.js,tab_vendas.js}` | new |
| `tests/painel_dom.py` | new: synthetic gold and Chrome helpers, imported by the later tab tests |
| `tests/test_painel.py` | new |
| `run.py` | `painel.run()` after `gold.run()` |
| `painel/index.html` | generated from the real data and versioned (epic decision 4) |

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `painel.run()` writes one self-contained page with every table of `gold.TABLES` (money in integer cents) and Plotly inside, no external `src` or `href`, the same bytes on a rerun over the same gold, and logs the step.
  - Test: `test_page_embeds_every_gold_table`, `test_page_is_self_contained`, `test_rerun_writes_the_same_page`, `test_logs_step_bytes_and_duration`.
- [ ] The four Vendas cards equal a DuckDB query on gold with no filter and with period, state and status filters, show Brazilian format (short, full on hover), the variation or "sem período anterior", and the monthly line.
  - Test: `test_cards_equal_gold` (one case per hash), `test_cards_show_brazilian_format`, `test_variation_uses_the_previous_period`, `test_no_previous_period_is_stated`.
- [ ] Every Vendas block of the table above shows the values of a DuckDB query on gold, with no filter and with filters, including category and seller state.
  - Test: `test_monthly_and_year_blocks_equal_gold`, `test_category_blocks_equal_gold` (without and with seller state), `test_picked_category_is_highlighted_and_does_not_cut_the_rankings`, `test_state_city_and_payment_blocks_equal_gold`.
- [ ] Filters come from the data and live in the hash; "Limpar filtros" resets them; a block or card that cannot answer an active filter says so; a filter without data shows the empty message and no error.
  - Test: `test_filter_options_come_from_gold`, `test_clear_button_resets_the_filters`, `test_blocks_say_which_filters_they_ignore`, `test_empty_result_is_stated`, `test_invalid_hash_values_are_ignored`.
- [ ] The shell follows PRD 5.1: brand, load date, menu of registered tabs, theme from the system then from the button (stored), text contrast of 4.5:1 in both themes, one column without horizontal scroll at 390 px.
  - Test: `test_shell_shows_brand_load_date_and_tabs`, `test_theme_follows_the_system_and_the_button`, `test_text_tokens_have_enough_contrast`, `test_phone_width_has_one_column_and_no_horizontal_scroll`.
- [ ] A new `tab_<name>.js` in the assets folder appears in the menu and uses cards (with and without period), bars, donut, line, map, table with tags and free text, with no change to another file.
  - Test: `test_new_tab_file_uses_the_contract`.
- [ ] `uv run python run.py` writes `painel/index.html` from the real data with the official numbers, and the screen matches PRD 5.1 in both themes at 1366 px and 390 px.
  - Test: the check of Task 5; `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` exit 0.

## Test Strategy

- Positive: build synthetic gold in a temporary folder, write the page there (never over `painel/index.html`), open it in headless Chrome with the state in the hash, compare the DOM with DuckDB on the same gold. Money compares as `Decimal`, ratios with `pytest.approx`.
- Negative: canceled orders, invalid hash values, a filter combination without rows, a period without a previous one, a map point without coordinates, a browser without WebGL2.
- Regression: the rest of the suite. Without Chrome the DOM tests are skipped with a reason (epic decision 5); in this environment none may be skipped.
- No Playwright: Chrome `--dump-dom` is enough and adds no dependency.
- Command: `uv run pytest && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run every command from the project root. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `feat: build the panel shell and the sales tab`). Besides this task file, do not touch `docs/`. Work test first: each task starts with its failing tests.

### Task 1: generator and test harness

**Files:**
- Create: `pipeline/painel.py`, `pipeline/painel_assets/base.html` (placeholders only at first), `core.js`, `style.css`, `tests/painel_dom.py`, `tests/test_painel.py`
- Modify: `run.py` (import `painel`, call `painel.run()` after `gold.run()`)

**Step 1:** Write `tests/painel_dom.py` (no tests inside):

- `PANEL_SAMPLES` and `panel_gold(root) -> Path`, which returns `test_gold.build(root, PANEL_SAMPLES)`, so the gold comes from the real queries. Generate the rows in code, keeping the CSV headers of `test_gold.SAMPLES`. They must hold: months 2017-01, 2017-02, 2017-03 and 2018-08; customers in SP and RJ; statuses `delivered`, `shipped`, `canceled`; 12 categories with different revenue; at least 11 cities; one order with one category bought from sellers of two states; one order with two payment types and installments above 1; a customer prefix without coordinates; reviews on some orders.
- `CHROME = shutil.which("google-chrome")` and `needs_chrome = pytest.mark.skipif(CHROME is None, reason="google-chrome not found")`.
- `dump(page: Path, fragment: str = "", script: str = "", dark: bool = False) -> ElementTree.Element`. With `script`, work on a copy of the page with `<script>setTimeout(() => {…}, 100)</script>` before `</body>`. Run `CHROME --headless=new --disable-gpu --no-first-run --user-data-dir=<temp> --window-size=1366,768 --virtual-time-budget=10000 --host-resolver-rules="MAP * ~NOTFOUND" --blink-settings=preferredColorScheme=<0 dark, 1 light> --dump-dom file://<page>#<fragment>`, timeout 60 s. Parse with `html.parser.HTMLParser` into ElementTree (handle void elements), so tests use `root.findall(".//*[@data-metric='pedidos']")`. Assert `data-pronto` and no `data-erro`.
- `dump_phone(page, fragment) -> ElementTree.Element`: a wrapper page with a 390×800 iframe whose script, after load, writes into its own `body` the iframe's `innerWidth`, `scrollWidth`, `clientWidth` and the count of distinct `offsetLeft` of `.bloco`. Add `--allow-file-access-from-files`.
- `query(gold_dir, sql) -> list[tuple]`, with one view per table of `gold.TABLES`.

**Step 2:** Write the four generator tests (criterion 1); the page goes to `tmp_path`. Build gold and page once per module (`tmp_path_factory`). Run `uv run pytest tests/test_painel.py`: expect an import error.

**Step 3:** Write `painel.py` as in § Page generator and wire `run.py`. The tests pass with minimal assets (`core.js` defines an empty `Vivalar.start`).

### Task 2: core and shell

**Files:**
- Modify: `core.js`, `base.html`, `style.css`, `tests/test_painel.py`
- Create: `tab_vendas.js` (registration and the four cards)

**Step 1:** Write the card, filter and shell tests (criteria 2, 4 and 5). Hashes for `test_cards_equal_gold`: `""`, `de=2017-02&ate=2017-03`, `uf=SP`, `status=canceled`, `uf=RJ&status=delivered&de=2017-01&ate=2017-01`. Variation: `de=2017-02&ate=2017-02` against January; none at the default. Theme: dark system gives `data-tema="escuro"`, a click on `#tema` flips it and stores the key. Contrast: parse both token sets from `style.css` and require 4.5 for `texto`, `apoio` and `principal` on `bloco` and `fundo`. Clear button and theme use the `script` argument.

**Step 2:** Implement decoding, hash state, filter controls, menu, `rows` and the helpers, cards with variation and sparkline, `block`, the filter note, formats, theme and the shell CSS. Run the tests until green (the block tests come in Task 3).

### Task 3: tables, charts and the Vendas blocks

**Files:**
- Modify: `core.js`, `style.css`, `tab_vendas.js`, `tests/test_painel.py`

**Step 1:** Write the block tests (criterion 3), with a state without filters and with `de`/`ate`, `uf`, `status`, `categoria` and `uf_vendedor`; with `uf_vendedor` the expected category orders are `sum(pedidos)`, without it `sum(pedidos_unicos)`. The two rankings are expected without the `categoria` condition, and with it the picked row carries `data-destaque`. Read charts with `json.loads(el.get("data-chart"))`, tables by `data-col` and `data-value`. Add the empty-result and filter-note tests that need blocks.

**Step 2:** Implement `table`, `chart.line`, `chart.donut` and the eight blocks. Run the tests until green.

### Task 4: the rest of the contract

**Files:**
- Modify: `core.js`, `style.css`, `tests/test_painel.py`

**Step 1:** Write `test_new_tab_file_uses_the_contract`: copy `ASSETS_DIR` to `tmp_path`, add `tab_teste.js` (order 90, `filters: ['periodo', 'uf']`) with a card without `periodo` using `distinct`, a `percent` card with `periodo` (opened also with `de=2017-02&ate=2017-02`: `data-variation` is the difference and the text ends in "p.p."), `chart.bars`, `chart.map` over `gold_mapa` (with `columns` for the seller rows), a table with a `tag` over `gold_qualidade_dados` and a `.texto` block; build with `assets_dir`, open `aba=teste&uf=SP`. Check the menu order, the card without variation or sparkline and with the filter note when due, `data-chart` of bars and map (`points`, `total`, `missing` equal to DuckDB), the map message and no `data-erro`.

**Step 2:** Implement `chart.bars`, `chart.map`, `tag`, `el`, `distinct` and `color`. Re-read § Contract of `core.js` line by line and add what is missing: later tasks cannot edit these files.

### Task 5: real data, screen check and evidence

**Step 1:** Run `uv run python run.py`. Expect `step=painel bytes=` around 8,000,000.

**Step 2:** From the project root, run `PYTHONPATH=tests uv run python - <<'EOF'` … `EOF` that dumps `painel/index.html` with `painel_dom.dump` and compares the cards with `painel_dom.query(gold.GOLD_DIR, …)`. At `#aba=vendas`: 13449529.68, 2234177.06, 97910 and a ticket that rounds to 137.37. At `#aba=vendas&de=2018-01&ate=2018-06&uf=SP`: the values equal the query and every card has a variation.

**Step 3:** Screenshots with `google-chrome --headless=new --disable-gpu --hide-scrollbars --screenshot=<scratch>/x.png` (not in the repository): 1366×1800 and the 390 px iframe wrapper, light and dark. Look at each with the Read tool and check the rules of PRD 5.1: at most three chart blocks before scrolling, aligned grid, no clipped label, readable donut, one column on the phone. Fix what fails and repeat.

**Step 4:** Run the command of § Test Strategy. `git status --porcelain` must list `painel/index.html` (not ignored) and no `.parquet`.

**Step 5:** Fill `## Execution evidence` (commands, results, page size, screenshot paths) and `## Execution notes`.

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

- 2026-12-28 — deviation — Each `tab_*.js` runs inside its own `{ }` block in the page (the plan puts each file in a `<script>` as it is): two tab files with the same top level name stopped the whole page (`Identifier 'ICON' has already been declared`, reproduced by the contract test), and the tab tasks are written apart. → no promotion
- 2026-12-28 — deviation — Styles beyond the plan: tokens `--topo` and `--sobre-topo`; from 1080 px up, a table in a `narrow` block lays each row in two "label: value" columns (the payments table was clipped); under 720 px the filters are a two-column grid and the label over a ranking bar uses `--texto` (the muted color is under 4.5:1 on `--barra` in the dark theme). → no promotion
- 2026-12-28 — deviation — Tests: the contract tab also lists `uf_vendedor` (to use `columns` on seller rows); `PANEL_SAMPLES` has one 45-character category name, `portateis_cozinha_e_preparadores_de_alimentos`; tests beyond the plan cover formats, hash writing, block order, unique orders, the map left-out quantity and the percent card. → no promotion
- 2026-12-28 — decision — Contract points the plan left open, which the tab tasks rely on: `data-chart` `x` holds the labels Plotly receives (formatted, as "jan/17"); `Vivalar.table` with no rows shows "Sem dados para este filtro." and no `<table>`; the filter note calls `periodo` "Período"; `Vivalar.table` also shows money of raw gold rows in reais. → no promotion
- 2026-12-28 — incident — Chart labels looked outlined: a global `svg { stroke }` rule in `style.css` reached Plotly's SVG. Fix: the rule is scoped to `.marca`, `.menu` and `.sparkline`. No test saw it; the screenshot did. → LEARN-002
- 2026-12-28 — incident — At 390 px the real page scrolled sideways (scroll width 376, client 375) while the synthetic phone test passed: a select takes the width of its longest option and the sample names were short. Fix: two-column filter grid; with the long name in the sample the test failed before the fix. → LEARN-003
- 2026-12-28 — environment — With `--virtual-time-budget` and software WebGL, `scattermap` records "Style is not done loading." and draws no base map. In real time (DevTools protocol) it draws both base styles with the points, with no error, also when the theme button renders again during the load. → no promotion

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- `uv run pytest -rs`
- `uv run ruff check .` and `uv run ruff format --check .`
- `uv run python run.py`

**Test results:**

- 139 passed, none skipped (40 in `tests/test_painel.py`, all new). Ruff: all checks passed, 19 files formatted.
- `run.py`: `step=painel bytes=7900073`. Test-first: each group of tests failed before its code.

**Manual / external evidence:**

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-011-panel-shell-sales-tab`, before the delivery commit
  - Command: `painel_dom.dump` of `painel/index.html` against `painel_dom.query` on `data/gold`
  - Summary: at `#aba=vendas` 13449529.68, 2234177.06, 97910 and ticket 137.37; at `#aba=vendas&de=2018-01&ate=2018-06&uf=SP` 2241405.43, 305969.62, 17656 and 126.95, equal to the query, every card with a variation. `dump_phone` on the real page: scroll width 375, client width 375, one column.
  - Raw output: terminal of the execution session, not kept
- Who ran it: agent | When: 2026-12-28 | Commit/branch: same
  - Command: `google-chrome --headless=new --screenshot`, 1366×1800 and a 390 px iframe, light and dark
  - Summary: looked at by the agent. At 1366 px two chart blocks before scrolling, aligned grid, no clipped label, readable donut; one column on the phone. The defects found are in the notes and were fixed. Mouse hover was not looked at, and no person has opened the page in a normal browser.
  - Raw output: `/tmp/claude-1000/s/422951711902/scratchpad/shots/` (temporary)
- Who ran it: agent | When: 2026-12-28 | Commit/branch: same
  - Command: a throwaway map tab over the real `gold_mapa`, outside the repository, driven by the DevTools protocol with software WebGL and the network on
  - Summary: 14,792 customer points drawn on `carto-positron` and `carto-darkmatter`, no error
  - Raw output: `/tmp/claude-1000/s/422951711902/scratchpad/map/` (temporary)

## Delivery summary

`run.py` now ends by writing `painel/index.html`, one self-contained file with the 12 gold tables, the Vivalar shell, filters in the URL hash, light and dark themes and the Vendas tab of PRD 5. It also fixes the `core.js` contract (cards, blocks, tables, line, bars, donut and map charts, formats) that the next tabs use by adding one `tab_<name>.js` each. Delivery entry: `ledger/deliveries/2026-12-28-fj-011-panel-shell-sales-tab.md`.

- **Evidence (from `## Execution evidence`):** `uv run pytest` 139 passed (40 new, none skipped); `ruff check` and `ruff format --check` clean; `run.py` wrote 7,900,073 bytes. Agent, 2026-12-28: cards equal the query on the real gold, screenshots at 1366 px and 390 px in both themes, map helper drawn with software WebGL. No person has looked at the page in a normal browser.
- **Notes promoted:** the CSS incident to LEARN-002 and the phone width incident to LEARN-003; the three `deviation`, the `decision` and the `environment` notes stay in the task (no promotion).
- **Learnings and decisions:** LEARN-002 and LEARN-003; no decision entry, the choices made here are easy to change and the rest was decided in epic fj-E03.
- **Idea Bank:** I3 stays In Progress (open tasks remain)
