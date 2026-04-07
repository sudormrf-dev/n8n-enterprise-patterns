# Pattern 02 — CI/CD Git Integration

Automate version control from n8n workflows using git push nodes with Error Trigger fallback.

## Problem
Production workflows are modified directly in the n8n editor with no version history. A mistake can destroy weeks of logic.

## Solution
Use the Execute Command node to run `git add && git commit && git push` after each workflow export. Combined with an Error Trigger, failures alert via Slack/email.

## Workflow Nodes
1. **Schedule Trigger** — runs every 6h
2. **Export Workflow** (HTTP Request to n8n API)  
3. **Write File** (saves JSON to disk)
4. **Execute Command** (`git add -A && git commit -m "auto: export" && git push`)
5. **Error Trigger** → **Slack notify** on failure

## Anti-Patterns
- Committing credentials inside workflow JSON
- Using `git push --force` in automation
- No error handling on the git step

## Usage
1. Import `workflow.json` into n8n
2. Set env `N8N_GIT_REPO_PATH` to your local clone
3. Set git credentials in OS keyring (not in n8n)
