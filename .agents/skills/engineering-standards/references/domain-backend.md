# Domain: Backend

Applies to backend logic, DB access, async and concurrency, jobs, queues, pipelines, integrations, retries, logging and error handling (`.py`, `.go`, `.java`, `.kt`, `.cs`, `.rb`, `.php`, `.rs`, and server, service, repo, worker, job, queue and db TypeScript files).

## Guardrails
- **Errors:** no silent failures. Catch only where you add context or convert to a safe domain or API error. Messages carry no secrets, tokens or internal paths.
- **Logging:** stable markers at key operations and failure points; nothing noisy in hot paths; never credentials, tokens or full sensitive payloads.
- **Data:** no N+1 or unbounded reads; transactions where consistency matters; query logic stays in the project's repo or service layer.
- **Integrations:** every external call has a timeout; retries only for idempotent or protected operations; transient and permanent errors are distinguished.
- **Concurrency:** no shared mutable state across workers; deterministic ordering where required; no blocking calls in async code.
- **Edge cases:** nulls, empty sets, missing keys and partial failures handled explicitly.

## Done when
- Inputs validated at every entry point (request, job, message).
- Tests cover the success path and at least one failure or edge case.
- A regression check was run on the touched flows.

## Reviewer checks
- Error handling leaks or swallows failures.
- Missing timeouts, or retries on non-idempotent work.
- N+1 queries, integrity or transaction mistakes.
- Concurrency or shared-state races; unsafe logging.

## Report
Timeouts and retries added or confirmed, concurrency risks considered, data integrity or transaction behavior touched, failure-case tests added.
