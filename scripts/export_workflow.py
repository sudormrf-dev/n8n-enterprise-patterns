"""Export n8n workflows via API to versionable JSON."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests


def export_workflow(
    workflow_id: str,
    output_dir: Path,
    base_url: str = "http://localhost:5678",
) -> Path:
    """Export a single workflow from n8n API to a JSON file.

    Args:
        workflow_id: The n8n workflow ID to export.
        output_dir: Directory where the JSON file will be written.
        base_url: Base URL of the n8n instance (default: http://localhost:5678).

    Returns:
        Path to the written JSON file.

    Raises:
        requests.HTTPError: If the API request fails.

    """
    api_key = os.environ.get("N8N_API_KEY", "")
    headers: dict[str, str] = {"X-N8N-API-KEY": api_key} if api_key else {}
    response = requests.get(
        f"{base_url}/api/v1/workflows/{workflow_id}",
        headers=headers,
        timeout=10,
    )
    response.raise_for_status()
    data: dict[str, Any] = response.json()
    name: str = data.get("name", workflow_id).lower().replace(" ", "_")
    out = output_dir / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def export_all_workflows(
    output_dir: Path,
    base_url: str = "http://localhost:5678",
) -> list[Path]:
    """Export all workflows from an n8n instance.

    Args:
        output_dir: Directory where JSON files will be written.
        base_url: Base URL of the n8n instance (default: http://localhost:5678).

    Returns:
        List of paths to the written JSON files.

    Raises:
        requests.HTTPError: If the API request fails.

    """
    api_key = os.environ.get("N8N_API_KEY", "")
    headers: dict[str, str] = {"X-N8N-API-KEY": api_key} if api_key else {}
    response = requests.get(
        f"{base_url}/api/v1/workflows",
        headers=headers,
        timeout=10,
    )
    response.raise_for_status()
    workflows: list[dict[str, Any]] = response.json().get("data", [])
    paths: list[Path] = []
    for wf in workflows:
        wf_id: str = str(wf.get("id", "unknown"))
        paths.append(export_workflow(wf_id, output_dir, base_url))
    return paths


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: export_workflow.py <workflow_id> [output_dir] [base_url]")
        sys.exit(1)

    wf_id = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("exported")
    url = sys.argv[3] if len(sys.argv) > 3 else "http://localhost:5678"
    exported = export_workflow(wf_id, out, url)
    print(f"Exported: {exported}")
