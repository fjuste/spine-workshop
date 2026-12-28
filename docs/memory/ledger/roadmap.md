---
last_updated: 2026-12-28
last_reviewed: 2026-12-28
review_cadence: monthly
goals_active: 0
ideas_total: 3
ice_method: "Impact × Confidence × Ease (1–10 each). See docs/governance/ice-scoring-guide.md."
---

# Roadmap

> Filled by `/spine-roadmap`. Bootstrap does not touch this file.
> ICE scoring guide: `docs/governance/ice-scoring-guide.md`.
> `## Completed milestones` is derived: refresh it with `python3 .spine/scripts/spine.py roadmap dates --apply`, never by hand.

## Completed milestones

| Completed on | Type | ID | Title | Tasks |
|---|---|---|---|---|
| 2026-12-28 | Goal | G1 | Raw data is trusted and measured | — |
| 2026-12-28 | Goal | G2 | One definition per number | — |
| 2026-12-28 | Goal | G3 | Teams get their answers from one place | — |
| 2026-12-28 | Idea | I1 | Trusted raw data: project scaffolding, bronze ingestion of the 9 files and bronze profile with the 13 reference items | fj-001, fj-002, fj-003, fj-004 |
| 2026-12-28 | Idea | I2 | One definition per number: the 6 open definitions recorded from profile evidence and applied in a tested silver layer | fj-005, fj-006, fj-007, fj-008 |
| 2026-12-28 | Idea | I3 | Answers in one place: the 12 gold tables, the 5-tab panel and the PRD 9 acceptance on a clean run | fj-009, fj-010, fj-011, fj-012, fj-013, fj-014, fj-015 |

## Goals

Goal definitions are outcome-based, measured, and time-bound. Goals depend on each other in order: G1 → G2 → G3. PRD = `docs/documentation/PRD-varejo-medalhao.md`.

### G1: Raw data is trusted and measured

- **Outcome:** The bronze profile reproduces the reference figures of the PRD, or records why a figure differs.
- **Impact metric:** Reference items checked: 5 revenue totals (PRD 2.2) and 8 measures (PRD annex G). Baseline: 0 of 13.
- **Outcome metric:** 13 of 13 (current: 13).
- **Horizon:** Short, due 2026-12-28
- **Status:** Achieved
- **Completed on:** 2026-12-28

### G2: One definition per number

- **Outcome:** Every open business definition is decided from profile evidence and applied only in silver.
- **Impact metric:** Open definitions closed with a record: official revenue, delay basis, order statuses, analysis window, review grain, customer address. Baseline: 0 of 6. The pilot decides on behalf of the client, from the profile evidence and a recommendation.
- **Outcome metric:** 6 of 6 recorded and covered by silver tests, including "no monetary value is duplicated by a join" (current: 6).
- **Horizon:** Short, due 2026-12-28
- **Status:** Achieved
- **Completed on:** 2026-12-28

### G3: Teams get their answers from one place

- **Outcome:** Sales, operations, customer service and the board read their answer in the panel, and a direct gold query returns the same number.
- **Impact metric:** Team questions of PRD 2.3 answered with matching numbers. Baseline: 0 of 4.
- **Outcome metric:** 4 of 4, with the acceptance criteria of PRD 9 met on a clean run (current: 4).
- **Horizon:** Short, due 2026-12-28. If the day gets tight, cut in PRD 10 order: maps go first.
- **Status:** Achieved
- **Completed on:** 2026-12-28

## Idea Bank

Ideas are linked to goals via the `Goal` column. Each gets an ICE score (see `docs/governance/ice-scoring-guide.md`). Tasks can reference ideas via the optional `roadmap_idea` frontmatter field. There is one idea per goal, delivered as one epic each (`/spine-epic`), in order I1 → I2 → I3.

