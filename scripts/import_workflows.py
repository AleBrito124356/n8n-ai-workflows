#!/usr/bin/env python3
"""Import every workflow template into an n8n instance via its REST API.

Reads N8N_API_URL and N8N_API_KEY from the environment (or a .env file in the
repo root), then POSTs each workflows/*/workflow.json to /api/v1/workflows.
Workflows arrive deactivated with placeholder credentials — you attach real
credentials in the n8n UI afterwards.

Usage:
    python scripts/import_workflows.py             # import all 12
    python scripts/import_workflows.py --only 01 08
    python scripts/import_workflows.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv is optional; env vars alone work fine
    load_dotenv = None

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / "workflows"

# The public n8n API only accepts these top-level fields on create;
# anything else (meta, active, pinData, tags) is rejected.
ALLOWED_FIELDS = ("name", "nodes", "connections", "settings")


def load_config() -> tuple[str, str]:
    if load_dotenv is not None:
        load_dotenv(REPO_ROOT / ".env")

    api_url = os.environ.get("N8N_API_URL", "").rstrip("/")
    api_key = os.environ.get("N8N_API_KEY", "")

    if not api_url or not api_key:
        print(
            "Missing N8N_API_URL or N8N_API_KEY.\n"
            "Copy .env.example to .env, then in n8n go to Settings -> n8n API\n"
            "-> Create an API key, and paste the values in."
        )
        sys.exit(1)
    return api_url, api_key


def collect_workflows(only: list[str] | None) -> list[Path]:
    files = sorted(WORKFLOWS_DIR.glob("*/workflow.json"))
    if only:
        files = [
            f
            for f in files
            if any(f.parent.name.startswith(prefix) for prefix in only)
        ]
    return files


def import_workflow(session: requests.Session, api_url: str, path: Path) -> bool:
    data = json.loads(path.read_text(encoding="utf-8"))
    payload = {key: data[key] for key in ALLOWED_FIELDS if key in data}

    response = session.post(f"{api_url}/api/v1/workflows", json=payload, timeout=30)
    if response.status_code in (200, 201):
        workflow_id = response.json().get("id", "?")
        print(f"OK    {path.parent.name}  ->  workflow id {workflow_id}")
        return True

    print(f"FAIL  {path.parent.name}  ->  HTTP {response.status_code}: {response.text[:300]}")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        nargs="+",
        metavar="PREFIX",
        help="import only workflows whose folder starts with these prefixes, e.g. --only 01 08",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="list what would be imported without calling the API",
    )
    args = parser.parse_args()

    files = collect_workflows(args.only)
    if not files:
        print("Nothing matched. Folders look like workflows/01-telegram-ai-assistant/")
        return 1

    if args.dry_run:
        for path in files:
            name = json.loads(path.read_text(encoding="utf-8")).get("name", "?")
            print(f"would import: {path.parent.name}  ({name})")
        return 0

    api_url, api_key = load_config()
    session = requests.Session()
    session.headers.update({"X-N8N-API-KEY": api_key, "Accept": "application/json"})

    ok = sum(import_workflow(session, api_url, path) for path in files)
    print(f"\n{ok}/{len(files)} workflows imported")
    print("Next: open n8n, attach your credentials to each imported workflow,")
    print("replace the REPLACE_WITH_* placeholders, then activate.")
    return 0 if ok == len(files) else 1


if __name__ == "__main__":
    sys.exit(main())
