---
name: engineering-standards
description: Team engineering standards. Development discipline, security baseline, output formats, Context7 usage, and the Definition of Done, guardrail and review checklists per task type and domain (UI, Backend, API, Architecture). Use before implementing, reviewing or declaring any change complete.
---

# Engineering Standards

These apply to every task unless the user explicitly overrides them.

## Context discipline (keeps token use low)

1. **Graph first.** If the project has a code graph (`GRAPH_REPORT.md`, or `graph.json` queried with `jq`), use it for symbols, callers and boundaries before broad repo-wide searches. Otherwise use targeted searches.
2. **Diff first.** For reviews, fixes and verification, run `git status` and `git diff --unified=5` before opening files.
3. **Slice large files.** On files over about 250 lines, read only the range around the symbol or hunk. Never read lockfiles, minified bundles or raw `graph.json` in full.
4. **Persist, don't repeat.** Detailed plans and findings go in the plan files, `review_findings.md` and `security_findings.md`. Chat output stays short.
5. **Targeted tests.** Run only the tests the change touches (see `testing.md` below). CI runs the full suite.

## Before changing code

- Read the function or section you will edit, and direct callers only if behavior changes.
- Follow the project's existing patterns, layering and naming. No new architecture unless the plan approves it.
- Stay inside the request or approved plan. No unrelated refactors.
- Keep diffs minimal, focused and reversible. Reuse existing utilities before adding new ones.

## Security baseline (always on)

- Validate every external input at the boundary.
- No injection paths: SQL, shell, path, template, command, deserialization, SSRF.
- Enforce auth and permission boundaries; least privilege; safe defaults; explicit failure behavior.
- Never hardcode secrets. Never log or return tokens, credentials or PII.
- External calls have timeouts; retries only when the operation is idempotent.
- Reference frameworks (guidance, not ceremony): OWASP ASVS, CIS secure configuration, ISO/IEC 27001 and 27034, IEC 62443 where control systems apply.

## Context7 (optional, each developer connects their own)

Context7 is an MCP server that serves current, version-specific library documentation. It is not bundled with this plugin; each developer connects it with their own key (see the README).

- Use it only on plan steps tagged `[Use Context7]`, or when a version-specific external API behavior decides correctness.
- If Context7 is not connected, use the library's official documentation instead, and say plainly when an API detail is unverified.
- Context7 is documentation support only. It is never evidence of security or compliance.

## Definition of Done and checklists

Before declaring work complete, read the checklists that match the plan's `## Task type`:

| When | Read |
|---|---|
| Primary: bug fix | `.agents/skills/engineering-standards/references/dod-bugfix.md` |
| Primary: feature | `.agents/skills/engineering-standards/references/dod-feature.md` |
| Primary: refactor | `.agents/skills/engineering-standards/references/dod-refactor.md` |
| Primary: API change | `.agents/skills/engineering-standards/references/dod-api-change.md` |
| Domains include UI | `.agents/skills/engineering-standards/references/domain-ui.md` |
| Domains include Backend | `.agents/skills/engineering-standards/references/domain-backend.md` |
| Domains include API | `.agents/skills/engineering-standards/references/domain-api.md` |
| Domains include Architecture | `.agents/skills/engineering-standards/references/domain-architecture.md` |
| Doing a review | `.agents/skills/engineering-standards/references/review-standards.md` |
| Running or writing tests | `.agents/skills/engineering-standards/references/testing.md` |
| A dependency manifest or lockfile changed | `.agents/skills/engineering-standards/references/dependencies.md` |

With no plan file, infer the task type from the request and the touched files (for example `.tsx` means UI). Each domain file holds the guardrails, the Done items and the reviewer checks for that domain.

Do not declare completion while any applicable item is unmet. Output `BLOCKED: <unmet item>` instead.

## Secret scan

A language-agnostic scanner ships with these rules. It checks known key formats, credentials in URLs, secret-looking assignments in any language or config format, high-entropy tokens and sensitive files (`.env`, private keys, cloud credentials):

```
python3 ".agents/skills/engineering-standards/scripts/secret_scan.py" --mode branch
```

`--mode changed` checks uncommitted work only; `--mode branch` checks everything since the default branch. Exit code 1 means findings (values are masked). If `gitleaks` is installed, also run `gitleaks git --no-banner --log-opts="<default branch>..HEAD"` and `gitleaks dir --no-banner .` on uncommitted changes. A reviewed false positive is silenced with `pragma: allowlist secret` on the line, or a path glob in `.secretscanignore`; say when you add one.

## Output formats

- **Blocked:** `BLOCKED: <reason>`, then exactly what is missing (file, log, env var, endpoint or decision).
- **File change summary:** changed files; tests added or updated, with command and pass/fail counts; assumptions made.
- **Finding:** severity, `file:line`, issue, why it matters, fix suggestion.
- **Result line:** pipeline agents end with one line `RESULT: <TOKEN>` (for example `RESULT: COMPLETE`) so the sdlc orchestrator can read the outcome.
