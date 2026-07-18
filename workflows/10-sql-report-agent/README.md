# 10 — SQL Report Agent

Ask a business question in plain language; get back the SQL that was run, the row count, and a 150-word executive summary. The generated SQL passes through a deterministic guard before it ever touches Postgres.

## Flow

```
Report Webhook (POST /sql-report) -> Write SQL (llama-3.3-70b, temp 0)
    -> Sanitize SQL -> SQL Safe? -> yes: Run Query (Postgres) -> Prepare Results
                                          -> Executive Summary -> Format Report -> Respond
                                 -> no:  Respond (with the refusal reason)
```

## Nodes (9)

The guard in **Sanitize SQL** is code, not prompting:

- strips markdown fences and trailing semicolons
- rejects anything that is not a single `SELECT`/`WITH` statement
- deny-list on `INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|GRANT|REVOKE|TRUNCATE|COPY|CALL|VACUUM|MERGE|SET|RESET`
- appends `LIMIT 200` when the model forgot one

Defense in depth still applies: **connect this node to a read-only database role.** The guard stops accidents; the role stops everything else.

The schema the model sees lives in the **Write SQL** system prompt — a demo e-commerce schema (`customers`, `products`, `orders`, `order_items`) with business rules included ("revenue means paid or shipped orders"). Replace it with your schema and your definitions; the definitions matter more than the DDL.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Write SQL, Executive Summary | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |
| Postgres reporting (read-only user) | Run Query | `CREATE ROLE reporter LOGIN PASSWORD '...'; GRANT SELECT ON ALL TABLES IN SCHEMA public TO reporter;` |

## Setup

1. Create the read-only role above and a credential using it.
2. Import `workflow.json`, attach credentials.
3. Paste your real schema + metric definitions into the **Write SQL** system prompt.
4. Activate.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/sql-report \
  -H "Content-Type: application/json" \
  -d '{"question": "Which product category made the most revenue last quarter?"}'
```

Response:

```json
{
  "ok": true,
  "question": "Which product category made the most revenue last quarter?",
  "sql": "SELECT p.category, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue ...",
  "row_count": 6,
  "summary": "Electronics led last quarter with $412K in revenue, roughly double the next category..."
}
```

A blocked query returns `{"ok": false, "error": "Generated SQL contains a forbidden keyword: delete", ...}`.

## Customize

- Chart output: feed `rows_json` into a Code node that renders a QuickChart URL and include it in the response.
- Slack bot: swap the webhook trigger for a Slack trigger and post the summary back to the channel.
