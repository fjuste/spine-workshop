---
id: LEARN-001
date: 2026-12-28
title: Script cut a task file at an inline heading mention
summary: Splitting a task file on a heading's text also matches inline mentions; anchor on the whole line and check the diff.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-010-gold-delivery-review-trust-tables
---

**Symptoms:** `task review` blocked with both execution sections missing after a script filled `## Execution evidence`.

**Root cause:** The script cut the file at the first occurrence of the heading text, which was a mention inside an Implementation Plan step, so the rest of the plan step and the execution notes were dropped.

**Detect early:** The gate reports sections as missing right after they were written; `git diff` of the task file shows removed lines outside the edited section.

**Prevention:** Edit task files with exact-match edits, or match the heading as a whole line (`\n## Execution evidence\n`). Read `git diff` of the task file after a scripted edit.

**Regression test:** `python3 .spine/scripts/spine.py task review <task file>` and `git diff` on the task file.

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
