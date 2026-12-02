# Review Standards

## Order (always this order)
1. **Requirements and Done:** plan scope, acceptance criteria, unmet Definition of Done items.
2. **Security and input validation:** authz boundaries, injection, secrets, unsafe defaults.
3. **Correctness:** logic bugs, error handling, silent failures, edge cases, races.
4. **Performance and reliability:** N+1, missing timeouts, unsafe retries, blocking I/O.
5. **Architecture and maintainability:** layering, overengineering, duplication, test gaps.

Also apply the reviewer checks in each matching `domain-*.md` file.

## Quality bar
- Direct and concise. No praise, no vague findings.
- Every finding has an exact `file:line`, why it matters, and a concrete fix.
- Every unmet Definition of Done item is a finding.
- Verify a claim by running or reading the code before reporting it. Drop findings you could not confirm.

## Severity
- 🔴 Critical: breaks correctness or security, or blocks merge.
- 🟠 Important: real defect or risk that should be fixed before merge.
- 🟢 Minor: low-risk improvement.

Verdict: `SAFE` when there are no Critical or Important items, otherwise `NEEDS FIXES`.
