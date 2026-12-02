# Definition of Done: Feature

## Scope
- Matches the approved plan and acceptance criteria; only in-scope functionality added.
- Assumptions documented; failure behavior considered, not just the happy path.

## Implementation
- Follows existing patterns and naming; focused diff; existing utilities reused.
- Edge cases and failure paths handled explicitly; error messages clear and safe.

## Security
- Every new or changed boundary validates input; auth and permission checks enforced.
- No sensitive data in logs or errors; external calls have timeouts.
- No new injection, path or subprocess risk.

## Performance and reliability
- No N+1 queries, repeated heavy calls or blocking calls in async paths.
- Caching behavior respected; no critical-path slowdown without a stated tradeoff.

## Testing
- Tests cover the main path and at least one failure or edge case (or say why not).
- Regression checks run on neighboring flows; results reported.

## Operations and handoff
- Logging is enough to troubleshoot without leaking secrets.
- Output, artifact or response schemas stay compatible for downstream consumers.
- Changed files, assumptions, limitations and any rollout or migration notes are listed.

## Done only when
The feature works for the intended flows, failure behavior is acceptable, checks ran and are reported, security and performance basics were checked, and remaining risks are listed.
