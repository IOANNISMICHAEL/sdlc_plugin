# Domain: Architecture

Applies to changes in module boundaries, layering, shared utilities, routing, orchestration, domain logic placement or cross-cutting concerns.

## Guardrails
- Follow the existing structure. Default dependency direction, unless the repo already uses another:
  UI/Views -> API/Controllers -> Services/Domain -> Data/Repos -> DB/External systems.
  Higher layers depend on lower ones, never the reverse.
- Controllers: validation, auth checks, request and response shaping. Services: business rules and orchestration. Repos: persistence and queries only. Utils: truly generic helpers, never domain logic.
- No new coupling between unrelated modules; no duplicate patterns for a solved problem; no global mutable state across concurrency boundaries.

## Major changes need plan approval
New module boundaries, a new service or repo abstraction, a new cross-cutting framework, replacing routing, state or DI patterns, or moving a large subsystem.
If one becomes necessary mid-task, stop: `BLOCKED: major architecture change required`.

## Done when
- Boundaries and dependency direction are preserved, and patterns and naming match the repo.
- A substantial change has a short decision note (ADR-lite) if the repo keeps them.
- Regression risk on core flows was assessed and tested.

## Reviewer checks
- Layering violations or reversed dependencies; business logic in the wrong layer.
- New coupling, duplicate patterns, overengineering.
- Scope creep presented as a refactor.

## Report
Which boundary was touched and why, how dependency direction was kept, and what was deliberately not changed.
