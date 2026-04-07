# Pattern 05 — Modular Sub-Workflows

Break large monolithic workflows into reusable, independently maintainable sub-workflows called via the Execute Workflow node.

## Problem
As n8n workflows grow, they become difficult to maintain, test, and reuse. Teams duplicate notification logic, audit logging, and data enrichment across dozens of workflows. A single change requires editing every copy.

## Solution
Extract reusable logic into dedicated sub-workflows. The orchestrator workflow calls them using the Execute Workflow node, optionally waiting for results. Sub-workflows can be versioned, tested, and updated independently. An Error Trigger on the parent workflow catches failures at any stage.

## Workflow Nodes
1. **Schedule Trigger** — runs every 4 hours
2. **Fetch Business Data** — HTTP Request pulling source records
3. **Enrich via Sub-Workflow** — Execute Workflow (synchronous, waits for enriched data)
4. **Transform Enriched Data** — Set node adding pipeline metadata
5. **Notify via Sub-Workflow** — Execute Workflow (fire-and-forget notification)
6. **Audit Log via Sub-Workflow** — Execute Workflow (fire-and-forget audit trail)
7. **Error Trigger** → **Build Error Alert** → **Alert on Pipeline Failure**

## Sub-Workflow Contracts
Each sub-workflow should define a clear input/output contract:

**Enrichment sub-workflow**
- Input: array of record objects
- Output: same records with additional fields (`geo`, `company_size`, etc.)
- `waitForSubWorkflow: true` (result needed for next step)

**Notification sub-workflow**
- Input: `{record_count, pipeline_run_id, enriched_at}`
- Output: none required
- `waitForSubWorkflow: false` (fire-and-forget)

**Audit log sub-workflow**
- Input: full pipeline context
- Output: none required
- `waitForSubWorkflow: false` (fire-and-forget)

## Anti-Patterns
- Embedding notification/logging logic directly in the orchestrator
- Passing secrets between parent and sub-workflows via input parameters
- Using `waitForSubWorkflow: true` for fire-and-forget tasks (wastes execution time)
- Hardcoding sub-workflow IDs — use environment variables instead
- Missing Error Trigger — a sub-workflow crash leaves the parent silently hanging

## Environment Variables
| Variable | Description |
|---|---|
| `DATA_API_URL` | Base URL for the source data API |
| `ENRICHMENT_WORKFLOW_ID` | n8n workflow ID for the enrichment sub-workflow |
| `NOTIFICATION_WORKFLOW_ID` | n8n workflow ID for the notification sub-workflow |
| `AUDIT_LOG_WORKFLOW_ID` | n8n workflow ID for the audit logging sub-workflow |
| `SLACK_ALERT_CHANNEL` | Slack channel for pipeline failure alerts |

## Usage
1. Create sub-workflows for enrichment, notification, and audit logging in n8n
2. Copy each sub-workflow's ID from the n8n editor URL
3. Set the environment variables above in your n8n instance
4. Import `workflow.json` into n8n
5. Activate the orchestrator workflow

## Benefits
- **Reusability**: one notification sub-workflow used by 50+ parent workflows
- **Testability**: sub-workflows can be run and debugged in isolation
- **Separation of concerns**: business logic vs. infrastructure concerns
- **Independent deployment**: update audit logging without touching business workflows
