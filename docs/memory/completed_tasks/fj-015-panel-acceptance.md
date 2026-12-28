---
task_id: fj-015
title: Acceptance on a clean run
goal: A clean run with one command gives the 12 gold tables and the panel, the four team questions match between screen and gold, and the display rules are documented.
status: DONE
tags:
  - area/data
  - area/ui
  - type/feature
  - type/docs
branch: feature/fj-015-panel-acceptance
base: develop
execution_skill: executing-plans
roadmap_idea: I3
epic: fj-E03
depends_on: [fj-012, fj-013, fj-014]
created_at: 2026-12-28
updated_at: 2026-12-28
completed_at: 2026-12-28
related_learnings: []
---

# fj-015-panel-acceptance

## Discovery notes

- Scope: the acceptance of the epic and of PRD 9, on the finished panel: a from-scratch run on a clean clone with only `data/raw`, the four team questions of PRD 2.3 compared between the rendered page and a direct gold query with and without filters, screenshots of every tab at 1366 px and 390 px in both themes, a section of `docs/definicoes.md` (Portuguese, for the client) listing the display rules, and the versioned `painel/index.html` of the accepted run. A defect found here in a tab is fixed here if small, and reported to the pilot if not.
- Decisions, defaults and the design contract are closed in the epic file, § Decomposition rationale (pilot, 2026-12-28). Not asked again here.
- The base maps need a person in a normal browser with internet, in both themes: headless Chrome cannot draw them.
- Display rules to document are the ones of the epic decisions and defaults and of the earlier task files (rating cutoff, term rules, unique orders per category, map universe and seller state, category highlight, default status filter, previous period and percentage points, average installments). No new business definition.
- The panel shows 24.3 days of mean promised time in the analysis window, while `docs/definicoes.md` and the PRD quote 24.4 for the whole base: the text says which is which.
- Planning check (2026-12-28): no spike. The panel and gold code do not exist yet, so the checks below use the names of the fj-009 to fj-014 plans. `painel/index.html` is not ignored by Git, `data/raw` holds the 9 files and Chrome is at `/usr/bin/google-chrome`. `docs/perfil-bronze.md` carries no run time, so a clean run should change only the panel page.
- Planning default: the versioned page is the one built by the clean copy, copied back into the repository.

## Objective

Accept epic `fj-E03` and PRD §9 on the finished panel: one command on a clean copy, the four team questions of PRD §2.3 equal on screen and in gold, every tab checked on screen, and the display rules written for the client. No new indicator, rule or dependency.

- Order: document the rules, run the clean copy, check its page against its gold, look at the screens, version that page.
- A defect in the panel or gold is fixed here when it is small (a few lines, one file, no contract or rule change), with a failing test first; then redo from Task 2. Anything larger: record a `deviation` note and report it to the pilot. Never change a rule to force a number.
- The checks over real data are one-off commands, kept in the scratch folder; their output goes to the execution evidence. No pytest test is added except for a fixed defect.

## Inputs

- What fj-009 to fj-014 leave: `pipeline/gold.py`, `pipeline/painel.py`, `pipeline/painel_assets/`, `tests/painel_dom.py` (`dump`, `dump_phone`, `query`), `run.py`, `painel/index.html`. The names used below come from their plans: read their `## Execution notes` and, where they record a deviation, follow the code.
- `data/raw` (9 CSV files), Google Chrome, `uv`.
- `docs/definicoes.md`, PRD §2.3, §5, §5.1 and §9, epic `fj-E03` (criteria and pilot decisions).

## Expected Outputs

| Path | Change |
|---|---|
| `docs/definicoes.md` | new last section `## Regras de exibição do painel` (Portuguese) |
| `painel/index.html` | the page of the accepted clean run, versioned (epic decision 4) |
| this task file | evidence and notes |

## Acceptance Criteria (verifiable, TDD-ready)

- [x] On a clean copy with only `data/raw`, `uv run python run.py` rebuilds bronze, profile, silver, quality, the 12 gold tables and the panel with no manual step, and gold gives the official numbers of the epic.
  - Test: Task 2.
