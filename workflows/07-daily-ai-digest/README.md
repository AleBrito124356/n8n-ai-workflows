# 07 — Daily AI Digest

Every morning at 07:00, the front page of Hacker News gets filtered for AI stories, ranked by an LLM editor, and delivered to your Telegram as a plain-text digest with one "why it matters" line per story.

## Flow

```
Schedule (07:00) -> Fetch Top Stories (HN API) -> Pick Story IDs (top 30)
    -> Fetch Story (one call per id) -> Curate Stories (keyword filter + sort)
    -> Summarize & Rank (llama-3.3-70b) -> Send Digest (Telegram)
```

## Nodes (7)

Two-stage filtering keeps quality up and tokens down:

1. **Code node** does the cheap part — regex keyword matching (`\bai\b`, `llm`, `gpt`, `nvidia`, `fine-tun`, ~20 patterns with word boundaries so "email" does not match "ai"), sorts by score, caps at 12 candidates. If fewer than 3 AI stories exist that day it falls back to the general front page rather than sending an empty digest.
2. **LLM** does the judgment part — picks up to 8, orders by relevance to someone building AI products, writes one concrete "why it matters" sentence each. The prompt forbids inventing stories or URLs and forbids markdown so Telegram never rejects the message.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Summarize & Rank | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |
| Telegram Bot | Send Digest | @BotFather -> `/newbot` |

The Hacker News Firebase API is public, keyless, and generous.

## Setup

1. Import `workflow.json`, attach both credentials.
2. In **Send Digest**, replace `YOUR_TELEGRAM_CHAT_ID` with your chat id (message your bot once, then read `message.chat.id` from `https://api.telegram.org/bot<TOKEN>/getUpdates`).
3. Adjust the cron in **Daily 07:00** to your timezone (n8n uses the instance timezone — set `GENERIC_TIMEZONE`).
4. Activate. Test by executing the workflow manually first.

## Sample output

```
AI Digest — 2026-07-17

1. Llama 4 fine-tuning now runs on a single 24GB GPU
Why it matters: Consumer-GPU fine-tuning removes the last cost excuse for custom models on private data.
Link: https://example.com/story

2. ...
```

## Customize

- Different sources: add HTTP nodes for RSS feeds or subreddit JSON, merge before **Curate Stories**.
- Different audience: rewrite one sentence in the system prompt ("for an AI engineer") — the ranking follows it.
- Email instead: replace the Telegram node with a Gmail *Send* node; keep the plain-text constraint.
