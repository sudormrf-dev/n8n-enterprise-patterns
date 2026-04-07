"""Tests for validate_workflow module."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.validate_workflow import (
    Issue,
    Severity,
    ValidationResult,
    validate_all,
    validate_workflow,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _write_workflow(tmp_path: Path, data: dict) -> Path:  # type: ignore[type-arg]
    """Write a workflow dict to a temporary JSON file."""
    wf = tmp_path / "workflow.json"
    wf.write_text(json.dumps(data), encoding="utf-8")
    return wf


def _minimal_workflow(name: str = "Test Workflow") -> dict:  # type: ignore[type-arg]
    """Return a minimal valid n8n workflow dict."""
    return {
        "name": name,
        "description": "A test workflow",
        "nodes": [
            {
                "id": "1",
                "name": "Manual Trigger",
                "type": "n8n-nodes-base.manualTrigger",
                "position": [0, 0],
                "parameters": {},
            },
            {
                "id": "2",
                "name": "Error Trigger",
                "type": "n8n-nodes-base.errorTrigger",
                "position": [200, 0],
                "parameters": {},
            },
        ],
        "connections": {},
    }


# ---------------------------------------------------------------------------
# Severity enum
# ---------------------------------------------------------------------------


def test_severity_values() -> None:
    """Severity enum should expose expected string values."""
    assert Severity.CRITICAL.value == "critical"
    assert Severity.WARNING.value == "warning"
    assert Severity.INFO.value == "info"


def test_severity_members_count() -> None:
    """Severity enum should have exactly three members."""
    assert len(list(Severity)) == 3


# ---------------------------------------------------------------------------
# Issue dataclass
# ---------------------------------------------------------------------------


def test_issue_creation() -> None:
    """Issue should store severity, message and fix."""
    issue = Issue(
        severity=Severity.WARNING,
        message="Test message",
        fix="Test fix",
    )
    assert issue.severity == Severity.WARNING
    assert issue.message == "Test message"
    assert issue.fix == "Test fix"


# ---------------------------------------------------------------------------
# ValidationResult dataclass
# ---------------------------------------------------------------------------


def test_validation_result_is_production_ready_no_issues() -> None:
    """Workflow with no issues should be production ready."""
    result = ValidationResult(workflow_name="My Workflow", issues=[], score=100)
    assert result.is_production_ready is True


def test_validation_result_not_ready_with_critical() -> None:
    """Workflow with a CRITICAL issue should not be production ready."""
    result = ValidationResult(
        workflow_name="My Workflow",
        issues=[Issue(Severity.CRITICAL, "Bad", "Fix it")],
        score=75,
    )
    assert result.is_production_ready is False


def test_validation_result_ready_with_only_warning() -> None:
    """Workflow with only WARNING issues should still be production ready."""
    result = ValidationResult(
        workflow_name="My Workflow",
        issues=[Issue(Severity.WARNING, "Consider X", "Do X")],
        score=95,
    )
    assert result.is_production_ready is True


def test_validation_result_default_issues_list() -> None:
    """ValidationResult issues list should default to empty."""
    result = ValidationResult(workflow_name="Test")
    assert result.issues == []


# ---------------------------------------------------------------------------
# validate_workflow: happy path
# ---------------------------------------------------------------------------


def test_valid_workflow_has_no_critical_issues(tmp_path: Path) -> None:
    """A well-formed workflow should have no critical issues."""
    wf = _write_workflow(tmp_path, _minimal_workflow())
    result = validate_workflow(wf)
    critical = [i for i in result.issues if i.severity == Severity.CRITICAL]
    assert critical == []


def test_valid_workflow_score_100(tmp_path: Path) -> None:
    """A workflow with no issues should score 100."""
    wf = _write_workflow(tmp_path, _minimal_workflow())
    result = validate_workflow(wf)
    assert result.score == 100


def test_valid_workflow_is_production_ready(tmp_path: Path) -> None:
    """A valid workflow should be reported as production ready."""
    wf = _write_workflow(tmp_path, _minimal_workflow())
    result = validate_workflow(wf)
    assert result.is_production_ready is True


def test_workflow_name_extracted_from_json(tmp_path: Path) -> None:
    """workflow_name should come from the 'name' field in the JSON."""
    wf = _write_workflow(tmp_path, _minimal_workflow("My Named Workflow"))
    result = validate_workflow(wf)
    assert result.workflow_name == "My Named Workflow"


def test_workflow_name_falls_back_to_stem(tmp_path: Path) -> None:
    """workflow_name should fall back to filename stem when 'name' is absent."""
    data = _minimal_workflow()
    del data["name"]
    wf = _write_workflow(tmp_path, data)
    result = validate_workflow(wf)
    assert result.workflow_name == "workflow"


# ---------------------------------------------------------------------------
# validate_workflow: error trigger check
# ---------------------------------------------------------------------------


def test_missing_error_trigger_raises_critical(tmp_path: Path) -> None:
    """Workflow without an Error Trigger node should raise a CRITICAL issue."""
    data = _minimal_workflow()
    data["nodes"] = [n for n in data["nodes"] if n["name"] != "Error Trigger"]
    wf = _write_workflow(tmp_path, data)
    result = validate_workflow(wf)
    critical_msgs = [
        i.message for i in result.issues if i.severity == Severity.CRITICAL
    ]
    assert any("Error Trigger" in m for m in critical_msgs)


def test_missing_error_trigger_reduces_score(tmp_path: Path) -> None:
    """Workflow without Error Trigger should have a score below 100."""
    data = _minimal_workflow()
    data["nodes"] = [n for n in data["nodes"] if n["name"] != "Error Trigger"]
    wf = _write_workflow(tmp_path, data)
    result = validate_workflow(wf)
    assert result.score < 100


# ---------------------------------------------------------------------------
# validate_workflow: hardcoded secrets
# ---------------------------------------------------------------------------


def test_hardcoded_password_raises_critical(tmp_path: Path) -> None:
    """Workflow with a hardcoded password field should raise CRITICAL."""
    data = _minimal_workflow()
    data["nodes"][0]["parameters"] = {"password": "supersecret"}
    wf = _write_workflow(tmp_path, data)
    result = validate_workflow(wf)
    critical_msgs = [
        i.message for i in result.issues if i.severity == Severity.CRITICAL
    ]
    assert any("password" in m.lower() for m in critical_msgs)


def test_hardcoded_api_key_raises_critical(tmp_path: Path) -> None:
    """Workflow with a hardcoded api_key field should raise CRITICAL."""
    data = _minimal_workflow()
    data["nodes"][0]["parameters"] = {"api_key": "sk-1234567890abcdef"}
    wf = _write_workflow(tmp_path, data)
    result = validate_workflow(wf)
    critical_msgs = [
        i.message for i in result.issues if i.severity == Severity.CRITICAL
    ]
    assert any("api_key" in m.lower() for m in critical_msgs)


# ---------------------------------------------------------------------------
# validate_workflow: missing description
# ---------------------------------------------------------------------------


def test_missing_description_raises_warning(tmp_path: Path) -> None:
    """Workflow without a description should raise a WARNING."""
    data = _minimal_workflow()
    del data["description"]
    wf = _write_workflow(tmp_path, data)
    result = validate_workflow(wf)
    warning_msgs = [
        i.message for i in result.issues if i.severity == Severity.WARNING
    ]
    assert any("description" in m.lower() for m in warning_msgs)


# ---------------------------------------------------------------------------
# validate_all
# ---------------------------------------------------------------------------


def test_validate_all_finds_all_workflows(tmp_path: Path) -> None:
    """validate_all should discover all workflow.json files recursively."""
    for sub in ["01-pattern", "02-pattern", "03-pattern"]:
        d = tmp_path / sub
        d.mkdir()
        _write_workflow(d, _minimal_workflow(sub))
    results = validate_all(tmp_path)
    assert len(results) == 3


def test_validate_all_empty_dir(tmp_path: Path) -> None:
    """validate_all on a directory with no workflows should return empty list."""
    results = validate_all(tmp_path)
    assert results == []


def test_validate_all_returns_validation_results(tmp_path: Path) -> None:
    """validate_all should return a list of ValidationResult objects."""
    d = tmp_path / "p1"
    d.mkdir()
    _write_workflow(d, _minimal_workflow())
    results = validate_all(tmp_path)
    assert all(isinstance(r, ValidationResult) for r in results)
