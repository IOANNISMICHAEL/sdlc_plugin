#!/usr/bin/env python3
"""PreToolUse(Read): block full reads of graph.json, large lockfiles and minified bundles or source maps.
A read with limit <= 120 lines is always allowed. Fails open: any error allows the read."""
import json
import sys
from pathlib import Path

MAX_SLICE_LINES = 120
SMALL_LOCKFILE_BYTES = 32_768  # tiny fixture lockfiles in tests are fine

LOCKFILE_HINTS = {
    "package-lock.json": "Read package.json, or query versions with jq or npm ls.",
    "pnpm-lock.yaml": "Read package.json, or use pnpm why.",
    "yarn.lock": "Read package.json, or use yarn why.",
    "bun.lock": "Read package.json, or use bun pm ls.",
    "poetry.lock": "Read pyproject.toml instead.",
    "uv.lock": "Read pyproject.toml instead.",
    "cargo.lock": "Read Cargo.toml instead.",
    "go.sum": "Read go.mod, or use go list -m.",
    "gemfile.lock": "Read Gemfile instead.",
    "composer.lock": "Read composer.json instead.",
}
BUNDLE_SUFFIXES = (".min.js", ".min.css", ".bundle.js", ".js.map", ".css.map")


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))


def main() -> None:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        tool_input = payload.get("tool_input") or {}
        file_path = tool_input.get("file_path")
        if not isinstance(file_path, str) or not file_path:
            return

        limit = tool_input.get("limit")
        if isinstance(limit, int) and 0 < limit <= MAX_SLICE_LINES:
            return

        path = Path(file_path)
        if not path.is_absolute():
            path = Path(payload.get("cwd") or ".") / path
        if not path.is_file():
            return  # let Read report the missing file itself

        name = path.name.lower()
        slice_hint = f"or pass offset and limit (<= {MAX_SLICE_LINES} lines)."

        if name == "graph.json":
            deny("Do not read graph.json in full. Use the Graphify tools, GRAPH_REPORT.md or a targeted jq filter, " + slice_hint)
        elif name in LOCKFILE_HINTS and path.stat().st_size > SMALL_LOCKFILE_BYTES:
            deny(f"Do not read {path.name} in full. {LOCKFILE_HINTS[name]} Or pass offset and limit (<= {MAX_SLICE_LINES} lines).")
        elif name.endswith(BUNDLE_SUFFIXES):
            deny(f"{path.name} is a minified bundle or source map. Read the source files instead, " + slice_hint)
    except Exception:
        return


if __name__ == "__main__":
    main()
