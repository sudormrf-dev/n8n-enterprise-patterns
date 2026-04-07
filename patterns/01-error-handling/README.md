# Pattern 01 — Production Error Handling

## Problem

Most n8n workflows fail silently. When a node throws an exception, the execution
stops and nobody is notified. Engineers discover failures hours or days later —
after data has been lost, SLAs have been breached, or downstream systems have
received corrupted data.

**In our internal analysis, the vast majority of production n8n workflows had zero error handling.**

## Solution

Every production workflow must attach a dedicated **Error Trigger** sub-flow.
The Error Trigger fires automatically whenever any node in the workflow raises
an unhandled exception. It receives a structured payload containing the
workflow name, failing node, execution ID, and full error message.

From that trigger you can:
- Send an immediate alert (Slack, PagerDuty, email, Telegram)
- Log the event to a database or observability platform
- Trigger automated recovery logic
- Enrich the error with business context before routing

## Workflow Structure

```
[Schedule Trigger] → [Fetch Data] → [Process Data]

[Error Trigger] → [Build Error Payload] → [Send Slack Alert] → [Log to Database]
```

The two branches are completely independent. The main branch runs your business
logic. The error branch runs only on failure — guaranteed by the n8n runtime.

## Key Nodes

| Node | Purpose |
|------|---------|
| `Error Trigger` | Fires on any unhandled exception in the workflow |
| `Build Error Payload` | Normalises the raw error object into a clean structure |
| `Send Slack Alert` | Notifies the on-call channel within seconds of failure |
| `Log to Database` | Persists the event for trend analysis and post-mortems |

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DATA_API_URL` | URL of the upstream data source |
| `SLACK_ALERT_CHANNEL` | Slack channel for failure notifications (e.g. `#alerts-prod`) |

## How to Import

1. Open your n8n instance.
2. Click **Workflows → Import from File**.
3. Select `workflow.json` from this directory.
4. Configure credentials for the Slack and Postgres nodes.
5. Set environment variables in **Settings → Variables**.
6. Activate the workflow.

## Error Payload Reference

When the Error Trigger fires, `$json` contains:

```json
{
  "workflow": { "id": "...", "name": "..." },
  "execution": { "id": "...", "lastNodeExecuted": "...", "mode": "..." },
  "error": {
    "message": "...",
    "stack": "...",
    "name": "NodeOperationError"
  }
}
```

## Validation

Run the bundled validator to confirm this workflow meets production standards:

```bash
python scripts/validate_workflow.py patterns/01-error-handling/workflow.json
```

Expected output:

```
[READY] 01 - Production Error Handling (score: 100/100)
```

## Related Patterns

- [Pattern 02 — CI/CD Git Sync](../02-cicd-git/README.md)
- [Pattern 03 — AI Agent Orchestration](../03-ai-agent-orchestration/README.md)
- [Pattern 05 — Modular Subworkflows](../05-modular-subworkflows/README.md)
