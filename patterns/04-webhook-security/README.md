# Pattern 04 — Webhook HMAC Security

Validate every incoming webhook request using HMAC-SHA256 signature verification before processing any payload. Reject tampered or unsigned requests with HTTP 401.

## Problem
Public-facing webhooks in n8n accept any POST request by default. Without signature validation, an attacker can forge requests, trigger workflows with malicious payloads, or cause denial-of-service by flooding the endpoint.

## Solution
Use a Code node to compute the expected HMAC-SHA256 signature from the raw request body and a shared secret stored in n8n environment variables. Compare using `crypto.timingSafeEqual` to prevent timing attacks. Route valid requests to processing; reject invalid ones immediately with a 401 response.

## Workflow Nodes
1. **Receive Webhook** — `POST /webhook/secure-endpoint` with `rawBody: true`
2. **Validate HMAC Signature** — Code node computing and comparing HMAC
3. **Check Signature Valid** — IF node branching on `_security.signature_valid`
4. **Process Verified Payload** — handles the trusted payload
5. **Return 200 OK** — JSON response for valid requests
6. **Reject Invalid Signature** — sets rejection metadata
7. **Return 401 Unauthorized** — JSON error for invalid signatures
8. **Error Trigger** → **Build Error Alert** → **Notify Security Team**

## Security Properties
- Uses `crypto.timingSafeEqual` to prevent timing oracle attacks
- Secret is read from `$env.WEBHOOK_SECRET`, never hardcoded
- Raw body is used for signature computation (not parsed JSON)
- `responseMode: responseNode` gives full control over HTTP status codes

## Anti-Patterns
- Comparing signatures with `===` instead of `timingSafeEqual`
- Storing `WEBHOOK_SECRET` as a plaintext node parameter
- Parsing the body before computing the HMAC (breaks signature)
- Returning 200 for rejected requests (hides security events from monitoring)
- Missing Error Trigger — a crypto failure silently accepts the request

## Environment Variables
| Variable | Description |
|---|---|
| `WEBHOOK_SECRET` | Shared secret used to compute the expected HMAC |
| `SLACK_SECURITY_CHANNEL` | Slack channel for security alerts |

## Usage
1. Import `workflow.json` into n8n
2. Set `WEBHOOK_SECRET` in your n8n environment
3. Configure your upstream service to sign requests:
   ```bash
   body='{"event":"deploy","ref":"main"}'
   sig="sha256=$(echo -n "$body" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" | awk '{print $2}')"
   curl -X POST https://your-n8n.com/webhook/secure-endpoint \
     -H "Content-Type: application/json" \
     -H "x-hub-signature-256: $sig" \
     -d "$body"
   ```

## Compatibility
This pattern is compatible with GitHub, GitLab, Stripe, and any service that supports HMAC-SHA256 webhook signatures. Adjust the header name (`x-hub-signature-256`) to match your provider.
