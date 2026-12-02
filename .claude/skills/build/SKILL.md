---
name: build
description: "Implements an approved plan (active_plan.md or the current phaseN_plan.md) step by step against the Definition of Done, then sets the plan to In review. Use when a plan exists and is ready to implement."
argument-hint: "[optional notes]"
disable-model-invocation: true
context: fork
agent: build
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the build stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
