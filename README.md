# n8n-ai-workflows

12 importable n8n workflow templates for AI automation — Telegram assistants, RAG chatbots, email triage, invoice extraction, lead enrichment — wired for free NVIDIA NIM endpoints.

![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![n8n](https://img.shields.io/badge/n8n-1.x-orange)
![NVIDIA NIM](https://img.shields.io/badge/NVIDIA%20NIM-free%20tier-76B900)

## Why

Most published n8n AI templates are toys: a chat trigger, an OpenAI node, done. The moment you need validation, routing, deduplication, or a webhook response with an actual contract, you are on your own. And they all assume a paid OpenAI key.

These 12 workflows are the version I wanted to find: complete pipelines with error paths, deterministic guards around the LLM (SQL deny-lists, totals checks, enum clamping, alt-text length enforcement in code — not in prompts), production-quality prompts, and per-workflow READMEs that tell you exactly which credentials to create and what the request/response looks like. Every LLM call runs against NVIDIA NIM's OpenAI-compatible endpoint, which has a free tier — you can import, test, and run all 12 without a paid API key anywhere.

n8n itself, in two lines: a source-available workflow automation tool (self-host with Docker or use n8n Cloud) where workflows are graphs of nodes — triggers, transforms, integrations — stored as JSON. That JSON is what ships in this repo.

## Architecture

Every workflow follows the same discipline: deterministic code around a well-prompted model.

```mermaid
flowchart LR
    subgraph T[Triggers]
        TG[Telegram]
        GM[Gmail]
        WH[Webhook]
        SC[Schedule]
    end
    subgraph W[n8n workflow]
        P[Pre-process<br/>Code / Set] --> L[LLM step<br/>Agent or HTTP]
        L --> V[Validate + Route<br/>Code / IF / Switch]
    end
    subgraph N[NVIDIA NIM — free tier]
        M1[llama-3.3-70b-instruct]
        M2[nv-embedqa-e5-v5]
        M3[llama-3.2-90b-vision]
    end
    T --> P
    L <--> N
    V --> A1[Telegram reply]
    V --> A2[Gmail labels]
    V --> A3[Google Sheets]
    V --> A4[Postgres]
    V --> A5[Alert webhook]
    V --> A6[HTTP response]
```

The LLM never touches a side effect directly. Parsing is defensive everywhere (fence-stripping, `JSON.parse` with fallbacks, enum clamping), and anything safety-relevant — SQL keywords, invoice arithmetic, alt-text limits — is enforced in Code nodes where a creative model answer cannot bypass it.

## The workflows

| # | Workflow | Trigger | What it automates | Nodes |
|---|---|---|---|---|
| 01 | [Telegram AI Assistant](workflows/01-telegram-ai-assistant/) | Telegram | Tool-using assistant with per-chat memory (weather + Wikipedia) | 8 |
| 02 | [RAG Docs Chatbot](workflows/02-rag-docs-chatbot/) | Webhook + Schedule | Q&A over Google Drive docs, embeddings in Postgres/pgvector | 16 |
| 03 | [Email Triage](workflows/03-email-triage/) | Gmail | urgent/support/sales/spam classification, labels, urgent alerts | 11 |
| 04 | [Lead Enrichment](workflows/04-lead-enrichment/) | Webhook | Form lead -> site scrape -> profile + fit score -> Sheets CRM | 9 |
| 05 | [Invoice Extraction](workflows/05-invoice-extraction/) | Gmail | PDF invoice -> validated JSON -> ledger, failures to review | 9 |
| 06 | [Content Repurposer](workflows/06-content-repurposer/) | Webhook | Article -> LinkedIn post + X thread + newsletter blurb, in parallel | 8 |
| 07 | [Daily AI Digest](workflows/07-daily-ai-digest/) | Schedule | HN AI stories filtered, ranked, delivered to Telegram at 07:00 | 7 |
| 08 | [Webhook Agent with Tools](workflows/08-webhook-agent-with-tools/) | Webhook | Agent-as-API: calculator + live FX tool + session memory | 7 |
| 09 | [Support Ticket Router](workflows/09-support-ticket-router/) | Webhook | Sentiment + intent -> per-team handoff with a ready reply draft | 9 |
| 10 | [SQL Report Agent](workflows/10-sql-report-agent/) | Webhook | Question -> guarded SELECT -> Postgres -> executive summary | 9 |
| 11 | [Error Log Summarizer](workflows/11-error-log-summarizer/) | Webhook | Dedupe error batches -> root-cause hypothesis -> one alert | 7 |
| 12 | [Image Caption Pipeline](workflows/12-image-caption-pipeline/) | Webhook | Image URL -> alt-text + social caption via NIM vision model | 6 |

## Quickstart

```bash
git clone https://github.com/AleBrito124356/n8n-ai-workflows.git
cd n8n-ai-workflows
pip install -r requirements.txt      # only needed for the helper scripts
cp .env.example .env                 # fill in what you use
```

**Get the free NVIDIA API key** (2 minutes): sign up at [build.nvidia.com](https://build.nvidia.com), open any model page, click **Get API Key**, copy the key starting with `nvapi-`. Free credits included, no credit card. Full credential walkthrough: [docs/nim-credential-setup.md](docs/nim-credential-setup.md).

**Run n8n** if you do not have it yet:

```bash
docker run -it --rm -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
```

## Importing the workflows

Three options, pick one:

1. **UI paste** — open a `workflow.json`, copy all, and paste (Ctrl+V) straight onto a blank n8n canvas. Fastest for trying a single template.
2. **CLI** (self-hosted) — `n8n import:workflow --input=workflows/08-webhook-agent-with-tools/workflow.json`
3. **REST API, all at once**:

```bash
python scripts/import_workflows.py            # imports all 12
python scripts/import_workflows.py --only 01 08
```

Expected output:

```
OK    01-telegram-ai-assistant  ->  workflow id kX3v...
OK    02-rag-docs-chatbot       ->  workflow id mR8w...
...
12/12 workflows imported
```

Before importing anything, `python scripts/validate_workflows.py` sanity-checks every JSON (structure, node fields, connection integrity, trigger presence) — the same check runs fine in CI.

## The one credential everything needs

Create a single **OpenAI-type credential pointed at NIM** and the LangChain nodes work as if NIM were OpenAI:

- API Key: `nvapi-XXXXXXXXXXXXXXXXXXXXXXXX` (your real key)
- Base URL: `https://integrate.api.nvidia.com/v1`

Workflows that call NIM over raw HTTP additionally use a Header Auth credential (`Authorization: Bearer nvapi-...`). Both are covered step-by-step, with troubleshooting, in [docs/nim-credential-setup.md](docs/nim-credential-setup.md). Other credentials (Telegram, Gmail, Google Sheets/Drive, Postgres) are listed per workflow in each folder's README.

## Adapting the templates

- **Swap the model**: every chat call uses `meta/llama-3.3-70b-instruct` by default; change the `model` field in the chat-model or HTTP node to any id from the NIM catalog. Nothing else moves.
- **Change the prompts**: system prompts live inside the nodes and are written to be edited — each states its output contract explicitly (exact JSON keys, formats, limits). Keep the contract stable and downstream parsing keeps working.
- **Keep the guard pattern**: when you extend a workflow, keep validation in Code/IF nodes rather than asking the model to police itself. The templates show the pattern for SQL, arithmetic, enums, and length limits.
- **Placeholders to replace**: anything spelled `REPLACE_WITH_...`, `YOUR_...`, or `your-*.example.com` is yours to fill. Grep for them after import.

## Project structure

```
n8n-ai-workflows/
├── README.md
├── LICENSE
├── .env.example
├── requirements.txt
├── docs/
│   └── nim-credential-setup.md
├── scripts/
│   ├── import_workflows.py      # bulk import via the n8n REST API
│   └── validate_workflows.py    # structural checks, CI-friendly
└── workflows/
    ├── 01-telegram-ai-assistant/
    │   ├── workflow.json
    │   └── README.md
    ├── 02-rag-docs-chatbot/
    │   └── ...
    └── ... (12 total, one folder each)
```

## Related projects

- [telegram-ai-agents](https://github.com/AleBrito124356/telegram-ai-agents) — the same Telegram assistant ideas as pure Python bots: tools + memory, talk-to-your-PDFs RAG, and a vision bot.
- [rag-blueprints](https://github.com/AleBrito124356/rag-blueprints) — 8 RAG architectures beyond workflow 02: hybrid search, reranking, HyDE, evaluation — each runnable standalone.
- [structured-extraction-agents](https://github.com/AleBrito124356/structured-extraction-agents) — the invoice-extraction problem taken seriously: Pydantic schemas, self-repair loops, confidence scoring, FastAPI endpoint.
- [nim-free-api-quickstarts](https://github.com/AleBrito124356/nim-free-api-quickstarts) — minimal copy-paste examples for every NIM capability used here: chat, streaming, vision, embeddings, function calling.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Alejandro Brito.
