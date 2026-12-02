#!/usr/bin/env bash
# Live smoke test: runs real Claude sessions against a throwaway repo. Costs a few model calls.
# Usage: bash maintainer/tests/smoke_test.sh
set -euo pipefail

SRC="$(cd "$(dirname "$0")/../.." && pwd)"
REPO="$(mktemp -d)"
pass=0; fail=0
ok()  { echo "PASS  $1"; pass=$((pass + 1)); }
bad() { echo "FAIL  $1"; fail=$((fail + 1)); }

cd "$REPO"
git init -q && git config user.email smoke@example.com && git config user.name smoke
printf 'def add(a, b):\n    return a + b\n' > calc.py
git add . && git commit -qm init
for f in .agents .claude .gemini .githooks AGENTS.md CLAUDE.md; do cp -R "$SRC/$f" "$REPO/"; done  # copy, no install
echo "Throwaway repo: $REPO"

# 1. Claude Code loads the copied agents and commands.
init="$(claude -p "Reply with OK only." --model haiku --max-turns 1 \
  --output-format stream-json --verbose < /dev/null | grep '"subtype":"init"' || true)"
found=0
for name in build check review security-auditor debug read test-arch test-gate test-runner verifier sdlc project audit; do
  grep -q "\"$name\"" <<<"$init" && found=$((found + 1))
done
[ "$found" -eq 13 ] && ok "agents and commands loaded" || bad "only $found of 13 agent and command names loaded"

# 2. Agents receive the shared project-planning skill: with no plan file, review must
#    stop with the BLOCKED line that exists only in that skill.
out="$(claude -p "/review" \
  --allowedTools "Read,Grep,Glob,Bash(git status*),Bash(git diff*),Bash(ls*)" < /dev/null 2>&1 || true)"
grep -q "Run the project skill first" <<<"$out" \
  && ok "review agent preloaded project-planning (blocked with no plan)" \
  || { bad "review agent did not use project-planning"; echo "$out" | tail -8; }

# 3. Full pipeline on a tiny plan: build, review, (check), test-gate must close the plan.
cat > active_plan.md <<'EOF'
# Active Plan: Add subtract

## Status
In progress

## Task type
- Lane: Standard
- Primary: feature
- Domains: None

## Objective
Add subtract(a, b) to calc.py with tests.

## Decisions
- Tests use the standard library unittest module in test_calc.py.

## Approach & Steps
1. Add subtract(a, b) to calc.py.
2. Add test_calc.py covering add and subtract, including negative numbers.
3. Stop Point: run python3 -m unittest.

## Acceptance criteria
- [ ] subtract exists and is tested
- [ ] python3 -m unittest passes
- [ ] Matching Definition of Done checklists satisfied (Primary + Domains)

## Open questions
- None

## Out of scope
- Any other operations

## Notes for next session
- None
EOF
git add active_plan.md && git commit -qm plan

claude -p "/sdlc standard" --permission-mode acceptEdits \
  --allowedTools "Read,Grep,Glob,Write,Edit,Agent,Skill,Bash(git *),Bash(python3 *),Bash(ls*)" \
  < /dev/null > sdlc_output.txt 2>&1 || true

grep -q "def subtract" calc.py && ok "build implemented subtract" || bad "subtract not implemented"
[ -f test_calc.py ] && python3 -m unittest -q 2>/dev/null && ok "tests exist and pass" || bad "tests missing or failing"
[ -f review_findings.md ] && ok "review wrote review_findings.md" || bad "no review_findings.md"
grep -A1 '^## Status' active_plan.md | grep -q Done && ok "test-gate closed the plan (Status: Done)" || bad "plan not closed out"
head -1 review_findings.md 2>/dev/null | grep -q "active_plan.md | Add subtract" && ok "findings carry the plan identity" || bad "review_findings.md header lacks plan identity"
grep -qx "review_findings.md" .gitignore 2>/dev/null && ok "plan files git-ignored" || bad ".gitignore block missing"
[ -s sdlc_runs.jsonl ] && python3 -c "import json,sys; [json.loads(l) for l in open('sdlc_runs.jsonl')]" && ok "run logged to sdlc_runs.jsonl" || bad "no valid sdlc_runs.jsonl"
git ls-files --error-unmatch review_findings.md >/dev/null 2>&1 && bad "findings were committed" || ok "findings not committed"

echo
echo "$pass passed, $fail failed. Pipeline transcript: $REPO/sdlc_output.txt"
[ "$fail" -eq 0 ]
