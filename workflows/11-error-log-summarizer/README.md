# 11 — Error Log Summarizer

POST a batch of raw errors; get deduplication, a root-cause hypothesis from an LLM acting as senior SRE, and a single readable alert — instead of 200 identical pages.

## Flow

```
Errors Webhook (POST /error-batch) -> Dedupe & Fingerprint (code)
    -> Above Threshold? -> yes: Root Cause Analysis (llama-3.3-70b)
                                 -> Format Alert -> Send Alert (webhook) -> Respond
                        -> no:  Respond (received, below threshold)
```

## Nodes (7)

Deduplication happens in code, before any tokens are spent. The fingerprint normalizes messages — lowercase, hex addresses to `<hex>`, UUIDs to `<uuid>`, all numbers to `<n>` — so `timeout after 4013ms on request 7f3a...` and `timeout after 5099ms on request 99c1...` collapse into one group with `count: 2`. Only the top 10 groups (with one sample message and 8 stack frames each) go to the model.

The RCA prompt forces a choice: *one* most likely root cause explaining the highest-count groups together, not a list of five maybes — and instructs the model to say when evidence is thin rather than invent specifics.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Root Cause Analysis | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |

Paste your alert webhook URL into **Send Alert**.

## Request format

```bash
curl -X POST https://your-n8n.example.com/webhook/error-batch \
  -H "Content-Type: application/json" \
  -d '{
    "service": "payments-api",
    "alert_threshold": 5,
    "errors": [
      {"message": "ECONNREFUSED 10.0.3.17:5432", "level": "error", "timestamp": "2026-07-17T09:41:02Z", "stack": "at Pool.connect ..."},
      {"message": "ECONNREFUSED 10.0.3.17:5432", "level": "error", "timestamp": "2026-07-17T09:41:05Z"},
      {"message": "query timeout after 30000ms", "level": "error", "timestamp": "2026-07-17T09:41:20Z"}
    ]
  }'
```

`alert_threshold` is optional (default 5): batches with fewer total errors are acknowledged but not analyzed, so a single flaky retry never wakes anyone up.

## Alert example

```
[HIGH] Database connectivity failure in payments-api
Service: payments-api — 47 errors, 3 unique
Hypothesis: The Postgres instance at 10.0.3.17 became unreachable around 09:41; connection refusals and query timeouts share the same window, pointing to the database rather than the app.
Likely component: database connection pool
First action: Check Postgres process and network path to 10.0.3.17:5432.
Top groups:
  31x ECONNREFUSED 10.0.3.17:5432
  12x query timeout after 30000ms
  4x pool exhausted
```

## Customize

- Ship from your app: a log-shipper sidecar, a Sentry webhook transform, or a cron that tails and batches — anything that can POST JSON.
- Severity routing: branch on `severity` after **Format Alert** to page for `critical` and post to a channel otherwise.
