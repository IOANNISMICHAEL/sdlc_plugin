---
name: check
description: "Fixes the open findings in review_findings.md and security_findings.md (or findings passed in the prompt) in priority order, re-runs the related tests and the Definition of Done, and marks each findings file resolved. Use after a review or security audit returns NEEDS FIXES."
argument-hint: "[optional notes or findings]"
disable-model-invocation: true
context: fork
agent: check
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the check stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
