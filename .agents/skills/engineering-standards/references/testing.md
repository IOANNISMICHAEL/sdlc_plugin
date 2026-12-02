# Testing policy: run what the change touches, not everything

CI runs the full suite and is the source of truth. Locally, agents run the smallest set of checks that proves the change.

## Pick the tests
1. List the changed files: `git diff --name-only HEAD` plus untracked files (`git ls-files --others --exclude-standard`).
2. Run the tests for those files only, using the project's runner:

| Runner | Targeted command |
|---|---|
| Jest | `npx jest --findRelatedTests <changed files>` |
| Vitest | `npx vitest related <changed files> --run` |
| pytest | `pytest <test files for the changed modules> -q` (or `-k <name>`) |
| Go | `go test ./<changed package dirs>/...` |
| Cargo | `cargo test -p <changed crate>` |
| Nx / Turborepo | `nx affected -t test` / `turbo run test --filter=...[HEAD]` |
| Other | the project's own way to run one file or one package |

   Prefer the project's scripts (`package.json`, `Makefile`, `justfile`) when they accept a file or package filter.
3. Lint and typecheck only the changed files when the tool allows it (`eslint <files>`, `ruff check <files>`, `mypy <files>`). A project-wide typecheck is fine when the tool has no per-file mode (`tsc --noEmit` with incremental builds).

## Widen only when
- The developer or the plan asks for the full suite.
- Shared test infrastructure changed (fixtures, test config, global setup) or a dependency manifest or lockfile changed: run the affected package, not the whole repo.
- A targeted run cannot be determined: say so and run the smallest enclosing package.

## E2E
Only the journeys the change touches. Never the whole browser suite locally.

## Output
Quiet mode, failures only (`-q`, `--silent`, `--reporter=dot`). Report the command and pass/fail counts, not the log.

## New tests
Unit first: test the changed behavior directly, including the failure and edge cases. Add integration or E2E only where a unit test cannot prove it.
