# 04 — Lead Enrichment

A form webhook takes `{name, email, website}`, scrapes the company site, has the LLM build a qualification profile with a 0-100 fit score, appends the row to a Google Sheets CRM, and pings sales when the lead is hot.

## Flow

```
Lead Webhook (POST /new-lead) -> Fetch Website (15s timeout, never errors)
    -> Clean Website Text (strip tags, 6000 chars) -> Profile Company (llama-3.3-70b)
    -> Parse Profile -> Append to CRM (Google Sheets) -> Hot Lead? (score >= 70)
        yes -> Notify Sales -> Respond
        no  -> Respond
```

## Nodes (9)

The scrape is deliberately dependency-free: one HTTP request plus regex tag-stripping in a Code node. `neverError` is on, so an unreachable site does not kill the run — the prompt tells the model to infer what it can from the domain alone and the score reflects the missing data.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Profile Company | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |
| Google Sheets account | Append to CRM | n8n Google Sheets OAuth2 credential |

## Setup

1. Create a Google Sheet with a tab named `Leads` and this header row: `Name, Email, Website, Industry, Company size, What they do, Pain points, Talking points, Fit score, Fit reason, Enriched at`.
2. Import `workflow.json`, attach credentials, and put your spreadsheet ID (from its URL) into **Append to CRM**.
3. Replace the placeholder URL in **Notify Sales** with your alert webhook.
4. The fit score is defined in the **Profile Company** system prompt as fit for "a B2B automation/AI consulting offer" — rewrite that sentence to describe *your* ideal customer before trusting the scores.
5. Activate, then point your website form (or Typeform/Tally webhook) at `/webhook/new-lead`.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/new-lead \
  -H "Content-Type: application/json" \
  -d '{"name": "Ada Lovelace", "email": "ada@acme-logistics.example", "website": "acme-logistics.example"}'
```

Response:

```json
{ "received": true, "fit_score": 78, "industry": "logistics", "hot_lead": true }
```

## Customize

- Threshold: the 70 cutoff lives in the **Hot Lead?** IF node.
- Deeper scrape: fetch `/about` and `/pricing` too, concatenate in **Clean Website Text**.
- CRM: swap the Sheets node for HubSpot/Airtable — everything upstream stays identical.