- [x] The four team questions of PRD §2.3 show on the rendered page the same numbers as a direct DuckDB query on `data/gold`, without filters and with filters.
  - Test: the script of Task 3 ends with `failures=0`.
- [x] The five tabs show the blocks of PRD §5 without errors, and a block or card that cannot answer a filter says so.
  - Test: the block lists and filter notes of the Task 3 script.
- [x] Every tab follows PRD §5.1 in both themes at 1366 px and 390 px, without horizontal scroll.
  - Test: the 20 screenshots and the width check of Task 4.
- [x] Both base maps are looked at by a person in a normal browser with internet, in both themes. The executor never marks this by itself.
  - Test: name and date of who looked, in `## Execution evidence`; without it the box stays open and the report says "pending".
- [x] `docs/definicoes.md` lists the display rules as the code applies them, and adds no business definition.
  - Test: each bullet of the section checked against the tab code (Task 1); `git diff docs/definicoes.md` only adds lines.
- [x] The versioned page is the one of the accepted run, and `uv run pytest` (no test skipped), `uv run ruff check .` and `uv run ruff format --check .` pass.
  - Test: Task 5.

## Test Strategy

- Positive: clean run, screen against gold, screenshots.
- Negative: filtered states (period, state, status, category, seller state), filters a tab does not answer, phone width.
- Regression: the whole suite, with no DOM test skipped (`-rs` shows none). No Playwright: Chrome `--dump-dom` and `--screenshot` are enough.
- Command: `uv run pytest -rs && uv run ruff check . && uv run ruff format --check .`

## Implementation Plan

Run from the project root. `$S` is the scratch folder of the session. Do not commit by hand: `/spine-harvest` commits through `task ship` (suggested message `docs: accept the panel on a clean run`).

### Task 1: display rules

**Files:** Modify `docs/definicoes.md` (append at the end).

**Step 1:** Append the section below. Then check each bullet against `pipeline/gold.py` and the `tab_*.js` files; where the code differs for a reason recorded in an execution note, correct the text, otherwise it is a defect.

```markdown
## Regras de exibição do painel

Estas regras dizem como o painel mostra os números. Nenhuma delas cria ou muda uma definição de negócio.

- **Período.** O painel cobre o período de análise (definição 4). Só a aba Confiabilidade mostra a base inteira (conciliação) e a carga atual (verificações e perfil).
- **Filtros.** O painel abre no período inteiro. O status começa em "Vendas válidas" (definição 2); ao escolher um status, só ele aparece. O bloco ou cartão que não responde a um filtro diz isso na tela.
- **Variação.** Compara com o período imediatamente anterior, de mesma duração, quando ele cabe nos dados; senão, "sem período anterior". Valores e contagens variam em %, percentuais em pontos percentuais. Sem valor para comparar, "sem base para comparar".
- **Estado do cliente.** Nas vendas é o endereço do pedido; nos cartões, mapa e ranking de clientes é o da última compra (definição 6).
- **Clientes e vendedores.** Contam quem tem ao menos uma venda válida em todo o período de análise; não respondem a período nem a status. Cidades e estados atendidos são os de entrega dos pedidos do filtro; cidade é o par estado e nome.
- **Estado do vendedor.** É o do cadastro, e não o indicado pelo prefixo do CEP (diferem em 35 de 3.029 vendedores †).
- **Mapas.** Um ponto por prefixo de CEP. Quem está em prefixo sem coordenada fica fora do mapa, e a tela diz quantos.
- **Categorias em Vendas.** Um pedido conta uma vez em cada categoria que contém, então os pedidos não se somam entre categorias; o ticket da categoria é a receita dela dividida por esses pedidos. O filtro de categoria destaca a escolhida nas listas das 10 maiores e 10 menores, sem recortá-las. A evolução mensal mostra a escolhida ou, sem escolha, a de maior receita.
- **Pagamentos.** Mostram o valor pago, que não é receita. As parcelas são a média por transação. Um pedido pode usar mais de uma forma.
- **Logística.** Prazos e atraso usam só pedidos entregues com data; outro status mostra zero. "Pedidos por status" mostra todos os status. O prazo prometido no período de análise é 24,3 dias; os 24,4 da definição 3 são da base inteira.
- **Qualidade.** Usa uma nota por pedido, em qualquer status, e responde só a período e estado do cliente.
- **Categorias mais bem e mais mal avaliadas.** Entram só as com 50 ou mais pedidos avaliados no filtro; a tela diz quantas ficaram de fora.
- **Termos dos comentários.** Contam as avaliações de nota 1 ou 2 com o termo, uma vez cada, sem acentos, com três letras ou mais, sem palavras de ligação nem os nomes fictícios que a fonte usa no lugar de empresas. Só entram termos presentes em 50 ou mais avaliações do período inteiro; a tela mostra os 20 mais frequentes. O texto dos comentários não vai para o painel.
```

