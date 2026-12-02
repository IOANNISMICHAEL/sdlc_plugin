#!/usr/bin/env python3
"""PreToolUse(Write|Edit|NotebookEdit|Bash): enforce what each engineering-workflow agent may change.

Prompts say "read-only"; this hook makes it true. Only the engineering-workflow agents (matched by name) are affected;
the main session, other agents and plugin agents (`plugin:name`) are never touched.
- File writes are limited to the agent's own output files in the repo root.
- Read-only agents get a Bash denylist for commands that change files, git state, packages or remote systems.
  The denylist is a best-effort guard for mistakes and injected instructions; it is not a sandbox.
Fails open (allows) on malformed input."""
from __future__ import annotations

import json
import re
from pathlib import Path

from _common import read_payload, repo_root

PHASE_RE = re.compile(r"^phase\d+_plan\.md$")

# Files each agent may write, relative to the repo root. Agents not listed here are not restricted.
WRITE_SCOPE = {
    "review": {"review_findings.md"},
    "security-auditor": {"security_findings.md"},
    "read": {"active_plan.md", "diagnostics_plan.md", ".gitignore"},
    "test-gate": {"active_plan.md", "roadmap_plan.md", "phase*"},
    "debug": set(),
    "verifier": set(),
}
READ_ONLY_BASH = {"review", "security-auditor", "debug", "verifier", "read"}

MUTATING_BASH = [
    (r"(?<![<>&2-9])>{1,2}\s*(?!&|/dev/null|/dev/stderr|/dev/stdout)\S", "output redirection to a file"),
    (r"\btee\b", "tee"),
    (r"(?:^|[;&|(`]\s*|\b(?:sudo|xargs|exec|env|nohup|time|command)\s+)(?:rm|rmdir|mv|cp|mkdir|touch|chmod|chown|ln|truncate|dd|shred|install|rsync|unlink|patch)\b",
     "file-changing command"),
    (r"\bfind\b[^|;&]*\s-(?:delete|fprint|fprintf|fls)\b", "find that deletes or writes files"),
    (r"\bsed\b[^|;&]*\s-[a-zA-Z]*i|\bperl\b[^|;&]*\s-[a-zA-Z]*i", "in-place edit"),
    (r"\bgit\s+(?:-c\s+\S+\s+)*(?:commit|push|pull|fetch|checkout|switch|reset|restore|rebase|merge|stash|clean|apply|am"
     r"|cherry-pick|revert|tag|branch\s+-[dDmM]|add|rm|mv|init|clone|submodule|worktree|config|update-ref|gc|prune)\b",
     "git command that changes state"),
    (r"\b(?:npm|pnpm|yarn|bun)\s+(?:i|install|add|remove|rm|uninstall|update|upgrade|link|publish|ci|dlx|exec|create)\b"
     r"|\bnpx\b|\bpip3?\s+(?:install|uninstall|download)\b|\buv\s+(?:add|remove|sync|pip\s+install|tool\s+install)\b"
     r"|\bpoetry\s+(?:add|remove|install|update)\b|\bcargo\s+(?:install|add|remove|update|publish)\b"
     r"|\bgo\s+(?:get|install|mod\s+(?:tidy|download))\b|\bbrew\s+(?:install|uninstall|upgrade)\b"
     r"|\bgem\s+install\b|\bbundle\s+(?:install|update)\b|\bcomposer\s+(?:require|install|update)\b",
     "package install or change"),
    (r"\bcurl\b[^|;&]*(?:\s-X\s*(?:POST|PUT|PATCH|DELETE)|\s--request\s+(?:POST|PUT|PATCH|DELETE)|\s-d\b|\s--data"
     r"|\s-F\b|\s--form|\s-T\b|\s--upload-file|\s-o\b|\s-O\b|\s--output)|\bwget\b",
     "network call that sends data or downloads files"),
    (r"\b(?:kubectl|helm)\s+(?:apply|create|delete|edit|patch|replace|scale|rollout|install|upgrade|uninstall)\b"
     r"|\bdocker\s+(?:run|rm|rmi|stop|kill|push|exec|compose\s+(?:up|down|rm))\b|\bterraform\s+(?:apply|destroy|import)\b"
     r"|\b(?:aws|gcloud|az)\s+\S+\s+(?:create|delete|put|update|deploy|remove|set)\S*",
     "infrastructure change"),
    (r"\b(?:python3?|node|deno|ruby|perl|php|bash|sh|zsh)\s+-[a-zA-Z]*[ceE]\b|\beval\b|(?:^|[;&|(]\s*)(?:source|\.)\s",
     "inline or sourced script (can write files)"),
]
MUTATING_BASH_RE = [(re.compile(rx, re.M), why) for rx, why in MUTATING_BASH]
QUOTED_RE = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")


def unquoted(command: str) -> str:
    """Blank out quoted strings so `grep '>' file` or `awk '$3 > 1'` are not read as redirection."""
    return QUOTED_RE.sub("''", command)


def deny(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


def allowed_write(agent: str, target: str, cwd: str | None) -> bool:
    scope = WRITE_SCOPE[agent]
    path = Path(target)
    root = repo_root(cwd) or Path(cwd or ".")
    if not path.is_absolute():
        path = Path(cwd or ".") / path
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return False  # outside the repository
    if len(rel.parts) != 1:
        return False  # only files in the repo root
    name = rel.parts[0]
    return name in scope or ("phase*" in scope and PHASE_RE.match(name) is not None)


def main() -> None:
    payload = read_payload()
    agent = payload.get("agent_type") or ""
    if agent not in WRITE_SCOPE and agent not in READ_ONLY_BASH and agent not in ("build", "check", "test-arch",
                                                                                 "test-runner"):
        return
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input") or {}
    if tool in ("Write", "Edit", "NotebookEdit") and agent in WRITE_SCOPE:
        target = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if not allowed_write(agent, target, payload.get("cwd")):
            scope = ", ".join(sorted(WRITE_SCOPE[agent])) or "nothing"
            deny(f"The {agent} agent may only write: {scope} (repo root). Report the change you wanted instead.")
    elif tool == "Bash" and agent in READ_ONLY_BASH:
        command = unquoted(tool_input.get("command") or "")
        for rx, why in MUTATING_BASH_RE:
            if rx.search(command):
                deny(f"The {agent} agent is read-only; blocked {why}. Use read-only inspection commands, "
                     "and use the Write tool only for your own output file.")
                return


if __name__ == "__main__":
    main()
