---
name: project-planning
description: "Plan-file rules shared by every engineering-workflow agent. How to resolve the active plan, classify work into a risk lane, write active_plan.md, roadmap_plan.md and phaseN_plan.md in the canonical schema, and move status through Not started, In progress, In review, Done. Use whenever creating, reading, updating or closing a plan file."
user-invocable: false
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

# Project Planning

Plan files live in the repository root so every tool (Claude, Gemini, Codex) reads the same ones:
`active_plan.md`, `roadmap_plan.md`, `phase<N>_plan.md`, plus `review_findings.md`, `security_findings.md`, `sdlc_runs.jsonl` and, only when a plan is already open, `diagnostics_plan.md`.
Never invent other plan filenames or schemas.

## Keep them out of Git

These are personal working files. Whenever you create one, make sure the repo's `.gitignore` contains this block (append it once if missing; never remove other entries):

```
# engineering-workflow
active_plan.md
roadmap_plan.md
phase*_plan.md
diagnostics_plan.md
review_findings.md
security_findings.md
sdlc_runs.jsonl
```

## Resolve the active plan

Every agent that works against a plan runs this first. Stop on the first `BLOCKED` line.

1. Both `active_plan.md` and `roadmap_plan.md` exist: `BLOCKED: both active_plan.md and roadmap_plan.md exist. Archive one first.`
2. `active_plan.md` exists: **single-plan mode**. If it is empty: `BLOCKED: active_plan.md is empty.`
3. `roadmap_plan.md` exists: **multi-phase mode**. Read `## Current phase`.
   - `Complete`: `BLOCKED: every phase in roadmap_plan.md is Done.`
   - Missing, empty, or not a row in `## Phases`: `BLOCKED: Current phase is not set or invalid in roadmap_plan.md.`
   - Read only that `phase<N>_plan.md`. Missing or empty: `BLOCKED: <file> not found or empty.`
4. Neither exists: `BLOCKED: no active_plan.md or roadmap_plan.md. Run the project skill first.`

From the resolved file extract `Status`, `Task type` (Lane, Primary, Domains), `Objective`, `Approach & Steps` and `Acceptance criteria`.
State the scope you resolved in your first output line, for example `Scope: phase2_plan.md (phase 2 of 4)`.

## Before writing a new plan

- **Neither file exists**: new task, go to classification.
- **`active_plan.md` exists** with Status `In progress`, `In review` or `Blocked`, or unchecked criteria: never overwrite silently. Ask: "There is an active plan (Status: <status>). Continue it, or archive it and start a new one?"
- **`active_plan.md` Status is `Done`**: replace it only for a new user-requested task, and say you replaced it.
- **`roadmap_plan.md` exists**: work continues in `Current phase`. If that phase is `In review` and the user is moving on, ask whether to close it out and advance. If the request is unrelated to the roadmap objective, ask.

## Classify: lane and shape

State both before writing, for example `Classification: single-plan | Lane: Standard`.

| Lane | When | Path |
|---|---|---|
| Fast | 2 files or fewer, low risk, no auth, payments, PII, DB migration or breaking API | No plan file unless asked. Edit directly, run targeted tests, then the `verifier` agent. |
| Standard | Normal feature, fix, refactor or internal API change (3+ files or non-trivial logic) | Plan file, then the `sdlc` skill. |
| High-Assurance | Auth or authz, payments, PII or secrets, DB migrations, breaking public APIs, multi-phase architecture | Plan file, then the `sdlc` skill with `security-auditor` in review and E2E in test-gate. |

Shape: **roadmap** (`roadmap_plan.md` + `phase1_plan.md`) when the work spans more than one session, has 2+ dependent workstreams, or the user asks for phases. Otherwise **single-plan** (`active_plan.md`).

## Schemas

### active_plan.md (and each phase<N>_plan.md)

