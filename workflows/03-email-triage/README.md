# 03 — Email Triage

Every unread email gets classified as `urgent`, `support`, `sales`, or `spam`, labeled in Gmail, and — when urgent — pushed to a Slack-style webhook with the reason and a suggested next action.

## Flow

```
Gmail Trigger (poll 1/min) -> Prepare Email -> Classify Email (LLM chain)
                                                |- NIM Chat Model
                                                |- Category Parser (structured output)
        -> Route by Category -> Label Urgent -> Notify Team
                             -> Label Support
                             -> Label Sales
                             -> Label Spam
```

## Nodes (11)

The interesting part is the classification stack: a **Basic LLM Chain** with a **Structured Output Parser** attached, so the category arrives as a validated object (`output.category`, `output.confidence`, `output.reason`, `output.suggested_action`) instead of free text you have to regex apart. The prompt defines each category with concrete boundaries and a tiebreak rule (urgent vs support), which is what keeps a 70B model consistent.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| Gmail account | Gmail Trigger, all four Label nodes | n8n Gmail OAuth2 credential |
| NVIDIA NIM API | NIM Chat Model | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |

The notification webhook needs no credential — paste your Slack incoming-webhook URL (or any endpoint accepting `{"text": "..."}`) into the **Notify Team** node.

## Setup

1. In Gmail, create four labels (for example `AI/Urgent`, `AI/Support`, `AI/Sales`, `AI/Spam`).
2. Get their IDs: in n8n, add a temporary Gmail node with the *Label -> Get Many* operation, run it, and copy the `Label_...` ids — or call `https://gmail.googleapis.com/gmail/v1/users/me/labels`.
3. Import `workflow.json`, attach credentials.
4. Replace `REPLACE_WITH_LABEL_ID_*` in the four Label nodes with your real label IDs.
5. Replace the placeholder URL in **Notify Team** with your alert webhook.
6. Activate. The trigger polls once per minute for unread mail outside Promotions.

## What a notification looks like

```
[URGENT EMAIL] From: cliente@example.com
Subject: Production site down since 09:40
Reason: Reports an active outage affecting all users.
Suggested action: Acknowledge within the hour and escalate to on-call.
```

## Customize

- Different taxonomy: edit the category list in **Classify Email** and mirror the change in the parser schema and switch rules. Keep the definitions concrete — the model follows examples, not vibes.
- Auto-archive spam: add a Gmail *Remove label* (INBOX) node after **Label Spam**.
- Confidence gate: insert an IF node after **Classify Email** that routes anything under `output.confidence < 0.6` to a "review" label instead of acting on it.