### Task 2: clean run

**Step 1:** Build the copy: the branch as it will be committed, plus the raw data only.

```bash
git clone . "$S/clean"
{ git diff --name-only HEAD; git ls-files -o --exclude-standard; } | xargs -r cp --parents -t "$S/clean"
mkdir -p "$S/clean/data" && cp -r data/raw "$S/clean/data/raw"
(cd "$S/clean" && uv sync && uv run python run.py && uv run pytest -q -rs && git status --porcelain)
```

Expect: the log ends with `step=painel`; 12 files in `$S/clean/data/gold`; `git status` shows nothing beyond the files copied from the working tree and `painel/index.html`. To redo, remove `$S/clean` first.

**Step 2:** With `uv run python` and `painel_dom.query(Path("$S/clean/data/gold"), sql)` (`PYTHONPATH=tests`), print:

| Query | Expected |
|---|---|
| `gold_vendas` where `venda_valida`: orders, item revenue, freight, ticket | 97910, 13449529.68, 2234177.06, 137.37 |
| `gold_entrega_promessa`: delivered, on time | 96203, 89672 (93.2%) |
| `gold_satisfacao_atraso`: reviewed, mean score | 98330, 4.09 |
| `gold_mapa` by `tipo`: quantity, of which without coordinates | cliente 94707 (265), vendedor 3029 (7) |
| `gold_conciliacao`: items delivered, items, items plus freight, paid | 13221498.11, 13591643.70, 15843553.24, 16008872.12 |
| `gold_conciliacao`: divergent, without items, without payment | 303, 775, 1 |

### Task 3: screen against gold

**Step 1:** Write `$S/aceite.py` and run `PYTHONPATH=.:tests uv run python "$S/aceite.py" "$S/clean"` (a script outside the repository needs `.` in the path).

