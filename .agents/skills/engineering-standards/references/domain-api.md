# Domain: API

Applies to endpoints, route handlers, controllers, request and response schemas, serializers and DTOs.

## Guardrails
- Validate params, query, body and headers at the boundary using the project's existing validation library.
- One consistent error shape across endpoints; correct status codes (400, 401, 403, 404, 422, 500); no stack traces, internal paths or secrets in payloads.
- Every non-public route checks auth; permission boundaries are explicit, never implied by omission; token and session handling follows existing patterns.
- Response shapes don't change without versioning or approval. New optional fields are safe; removing or renaming a field is breaking.
- Pagination, filtering and sorting follow existing conventions.
- External calls in the request path have timeouts, don't block async contexts, and retry only when idempotent.
- The API layer validates and shapes; business logic lives in the service layer.

## Done when
- The contract change is documented, and any break was approved.
- Validation, auth and error paths are tested.

## Reviewer checks
- Missing boundary validation; inconsistent auth checks.
- Inconsistent error shape or wrong status codes.
- Pagination or filtering conventions broken.
- Backward-compatibility impact not stated.
- Missing timeouts or blocking calls in the request path.

## Report
Endpoints affected, request and response contract changes, backward-compatibility impact, auth and validation coverage.
