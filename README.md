# Engineering Workflow

A plan-driven SDLC for AI coding tools: scope the work, build it, review it, fix the findings, and gate it before merge. Ready to use in **Claude Code, Codex and Gemini CLI**, with nothing to install.

> Most of this repo lives in hidden folders (`.agents`, `.claude`, `.gemini`). On a Mac, press `Cmd+Shift+.` in Finder to see them.

## Use it

Pick one:

- **New project:** start from this repo (on GitHub: *Use this template*), then open Claude Code, Codex or Gemini CLI in it.
- **Existing project:** copy these into the project root and commit them:
  `.agents/  .claude/  .gemini/  .githooks/  .github/workflows/engineering-workflow.yml  AGENTS.md  CLAUDE.md`
  If the project already has an `AGENTS.md`, `CLAUDE.md` or `.claude/settings.json`, merge the contents instead of overwriting.

Everyone who pulls the project gets the workflow on their next pull, in whichever tool they use. Requires `python3` 3.9+ and `git`.

Optional, once per clone: `git config core.hooksPath .githooks` blocks commits that contain secrets.

## Commands

| Command | Claude Code | Codex | Gemini CLI | What it does |
|---|---|---|---|---|
| project | `/project <request>` | `$project <request>` | `/project <request>` | Scopes the work, asks only decision-changing questions, picks a risk lane, writes the plan file |
| sdlc | `/sdlc` | `$sdlc` | `/sdlc` | The normal process: build, review (plus audit when needed), up to 2 fix rounds, test-gate; logs the run |
| build | `/build` | `$build` | `/build` | Implements the active plan |
| review | `/review` | `$review` | `/review` | Read-only review; writes `review_findings.md` |
| audit | `/audit` | `$audit` | `/audit` | Read-only security audit; writes `security_findings.md` |
| check | `/check` | `$check` | `/check` | Fixes open review and security findings |
| test-gate | `/test-gate` | `$test-gate` | `/test-gate` | Targeted lint, typecheck and tests, secret scan, dependency audit, E2E for touched UI; closes the plan on PASS |
| test-arch | `/test-arch` | `$test-arch` | `/test-arch` | Designs and writes a test suite, unit first |
| debug | `/debug <error>` | `$debug <error>` | `/debug <error>` | Root-cause analysis, no code changes |
| read | `/read <log>` | `$read <log>` | `/read <log>` | Turns a run's logs into a fix plan |

The agent also uses `test-runner`, `verifier` and `handoff` on its own when a task calls for them, and every stage first loads the shared rules (`project-planning`, `engineering-standards`).

## Typical flow

1. `/project add rate limiting to the public API`
2. Answer its questions; it writes `active_plan.md`.
3. `/sdlc`.

For a quick daily task, `/build` then `/test-gate` is fine. On a High-Assurance plan, run `/audit` before `/test-gate`.

**Risk lanes:** Fast (2 files or fewer, low risk) skips the plan and just verifies. Standard runs the pipeline. High-Assurance (auth, payments, PII, migrations, breaking APIs) always adds the security audit and E2E; Standard adds the audit when the diff touches auth, payments, secrets, user data or dependencies.

**Plan and findings files** live in the project root (`active_plan.md`, `roadmap_plan.md`, `phase<N>_plan.md`, `diagnostics_plan.md`, `review_findings.md`, `security_findings.md`, `sdlc_runs.jsonl`) and are git-ignored. All tools share them, so a plan started in Codex can be reviewed in Claude. Findings carry the plan's name, so old findings never apply to a new plan, and test-gate fails while any finding is open.

**Tests.** Stages run only the tests related to the changed files. CI runs the full suite and stays the source of truth.

**Dependencies.** Adding or upgrading one must be justified in the plan, pinned, and audited (`npm audit`, `pip-audit`, `osv-scanner`, `govulncheck`, ...).

**Run log.** Every `sdlc` run appends a line to `sdlc_runs.jsonl` (tool, lane, verdicts, fix rounds, finding counts, duration).

## What each tool gets

| | Claude Code | Codex | Gemini CLI |
|---|---|---|---|
| Rules | `CLAUDE.md` imports `AGENTS.md` | `AGENTS.md` | `AGENTS.md` (via `.gemini/settings.json`) |
| Skills | `.claude/skills/` | `.agents/skills/` | `.agents/skills/` |
| Each stage in a clean context | yes, one subagent per stage | in your session | in your session |
| Per-stage model tier | strong for review, audit, debug, test design; standard for the rest | your session model | your session model |
| Read-only stages enforced | by hook | by instruction | by instruction |
| Secret scan before the agent stops | by hook | by instruction | by instruction |
| Secret scan on commit and in CI | yes | yes | yes |

Claude Code gets the most enforcement because it has the richest hook and subagent support. The commit hook and the included CI workflow catch secrets whichever tool, or person, wrote the code.

## Secret scanning

One scanner for every language and file type: ~35 known key formats, credentials in URLs and connection strings, secret-looking assignments, high-entropy tokens, and sensitive files (`.env`, private keys, cloud credentials, tfstate). Values are always masked. It runs when Claude stops, on commit (`.githooks`), in CI (`.github/workflows/engineering-workflow.yml`), and in test-gate.

False positives: add `pragma: allowlist secret` on the line, or a path glob in `.secretscanignore`.

## Optional MCP servers (each developer connects their own)

Nothing here ships with a key. Skills use these when connected and fall back to official docs or the project's own runner when not.

**Context7** gives current, version-specific library docs (key optional; free at context7.com). In Claude Code use exactly the name `context7`:

```
claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp --header "CONTEXT7_API_KEY: <your-key>"
```

In Codex and Gemini CLI, add the same URL and header in each tool's MCP settings.

**Playwright** is for browser E2E in test-gate and test-arch (Claude Code name: `playwright`):

```
claude mcp add --scope user playwright -- npx -y @playwright/mcp@latest
```

## Adjusting it for your company

`.agents/skills/` is the one source of truth. Edit a skill there, then run:

```
python3 maintainer/sync.py
```

That regenerates the Claude Code copies (`.claude/skills`, `.claude/agents`) and the Gemini slash commands (`.gemini/commands`). Claude-only settings (model tier, tool list and preloaded rules per stage) are in `maintainer/claude-agents.json`; slash-command options are in `maintainer/claude-skills.json`. Commit the result. `python3 maintainer/sync.py --check` fails if someone edited a generated copy by hand.

Tests: `python3 -m unittest discover -s maintainer/tests`. Live Claude check (a few real model calls): `bash maintainer/tests/smoke_test.sh`.

The `maintainer/` folder is not needed in your projects.
