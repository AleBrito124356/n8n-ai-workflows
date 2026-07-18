# 08 — Webhook Agent with Tools

"Agent as API": a generic REST endpoint that wraps an n8n LangChain agent with a calculator, a live exchange-rate tool, and per-session memory. POST a message, get a grounded answer. Use it as the starting skeleton for any agent endpoint.

## Flow

```
Agent Webhook (POST /agent) -> AI Agent -> Respond
                                |- NIM Chat Model (llama-3.3-70b)
                                |- Session Memory (keyed by body.session_id)
                                |- Calculator
                                |- Exchange Rate Tool (Frankfurter API, no key)
```

## Nodes (7)

The system prompt is written for machine callers: no greetings, no filler, answer under 150 words, state assumptions explicitly, and *always* use the calculator for multi-step arithmetic — the single most common failure mode of raw LLM endpoints.

Memory is keyed by `session_id` from the request body, so each caller (or conversation) gets isolated context across requests. Omit `session_id` and you share the `default` session.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM API | NIM Chat Model | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |

Frankfurter (exchange rates, ECB data) is keyless.

## Setup

Import, attach the NIM credential, activate. The endpoint is live at `/webhook/agent`.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/agent \
  -H "Content-Type: application/json" \
  -d '{"message": "If I earn 3200 USD and rent is 40% of that, how much is the rent in EUR?", "session_id": "user-42"}'
```

Response:

```json
{
  "reply": "Rent is 1280 USD (40% of 3200). At the current rate of about 0.92 EUR/USD, that is roughly 1178 EUR.",
  "session_id": "user-42"
}
```

Follow-up in the same session — "and per week?" — works because of the memory node.

## Customize

- Real production hardening: put the webhook behind n8n's header-auth webhook option, and add a Code node that rejects bodies without `message`.
- More tools: any `toolHttpRequest` with a clear description, or a `toolWorkflow` pointing at another n8n workflow — that pattern turns every workflow you own into a callable tool.
- Streaming: n8n webhooks respond once; for token streaming you want a custom endpoint instead (see the [nim-free-api-quickstarts](https://github.com/AleBrito124356/nim-free-api-quickstarts) repo).
