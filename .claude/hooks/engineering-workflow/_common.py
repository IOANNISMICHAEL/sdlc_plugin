"""Shared helpers for the plugin hooks."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

# The scanner ships with the engineering-standards skill: .claude/skills/... (Claude copy) or .agents/skills/... (source).
_HERE = Path(__file__).resolve()
for _scripts in (_HERE.parents[2] / "skills" / "engineering-standards" / "scripts",
                 _HERE.parents[3] / ".agents" / "skills" / "engineering-standards" / "scripts"):
    if (_scripts / "secret_scan.py").is_file():
        sys.path.insert(0, str(_scripts))
        break

import secret_scan  # noqa: E402  (shared scanner, also run by the test-gate agent)

PLAN_FILES = ("active_plan.md", "roadmap_plan.md", "diagnostics_plan.md")


def read_payload() -> dict:
    try:
        return json.loads(sys.stdin.read() or "{}")
    except Exception:
        return {}


def repo_root(cwd: str | None) -> Path | None:
    if not cwd or not Path(cwd).is_dir():
        return None
    res = secret_scan.git(Path(cwd), "rev-parse", "--show-toplevel")
    return Path(res.stdout.strip()) if res.returncode == 0 and res.stdout.strip() else None


def snapshot_path(session_id: str) -> Path:
    safe = "".join(c for c in session_id if c.isalnum() or c in "-_") or "default"
    folder = Path(tempfile.gettempdir()) / "engineering-workflow"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{safe}.json"


def dirty_digests(root: Path) -> dict[str, str]:
    """Digest of every file that differs from HEAD (or is untracked) right now."""
    digests = {}
    for rel in secret_scan.collect_targets(root, "changed"):
        d = secret_scan.file_digest(root / rel)
        if d:
            digests[rel] = d
    return digests
