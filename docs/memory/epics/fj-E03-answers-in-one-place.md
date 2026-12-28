---
epic_id: fj-E03
title: Answers in one place
goal: The 12 gold tables and the 5-tab HTML panel answer the four team questions with the same number on screen and in a direct gold query, on a clean run.
roadmap_goal: G3
tags:
  - area/data
  - area/ui
  - stack/python
  - type/feature
created_at: 2026-12-28
updated_at: 2026-12-28
---

# fj-E03-answers-in-one-place

## Goal

Deliver the gold and panel part of phase 2 of the PRD (`docs/documentation/PRD-varejo-medalhao.md` §5, §5.1, §9, annex D), which covers roadmap goal G3. Gold adds up what silver already marks; the panel filters, sums and divides what gold declares. No business definition is created in either layer.

## Ideas

- I3

## Acceptance Criteria

- [ ] `uv run python run.py`, on a clone with only `data/raw` filled, rebuilds bronze, profile, silver, quality and the 12 gold tables of annex D in `data/gold`, then writes `painel/index.html`, with no manual step. The page of the accepted run is versioned.
- [ ] Gold matches the official numbers of `docs/definicoes.md` in the analysis window: 97,910 valid orders, item revenue R$ 13,449,529.68, freight revenue R$ 2,234,177.06, average ticket R$ 137.37; 96,203 delivered orders, 89,672 on time (93.2%); 98,330 reviewed orders, mean score 4.09. `gold_mapa` counts 94,707 customers and 3,029 sellers.
- [ ] `gold_conciliacao`, over the whole base, reproduces the first four totals of PRD 2.2 and the 303 divergent orders, 775 without items and 1 without payment.
- [ ] The four team questions of PRD 2.3 are answered in the panel, and each number read from the rendered page equals a direct DuckDB query on `data/gold`, with no filter and with filters applied.
- [ ] The 5 tabs show the blocks of PRD 5, and a block that cannot answer a filter says so on screen.
- [ ] The panel follows PRD 5.1 in both themes, checked with screenshots at notebook (1366 px) and phone (390 px) width.
- [ ] `docs/definicoes.md` lists the display rules of this epic, and no business definition was added in gold or panel.
- [ ] `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` pass.

## Decomposition rationale

Two gold slices, four panel slices and the acceptance. The first gold slice creates the gold module with the sales tables and the map; the second extends that module with delivery, reviews and trust tables, so it follows the first. The panel shell with the sales tab follows both gold slices: the top bar shows the load date, which only the tables of the second slice carry. After the shell, each tab is one file of its own, so the tab tasks can run in parallel. The acceptance runs on the finished panel.

The order also follows the cut order of PRD 10 (cards and sales, reliability, logistics, quality, maps last): the map tab is on its own and can be dropped without touching anything else. Logistics and quality share a task because both are read from the delivery and review tables and use the same delay bands.

### Pilot decisions (2026-12-28)

