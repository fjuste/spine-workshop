---
name: spine-promote
description: "[SPINE-INTERNAL] Commit, push develop, and cascade merge to staging, production, and master"
disable-model-invocation: true
model: sonnet
---

Follow the Spine workflow in [procedure.md](procedure.md). Arguments passed after the slash command are `$ARGUMENTS`.

When procedure.md names a Spine skill with `@name` (for example `@grill-me`, `@writing-plans`, or `@executing-plans`), load that installed skill and follow it. On Claude Code and Antigravity the slash form is `/name`.
