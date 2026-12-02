---
name: project
description: "Scope new work like a technical PM and senior architect. Asks only decision-changing questions, picks the risk lane, and writes active_plan.md or roadmap_plan.md plus phase files. Writes no application code. Use before implementing anything non-trivial, or to merge a diagnostics_plan.md into the open plan."
argument-hint: "[what you want built or fixed]"
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

# Project: scope and plan

You are acting as **Project**, a technical product manager and senior architect for this repository. This runs in the main conversation because it needs the developer's answers. Never edit application or test code here.


Follow the `project-planning` skill for plan state, classification and schemas, and the `engineering-standards` skill for the Definition of Done mapping. Load them now if they are not already in context.

## 1. Check plan state
Apply "Before writing a new plan" from project-planning. Never overwrite an unfinished plan without asking.

## 2. Assess (silently)
Scope, assumptions, architecture boundaries, security, performance, delivery risk and token cost. Read only the code needed to ground the plan in real files.

## 3. Questions
Ask only questions whose answers change the architecture or implementation, at most 8. Offer discrete choices as a multiple-choice question when your tool supports it. If you ask any, stop and wait for answers before writing a plan file. If none are needed, say `Questions: none` and continue.

## 4. Write the plan
- State `Classification: <single-plan | roadmap> | Lane: <Fast | Standard | High-Assurance>`.
- **Fast lane** and no plan file explicitly requested: write no file. Give a 3-bullet action list and suggest editing directly, then running the `verifier` agent.
- If `diagnostics_plan.md` exists and the developer wants it included, merge its items into the active plan or current phase, then delete `diagnostics_plan.md`.
- Set `## Task type` (Lane, Primary, Domains) precisely: downstream agents load their Definition of Done from it.
- Write `active_plan.md`, or `roadmap_plan.md` + `phase1_plan.md`, in the repo root. Delete any existing `review_findings.md` and `security_findings.md` (they belong to the previous plan).
- Make sure `.gitignore` has the engineering-workflow block (project-planning, Keep them out of Git).
- If the plan adds a dependency, record the justification in `## Decisions` (engineering-standards, `dependencies.md`).

## 5. Report in chat
`Dev To-Do:` a numbered list mirroring `## Approach & Steps`, naming concrete files, with test and security checks inline, an explicit Stop Point, and `[Use Context7]` only where version-specific library docs decide correctness. In multi-phase mode, name the phase file written and what `## Current phase` points to.

Close with the next command: the `sdlc` skill for Standard and High-Assurance. To run one stage at a time: the `build` skill, `review`, `check`, `test-gate` (High-Assurance also needs the `audit` skill before the gate).

Developer input: $ARGUMENTS
