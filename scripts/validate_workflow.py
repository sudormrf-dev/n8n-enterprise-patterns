"""Validate n8n workflow JSON for production readiness."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Severity(Enum):
    """Severity level of a validation issue."""

    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Issue:
    """Single validation issue found in a workflow."""

    severity: Severity
    message: str
    fix: str


@dataclass
class ValidationResult:
    """Result of workflow validation."""

    workflow_name: str
    issues: list[Issue] = field(default_factory=list)
    score: int = 0

    @property
    def is_production_ready(self) -> bool:
        """Return True if no critical issues were found."""
        return not any(i.severity == Severity.CRITICAL for i in self.issues)


def _check_error_trigger(
    nodes: list[dict[str, Any]], result: ValidationResult
) -> None:
    """Check that the workflow has an Error Trigger node."""
    has_error_trigger = any(
        n.get("type") == "n8n-nodes-base.errorTrigger" for n in nodes
    )
    if not has_error_trigger:
        result.issues.append(
            Issue(
                severity=Severity.CRITICAL,
                message="No Error Trigger node found",
                fix="Add an Error Trigger node to handle workflow failures",
            )
        )


def _check_hardcoded_secrets(
    workflow_str: str, result: ValidationResult
) -> None:
    """Check for hardcoded credentials in workflow JSON.

    Searches for keys like "password", "api_key", "secret", and "token"
    that appear to have literal (non-expression) values.
    """
    secret_keys = ["password", "api_key", "secret", "token"]
    lower_str = workflow_str.lower()
    for secret in secret_keys:
        needle = f'"{secret}":'
        # Find each occurrence and check whether its value is an expression
        start = 0
        while True:
            idx = lower_str.find(needle, start)
            if idx == -1:
                break
            # Check the value region after the key for an n8n expression marker
            value_region = workflow_str[idx : idx + len(needle) + 200]
            if "={{" not in value_region:
                result.issues.append(
                    Issue(
                        severity=Severity.CRITICAL,
                        message=f"Possible hardcoded {secret} detected",
                        fix="Use n8n credentials store instead of inline values",
                    )
                )
                break  # One finding per key is enough
            start = idx + len(needle)


def _check_missing_descriptions(
    data: dict[str, Any], result: ValidationResult
) -> None:
    """Warn when workflow has no description."""
    if not data.get("description"):
        result.issues.append(
            Issue(
                severity=Severity.WARNING,
                message="Workflow has no description",
                fix="Add a description explaining what this workflow does",
            )
        )


def _check_node_naming(
    nodes: list[dict[str, Any]], result: ValidationResult
) -> None:
    """Warn when nodes keep default names like 'Node' or 'HTTP Request'."""
    default_patterns = {"node", "http request", "set", "if", "switch"}
    for node in nodes:
        name: str = node.get("name", "")
        if name.lower() in default_patterns:
            result.issues.append(
                Issue(
                    severity=Severity.WARNING,
                    message=f"Node '{name}' appears to use a default name",
                    fix="Rename nodes to reflect their business purpose",
                )
            )


def _compute_score(result: ValidationResult) -> int:
    """Compute a production-readiness score from 0 to 100."""
    critical_count = sum(
        1 for i in result.issues if i.severity == Severity.CRITICAL
    )
    warning_count = sum(
        1 for i in result.issues if i.severity == Severity.WARNING
    )
    score = 100 - critical_count * 25 - warning_count * 5
    return max(0, score)


def validate_workflow(path: Path) -> ValidationResult:
    """Validate an n8n workflow file for production antipatterns.

    Args:
        path: Path to the workflow JSON file.

    Returns:
        A ValidationResult with issues and a production-readiness score.
    """
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    name: str = data.get("name", path.stem)
    result = ValidationResult(workflow_name=name)

    nodes: list[dict[str, Any]] = data.get("nodes", [])
    workflow_str = json.dumps(data)

    _check_error_trigger(nodes, result)
    _check_hardcoded_secrets(workflow_str, result)
    _check_missing_descriptions(data, result)
    _check_node_naming(nodes, result)

    result.score = _compute_score(result)
    return result


def validate_all(patterns_dir: Path) -> list[ValidationResult]:
    """Validate all workflow.json files found under a directory.

    Args:
        patterns_dir: Root directory to search for workflow.json files.

    Returns:
        List of ValidationResult objects, one per workflow found.
    """
    results: list[ValidationResult] = []
    for wf in sorted(patterns_dir.rglob("workflow.json")):
        results.append(validate_workflow(wf))
    return results


def _print_results(results: list[ValidationResult]) -> None:
    """Print validation results to stdout."""
    for r in results:
        status = "READY" if r.is_production_ready else "NOT READY"
        print(f"[{status}] {r.workflow_name} (score: {r.score}/100)")
        for issue in r.issues:
            print(f"  [{issue.severity.value.upper()}] {issue.message}")
            print(f"    Fix: {issue.fix}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("patterns")
    all_results = (
        validate_all(target) if target.is_dir() else [validate_workflow(target)]
    )
    _print_results(all_results)
    has_critical = any(
        not r.is_production_ready for r in all_results
    )
    sys.exit(1 if has_critical else 0)
