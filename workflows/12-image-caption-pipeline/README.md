# 12 — Image Caption Pipeline

POST an image URL; get accessibility alt-text (hard 125-char cap), a social caption, and hashtags — from NVIDIA's hosted `meta/llama-3.2-90b-vision-instruct`, in one call.

## Flow

```
Image Webhook (POST /caption-image) -> Valid URL? -> yes: Caption Image (vision model)
                                                          -> Parse Captions -> Respond
                                                  -> no:  Reject Input -> Respond
```

## Nodes (6)

The vision call is a plain HTTP Request node using OpenAI-style multimodal messages: a `text` part with the instruction and an `image_url` part with the URL. The prompt separates the two jobs cleanly — alt-text is *factual* ("describe only what is visible, no 'image of' prefix, no mood interpretation"), the caption is *editorial*. **Parse Captions** enforces the 125-character alt limit in code and normalizes hashtags, because accessibility rules should not depend on model obedience.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Caption Image | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |

## Setup

Import, attach the NIM credential, activate. Done.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/caption-image \
  -H "Content-Type: application/json" \
  -d '{"image_url": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Panama_Canal_Miraflores_Locks.jpg"}'
```

Response:

```json
{
  "ok": true,
  "image_url": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Panama_Canal_Miraflores_Locks.jpg",
  "alt_text": "Cargo ship passing through the Miraflores Locks of the Panama Canal under a cloudy sky",
  "caption": "A hundred years on, the Miraflores Locks still lift 14,000 ships a year between two oceans.",
  "hashtags": ["#PanamaCanal", "#Engineering", "#Maritime"],
  "model": "meta/llama-3.2-90b-vision-instruct"
}
```

A missing or non-HTTP `image_url` returns `{"ok": false, "error": "Body must include \"image_url\"..."}`.

## Customize

- Private images: the NIM endpoint must be able to fetch the URL. For local files, base64-encode and embed as a `data:` URL in the `image_url` field (NIM accepts data URLs up to a few MB).
- Batch mode: wrap this webhook in another workflow that loops a list of URLs through it, or convert the webhook to accept an array and use *Split Out*.
- Product photos: add your product vocabulary to the text prompt ("use the term 'sneaker', never 'shoe'") for consistent e-commerce alt-text.
