#!/usr/bin/env python3
"""Stop: before Claude finishes, scan what changed in this session for secrets (any language, any file type).
Files already dirty when the session started are skipped unless Claude changed them since.
Blocks at most once per turn. Silent outside Git, when clean, or on any internal error."""
from __future__ import annotations

import json

from _common import read_payload, repo_root, secret_scan, snapshot_path


def main() -> None:
    payload = read_payload()
    if payload.get("stop_hook_active"):
        return
    root = repo_root(payload.get("cwd"))
    if not root:
        return
    try:
        snap_file = snapshot_path(payload.get("session_id", ""))
        before = json.loads(snap_file.read_text()) if snap_file.is_file() else None
        findings, _ = secret_scan.scan_repo(root, "changed", skip_unchanged=before)
    except Exception:
        return
    if not findings:
        return
    shown = "; ".join(f.text() for f in findings[:5])
    more = f" (+{len(findings) - 5} more)" if len(findings) > 5 else ""
    print(json.dumps({
        "decision": "block",
        "reason": (
            f"Secret scan found possible credentials in files changed this session: {shown}{more}. "
            "Move real secrets to environment variables or a secrets manager and reference them instead. "
            "If a finding is a reviewed false positive, add `pragma: allowlist secret` on that line or list the path in "
            ".secretscanignore, and tell the developer you did."
        ),
    }))


if __name__ == "__main__":
    main()
