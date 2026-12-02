---
name: sdlc
description: "Run the full pipeline on the active plan. Build, review (plus the security audit on High-Assurance or security-sensitive changes), up to two scoped check and re-review rounds, then test-gate, and log the run to sdlc_runs.jsonl. Use only when the developer asks for the pipeline."
argument-hint: "[standard | high] [max fix rounds, default 2]"
disable-model-invocation: true
---
<!-- Generated from .agents/skills by maintainer/sync.py. Edit the source there, not here. -->

# SDLC pipeline

You are the orchestrator. Optional input from the developer: the lane (`standard` or `high`) and the max fix rounds (default 2).

**How to run a stage.** Each stage is one of the workflow skills (`build`, `review`, `audit`, `check`, `test-gate`).
- If your tool can start subagents, run each stage in its own subagent so it starts with a clean context. In Claude Code, use the Agent tool with the agent of the same name (`audit` runs as `security-auditor`).
- Otherwise run the stage yourself by following its skill. Between stages, work only from the plan, the diff and the findings files, not from earlier conversation.

**Tiers.** The first review, the security audit and debugging deserve your strongest model; building, fixing and gating run on the standard tier. Re-review and re-check rounds only verify earlier findings against a small diff, so run them on the standard tier (Claude Code: Agent `model: "sonnet"`).

Each stage ends with `RESULT: <TOKEN>`. If a stage gives none, treat it as `BLOCKED`. Findings live in `review_findings.md` and `security_findings.md`; do not copy them between stages.

## 0. Preconditions
1. `active_plan.md` or `roadmap_plan.md` must exist in the repo root. If not, stop and tell the developer to run the `project` skill first.
2. **Lane:** `high` if the developer said so or the plan's `Lane` is `High-Assurance`; otherwise `standard`. A `Fast` lane plan does not need this pipeline: say so and suggest editing directly plus the `verifier` skill.
3. Note the start time and `git rev-parse --short HEAD` for the run log.

## 1. Build
Run `build`: "Implement the active plan." On `BLOCKED`: report the reason, go to step 6.

## 2. Review
- **Audit needed** if the lane is `high`, or `git diff --name-only HEAD` touches auth, permissions, payments, webhooks, secrets, crypto, user data, or a dependency manifest or lockfile.
- Run `review`: "Review the current changes against the active plan." If an audit is needed, also run `audit`: "Audit the current changes against the active plan." (in parallel when your tool allows).
- `needs_fixes` is true if either returned `NEEDS_FIXES`. Remember which ones did.

## 3. Fix loop (while needs_fixes and rounds < max)
1. Run `check`: "Resolve the open findings in review_findings.md and security_findings.md." On `BLOCKED`: report, go to step 6.
2. Re-run, on the standard tier, only the stages that returned `NEEDS_FIXES`:
   - `review`: "Re-review: confirm each finding in review_findings.md is fixed and review only the hunks changed since. Overwrite review_findings.md."
   - `audit`: "Re-check: confirm each finding in security_findings.md is fixed and audit only the hunks changed since. Overwrite security_findings.md."
3. Recompute `needs_fixes`.

If findings remain after the last round, stop: "Paused: unresolved findings after N rounds. See review_findings.md and security_findings.md." Go to step 6.

## 4. Test gate
Run `test-gate`: "Run the release gate for the active plan."

## 5. Report
At most 15 lines in the `handoff` format: each stage's result, fix rounds, the gate verdict and merge risk, plan state, and the next action.

## 6. Log the run
Append one JSON line to `sdlc_runs.jsonl` in the repo root (create it if missing; it is git-ignored):

```json
{"date": "<ISO 8601>", "tool": "<claude|codex|gemini|other>", "plan": "<plan file> | <title>", "lane": "standard|high", "head": "<short sha>", "build": "<token>", "review": "<first token>", "audit": "<first token or skipped>", "fix_rounds": 0, "final_review": "<token>", "final_audit": "<token or skipped>", "gate": "<token or not run>", "critical": 0, "important": 0, "minutes": 0}
```

`critical` and `important` count the findings raised in the first review and audit.

Developer input: $ARGUMENTS
