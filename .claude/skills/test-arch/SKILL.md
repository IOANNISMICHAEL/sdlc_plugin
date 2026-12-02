---
name: test-arch
description: "Test-suite architect. Turns the active plan's use cases (or named modules) into domain-organized suites, unit first, with integration and Playwright E2E only where a unit test cannot prove the behavior. Writes them and runs only the new suites. Use when a feature needs a designed test suite rather than one-off tests."
argument-hint: "[modules or 'design only']"
disable-model-invocation: true
context: fork
agent: test-arch
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the test-arch stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
