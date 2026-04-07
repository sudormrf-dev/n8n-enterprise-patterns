# Pattern 03 — AI Agent Orchestration

Coordinate multiple specialized AI sub-agents from a single n8n orchestrator workflow, with full error handling via Error Trigger.

## Problem
Complex AI tasks (research + summarize + code review) often need multiple models or services. Without orchestration, developers build fragile monolithic prompts or duplicate logic across workflows.

## Solution
A central orchestrator workflow receives task requests via webhook, routes them to specialized sub-agent endpoints based on task type, and aggregates results. An Error Trigger catches any failure and notifies the ops team on Slack.

## Workflow Nodes
1. **Webhook Trigger** — receives `{task_type, payload, session_id}` via POST
2. **Parse Task Request** — extracts and normalizes incoming data
3. **Route to Sub-Agent** — Switch node routing to 3 specialized agents
4. **Research Agent** — HTTP call to research microservice
5. **Summarize Agent** — HTTP call to summarization microservice
6. **Code Review Agent** — HTTP call to code review microservice
7. **Unsupported Task Response** — graceful rejection for unknown task types
8. **Format Agent Response** — normalizes output with status and timestamp
9. **Error Trigger** → **Build Error Alert** → **Notify Ops on Failure**

## Anti-Patterns
- Hardcoding agent URLs or API keys inside node parameters
- No fallback for unrecognized `task_type` values
- Calling agents sequentially when they can run in parallel
- Missing Error Trigger — a crashed sub-agent call silently fails
- Storing intermediate results in workflow memory instead of a shared cache

## Environment Variables
| Variable | Description |
|---|---|
| `RESEARCH_AGENT_URL` | Endpoint for the research sub-agent |
| `SUMMARIZE_AGENT_URL` | Endpoint for the summarization sub-agent |
| `CODE_REVIEW_AGENT_URL` | Endpoint for the code review sub-agent |
| `SLACK_OPS_CHANNEL` | Slack channel for operational alerts |

## Usage
1. Import `workflow.json` into n8n
2. Set the environment variables above in your n8n instance
3. POST to `{N8N_BASE_URL}/webhook/agent-orchestrate` with body:
   ```json
   {"task_type": "research", "payload": {"query": "..."}, "session_id": "abc123"}
   ```
4. The response includes `result`, `completed_at`, and `status`

## Extending
- Add new task types by inserting Switch rules and new agent HTTP nodes
- Replace HTTP Request nodes with n8n's native AI Agent node for LLM-backed agents
- Use the Execute Workflow node to call sub-workflows instead of external HTTP services
