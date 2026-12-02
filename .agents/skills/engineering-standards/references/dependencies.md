# Dependency review

Applies whenever a dependency manifest or lockfile changes (`package.json`, `requirements*.txt`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Gemfile`, `composer.json`, `*.csproj`, and their lockfiles).

## Before adding a dependency
1. **Need it?** Prefer the standard library, then a dependency the project already has.
2. **Justify it** in the plan's `## Decisions`: what it replaces and why it is worth the supply-chain risk.
3. **Check it:** maintained (recent release, open issues answered), widely used, license compatible with the project (no GPL or AGPL in proprietary code without approval), no known vulnerabilities.
4. **Pin it** through the lockfile; commit the lockfile with the manifest. No `latest`, `*` or unbounded ranges.
5. **Name it exactly.** Check the spelling against the registry to avoid typosquats.

## Audit
Run the ecosystem's audit when the tool is installed; say plainly when it is not:

| Ecosystem | Command |
|---|---|
| npm / pnpm / yarn | `npm audit --omit=dev` / `pnpm audit --prod` / `yarn npm audit` |
| Python | `pip-audit` |
| Any (lockfile based) | `osv-scanner scan -r .` |
| Go | `govulncheck ./...` |
| Rust | `cargo audit` |
| Ruby | `bundle audit` |
| PHP | `composer audit` |
| .NET | `dotnet list package --vulnerable` |

A new Critical or High advisory introduced by the change is a 🔴 Critical finding. Pre-existing advisories are reported, not blocking.
