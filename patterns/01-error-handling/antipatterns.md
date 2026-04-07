# Antipatterns — Error Handling

The following patterns appear frequently in production n8n deployments. Each one
creates a silent failure mode that is expensive to debug under pressure.

---

## Antipattern 1: No Error Trigger at All

**What it looks like**

A workflow with only a trigger and business-logic nodes. Nothing handles the
failure path.

**Why it happens**

Developers prototype quickly and skip the error branch. The workflow ships to
production as-is.

**Consequence**

When a node fails at 3 AM, no alert fires. The failure is discovered when a
stakeholder asks "why didn't X happen?" The only recovery information is a
stale execution log buried in the n8n UI.

**Fix**

Add an Error Trigger node. Connect it to at minimum one notification step.
Even a single HTTP Request to a webhook is better than silence.

---

## Antipattern 2: Error Trigger Connected to Nothing

**What it looks like**

```
[Error Trigger]  ← dead end, no outgoing connections
```

**Why it happens**

Someone added the Error Trigger node to satisfy a checklist but never connected
it to downstream alert nodes.

**Consequence**

The validator passes (the node exists), but errors still produce no
notifications. False confidence in the workflow's robustness.

**Fix**

Always connect the Error Trigger to at least one alert node. Use the
`validate_workflow.py` script — it checks for the node's presence but you must
also manually verify it has outgoing connections.

---

## Antipattern 3: Swallowing Errors with IF Nodes

**What it looks like**

```
[HTTP Request] → [IF: statusCode == 200] → [Process]
                                        → [Set: status = "skipped"]
```

**Why it happens**

Developers try to make workflows "tolerant" by silently discarding failures on
the false branch.

**Consequence**

Data loss. A failed HTTP call returns a 500, the IF routes to "skipped", and
the record is permanently dropped — with no log, no alert, no retry.

**Fix**

The false branch should always route to an alert or a retry queue. Never
silently drop records. Emit a WARNING-level log entry at minimum.

---

## Antipattern 4: Hardcoded Credentials in Node Parameters

**What it looks like**

```json
{
  "parameters": {
    "api_key": "sk-live-abc123xyz",
    "password": "hunter2"
  }
}
```

**Why it happens**

Quick testing, copy-paste from documentation, or exporting a workflow without
cleaning it first.

**Consequence**

Credentials leak into version control, workflow exports, and n8n audit logs.
Rotating the secret requires editing every workflow that contains it.

**Fix**

Use the n8n Credentials Store for all secrets. Reference them via
`{{ $credentials.myCredential.apiKey }}` — never inline. The bundled validator
detects this antipattern at the CRITICAL severity level.

---

## Antipattern 5: Generic Node Names

**What it looks like**

```
[HTTP Request] → [Set] → [IF] → [HTTP Request1] → [Set1]
```

**Why it happens**

n8n auto-names nodes. Developers never rename them.

**Consequence**

When an error fires and the payload says `"lastNodeExecuted": "HTTP Request1"`,
the on-call engineer has no idea which of the twelve HTTP Request nodes in the
workflow that refers to. Debugging time triples.

**Fix**

Rename every node to reflect its business purpose:
`Fetch Customer Orders`, `Enrich with Geo Data`, `Route by Region`.

---

## Antipattern 6: No Retry Logic on Transient Failures

**What it looks like**

An HTTP Request node that calls an external API with no retry configuration.

**Why it happens**

n8n does not enable retries by default.

**Consequence**

A single transient network timeout causes the entire workflow to fail and
triggers the error alert. High alert volume desensitises the team (alert
fatigue), causing real failures to be ignored.

**Fix**

Enable retries on HTTP Request nodes for calls to external services:
`On Error → Retry on Fail: 3 attempts, 5 second wait`.
Reserve the Error Trigger for genuinely unrecoverable failures.

---

## Antipattern 7: Single Monolithic Workflow

**What it looks like**

One workflow with 80+ nodes handling data ingestion, transformation,
enrichment, export, and alerting all in sequence.

**Why it happens**

Incremental feature additions over time. Nobody wants to refactor a "working"
workflow.

**Consequence**

A failure in step 72 of 80 triggers the Error Trigger but the payload only
shows the last node — not the root cause. Debugging requires reading the entire
execution log. Reprocessing requires re-running the full pipeline.

**Fix**

Apply Pattern 05 (Modular Subworkflows). Break the workflow into independent
sub-workflows, each with its own Error Trigger, each responsible for one
business function.