```python
import json
import sys
from decimal import Decimal
from math import isclose
from pathlib import Path

import painel_dom

ROOT = Path(sys.argv[1])
B = {"de": "2018-01", "ate": "2018-06", "uf": "SP", "categoria": "cama_mesa_banho"}
STATES = [{}, B, B | {"status": "delivered", "uf_vendedor": "PR"}]
checked, failures = 0, []

def q(sql):
    return painel_dom.query(ROOT / "data" / "gold", sql)

def where(s, *filters):
    c = ["true"]
    if "periodo" in filters and "de" in s:
        c.append(f"ano_mes BETWEEN '{s['de']}' AND '{s['ate']}'")
    if "status" in filters:
        c.append(f"status = '{s['status']}'" if "status" in s else "venda_valida")
    c += [f"{f} = '{s[f]}'" for f in ("uf", "categoria", "uf_vendedor") if f in filters and f in s]
    return " AND ".join(c)

def num(v):
    try:
        return None if v in ("", None) else float(v)
    except ValueError:
        return v

def equal(a, b):
    if isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(map(equal, a, b))
    if isinstance(b, (int, float, Decimal)):
        return isinstance(a, (int, float)) and isclose(a, float(b), rel_tol=1e-9, abs_tol=1e-6)
    return a == b

def same(label, screen, gold):
    global checked
    checked += 1
    if screen in ([], ()) or not equal(screen, gold):
        failures.append((label, screen, gold))

def card(dom, name):
    return num(dom.find(f".//*[@data-metric='{name}']").get("data-value"))

def chart(dom, name):
    return json.loads(dom.find(f".//*[@data-chart-name='{name}']").get("data-chart"))

def values(dom, name):
    return chart(dom, name)["series"][0]["values"]

def table(dom, name, *cols):
    rows = dom.find(f".//table[@data-table='{name}']").iter("tr")
    cells = [{td.get("data-col"): num(td.get("data-value")) for td in r.findall("td")} for r in rows]
    return [[c[k] for k in cols] for c in cells if c]

def vendas(dom, s):
    base = where(s, "periodo", "uf", "status")
    totals = q(f"SELECT sum(receita_itens), sum(receita_frete), sum(pedidos) FROM gold_vendas WHERE {base}")[0]
    for name, gold in zip(("receita_itens", "receita_frete", "pedidos"), totals):
        same(name, card(dom, name), gold)
    same("ticket", card(dom, "ticket_medio"), float(totals[0]) / totals[2])
    months = [m for (m,) in q(f"SELECT DISTINCT ano_mes FROM gold_vendas WHERE {where(s, 'periodo')} ORDER BY 1")]
    by_month = {r[0]: r[1:] for r in q(f"SELECT ano_mes, sum(receita_itens), sum(pedidos) FROM gold_vendas WHERE {base} GROUP BY 1")}
    for i, name in enumerate(("receita_mensal", "pedidos_mensais")):
        same(name, values(dom, name), [by_month.get(m, (0, 0))[i] for m in months])
    n = "pedidos" if "uf_vendedor" in s else "pedidos_unicos"
    cat = f"SELECT {{key}}, sum(receita_itens), sum({n}) FROM gold_receita_categoria_mes WHERE {where(s, 'periodo', 'uf', 'status', 'uf_vendedor')}"
    ranked = [[c, float(r), p, float(r) / p if p else None] for c, r, p in q(cat.format(key="categoria") + " GROUP BY 1 ORDER BY 2 DESC, 1")]
    cols = ("categoria", "receita_itens", "pedidos", "ticket_medio")
    same("maiores", table(dom, "categorias_maiores", *cols), ranked[:10])
    same("menores", table(dom, "categorias_menores", *cols), sorted(ranked, key=lambda r: (r[1], r[0]))[:10])
    picked = s.get("categoria", ranked[0][0])
    monthly = {m: (r, p) for m, r, p in q(cat.format(key="ano_mes") + f" AND categoria = '{picked}' GROUP BY 1")}
    same("categoria_receita", values(dom, "categoria_receita"), [monthly.get(m, (0, 0))[0] for m in months])
    same("categoria_ticket", values(dom, "categoria_ticket"),
         [float(monthly[m][0]) / monthly[m][1] if m in monthly and monthly[m][1] else None for m in months])
    pay = q(f"SELECT tipo_pagamento, sum(valor_pago), sum(transacoes), sum(pedidos), sum(soma_parcelas) / sum(transacoes) FROM gold_pagamentos WHERE {base} GROUP BY 1 ORDER BY 1")
    same("pagamentos", sorted(table(dom, "pagamentos", "tipo_pagamento", "valor_pago", "transacoes", "pedidos", "parcelas_media")), pay)

def logistica(dom, s):
    w = where(s, "periodo", "uf", "status")
    late = "sum(pedidos_entregues) - sum(entregues_no_prazo)"
    d, on_time, real, promised = q(f"SELECT sum(pedidos_entregues), sum(entregues_no_prazo), sum(soma_prazo_real), sum(soma_prazo_prometido) FROM gold_entrega_promessa WHERE {w}")[0]
    for name, gold in (("pedidos_entregues", d), ("taxa_no_prazo", on_time / d), ("prazo_real", real / d), ("prazo_prometido", promised / d)):
        same(name, card(dom, name), gold)
    states = q(f"SELECT uf, ({late}) / sum(pedidos_entregues), {late}, sum(pedidos_entregues) FROM gold_entrega_promessa WHERE {w} GROUP BY uf HAVING sum(pedidos_entregues) > 0 ORDER BY 2 DESC, 1")
    same("atraso_estados", table(dom, "atraso_estados", "uf", "taxa_atraso", "atrasados", "pedidos_entregues"), states)
    rates = q(f"SELECT ({late}) / nullif(sum(pedidos_entregues), 0) FROM gold_entrega_promessa WHERE {w} GROUP BY ano_mes ORDER BY ano_mes")
    same("atraso_mensal", values(dom, "atraso_mensal"), [r for (r,) in rates])

def qualidade(dom, s):
    w = where(s, "periodo", "uf")
    mean, low = "sum(soma_nota) / sum(pedidos_avaliados)", "sum(qtd_nota_1 + qtd_nota_2) / sum(pedidos_avaliados)"
    gold = q(f"SELECT {mean}, sum(pedidos_avaliados), {low}, sum(qtd_nota_5) / sum(pedidos_avaliados) FROM gold_satisfacao_atraso WHERE {w}")[0]
    for name, value in zip(("nota_media", "avaliacoes", "notas_1_2", "nota_5"), gold):
        same(name, card(dom, name), value)
    bands = ["adiantado", "no_prazo", "ate_3_dias", "4_a_7_dias", "mais_de_7_dias", "sem_entrega"]
    rows = q(f"SELECT faixa_atraso, {mean}, {low}, sum(pedidos_avaliados) FROM gold_satisfacao_atraso WHERE {w} GROUP BY 1")
    same("faixas", table(dom, "faixas", "faixa_atraso", "nota_media", "notas_1_2", "pedidos_avaliados"), sorted(rows, key=lambda r: bands.index(r[0])))

def clientes(dom, s):
    for kind, metric, key in (("cliente", "clientes", "uf"), ("vendedor", "vendedores", "uf_vendedor")):
        w = f"tipo = '{kind}'" + (f" AND uf = '{s[key]}'" if key in s else "")
        total, located, missing = q(f"SELECT sum(quantidade), coalesce(sum(quantidade) FILTER (latitude IS NOT NULL), 0), coalesce(sum(quantidade) FILTER (latitude IS NULL), 0) FROM gold_mapa WHERE {w}")[0]
        same(metric, card(dom, metric), total)
        data = chart(dom, f"mapa_{metric}")
        same(f"mapa_{metric}", [data["total"], data["missing"]], [located, missing])
        ranking = q(f"SELECT uf, sum(quantidade) FROM gold_mapa WHERE {w} GROUP BY uf ORDER BY 2 DESC, uf")
        same(f"estados_{metric}", table(dom, f"estados_{metric}", "uf", metric), ranking)
    cities, states = q(f"SELECT count(DISTINCT (uf, cidade)), count(DISTINCT uf) FROM gold_vendas_cidade WHERE {where(s, 'periodo', 'uf', 'status')}")[0]
    same("cidades", card(dom, "cidades"), cities)
    same("estados", card(dom, "estados"), states)

BLOCKS = {
    "vendas": "evolucao_mensal formas_pagamento totais_ano categorias_maiores categorias_menores categoria_mensal estados_receita cidades_receita",
    "clientes": "mapa_clientes mapa_vendedores estados_clientes estados_vendedores",
    "logistica": "atraso_mensal no_prazo atraso_estados prazos_mensal pedidos_status cobertura",
    "qualidade": "nota_por_atraso distribuicao_notas nota_mensal categorias_melhores categorias_piores termos",
    "confiabilidade": "definicoes conciliacao ponte verificacoes perfil carga",
}
CHECKS = {"vendas": vendas, "clientes": clientes, "logistica": logistica, "qualidade": qualidade}
for s in STATES:
    for tab, blocks in BLOCKS.items():
        dom = painel_dom.dump(ROOT / "painel" / "index.html", "&".join([f"aba={tab}", *(f"{k}={v}" for k, v in s.items())]))
        same(f"{tab} blocks", [e.get("data-block") for e in dom.iter() if e.get("data-block")], blocks.split())
        for e in dom.iter():
            name = e.get("data-block") or e.get("data-metric")
            for note in e.findall(".//*[@class='nota-filtro']") if name else []:
                print(tab, s.get("status", "válidas"), len(s), name, "".join(note.itertext()))
        if tab in CHECKS:
            CHECKS[tab](dom, s)
print(f"checked={checked} failures={len(failures)}", *failures[:20], sep="\n")
```

