# Contributing to n8n Enterprise Patterns

Thank you for your interest in contributing. This guide covers how to add new patterns, improve existing ones, and extend the Python validator.

## Getting Started

```bash
git clone https://github.com/your-org/n8n-enterprise-patterns
cd n8n-enterprise-patterns
pip install -e ".[dev]"
pytest tests/ -v
```

All tests must pass before submitting a pull request.

## Adding a New Pattern

1. Create a directory under `patterns/` using the next available number and a kebab-case name:
   ```
   patterns/06-my-new-pattern/
   ```

2. Create the required files:
   - `workflow.json` — a valid n8n v2 workflow JSON
   - `README.md` — documentation following the structure below

3. Ensure `workflow.json` passes the validator:
   ```bash
   python -m scripts.validate_workflow patterns/06-my-new-pattern/workflow.json
   ```

### Workflow JSON Requirements

- Must include a node of type `n8n-nodes-base.errorTrigger`
- Must not include a `n8n-nodes-base.start` node (removed in n8n v2)
- Must not contain hardcoded credentials (`password`, `api_key`, `secret`, `token`)
- Must have a `description` field at the top level
- All environment variable references must use `$env.VARIABLE_NAME` syntax

### README Structure

Each pattern README should include the following sections:

```markdown
# Pattern NN — Title

One-sentence description.

## Problem
What breaks in production without this pattern.

## Solution
How this pattern solves the problem.

## Workflow Nodes
Numbered list of every node and its role.

## Anti-Patterns
Bullet list of things NOT to do.

## Environment Variables
Table of required env vars with descriptions.

## Usage
Step-by-step instructions for importing and configuring.
```

## Improving Existing Patterns

- Keep changes backward-compatible where possible
- If you change the structure of a `workflow.json`, update the README accordingly
- Run the full test suite before submitting

## Extending the Validator

The validator lives in `scripts/validate_workflow.py`. Each check is a standalone function prefixed with `_check_`.

To add a new check:

1. Write a function with the signature:
   ```python
   def _check_something(nodes: list[dict[str, Any]], result: ValidationResult) -> None:
   ```

2. Append issues using `result.issues.append(Issue(severity=..., message=..., fix=...))`.

3. Call your function inside `validate_workflow()`.

4. Add tests in `tests/test_validate_workflow.py` covering both the pass and fail cases.

## Code Style

- Python code must pass `ruff check scripts/ tests/`
- Line length: 120 characters (configured in pyproject.toml)
- Type annotations are required on all functions
- Follow existing patterns for docstrings and naming

## Pull Request Checklist

- [ ] `ruff check scripts/ tests/` passes with no errors
- [ ] `mypy scripts/ --ignore-missing-imports` passes
- [ ] `pytest tests/ -v` passes with no failures
- [ ] New workflow.json files score 100/100 with the validator
- [ ] README follows the required structure
- [ ] Environment variables are documented

## Reporting Issues

Open a GitHub issue with:
- The pattern number and name
- The n8n version you are using
- The exact error or unexpected behavior
- Steps to reproduce
