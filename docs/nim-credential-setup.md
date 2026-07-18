# NVIDIA NIM credential setup for n8n

All 12 workflows call NVIDIA's hosted NIM endpoint, which is OpenAI-API-compatible and has a free tier. You need **one API key** and, depending on the workflow, one or both of **two n8n credentials** built from it.

## 1. Get the free API key (about 2 minutes)

1. Go to [build.nvidia.com](https://build.nvidia.com) and sign up (email only, no credit card).
2. Open any model page — for example `meta/llama-3.3-70b-instruct`.
3. Click **Get API Key** and copy the key. It starts with `nvapi-`.

New accounts get free credits, enough for serious experimentation with every workflow in this repo.

## 2. Credential A — "NVIDIA NIM API" (OpenAI type)

Used by the LangChain nodes (`AI Agent`, `Basic LLM Chain`, `NIM Chat Model`) in workflows **01, 03, 08**.

1. In n8n: **Credentials -> Add credential -> OpenAI**.
2. Name it `NVIDIA NIM API`.
3. **API Key**: your `nvapi-XXXXXXXXXXXXXXXXXXXXXXXX` key.
4. **Base URL**: `https://integrate.api.nvidia.com/v1` — this is the whole trick. The standard OpenAI credential works unchanged against NIM once the base URL points there.
5. Save. (The chat-model nodes in this repo also set `baseURL` in their options, so either place works; setting it in the credential keeps future nodes correct by default.)

## 3. Credential B — "NVIDIA NIM Header Auth" (Header Auth type)

Used by the raw HTTP Request nodes that call `/chat/completions` and `/embeddings` directly in workflows **02, 04, 05, 06, 07, 09, 10, 11, 12**.

1. In n8n: **Credentials -> Add credential -> Header Auth**.
2. Name it `NVIDIA NIM Header Auth`.
3. **Name** field: `Authorization`
4. **Value** field: `Bearer nvapi-XXXXXXXXXXXXXXXXXXXXXXXX` (the word `Bearer`, a space, then your key).
5. Save.

## 4. Attach after import

Imported workflows reference credentials by placeholder IDs. Open each workflow, click every node with a credential warning, and pick the credential you just created from the dropdown. n8n remembers the mapping per node from then on.

## Models used in this repo

| Model | Purpose | Workflows |
|---|---|---|
| `meta/llama-3.3-70b-instruct` | chat, agents, classification, SQL, summaries | all except 12 |
| `nvidia/nv-embedqa-e5-v5` | embeddings (1024-dim, passage/query aware) | 02 |
| `meta/llama-3.2-90b-vision-instruct` | image understanding | 12 |

Swap any chat model by editing the `model` field in the node — the [NIM catalog](https://build.nvidia.com) lists every available id.

## Troubleshooting

- **401 Unauthorized**: the header value must be `Bearer nvapi-...` — a missing `Bearer ` prefix is the most common mistake in Credential B.
- **404 model not found**: model ids are exact strings including the vendor prefix (`meta/`, `nvidia/`). Copy them from the catalog page.
- **429 / quota errors**: you burned the free credits; the account page at build.nvidia.com shows remaining credits.
- **LangChain node says "Invalid URL"**: the Base URL must not have a trailing slash after `/v1`.
- **Timeouts on vision calls**: the 90B vision model is slower; workflow 12 sets a 60s timeout on that node already.
