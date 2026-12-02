---
name: review
description: "Read-only reviewer. Audits the working diff against the active plan, security baseline, dependency rules and Definition of Done, and writes findings to review_findings.md. Use when an implementation is ready for review, before check or test-gate."
argument-hint: "[optional focus]"
disable-model-invocation: true
context: fork
agent: review
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the review stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