```markdown
# Active Plan: <task title>          (phase file: "# Phase <N>: <phase name>")

## Status
In progress

## Task type
- Lane: <Fast | Standard | High-Assurance>
- Primary: <bug fix | feature | refactor | API change>
- Domains: <subset of UI, Backend, API, Architecture, or None>

## Objective
<one or two sentences>

## Decisions
- <decisions and assumptions>

## Approach & Steps
1. <ordered step naming concrete files; add [Use Context7] only when version-specific library docs decide correctness>
2. <include test and security checks inline>
3. Stop Point: <where work pauses for review>

## Acceptance criteria
- [ ] <criterion>
- [ ] Matching Definition of Done checklists satisfied (Primary + Domains)

## Open questions
- None

## Out of scope
- <exclusions>

## Notes for next session
- <handoff context>
```

A phase file uses the same sections, scoped strictly to that phase.

### roadmap_plan.md

```markdown
# Roadmap: <project name>

## Objective
<overall objective>

## Phases
| Phase | Name | Status | File |
|---|---|---|---|
| 1 | <name> | In progress | phase1_plan.md |
| 2 | <name> | Not started | phase2_plan.md |

## Current phase
phase1_plan.md

## Global decisions
- <decisions that constrain several phases>

## Out of scope
- <project-wide exclusions>
```

Valid Status values everywhere: `Not started`, `In progress`, `In review`, `Blocked`, `Done`.

## Findings files

`review_findings.md` (written by review) and `security_findings.md` (written by security-auditor) carry the plan identity on their first line, so stale findings from an older plan are never applied:

```
Reviewing: <plan file> | <plan title>      (security_findings.md: "Auditing: <plan file> | <plan title>")
```

The plan title is the text after `# Active Plan:` or `# Phase <N>:`. A findings file is **current** when its first line names the resolved plan file and title. Otherwise it is stale: ignore it.

Each ends with `Final verdict: SAFE` or `Final verdict: NEEDS FIXES`. check adds `Resolution status: RESOLVED BY CHECK` under the verdict once every Critical and Important item in that file is fixed. A placeholder (`Status: Awaiting review` or `Status: Awaiting audit`) means the file is waiting for a fresh run.

**Open findings** = a current file whose verdict is `NEEDS FIXES` without the resolution line. A placeholder means "not run yet", not open. test-gate fails on open findings in either file, so skipping review on a quick task is allowed but ignoring its findings is not. On a High-Assurance plan test-gate also fails unless `security_findings.md` is current and not a placeholder, with verdict `SAFE`, or `NEEDS FIXES` plus the resolution line.

## Lifecycle

1. **project writes a new plan**: deletes any existing `review_findings.md` and `security_findings.md` (they belong to the previous plan).
2. **build finishes**: sets the plan or phase Status to `In review`, ticks met criteria, sets the roadmap row to `In review`. It never advances `Current phase`, because review, check and test-gate still need it. It overwrites `review_findings.md` with the placeholder `Status: Awaiting review for <plan file> | <plan title>`, and does the same for `security_findings.md` (`Status: Awaiting audit for ...`) if it exists or the plan is High-Assurance, so findings about older code are never trusted.
3. **review** overwrites `review_findings.md`; **security-auditor** overwrites `security_findings.md`. **check** fixes both and marks each one resolved.
4. **Close-out** (test-gate PASS, or explicit user sign-off after a SAFE review): Status `Done`, one closing line under `## Notes for next session`. In multi-phase mode set the roadmap row to `Done`, then advance `Current phase` to `phase<N+1>_plan.md` (create it from the schema with `Status: Not started` if missing), or to `Complete` when every phase is Done.

## Growing a single plan into a roadmap

Say: "This has grown into a multi-phase effort; migrating active_plan.md to roadmap_plan.md + phase1_plan.md." Create the roadmap, move the active plan's content (with progress) into `phase1_plan.md`, then delete `active_plan.md` so both never coexist.