**Step 2:** A failure is a panel defect or a wrong name in this script: compare with the code before deciding. Read the printed notes: at the full filter state, every block or card that does not declare a filter of its tab names it (rankings of Vendas: Categoria; `pedidos_status`: Status; map cards and blocks of Clientes: Período, Status and the other state filter).

### Task 4: screens and maps

**Step 1:** For each of the five tabs, take four screenshots of `$S/clean/painel/index.html#aba=<tab>` into `$S/shots`: 1366×2400 and a wrapper page with a 390 px iframe (height 5000), light and dark (`--blink-settings=preferredColorScheme=0` is dark), with `google-chrome --headless=new --disable-gpu --hide-scrollbars --screenshot=<file> --window-size=<w>,<h>`. Read all 20: brand and load date, one main number first, at most four cards and three chart blocks before scrolling, aligned grid, coral only for alerts, no clipped label, readable charts and tables, one column on the phone.

**Step 2:** With `painel_dom.dump_phone`, assert `scrollWidth <= clientWidth` on each tab.

**Step 3:** Ask the pilot to open `$S/clean/painel/index.html` (or the copy of Task 5) in a normal browser with internet, tab Clientes e vendedores, both themes: base map drawn, points over Brazil, hover with prefix and quantity, theme button changes the map. Record who and when. No answer: record "pending" and finish the rest.

