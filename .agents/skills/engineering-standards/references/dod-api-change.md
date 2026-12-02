# Definition of Done: API Change

Read together with `domain-api.md`.

## Contract
- Affected endpoints, methods and payloads are named explicitly.
- Request and response contracts are defined or updated.
- Any breaking change is documented and was approved in the plan.

## Boundary safety
- Params, query, body and relevant headers are validated; invalid input gets a safe, predictable error.
- Error responses leak no internals; auth and authz enforced on changed routes.
- Rate limiting or abuse handling considered where the endpoint needs it.

## Compatibility and reliability
- Existing clients keep working unless a break was approved.
- Defaults and fallbacks are explicit and safe.
- Empty, missing, invalid, timeout and downstream-failure cases handled.
- Dependencies have timeouts; async behavior preserved; failures observable.

## Testing
- Tests for the success path, a validation failure, and at least one error or edge case.
- Existing endpoint tests still pass; manual examples documented where automation is impossible.

## Operations and handoff
- API docs or spec (OpenAPI, schema, examples) updated when the contract changed.
- Metrics and traces intact; logs safe.
- Endpoints, contract changes, client impact and migration notes listed.

## Done only when
Behavior is correct for intended paths, validation and errors are safe, compatibility is confirmed (or the break is approved and documented), checks ran and are reported, and client impact is listed.
