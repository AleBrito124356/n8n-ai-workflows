# 05 — Invoice Extraction

PDF invoices arriving by email become validated rows in an accounting sheet. Extraction failures and inconsistent totals go to a review alert instead of silently polluting your books.

## Flow

```
Gmail Trigger (has:attachment filename:pdf) -> Has PDF? -> Extract PDF Text
    -> Prepare Invoice Text -> Extract Fields (llama-3.3-70b, temperature 0)
    -> Parse & Validate -> Valid? -> yes: Append to Ledger (Google Sheets)
                                  -> no:  Alert Failed Extraction (webhook)
```

## Nodes (9)

Validation is the point of this template. The Code node checks, deterministically, what the LLM cannot be trusted to check about itself:

- required fields present (vendor, invoice number, total)
- `subtotal + tax == total` within 0.02
- line items sum to the subtotal within 0.02

Anything that fails goes down the alert path with the exact list of problems, so a human fixes five invoices a month instead of auditing five hundred.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| Gmail account | Gmail Trigger | n8n Gmail OAuth2 credential |
| NVIDIA NIM Header Auth | Extract Fields | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |
| Google Sheets account | Append to Ledger | n8n Google Sheets OAuth2 credential |

## Setup

1. Create a sheet with a tab `Invoices` and header: `Vendor, Invoice number, Invoice date, Due date, Currency, Subtotal, Tax, Total, Line items, Source email, Processed at`.
2. Import `workflow.json`, attach credentials, set your spreadsheet ID in **Append to Ledger**.
3. Replace the placeholder URL in **Alert Failed Extraction** with your alert webhook.
4. Optionally narrow the Gmail query (e.g. `from:facturas@ has:attachment filename:pdf is:unread`) in the trigger so it only sees invoice traffic.
5. Activate.

## Output row example

| Vendor | Invoice number | Total | Line items |
|---|---|---|---|
| Cloud Hosting SA | INV-2026-0117 | 342.40 | `[{"description":"Compute","quantity":1,...}]` |

## Limits

- Scanned (image-only) PDFs have no text layer; the workflow detects this and routes to the alert path with a clear message. Add an OCR step (e.g. a vision model call like workflow 12) if you receive scans.
- Multi-currency ledgers: the model reports the invoice currency; conversion is intentionally out of scope.
