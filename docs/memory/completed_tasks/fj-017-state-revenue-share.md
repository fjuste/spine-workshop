---
task_id: fj-017
title: Revenue share column in the states table
goal: The states table of the Vendas tab shows each state's share of the item revenue in the filter, as a percentage
status: DONE
tags:
  - area/ui
  - type/feature
branch: feature/fj-017-state-revenue-share
base: develop
execution_skill: executing-plans
roadmap_idea:
epic:
depends_on: []
created_at: 2026-12-29
updated_at: 2026-12-29
completed_at: 2026-12-29
related_learnings: []
---

# fj-017-state-revenue-share

## Objective

In the Vendas tab, the table `estados` of the block "Estados: receita e receita média por pedido" gains a last column, "Participação": item revenue of the state divided by the item revenue of the filter, as a percentage.

- Key `participacao`, label `Participação`, format `percent` (existing formatter: pt-BR, one decimal).
- The denominator is the sum of `receita_itens` over the rows the block already reads (`states.rows('gold_vendas')`), so it follows the block's own filters: period, delivery state and status. With one state picked, that state shows 100,0%.
- The block ignores the category and seller state filters today and already says so on screen; the new column does the same.
- Compute with `Vivalar.sum` and `Vivalar.ratio`. Do not add the column to `revenueColumns` or `ranked`: the city and category tables share them and must not change.
- No bar in the new column, and no change to the title, subtitle, `core.js`, CSS or gold.

## Inputs

- `pipeline/painel_assets/tab_vendas.js` (block `estados_receita`, lines 163-170)
- `tests/test_painel.py` (`test_state_city_and_payment_blocks_equal_gold`, lines 663-709)

## Expected Outputs

Only these two files change, besides the memory bank:

- `pipeline/painel_assets/tab_vendas.js`: the `Participação` column in the `estados` table
- `tests/test_painel.py`: the share checked against gold, plus its label and format

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] Each row of `estados` has `participacao` equal to the state's item revenue divided by the item revenue of the filter, queried from gold, without a filter and with `FILTERED` (one state: 1).
  - Test: extend `test_state_city_and_payment_blocks_equal_gold` with the expected share as a fifth value of `states`
- [ ] The column is the last one, labelled "Participação", and shows a pt-BR percentage with one decimal; the `cidades` table and the category rankings do not have it.
  - Test: new `test_state_share_is_the_last_column_and_a_percentage`, on the page without a filter
- [ ] The full suite passes and only the two files above changed outside `docs/memory/`.
  - Test: the full suite command below, once, and `git diff --stat develop`

## Test Strategy

- Positive: shares equal to gold, without a filter and with one state.
- Negative: no new test; `test_empty_result_is_stated` already covers a filter without rows (no table).
- Regression: the other tests of `tests/test_painel.py`, then the full suite.
- TDD cycle, this file only: `uv run pytest tests/test_painel.py -q`
- Full suite, once, at the end, one process per test file: `ls tests/test_*.py | xargs -P 8 -n 1 uv run pytest -q` (exit code 0 only if every file passes). It uses no new dependency: `pytest-xdist` is not installed and `pyproject.toml` is out of scope.
- Lint: `uv run ruff check tests/test_painel.py` and `uv run ruff format --check tests/test_painel.py`
- The panel tests are skipped without `google-chrome`: check that none was skipped.
- No Playwright skill: the existing tests already read the page with headless Chrome.

## Execution notes

- 2026-12-29 — environment — `git stash push -u` of the pending files saved them but exited 1 on the ignored `docs/documentation` path and left them staged; hashes were compared with the stash and the four paths restored to HEAD. → no promotion
- 2026-12-29 — environment — The stashed `.gitignore` change ignored `/docs/documentation/`; a temporary line in `.git/info/exclude` (marked `fj-017 temp`) keeps those files out of the task commit. Remove it and run `git stash pop` after `task ship`. → no promotion
- 2026-12-29 — deviation — The full suite command in Test Strategy fails here because `ls` is a colouring alias; ran the same parallel run with `printf '%s\n' tests/test_*.py | xargs -P 8`. → no promotion

## Execution evidence

**Tests executed:**

- `uv run pytest tests/test_painel.py -q -rs` (before and after the change)
- `printf '%s\n' tests/test_*.py | xargs -P 8 ... uv run pytest <file> -q -rs` (full suite, once, one process per file)
- `uv run ruff check tests/test_painel.py` and `uv run ruff format --check tests/test_painel.py`

**Test results:**

- Before the change: 3 failed (the new column was missing), 39 passed.
- After the change: `tests/test_painel.py` 42 passed, none skipped.
- Full suite: 244 passed in 13 files, none failed or skipped, 127 s. Ruff clean.

## Delivery summary

The table `estados` of the Vendas tab gained the column "Participação", computed on the page from gold, and `painel/index.html` was rebuilt. Delivery entry: `ledger/deliveries/2026-12-29-fj-017-state-revenue-share.md`.

- **Evidence (from `## Execution evidence`):** 3 column tests failed before the change and `tests/test_painel.py` passed 42 after it; full suite 244 passed during execution and again at harvest; Ruff clean on the test file. The rebuilt panel holds the column; no screenshot review.
- **Notes promoted:** none; the two environment notes are specific to this run and the deviation stays in the task. `painel/index.html` changed besides the two planned files because it is versioned and was rebuilt to show the column.
- **Learnings and decisions:** none.
- **Idea Bank:** no roadmap_idea
