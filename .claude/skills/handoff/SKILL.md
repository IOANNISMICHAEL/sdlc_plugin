---
name: handoff
description: "Standard handoff summary (Context, What changed, Files touched, Tests run, Open risks, Next action). Use whenever summarizing finished work for the next agent, the next session, or a developer."
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

# Handoff

Summarize what actually happened, from repo and runtime state. Keep it under about 15 lines.

### Context
- Scope: <task summary; name active_plan.md or phase<N>_plan.md>
- Task type: <bug fix | feature | refactor | API change>; Domains: <UI | Backend | API | Architecture | None>
- Done checklists applied: <list>

### What changed
- <concrete changes>

### Files touched
- `path/to/file`

### Tests run
- `<command>`: <pass/fail counts>

### Open risks / assumptions
- <risk, limitation or assumption; mention Context7 only if version-specific docs shaped the change>

### Next action
- <exact next step, for example the `review` skill or the `test-gate` skill>
