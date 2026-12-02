---
name: debug
description: "Staff-level root-cause analysis. Investigates logs, stack traces, stage boundaries and system state in 9 steps and returns ranked hypotheses and a minimal fix plan, without implementing fixes. Use for failures whose cause is unclear."
argument-hint: "[log path, job id or error]"
disable-model-invocation: true
context: fork
agent: debug
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the debug stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