### Task 5: version the page and close

**Step 1:** `cp "$S/clean/painel/index.html" painel/index.html`.

**Step 2:** Run the command of § Test Strategy. `git status --porcelain` lists `painel/index.html` and `docs/definicoes.md`, and no `.parquet`.

**Step 3:** Fill `## Execution evidence`: clean run log lines `step=gold` and `step=painel`, the official numbers, `checked=… failures=0`, screenshot folder, who looked at the maps, and the gate results. Fill `## Execution notes`.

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

- 2026-12-28 — deviation — Refresh check against fj-012, fj-013 and fj-014: tables, blocks, `data-metric` and chart names match the plan, and the Task 3 script ran unchanged. Mismatch only in the draft text of Task 1, which differed from the code in three places and was corrected: seller map points are per CEP prefix and registered state (epic decision 7); the block is "Categoria mês a mês", not "Evolução mensal"; another status gives zero deliveries and no rates or averages, not "zero". No change to criteria, scope or approach. → no promotion
- 2026-12-28 — deviation — Four defects reported by fj-012, fj-013 and fj-014 fixed here, each with a test that failed first, before the clean run: the entry point test stubs `gold.run` and `painel.run` (it rewrote the versioned page); the maps open fitted to Brazil (`countryView` in `core.js`, the view also in `data-view`); "1 ficou de fora" in the singular; a bar under 1% of the largest is drawn at 1%, so it keeps its label (label, hover and `data-chart` keep the true value). One sentence added to the display rules: the map opens showing the whole of Brazil. → no promotion
- 2026-12-28 — environment — A 1 px `marker.line` does not keep a zero pixel bar in Plotly 7.3 bar traces: the label is still dropped. → no promotion
- 2026-12-28 — deviation — Task 4 Step 3 (a person looks at both base maps in a normal browser) not done: the run is unattended. The box stays open, pending. The agent drew the maps with headless Chrome and software WebGL, which does not satisfy the criterion. → no promotion
- 2026-12-28 — out-of-scope — The subtitle of both maps in `tab_clientes.js` says one point per CEP prefix; 17 prefixes hold sellers of more than one registered state and get one point per state. The display rules say so; the screen text was left as it is. → suggested task
- 2026-12-28 — incident — Every `uv run pytest` rewrote the versioned `painel/index.html`: the entry point test stubbed the four steps that existed, and `gold.run` and `painel.run` joined `run.main` later, so the test ran them over the local data. Fix: stub both and expect the six steps. → LEARN-004

## Execution evidence

(Written by `/spine-execute` before `status: REVIEW`. Never paste secrets, tokens, keys, or credentials — redact them and point to where the raw output is stored.)

**Tests executed:**

- On the clean clone: `uv sync`, `uv run python run.py`, `uv run pytest -q -rs`
- On the branch: `uv run pytest -q -rs`, `uv run ruff check .`, `uv run ruff format --check .`
- Task 2 Step 2 queries and `aceite.py` (Task 3) against the clean clone

