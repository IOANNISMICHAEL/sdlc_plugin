---
name: read
description: "Runtime diagnostics analyst. Inspects job runs, logs, queues and timings, finds errors and bottlenecks, and writes a fix plan to active_plan.md (or diagnostics_plan.md when a plan is already open). Never changes source code. Use after a run or pipeline job to turn what happened into a plan."
argument-hint: "[log path, job id or run]"
disable-model-invocation: true
context: fork
agent: read
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the read stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
