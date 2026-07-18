#!/usr/bin/env python3
"""Validate every workflows/*/workflow.json before importing.

Checks that each file:
- parses as JSON
- has the n8n export shape (name, nodes, connections, settings)
- gives every node the required fields (id, name, type, typeVersion, position)
- has unique node names (connections are keyed by name, duplicates break routing)
- only references existing node names in its connections
- contains at least one trigger node

Usage:
    python scripts/validate_workflows.py
Exit code 0 when everything passes, 1 otherwise.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / "workflows"

NODE_REQUIRED_FIELDS = ("id", "name", "type", "typeVersion", "position", "parameters")

TRIGGER_MARKERS = ("trigger", ".webhook")


def is_trigger(node_type: str) -> bool:
    node_type = node_type.lower()
    return any(marker in node_type for marker in TRIGGER_MARKERS)


def validate_workflow(path: Path) -> list[str]:
    """Return a list of problems (empty means the workflow is valid)."""
    problems: list[str] = []

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [f"cannot parse: {exc}"]

    for key in ("name", "nodes", "connections", "settings"):
        if key not in data:
            problems.append(f"missing top-level key '{key}'")
    if problems:
        return problems

    nodes = data["nodes"]
    if not isinstance(nodes, list) or not nodes:
        return ["'nodes' must be a non-empty list"]

    names: list[str] = []
    for i, node in enumerate(nodes):
        for field in NODE_REQUIRED_FIELDS:
            if field not in node:
                problems.append(f"node #{i} ({node.get('name', '?')}) missing '{field}'")
        name = node.get("name")
        if name:
            names.append(name)
        position = node.get("position")
        if not (isinstance(position, list) and len(position) == 2):
            problems.append(f"node '{node.get('name', '?')}' has invalid position {position!r}")

    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        problems.append(f"duplicate node names: {sorted(duplicates)}")

    name_set = set(names)
    connections = data["connections"]
    if not isinstance(connections, dict):
        problems.append("'connections' must be an object")
        connections = {}

    for source, conn_types in connections.items():
        if source not in name_set:
            problems.append(f"connection source '{source}' is not a node")
            continue
        for conn_type, outputs in conn_types.items():
            if not isinstance(outputs, list):
                problems.append(f"'{source}'.{conn_type} must be a list of outputs")
                continue
            for out_index, targets in enumerate(outputs):
                if not isinstance(targets, list):
                    problems.append(
                        f"'{source}'.{conn_type}[{out_index}] must be a list of targets"
                    )
                    continue
                for target in targets:
                    target_node = target.get("node")
                    if target_node not in name_set:
                        problems.append(
                            f"'{source}' ({conn_type}) points at unknown node '{target_node}'"
                        )
                    if target.get("type") != conn_type:
                        problems.append(
                            f"'{source}' -> '{target_node}': target type "
                            f"'{target.get('type')}' does not match connection type '{conn_type}'"
                        )

    if not any(is_trigger(node.get("type", "")) for node in nodes):
        problems.append("no trigger node found (webhook/schedule/telegram/gmail trigger)")

    return problems


def main() -> int:
    workflow_files = sorted(WORKFLOWS_DIR.glob("*/workflow.json"))
    if not workflow_files:
        print(f"No workflow.json files found under {WORKFLOWS_DIR}")
        return 1

    failures = 0
    for path in workflow_files:
        rel = path.relative_to(REPO_ROOT)
        problems = validate_workflow(path)
        data = {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
        node_count = len(data.get("nodes", [])) if isinstance(data, dict) else 0

        if problems:
            failures += 1
            print(f"FAIL  {rel}")
            for problem in problems:
                print(f"      - {problem}")
        else:
            print(f"OK    {rel}  ({node_count} nodes)")

    total = len(workflow_files)
    print(f"\n{total - failures}/{total} workflows valid")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