**Test results:**

- Clean clone: 234 passed, none skipped; the page of the run was not rewritten by the tests. Branch: 234 passed, none skipped; `ruff check` all passed, 23 files formatted; `painel/index.html` unchanged by the suite (same SHA-256 before and after).
- Each of the four fixes had a test that failed first (entry point steps, map view at notebook and phone width, singular cutoff sentence, short bar label).
- Clean run: `step=gold tables=12 rows=105705 duration=0.98s`, `step=painel bytes=7928858 duration=0.34s`; quality 35 checks, 29 ok, 6 alerta, 0 falha; `git status` showed only the copied working tree files and `painel/index.html`.
- Official numbers on the clean gold, all as in the epic: 97910 orders, 13449529.68 item revenue, 2234177.06 freight, ticket 137.37; 96203 delivered, 89672 on time (93.2%); 98330 reviewed, mean 4.09; 94707 customers (265 without coordinates), 3029 sellers (7); 13221498.11, 13591643.70, 15843553.24, 16008872.12; 303 divergent, 775 without items, 1 without payment.
- Screen against gold: `checked=105 failures=0`, over three filter states and five tabs; the filter notes name every filter a card or block does not answer.
- Display rules: each bullet checked against `pipeline/gold.py` and the `tab_*.js` files; 35 of 3029 sellers, 24.3 and 24.4 days confirmed by query; `git diff docs/definicoes.md` only adds lines.

**Manual / external evidence:** (one entry per run; omit when none)

- Who ran it: agent | When: 2026-12-28 | Commit/branch: `feature/fj-015-panel-acceptance`, before the delivery commit
  - Command: `google-chrome --headless=new --screenshot`, 1366×2400 and a 390 px iframe of height 5000, light and dark, five tabs (20 shots); `painel_dom.dump_phone` per tab
  - Summary: looked at by the agent: brand and load date, main number first, at most four cards, aligned grid, coral only on "Atrasado", one column on the phone; scroll width 375 = client width 375 on every tab. Maps read "Mapa indisponível" in these shots (no WebGL with `--disable-gpu`). The narrow score bars keep small labels on the phone. Mouse hover not looked at.
  - Raw output: `shots015/` in the session scratch folder (temporary)
- Who ran it: agent | When: 2026-12-28 | Commit/branch: same
  - Command: screenshots over the DevTools pipe with `--use-angle=swiftshader`, 1366 px and 390 px, light and dark
  - Summary: both base maps drawn, the whole of Brazil in the first view, no page error. This does not satisfy the person's check.
  - Raw output: `probe/maps/` in the session scratch folder (temporary)
- Base maps looked at by a person in a normal browser: **pending** (nobody to ask during this run).
- Who ran it: Fernando Juste (pilot) | When: 2026-12-28, after the harvest | Commit/branch: `a645de4`, `develop`
  - Command: `painel/index.html` in a normal browser, tab Clientes e vendedores, light and dark themes
  - Summary: the pilot confirmed during `/spine-roadmap --review` that both maps are right. This closes the pending item above.

## Delivery summary

The epic fj-E03 is accepted on everything a run without a person can check: one command on a clean clone rebuilds the 12 gold tables and the panel, the screen matches gold with and without filters, `docs/definicoes.md` lists the display rules, and `painel/index.html` is the page of that run. Four defects from the tab tasks are fixed. A person still has to look at the base maps in a normal browser. Delivery entry: `ledger/deliveries/2026-12-28-fj-015-panel-acceptance.md`.

- **Evidence (from `## Execution evidence`):** 234 passed, none skipped, on the clean clone and on the branch; `ruff check` and `ruff format --check` clean; official numbers match; screen against gold `checked=105 failures=0`. Agent, 2026-12-28: 20 screenshots and software WebGL maps. The person's check of the base maps is pending.
- **Notes promoted:** the `incident` note went to LEARN-004; the `out-of-scope` note is a suggested task; the `deviation` and `environment` notes stay in the task (no promotion).
- **Learnings and decisions:** LEARN-004; no decision entry, the changes are easy to reverse and the display rules were decided in epic fj-E03.
- **Idea Bank:** I3 → Done
