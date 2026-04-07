"""Tests for export_workflow module."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts.export_workflow import export_all_workflows, export_workflow


# ---------------------------------------------------------------------------
# export_workflow
# ---------------------------------------------------------------------------


def test_export_workflow_writes_json(tmp_path: Path) -> None:
    """export_workflow should write the API response to a JSON file."""
    fake_data = {"name": "My Workflow", "nodes": [], "connections": {}}
    mock_response = MagicMock()
    mock_response.json.return_value = fake_data
    mock_response.raise_for_status = MagicMock()

    with patch("scripts.export_workflow.requests.get", return_value=mock_response):
        result = export_workflow("123", tmp_path, "http://localhost:5678")

    assert result.exists()
    assert result.name == "my_workflow.json"
    content = json.loads(result.read_text(encoding="utf-8"))
    assert content["name"] == "My Workflow"


def test_export_workflow_uses_api_key(tmp_path: Path) -> None:
    """export_workflow should send the N8N_API_KEY header when set."""
    fake_data = {"name": "Test", "nodes": [], "connections": {}}
    mock_response = MagicMock()
    mock_response.json.return_value = fake_data
    mock_response.raise_for_status = MagicMock()

    with (
        patch(
            "scripts.export_workflow.requests.get",
            return_value=mock_response,
        ) as mock_get,
        patch.dict("os.environ", {"N8N_API_KEY": "test-key-123"}),
    ):
        export_workflow("456", tmp_path)

    call_kwargs = mock_get.call_args
    assert call_kwargs[1]["headers"]["X-N8N-API-KEY"] == "test-key-123"


def test_export_workflow_no_api_key(tmp_path: Path) -> None:
    """export_workflow should send empty headers when N8N_API_KEY is unset."""
    fake_data = {"name": "Test", "nodes": [], "connections": {}}
    mock_response = MagicMock()
    mock_response.json.return_value = fake_data
    mock_response.raise_for_status = MagicMock()

    with (
        patch(
            "scripts.export_workflow.requests.get",
            return_value=mock_response,
        ) as mock_get,
        patch.dict("os.environ", {}, clear=True),
    ):
        export_workflow("789", tmp_path)

    call_kwargs = mock_get.call_args
    assert call_kwargs[1]["headers"] == {}


def test_export_workflow_creates_parent_dirs(tmp_path: Path) -> None:
    """export_workflow should create nested output directories."""
    fake_data = {"name": "Nested", "nodes": [], "connections": {}}
    mock_response = MagicMock()
    mock_response.json.return_value = fake_data
    mock_response.raise_for_status = MagicMock()

    nested = tmp_path / "a" / "b" / "c"
    with patch("scripts.export_workflow.requests.get", return_value=mock_response):
        result = export_workflow("1", nested)

    assert result.exists()
    assert result.parent == nested


def test_export_workflow_fallback_name(tmp_path: Path) -> None:
    """export_workflow should use workflow_id as filename when name is missing."""
    fake_data: dict[str, object] = {"nodes": [], "connections": {}}
    mock_response = MagicMock()
    mock_response.json.return_value = fake_data
    mock_response.raise_for_status = MagicMock()

    with patch("scripts.export_workflow.requests.get", return_value=mock_response):
        result = export_workflow("abc-123", tmp_path)

    assert result.name == "abc-123.json"


# ---------------------------------------------------------------------------
# export_all_workflows
# ---------------------------------------------------------------------------


def test_export_all_workflows_exports_each(tmp_path: Path) -> None:
    """export_all_workflows should export every workflow returned by the API."""
    list_data = {"data": [{"id": "1"}, {"id": "2"}]}
    wf1_data = {"name": "Workflow One", "nodes": [], "connections": {}}
    wf2_data = {"name": "Workflow Two", "nodes": [], "connections": {}}

    list_response = MagicMock()
    list_response.json.return_value = list_data
    list_response.raise_for_status = MagicMock()

    wf1_response = MagicMock()
    wf1_response.json.return_value = wf1_data
    wf1_response.raise_for_status = MagicMock()

    wf2_response = MagicMock()
    wf2_response.json.return_value = wf2_data
    wf2_response.raise_for_status = MagicMock()

    with patch(
        "scripts.export_workflow.requests.get",
        side_effect=[list_response, wf1_response, wf2_response],
    ):
        paths = export_all_workflows(tmp_path)

    assert len(paths) == 2
    names = {p.name for p in paths}
    assert "workflow_one.json" in names
    assert "workflow_two.json" in names


def test_export_all_workflows_empty(tmp_path: Path) -> None:
    """export_all_workflows should return empty list when no workflows exist."""
    list_response = MagicMock()
    list_response.json.return_value = {"data": []}
    list_response.raise_for_status = MagicMock()

    with patch("scripts.export_workflow.requests.get", return_value=list_response):
        paths = export_all_workflows(tmp_path)

    assert paths == []
