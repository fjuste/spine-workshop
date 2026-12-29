---
# Recommended next step, written by /spine-harvest and /spine-plan; shown by spine.py brief and the digest.
next_step: Clone the live demo copy at the commit before fj-017, then rehearse the workshop
next_command: git clone -b develop ~/Workspace/infra/selbetti/spine-workshop ~/Workspace/demo/spine-demo && git -C ~/Workspace/demo/spine-demo reset --hard ee8a566
next_alternatives:
  - /spine-commit
  - /spine-roadmap
---
# Progress

> Current state only. Each delivery is one file in `ledger/deliveries/` (list: `ledger/deliveries/INDEX.md`).

## Current state
- In flight: nothing. Epics fj-E01 (I1), fj-E02 (I2) and fj-E03 (I3) are done: `uv run python run.py` rebuilds bronze to the 12 gold tables and `painel/index.html` (5 tabs); on a clean clone the screen matches gold; 35 quality checks (29 ok, 6 alerta); display rules in `docs/definicoes.md`. The workshop deck and run sheet are in `workshop/`, not yet rehearsed.
- Blocked: nothing. Sales and operations have not confirmed the definitions.
- Next: rehearse the workshop with the two demo copies; `develop` already has the demo column (fj-017, "Participação"), so the live copy must start at ee8a566. No active goal: confirm the 6 definitions with sales and operations, then set the goals of the next cycle (PRD phase 3). G1, G2 and G3 are Achieved.
