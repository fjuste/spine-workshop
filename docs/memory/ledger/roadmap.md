---
last_updated: 2026-12-28
last_reviewed: 2026-12-28
review_cadence: monthly
goals_active: 3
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
| 2026-12-28 | Idea | I1 | Trusted raw data: project scaffolding, bronze ingestion of the 9 files and bronze profile with the 13 reference items | fj-001, fj-002, fj-003, fj-004 |
| 2026-12-28 | Idea | I2 | One definition per number: the 6 open definitions recorded from profile evidence and applied in a tested silver layer | fj-005, fj-006, fj-007, fj-008 |

## Goals

Goal definitions are outcome-based, measured, and time-bound. Goals depend on each other in order: G1 → G2 → G3. PRD = `docs/documentation/PRD-varejo-medalhao.md`.

### G1: Raw data is trusted and measured

- **Outcome:** The bronze profile reproduces the reference figures of the PRD, or records why a figure differs.
- **Impact metric:** Reference items checked: 5 revenue totals (PRD 2.2) and 8 measures (PRD annex G). Baseline: 0 of 13.
- **Outcome metric:** 13 of 13 (current: 0).
- **Horizon:** Short, due 2026-12-28
- **Status:** Active
- **Completed on:**

### G2: One definition per number

- **Outcome:** Every open business definition is decided from profile evidence and applied only in silver.
- **Impact metric:** Open definitions closed with a record: official revenue, delay basis, order statuses, analysis window, review grain, customer address. Baseline: 0 of 6. The pilot decides on behalf of the client, from the profile evidence and a recommendation.
- **Outcome metric:** 6 of 6 recorded and covered by silver tests, including "no monetary value is duplicated by a join" (current: 0).
- **Horizon:** Short, due 2026-12-28
- **Status:** Active
- **Completed on:**

### G3: Teams get their answers from one place

- **Outcome:** Sales, operations, customer service and the board read their answer in the panel, and a direct gold query returns the same number.
- **Impact metric:** Team questions of PRD 2.3 answered with matching numbers. Baseline: 0 of 4.
- **Outcome metric:** 4 of 4, with the acceptance criteria of PRD 9 met on a clean run (current: 0).
- **Horizon:** Short, due 2026-12-28. If the day gets tight, cut in PRD 10 order: maps go first.
- **Status:** Active
- **Completed on:**

## Idea Bank

Ideas are linked to goals via the `Goal` column. Each gets an ICE score (see `docs/governance/ice-scoring-guide.md`). Tasks can reference ideas via the optional `roadmap_idea` frontmatter field. There is one idea per goal, delivered as one epic each (`/spine-epic`), in order I1 → I2 → I3.

**Status lifecycle:** `/spine-plan` sets `In Progress` when a task links `roadmap_idea`; `/spine-harvest` sets `Done` when no other open linked tasks remain and then fills `Completed on` (the largest `completed_at` among the idea's tasks) with `spine.py roadmap dates --apply`. `Completed on` stays empty until `Done`. ICE/Confidence/Impact changes stay in `/spine-roadmap`.

| ID  | Idea | Goal | ICE | Confidence | Status    | Completed on |
|-----|------|------|-----|------------|-----------|--------------|
| I1 | Trusted raw data: project scaffolding, bronze ingestion of the 9 files and bronze profile with the 13 reference items | G1 | 480 (10×8×6) | 8 | Done | 2026-12-28 |
| I2 | One definition per number: the 6 open definitions recorded from profile evidence and applied in a tested silver layer | G2 | 350 (10×7×5) | 7 | Done | 2026-12-28 |
| I3  | Answers in one place: the 12 gold tables, the 5-tab panel and the PRD 9 acceptance on a clean run | G3 | 280 (10×7×4) | 7 | Candidate |  |

**Scoring basis**
- Impact: 10 on all three, since each idea is the whole path to its goal's outcome metric.
- Confidence: 8 for I1, where the PRD gives figures and grains to test against; 7 for I2 (depends on decisions) and I3 (includes visual acceptance).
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
