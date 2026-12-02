---
name: test-gate
description: "Release gate. Runs targeted lint, typecheck and tests for the changed files, a secret scan, dependency audit when manifests changed, E2E for touched UI journeys, checks review and security findings, then closes out the plan or phase on PASS. Use as the last step before merge."
argument-hint: "[optional notes]"
disable-model-invocation: true
context: fork
agent: test-gate
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

Run the test-gate stage following your instructions. End with the RESULT line.

Extra instructions from the developer: $ARGUMENTS
