---
epic_id: xx-E00
title: Epic title (human-readable)
goal: One-line outcome the epic must achieve
roadmap_goal: G0
tags:
  - type/feature
created_at: YYYY-MM-DD
updated_at: YYYY-MM-DD
---

# xx-E00-descriptive-name

> Reference template only — not an epic. `/spine-epic` copies this structure for one roadmap Goal.
> The epic file never lists tasks and never stores a status. Each task names its epic (`epic:`) and its
> dependencies (`depends_on:`) in its own frontmatter; `python3 .spine/scripts/spine.py epic status <epic_id>`
> derives the status and the ready list. ID: `python3 .spine/scripts/spine.py epic next-id` (`<prefix>-E<NN>`).

## Goal

(Expanded outcome — may elaborate frontmatter `goal`.)

## Ideas

- [I<n> — Idea Bank items of the goal selected for this epic]

## Acceptance Criteria

- [ ] [Observable result that proves the epic is done]

## Decomposition rationale

(Why the work splits into these tasks, which tasks can run in parallel, and what forces the order of the rest.
Describe the shape here; keep the task list and the `depends_on` edges in the task files.)

## Out of scope

- [What this epic deliberately leaves out]
