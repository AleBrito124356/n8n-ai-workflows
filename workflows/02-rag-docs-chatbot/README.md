# 02 — RAG Docs Chatbot (Google Drive + pgvector)

Q&A over your Google Drive documents. A nightly branch indexes Google Docs into Postgres/pgvector with NIM embeddings; a webhook branch answers questions with citations, grounded in the retrieved chunks.

## Flow

```
Ingestion (nightly 02:00):
Schedule -> List Drive Files -> Split Files -> Export Doc Text
        -> Chunk Text (1200 chars, 200 overlap) -> Embed Chunk (nv-embedqa-e5-v5)
        -> Build Insert SQL -> Store Embedding (Postgres upsert)

Query (POST /ask-docs):
Webhook -> Embed Question -> Prepare Search -> Search Chunks (cosine, top 5)
        -> Assemble Context -> Generate Answer (llama-3.3-70b) -> Format -> Respond
```

## Nodes (16)

Two independent branches live in one workflow — n8n supports multiple triggers. The ingestion branch upserts on `(doc_id, chunk_index)`, so re-runs update changed docs instead of duplicating them.

## Database schema

Run this once on a Postgres 15+ instance with pgvector:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id          bigserial PRIMARY KEY,
    doc_id      text NOT NULL,
    source      text NOT NULL,
    chunk_index int  NOT NULL,
    content     text NOT NULL,
    embedding   vector(1024) NOT NULL,
    UNIQUE (doc_id, chunk_index)
);

CREATE INDEX documents_embedding_idx
    ON documents USING hnsw (embedding vector_cosine_ops);
```

`nvidia/nv-embedqa-e5-v5` produces 1024-dimension vectors and distinguishes `passage` (indexing) from `query` (search) inputs — the workflow sets `input_type` correctly on each branch.

## Credentials

| Credential | Used by | Where to get it |
|---|---|---|
| NVIDIA NIM Header Auth | Embed Chunk, Embed Question, Generate Answer | [docs/nim-credential-setup.md](../../docs/nim-credential-setup.md) |
| Google Drive account | List Drive Files, Export Doc Text | n8n Google Drive OAuth2 credential (Google Cloud OAuth app) |
| Postgres pgvector | Store Embedding, Search Chunks | Your own instance — local Docker, Supabase, or Neon |

## Setup

1. Create the table above.
2. Import `workflow.json`, attach the three credentials.
3. In **List Drive Files**, replace `YOUR_DRIVE_FOLDER_ID` in the `q` query parameter with the folder ID from your Drive folder URL.
4. Run the ingestion branch once manually (execute the **Reindex Schedule** node), confirm rows land in `documents`.
5. Activate the workflow.

## Try it

```bash
curl -X POST https://your-n8n.example.com/webhook/ask-docs \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our refund policy for annual plans?"}'
```

Expected shape:

```json
{
  "answer": "Annual plans can be refunded within 30 days [1] ...",
  "sources": ["policies.gdoc", "billing-faq.gdoc"],
  "chunks_used": 5,
  "model": "meta/llama-3.3-70b-instruct"
}
```

## Notes and limits

- Insert SQL is built in a Code node with quote escaping because n8n's comma-separated query parameters cannot carry vector literals or free text safely. For a production system, move ingestion behind a parameterized API.
- Only Google Docs are indexed (they export cleanly to `text/plain`). PDFs need an extract step — see workflow 05 for the pattern.
- Chunking is character-based by design: predictable, dependency-free, good enough for prose. Swap in heading-aware chunking in **Chunk Text** if your docs are highly structured.
