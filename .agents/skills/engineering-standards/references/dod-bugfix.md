# Definition of Done: Bug Fix

## Scope and correctness
- The bug is reproduced, or was reproducible from logs or evidence.
- The root cause is identified, not just the symptom.
- The fix addresses the root cause, or a temporary workaround is documented as such.
- No unrelated refactors.

## Code quality
- Follows existing patterns and naming; minimal, focused, reversible.
- Edge cases around the bug are handled explicitly.
- Error handling is present and does not hide failures.

## Security
- Inputs at the affected boundary are validated.
- No sensitive data logged; no new injection, path or subprocess risk.
- Auth and permission behavior unchanged unless the bug was a security bug.

## Testing
- A test reproduces the bug path and now passes (if impossible, say why).
- Verified against the original failing scenario.
- Regression checks run on the touched flow; results reported.

## Runtime (when applicable)
- Logs stay useful and safe; new logs are minimal.
- For pipeline or runtime bugs, the artifact or output shape is still valid.

## Done only when
The bug is fixed in the intended flow, no known regressions remain in the touched area, checks ran and are reported, and remaining risks are listed.
