# 09 — Support Ticket Router

Incoming tickets get sentiment, intent, and urgency analysis in one LLM call, then route to the right team's handoff endpoint — with a complete, ready-to-send first reply attached so the agent edits instead of drafting.

## Flow

```
Ticket Webhook (POST /support-ticket) -> Analyze Ticket (llama-3.3-70b)
    -> Parse Analysis -> Route by Intent -> Handoff Billing    \
                                         -> Handoff Technical  |-> Respond
                                         -> Handoff Account    |
                                         -> Handoff General    /
```

## Nodes (9)

One LLM call returns everything (`sentiment`, `intent`, `urgency`, `summary`, `suggested_reply`) as a single JSON object — cheaper and more consistent than separate classification calls. **Parse Analysis** then clamps every enum to its allowed set, so a creative model answer like `"very negative"` degrades safely to `neutral` routing instead of crashing the switch.

The suggested reply prompt is opinionated: acknowledge the specific issue in the customer's own terms, one concrete next step, a realistic expectation, `[CUSTOMER NAME]` placeholder, no corporate filler. That is the difference between a draft an agent sends and a draft an agent deletes.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Analyze Ticket | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |

The four handoff nodes POST to placeholder URLs — point them at whatever receives tickets on each team: a helpdesk API, a Slack webhook per channel, another n8n workflow.

## Setup

1. Import `workflow.json`, attach the NIM credential.
2. Replace the four `https://your-helpdesk.example.com/api/handoff/...` URLs.
3. Activate, then point your ticket form or helpdesk webhook at `/webhook/support-ticket`.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/support-ticket \
  -H "Content-Type: application/json" \
  -d '{"ticket_id": "T-1042", "customer_email": "sam@example.com", "subject": "Charged twice this month", "message": "I see two charges of $49 on my card for July. Please fix this today, I am filing a chargeback tomorrow otherwise."}'
```

Response:

```json
{
  "ticket_id": "T-1042",
  "routed_to": "billing",
  "urgency": "high",
  "sentiment": "negative",
  "summary": "Customer was double-charged $49 in July and threatens a chargeback within a day."
}
```

The billing team's endpoint simultaneously receives the full payload including `suggested_reply`.

## Customize

- Teams: edit the switch rules and add/remove handoff nodes; keep the enum list in the prompt, the parser clamp, and the switch in sync.
- SLA escalation: after **Parse Analysis**, branch on `urgency == "high"` into a paging webhook in parallel with the team handoff.