| # | Question | Decision |
|---|---|---|
| 1 | Who does `gold_mapa` count? | People and sellers with at least one valid sale in the analysis window (94,707 and 3,029), so the tab agrees with the 97,910 orders of the sales tab. The card ignores the period and status filters and says so |
| 2 | Variation against the previous period | The panel opens on the whole window, without variation. The variation appears when the filtered period has a previous period of the same length inside the window; otherwise the card says "sem período anterior" |
| 3 | Best and worst rated categories | Display cutoff: only categories with 50 or more reviewed orders under the current filter. The screen states the cutoff and how many categories it left out |
| 4 | `painel/index.html` in Git | Versioned, so that Git keeps the history of the panel, as PRD 6 says ("versiona junto com o código"). It changes on every `run.py` (load date): each panel task and the acceptance commit the regenerated file, and tests write their page to a temporary folder, never over the versioned one. A merge conflict on it is solved by running `run.py` again, never by hand |
| 5 | How the panel is tested | `pytest` opens the page in the installed Google Chrome (headless, `--dump-dom`) with the state in the URL hash and compares the DOM with DuckDB on gold. No new dependency; without Chrome these tests are skipped with a reason |
| 6 | Orders per category without a seller state filter | `gold_receita_categoria_mes` gets one more additive column, `pedidos_unicos`, which counts each order in only one seller state row of its month, category, customer state and status. The panel sums `pedidos_unicos` without a seller state filter and `pedidos` with one, so both are exact (summing `pedidos` over seller states counts 276 orders twice). One column beyond annex D, same grain |
| 7 | State of a seller in `gold_mapa` | The registered state (`dim_vendedor.uf`), the same as `uf_vendedor`, not the state of the CEP prefix (35 of 3,029 differ). The grain becomes (tipo, prefixo de CEP, uf): 17 prefixes hold sellers of more than one registered state. No customer row changes |
| 8 | Category filter on the two category rankings of the sales tab | The 10 largest and 10 smallest rankings keep every category; the picked one is highlighted when it is among the 10, and the block says that the category filter does not cut the ranking. The seller state filter still applies to them, and the monthly category chart follows the category filter |
| 9 | Variation of a percentage card | In percentage points ("▲ 3,0 p.p."), not as a relative change. Money and count cards keep the relative variation |

### Defaults derived from the PRD and the definitions

- Every gold table covers the analysis window (`fato_pedido.na_janela`), except `gold_conciliacao`, `gold_qualidade_dados` and `gold_perfil`. The reconciliation uses the whole base, as `docs/definicoes.md` § 4 states.
- Gold keeps every order status. Tables that have both `status` and sales measures also carry `venda_valida`, copied from silver, which depends only on `status` and does not change the grain. The status filter starts at "Vendas válidas" and sums the rows that silver marked; picking a status shows that status alone. The panel never lists the excluded statuses itself.
- `gold_termos_avaliacao`: `ocorrencias` is the number of reviews, among valid scores 1 and 2, whose comment has the term. Lower case, no accents, three letters or more, without stop words nor the house names that the source uses in place of company names (such as `lannister`). A term found in fewer than 50 reviews of the window is left out, so no rare word (name, e-mail) reaches gold.
- `gold_qualidade_dados` holds the results of the current run, and `gold_perfil` is the bronze column profile.
- Coral `#E36414` has 3.44:1 on white, so it colors marks, icons and borders only; text next to it uses the normal text color. This closes the open contrast risk of `tech-context.md` without a new color.
- Plotly 7.3 no longer has `scattermapbox`: maps use `scattermap` with the `carto-positron` and `carto-darkmatter` base styles.

### Design contract shared by the tasks

- `pipeline/gold.py`: `GOLD_DIR = data/gold`, `TABLES` (name → SQL over the silver views, plus the profile and quality files), `run()` as in `pipeline/silver.py`. Money stays `DECIMAL(18,2)`. Items and payments are added up to the order before any join.
- `pipeline/painel.py`: `run()` reads only `data/gold`, embeds every table of `gold.TABLES` (columnar JSON, money in integer cents) and writes `painel/index.html`. It computes no indicator.
- `pipeline/painel_assets/`: `base.html`, `style.css` (color tokens as CSS variables), `core.js` (data decoding, filters, URL hash, number formats, themes, chart helpers, tab registry) and one `tab_<name>.js` per tab. The menu shows only registered tabs, so there is never a dead button and a tab task touches no shared file.
- The seller state filter is single choice: `pedidos` is exact for one seller state, not for several summed together.
- The URL hash holds the tab and the filters, for example `#aba=vendas&uf=SP`. Every card value carries `data-metric="<name>"` and `data-value="<raw number>"`, which the tests read.
- Headless Chrome opens no window under 500 px: the phone check loads the page in a 390 px iframe. The base map does not finish drawing in headless mode, so tests check the map data and the base map is looked at in a normal browser.

## Out of scope

- Seller performance ranking, sentiment analysis, incremental load (PRD phase 3).
- Offline base map, feeding a corporate BI tool, any new indicator or business definition.
- Confirming the definitions with sales and operations.
- New dependencies.
