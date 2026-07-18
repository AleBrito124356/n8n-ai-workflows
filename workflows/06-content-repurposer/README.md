# 06 — Content Repurposer

One article in, three channel-native formats out: a LinkedIn post, an X thread (as an array of tweets), and a newsletter blurb with a subject line. Three parallel prompts, each written for its channel's actual constraints.

## Flow

```
Article Webhook (POST /repurpose) -> Extract Article -> LinkedIn Post   \
                                                     -> X Thread        -> Merge -> Package -> Respond
                                                     -> Newsletter Blurb/
```

## Nodes (8)

The three LLM calls run in parallel (fan-out from **Extract Article**, fan-in at **Merge Formats**), so total latency is one call, not three. Each prompt encodes channel rules that generic "write me a post" prompts miss:

- **LinkedIn**: the first line must survive the "see more" fold; max 3 hashtags; ends with a question.
- **X**: tweet 1 leads with the most surprising number, never announces "a thread"; hard 260-char ceiling; tweets separated by `---` so the Code node can split them reliably.
- **Newsletter**: 40-70 words, subject line under 55 chars, ends with what the reader can *do* after clicking.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | all three LLM nodes | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |

## Setup

Import, attach the NIM credential to the three HTTP nodes, activate. That is all — no other services involved.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/repurpose \
  -H "Content-Type: application/json" \
  -d '{"title": "We cut our LLM bill 60% with caching", "audience": "engineering leads", "article": "Full article text here..."}'
```

Response shape:

```json
{
  "source_title": "We cut our LLM bill 60% with caching",
  "linkedin_post": "Our LLM bill dropped 60% last quarter...",
  "x_thread": ["We cut our LLM bill 60%. Here is the...", "...", "..."],
  "newsletter": { "subject": "The caching trick that cut our AI bill", "blurb": "..." }
}
```

## Customize

- Brand voice: add a paragraph of voice rules to each system prompt — or accept a `voice` field in the request body and interpolate it.
- More formats: copy any HTTP node, write its prompt, raise `numberInputs` on **Merge Formats**, and read the extra index in **Package Outputs**.
- Auto-publish: chain the outputs into Buffer/Typefully/LinkedIn API nodes; this template deliberately stops at "ready to paste" so a human approves copy.
