---
task_id: fj-018
title: Prepare the repository to be shared with the team
goal: A teammate can clone the repository and follow it from a README, with the PRD in place, secrets ignored, relative paths and one set of workshop material
status: DONE
tags:
  - area/infra
  - type/docs
branch: feature/fj-018-team-sharing-cleanup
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

# fj-018-team-sharing-cleanup

## Discovery notes

Decisions of the pilot on 2026-12-29, over the repository analysis:

- The repository stays public. No change for licence or data: the data are public and anonymized.
- Do: keep the PRD (move to `docs/PRD.md`), create `README.md`, ignore `.env`, replace personal paths with paths from the project root, keep one set of workshop material.
- Do not touch: `opencode.json`, the Chrome lookup of the panel tests, the Spine skills and IDE trees, the versioned panel.
- Workshop material that stays: `Caderno de atividades Vivalar.md`, `Roteiro da demo SPINE.md` and the PDF v3. `slides.html`, `roteiro.md` and `tests/test_workshop.py` go.

## Objective

A teammate can clone the public repository and understand and run it.

- `README.md` at the root, in Portuguese like the other material read by people (`docs/definicoes.md`, `workshop/`): what the project is, requirements (Python 3.11, uv, Git, Google Chrome), where the 9 Olist CSVs go and their source and licence as recorded in `tech-context.md`, run and test commands, `python3 .spine/scripts/spine.py install` (the pre-commit hook does not come with a clone), a short folder map, and links to the PRD, the definitions and the workshop. State plainly that the panel tests are skipped when `google-chrome` is not on PATH.
- PRD moved to `docs/PRD.md`, versioned; live references follow it, including the `curl` URL of the caderno (valid after `main` receives the change). Completed tasks and deliveries are history and keep the old path.
- `.gitignore`: `.env` and `.env.*`, plus the pilot's pending `/docs/documentation/` rule.
- Personal paths: in `workshop/*.md` and `progress.md`, write paths from the project root (demo copies in `../demo/`, the Spine clone in `../spine`). In `.spine-vendor`, remove the `source=` line: the tool then prints its placeholder. A later `spine.py update` writes it again.

## Inputs

- `docs/documentation/PRD-varejo-medalhao.md` (tracked; an identical untracked copy sits at the root)
- `.gitignore` with an uncommitted change by the pilot
- `workshop/`, `.spine-vendor`, `tests/test_scaffold.py`, `docs/memory/global/tech-context.md`
- `caderno-de-atividades-Vivalar.md` at the root (untracked, identical to the copy in `workshop/`)

## Expected Outputs

- Create: `README.md`
- Move: the PRD to `docs/PRD.md`
- Modify: `.gitignore`, `.spine-vendor`, `tests/test_scaffold.py`, both Markdown files of `workshop/`
- Modify (PRD path only): `docs/memory/global/project-brief.md`, `docs/memory/epics/fj-E0{1,2,3}-*.md`, `docs/memory/ledger/decisions/2026-12-28-bootstrap-baseline.md`, `docs/memory/ledger/roadmap.md`
- Delete: `workshop/slides.html`, `workshop/roteiro.md`, `tests/test_workshop.py`, and the two untracked copies at the root

## Acceptance Criteria (verifiable, TDD-ready)

- [ ] `README.md` exists and covers the data folder, `uv sync`, `uv run python run.py`, `uv run pytest`, the Spine install and the Chrome requirement, and every relative link resolves.
  - Test: `test_readme_guides_a_new_clone`
- [ ] `.env` and `.env.local` are ignored by Git, and so is `docs/documentation/`.
  - Test: `test_secrets_and_local_docs_are_ignored`
- [ ] The PRD is tracked at `docs/PRD.md` with unchanged content, and no live file names the old path.
  - Test: `test_prd_is_versioned_and_referenced` (skips completed tasks, deliveries, this task and `.gitignore`); `git diff -M develop --stat` shows a pure rename
- [ ] `workshop/*.md`, `.spine-vendor` and `progress.md` hold no `/home/` or `~/` path.
  - Test: `test_no_personal_paths`
- [ ] `workshop/` holds exactly the caderno, the run sheet and the PDF.
  - Test: `test_workshop_holds_one_set_of_material`
- [ ] The full suite passes, and `opencode.json`, `tests/painel_dom.py`, the Spine trees and `painel/index.html` are unchanged.
  - Test: full suite command below; `git diff --stat develop`

## Test Strategy

- Positive: the five new tests in `tests/test_scaffold.py`, seen failing before the change.
- Negative: `test_sources_are_not_ignored` also checks `docs/PRD.md` and `README.md`.
- Regression: full suite. `tests/test_workshop.py` is removed, so 9 tests leave the count.
- TDD cycle: `uv run pytest tests/test_scaffold.py -q`
- Full suite, once, at the end: `printf '%s\n' tests/test_*.py | xargs -P 8 -n 1 uv run pytest -q` (`ls` is a colouring alias in this shell)
- Lint: `uv run ruff check .` and `uv run ruff format --check .`

## Implementation Plan

### Task 1: Start with a clean tracked tree

**Step 1:** Check that the root PRD equals the tracked one (`git show HEAD:docs/documentation/PRD-varejo-medalhao.md | cmp - PRD-varejo-medalhao.md`) and that the two caderno copies are equal (`cmp`). Stop if either differs.
**Step 2:** `git restore .gitignore docs/documentation/PRD-varejo-medalhao.md` (Task 2 writes the ignore rule again), then `task start`.

### Task 2: Ignore rules and PRD

**Step 1:** Write the two tests; see them fail.
**Step 2:** Add `.env`, `.env.*` and `/docs/documentation/` to `.gitignore`; `git mv` the PRD to `docs/PRD.md`; delete the root copy; update the references.

### Task 3: Paths and workshop material

**Step 1:** Write the two tests; see them fail.
**Step 2:** Delete the files listed above, rewrite the paths, remove `source=` from `.spine-vendor`.

### Task 4: README

**Step 1:** Write the test; see it fail. **Step 2:** Write `README.md`. **Step 3:** Full suite, lint, evidence, `task review`.

## Execution notes

No deviations from plan.

## Execution evidence

**Tests executed:**

- `uv run pytest tests/test_scaffold.py -q` (before and after the change)
- `printf '%s\n' tests/test_*.py | xargs -P 8 ... uv run pytest <file> -q -rs` (full suite, once)
- `uv run ruff check .` and `uv run ruff format --check .`

**Test results:**

- Before the change: 7 new cases failed, 11 passed. After: 18 passed.
- Full suite: 244 passed in 12 files, none failed or skipped. Ruff clean after formatting the new test line.
- `git diff -M --stat develop`: the PRD is a pure rename; `opencode.json`, `tests/painel_dom.py`, the Spine trees and the panel are unchanged.

## Delivery summary

The repository has a README, the PRD at `docs/PRD.md`, ignore rules for secrets and local documentation, paths from the project root and one set of workshop material. Delivery entry: `ledger/deliveries/2026-12-29-fj-018-team-sharing-cleanup.md`.

- **Evidence (from `## Execution evidence`):** 7 new cases failed before the change and `tests/test_scaffold.py` passed 18 after it; full suite 244 passed during execution and again at harvest; Ruff clean. No manual run.
- **Notes promoted:** none; `No deviations from plan.`
- **Learnings and decisions:** none.
- **Idea Bank:** no roadmap_idea
