# Definition of Done: Refactor

## Intent
- The refactor goal is stated (readability, duplication, structure).
- No new product behavior unless approved; any behavior change is documented.
- No scope expansion beyond the approved target.

## Behavior preserved
- Inputs, outputs, contracts and side effects stay compatible.
- Error handling is equivalent or better, never silently changed.
- Auth, validation, caching and async behavior unchanged unless intended.

## Quality
- Complexity is reduced, not just moved. No new abstractions or "frameworking".
- Duplication removed only where it helps maintenance. Focused, reversible diff.

## Security and performance
- No new injection, path, subprocess or deserialization risk; no sensitive data added to logs.
- No regression on critical paths without a stated reason.

## Testing
- Existing tests pass for the affected flows; tests change only where contracts changed on purpose.
- With no tests, manual verification steps are written down.

## Handoff
- Changed files, refactor intent, and behavior-equivalence assumptions are listed. Follow-up cleanup is marked out of scope.

## Done only when
The goal is met, behavior is preserved (or changes are documented), regression checks ran and are reported, and no new security or performance issues exist.
