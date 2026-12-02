# AGENTS.md

Instructions for AI coding agents (Codex, Gemini CLI, Claude Code and others) working in this repository.
Add your project's own build, test and style notes above or below the workflow section.

## Engineering workflow

This repository uses a plan-driven workflow. Its rules and stages are skills (Claude Code: `.claude/skills/`; Codex and Gemini CLI: `.agents/skills/`).

- **Before planning, building, reviewing or testing**, load the `project-planning` and `engineering-standards` skills and follow them. They define the plan files, risk lanes, Definition of Done, security baseline, testing policy and dependency rules.
- **Plan and findings files** live in the repo root and are git-ignored: `active_plan.md`, `roadmap_plan.md`, `phase<N>_plan.md`, `diagnostics_plan.md`, `review_findings.md`, `security_findings.md`, `sdlc_runs.jsonl`. Never invent other names.
- **Flow:** `project` scopes the work and writes the plan, then `sdlc` runs build, review (plus `audit` when needed), check and `test-gate`. For a quick task, `build` then `test-gate` is fine. Other skills: `debug`, `read`, `test-arch`, `test-runner`, `verifier`, `handoff`.
- **Running a skill:** Claude Code `/<name>`, Codex `$<name>` (or `/skills`), Gemini CLI by asking for it by name (or `/skills`).
- **Tests:** run only the tests related to the changed files; CI runs the full suite and is the source of truth.
- **Secrets:** never hardcode them. Before finishing, run `python3 .agents/skills/engineering-standards/scripts/secret_scan.py --mode changed` (exit code 1 means findings).