**Status lifecycle:** `/spine-plan` sets `In Progress` when a task links `roadmap_idea`; `/spine-harvest` sets `Done` when no other open linked tasks remain and then fills `Completed on` (the largest `completed_at` among the idea's tasks) with `spine.py roadmap dates --apply`. `Completed on` stays empty until `Done`. ICE/Confidence/Impact changes stay in `/spine-roadmap`.

| ID  | Idea | Goal | ICE | Confidence | Status    | Completed on |
|-----|------|------|-----|------------|-----------|--------------|
| I1 | Trusted raw data: project scaffolding, bronze ingestion of the 9 files and bronze profile with the 13 reference items | G1 | 600 (10×10×6) | 10 | Done | 2026-12-28 |
| I2 | One definition per number: the 6 open definitions recorded from profile evidence and applied in a tested silver layer | G2 | 450 (10×9×5) | 9 | Done | 2026-12-28 |
| I3 | Answers in one place: the 12 gold tables, the 5-tab panel and the PRD 9 acceptance on a clean run | G3 | 360 (10×9×4) | 9 | Done | 2026-12-28 |

**Scoring basis**
- Impact: 10 on all three, since each idea is the whole path to its goal's outcome metric.
- Confidence: 10 for I1, proven by delivery (13 of 13 items match, 18 of 18 annex C hypotheses confirmed); 9 for I2, proven on real data but with the definitions not yet confirmed by sales and operations; 9 for I3, proven on a clean run (105 screen against gold comparisons, no failure; maps checked by the pilot) but not yet used by the four teams.
- Ease: I3 is the widest delivery (gold plus panel).
- Panel cut order if time runs out: cards and sales, reliability, logistics, quality, maps last (PRD 10).

## Review Log

| Date | Goal/ID | Change |
|------|---------|--------|
| 2026-12-28 | — | Template created |
| 2026-12-28 | G1–G3, I1–I9 | Initial fill by `/spine-roadmap`: 3 goals due the same day, 9 ideas scored |
| 2026-12-28 | I1–I3 | Idea Bank consolidated from 9 ideas to one per goal, so each goal runs as one epic; ICE re-scored |
| 2026-12-28 | I1 | Epic fj-E01 planned with 4 tasks (In Progress) |
| 2026-12-28 | I1 | Harvested task fj-001-project-scaffolding — still In Progress (open tasks remain) |
| 2026-12-28 | I1 | Harvested task fj-002-bronze-ingestion — still In Progress (open tasks remain) |
| 2026-12-28 | I1 | Harvested task fj-003-bronze-profile — still In Progress (open tasks remain) |
| 2026-12-28 | I1 | Harvested task fj-004-reference-checks → Done |
| 2026-12-28 | I2 | Epic fj-E02 planned, 4 tasks for this idea (In Progress) |
| 2026-12-28 | I2 | Harvested task fj-005-definition-records — still In Progress (open tasks remain) |
| 2026-12-28 | I2 | Harvested task fj-006-silver-dimensions — still In Progress (open tasks remain) |
| 2026-12-28 | I2 | Harvested task fj-007-silver-facts — still In Progress (open tasks remain) |
| 2026-12-28 | I2 | Harvested task fj-008-silver-quality-checks → Done |
| 2026-12-28 | G1, G2, I1, I2 | Review: G1 Achieved (13 of 13 items match) and G2 Achieved (6 of 6 definitions recorded and tested in silver). I1 confidence 8 → 10 (ICE 480 → 600), I2 confidence 7 → 9 (ICE 350 → 450); impact confirmed. G3 and I3 unchanged |
| 2026-12-28 | I3 | Epic fj-E03 planned, 7 tasks for this idea (In Progress) |
| 2026-12-28 | I3 | Harvested task fj-009-gold-sales-tables — still In Progress (open tasks remain) |
| 2026-12-28 | I3 | Harvested task fj-010-gold-delivery-review-trust-tables — still In Progress (open tasks remain) |
| 2026-12-28 | I3 | Harvested task fj-011-panel-shell-sales-tab — still In Progress (open tasks remain) |
| 2026-12-28 | I3 | Harvested task fj-012-reliability-tab — still In Progress (open tasks remain) |
| 2026-12-28 | I3 | Harvested task fj-013-logistics-quality-tabs — still In Progress (open tasks remain) |
| 2026-12-28 | I3 | Harvested task fj-014-customers-sellers-maps-tab — still In Progress (open tasks remain) |
| 2026-12-28 | I3 | Harvested task fj-015-panel-acceptance → Done |
| 2026-12-28 | G3, I3 | Review: G3 Achieved (4 of 4 team questions match between panel and gold, PRD 9 met on a clean run, maps checked by the pilot in a normal browser). I3 confidence 7 → 9 (ICE 280 → 360); impact confirmed. G1, G2, I1 and I2 unchanged; no active goal left |
