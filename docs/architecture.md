# Architecture and Design Choices

```
Staff question (Streamlit chat)
   |
   v
1. Input guardrails (regex, no LLM) -- injection / system-prompt / passenger-data / other airline --> fixed refusal
   |
   v
2. Router (LLM) -- out of scope --> fixed polite refusal
   |  rewrites follow-ups into a standalone question using the last 5 turns
   v
3. Retriever: Chroma (cosine) + local bge-small embeddings, top-k = 5
   |  keep only chunks with relevance >= threshold (0.57)
   +-- none left --> "I don't know, please call your supervisor" + create_ticket
   v
4. Generator (LLM bound to create_ticket tool)
   |  system prompt + last 5 turns + <context> chunks tagged with cite + authority
   |  model may call create_ticket (conflict / exception / uncertain)
   v
5. Output validation (Python)
   |  - every [doc, p.N] citation must match a retrieved chunk
   |  - every fee/limit (Rs., kg, cm, Wh, hours, days...) must appear WITH THE SAME UNIT
   |    in the retrieved text, or in the question
   |  - fail --> answer blocked --> IDK + ticket
   |  - "CONFLICT" or IDK without a ticket --> ticket auto-created
   v
Answer + citations + ticket ID + expandable "Retrieved chunks" panel (scores, authority, section)
```

## Why these choices

| Decision | Choice | Reason |
|---|---|---|
| Framework | LangChain (core, text-splitters, chroma, `init_chat_model`, `@tool`) | One env var swaps the LLM provider; standard tool-calling interface |
| Vector DB | Chroma, local, persistent, cosine space | Zero setup; cosine gives a 0-1 relevance score usable as a threshold |
| Embeddings | `BAAI/bge-small-en-v1.5` via FastEmbed (ONNX, CPU) | Free, no API key, good retrieval quality for its size, ~70 MB |
| LLM | Configurable (`LLM_PROVIDER`, `LLM_MODEL`); default `anthropic:claude-sonnet-5-5` | Requirement: model configurable by env var |
| Chunking | 650 tokens, 100 overlap, recursive splitter (paragraph > line > sentence) | See below |
| Guardrails | Layered: regex pre-filter, prompt rules, Python post-validation | Prompt-only guardrails are bypassable; rules that must never fail are enforced in code |
| Handoff | Real LangChain tool `create_ticket` + code-enforced fallback | The model decides on exceptions; code guarantees tickets on conflict / no evidence |
| Memory | `deque(maxlen=5)` of (question, answer) inside the session's agent object | RAM only; new session or page refresh wipes it; context chunks are not stored |

## Chunking choice (requirement 1)
- **650 tokens (cl100k_base), 100-token overlap (~15%).** Policy documents are written as numbered
  sections of 80-300 tokens. 650 tokens keeps 2-4 whole sections together, so a rule and its
  limits/exceptions sit in the same chunk (e.g. all three power-bank Wh bands together).
  Smaller chunks (<300) split a rule from its numbers; larger chunks (>1000) blur the embedding
  and send more irrelevant text to the LLM.
- **Overlap** ensures a sentence cut at a boundary appears whole in at least one chunk.
- **Recursive splitting** prefers paragraph/section boundaries, then lines, then sentences.
- **Whole-document splitting with a page-offset map** lets chunks cross page breaks while still
  recording `page` and `page_end` for citations.
- **Metadata:** `doc_name, title, authority, page, page_end, section, chunk_id, n_tokens`.
  `authority` (REGULATOR / AIRLINE POLICY / INTERNAL SOP) is what lets the model label conflicts.
- **Note on the synthetic KB:** each synthetic document is only 400-650 tokens, so with this
  setting each document becomes one chunk (9 chunks, avg 522 tokens). Real CAR/policy PDFs
  (10-40 pages) produce many chunks per document with the same settings.

## Similarity threshold
Relevance = 1 - cosine distance. Measured with `python calibrate.py`:
in-scope questions top-1 = 0.598-0.737, off-topic questions top-1 = 0.396-0.536.
Threshold set to **0.57** (midpoint). Below-threshold chunks are still shown (greyed out)
in the UI panel for transparency but never reach the LLM.
