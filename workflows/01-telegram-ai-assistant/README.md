# 01 — Telegram AI Assistant

A Telegram bot with an LLM agent brain, per-chat conversation memory, and two live tools (weather and Wikipedia). Message it like a person; it answers like one.

## Flow

```
Telegram Trigger -> Extract Message -> AI Agent -> Send Reply
                                        |- NIM Chat Model (llama-3.3-70b)
                                        |- Chat Memory (per chat_id, last 10 turns)
                                        |- Weather Tool (Open-Meteo, no key needed)
                                        |- Wikipedia Tool (REST summary API, no key needed)
```

## Nodes (8)

| Node | Type | Purpose |
|---|---|---|
| Telegram Trigger | `telegramTrigger` | Fires on every incoming message |
| Extract Message | `set` | Pulls `text`, `chat_id`, `first_name` out of the update |
| AI Agent | `@n8n/n8n-nodes-langchain.agent` | Decides between answering directly and calling tools |
| NIM Chat Model | `lmChatOpenAi` | `meta/llama-3.3-70b-instruct` via NIM's OpenAI-compatible endpoint |
| Chat Memory | `memoryBufferWindow` | Keyed by `chat_id`, so each chat has its own history |
| Weather Tool | `toolHttpRequest` | Open-Meteo current conditions; the model supplies lat/lon |
| Wikipedia Tool | `toolHttpRequest` | Lead-paragraph summaries for factual questions |
| Send Reply | `telegram` | Sends the agent's answer back to the same chat |

## Credentials

| Credential | Type | Where to get it |
|---|---|---|
| Telegram Bot | Telegram API | Telegram -> @BotFather -> `/newbot` -> copy token |
| NVIDIA NIM API | OpenAI API | See [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) — base URL must be `https://integrate.api.nvidia.com/v1` |

Both tools (Open-Meteo, Wikipedia) are public APIs and need no keys.

## Setup

1. Import `workflow.json` (paste into the n8n canvas or use `scripts/import_workflows.py`).
2. Open **Telegram Trigger** and **Send Reply**, select your Telegram credential.
3. Open **NIM Chat Model**, select your NVIDIA NIM credential (OpenAI type, NIM base URL).
4. Activate the workflow. n8n registers the Telegram webhook automatically — your n8n instance must be reachable over HTTPS (use the n8n tunnel or a public URL for local testing).
5. Message your bot.

## Try it

- "what's the weather in Panama City right now?" — triggers the weather tool.
- "who built the Panama Canal?" — triggers the Wikipedia tool.
- "and how long did that take?" — answered from memory + context of the previous turn.

## Customize

- Swap the model: change `model` in **NIM Chat Model** to any NIM chat model id.
- Add a tool: drop in another `toolHttpRequest` node, write a one-sentence `toolDescription` that says when to use it and what the placeholders mean, connect it to the agent.
- Longer memory: raise `contextWindowLength` in **Chat Memory** (each extra turn costs tokens on every request).
