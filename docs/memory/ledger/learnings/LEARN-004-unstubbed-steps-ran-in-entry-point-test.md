---
id: LEARN-004
date: 2026-12-28
title: Entry point test ran the steps added after it
summary: A test that stubs each step of run.main runs any step added later for real; stub the new step in the same change.
tags:
  - area/data
  - stack/python
  - type/feature
task: fj-015-panel-acceptance
---

**Symptoms:** `uv run pytest` rewrote the versioned `painel/index.html` and needed `data/silver` on disk. Every test passed.

**Root cause:** `test_run_main_executes_the_steps_in_order` stubbed the four steps that existed when it was written. `gold.run` and `painel.run` were added to `run.main` by later tasks and ran for real inside the test.

**Detect early:** A versioned file with a new modification time, or a `git status` change, after the test run.

**Prevention:** A new step in `run.py` gets its stub and its name in the expected list of that test in the same change. Tests write to temporary folders only.

**Regression test:** `test_run_main_executes_the_steps_in_order` (`tests/test_bronze.py`).

**Recurrences:**
- (append-only — one line per recurrence with date and task ref)
