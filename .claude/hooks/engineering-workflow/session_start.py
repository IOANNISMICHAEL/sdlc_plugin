#!/usr/bin/env python3
"""SessionStart:
1. Record which files were already changed before Claude did anything, so the stop gate only judges Claude's work.
2. If the project has a Graphify code graph, tell Claude to query it before broad searches.
Never fails the session."""
from __future__ import annotations

import json
from pathlib import Path

from _common import dirty_digests, read_payload, repo_root, snapshot_path

GRAPH_LOCATIONS = ("GRAPH_REPORT.md", "graph.json", "graphify-out/GRAPH_REPORT.md", "graphify-out/graph.json",
                   ".graphify/graph.json")


def main() -> None:
    payload = read_payload()
    root = repo_root(payload.get("cwd"))
    if root and payload.get("source", "startup") in ("startup", "clear"):
        try:
            snapshot_path(payload.get("session_id", "")).write_text(json.dumps(dirty_digests(root)))
        except Exception:
            pass
    base = root or Path(payload.get("cwd") or ".")
    found = [rel for rel in GRAPH_LOCATIONS if (base / rel).is_file()]
    if found:
        message = (f"Codebase graph found ({', '.join(found[:2])}). Before broad Grep or Glob sweeps, use it "
                   "(GRAPH_REPORT.md or a targeted jq filter) to find target files, callers and subsystem boundaries. "
                   "Never Read graph.json in full.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": message}}))


if __name__ == "__main__":
    main()
