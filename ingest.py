"""Ingest PDFs from ./kb into a local Chroma collection.

CHUNKING CHOICE (also in docs/architecture.md)
------------------------------------------------
* Size: 650 tokens (cl100k_base), overlap 100 tokens (~15%).
  - Policy documents are written as numbered sections of 80-300 tokens. 650 tokens
    keeps 2-4 whole sections together, so a rule and its exceptions/limits usually
    land in the same chunk (e.g. "power banks up to 100 Wh ... above 160 Wh forbidden").
  - Smaller chunks (<300) split a rule from its numbers; larger chunks (>1000) dilute
    the embedding and push more irrelevant text into the prompt.
  - 100-token overlap means a sentence cut at a boundary still appears whole in one chunk.
* Splitter: RecursiveCharacterTextSplitter (token-counted) with separators ordered
  section-heading > paragraph > line > sentence > word, so it breaks at section
  boundaries first and only falls back to sentence splits when it must.
* Whole-document splitting (not per page): text is concatenated with a page-offset
  map, so a chunk can span a page break; we store page (start) and page_end.
* Metadata per chunk: doc_name, title, authority (REGULATOR / AIRLINE POLICY /
  INTERNAL SOP), page, page_end, section, chunk_id, n_tokens.
  `authority` is what lets the agent detect "DGCA says X but airline policy says Y".

Run:  python ingest.py            (rebuilds the collection from scratch)
"""
from __future__ import annotations

import bisect
import re
import shutil
import sys

import tiktoken
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

import config
from rag import get_vectorstore

ENC = tiktoken.get_encoding("cl100k_base")
HEADING_RE = re.compile(r"^(\d{1,2})\s+[A-Z][A-Za-z0-9 ,()/&'\-]{2,80}$")
NOISE_RE = re.compile(r"^(SYNTHETIC (SUMMARY|DOCUMENT).*|.*\.pdf\s+\|\s+Page \d+)$")
AUTH_RE = re.compile(r"Authority level:\s*([A-Z ]+?)\s*\|")


def read_pdf(path) -> tuple[str, list[int], str, str]:
    """Return (full_text, page_start_offsets, title, authority)."""
    reader = PdfReader(str(path))
    parts, offsets, pos = [], [], 0
    for page in reader.pages:
        raw = page.extract_text() or ""
        lines = [ln.strip() for ln in raw.splitlines()]
        lines = [ln for ln in lines if ln and not NOISE_RE.match(ln)]
        text = "\n".join(lines) + "\n\n"
        offsets.append(pos)
        parts.append(text)
        pos += len(text)
    full = "".join(parts)
    title = (reader.metadata.title if reader.metadata and reader.metadata.title else path.stem)
    m = AUTH_RE.search(full.replace("\n", " "))
    authority = m.group(1).strip() if m else "UNKNOWN"
    return full, offsets, title, authority


def find_headings(full: str) -> list[tuple[int, str]]:
    heads, pos = [], 0
    for line in full.splitlines(keepends=True):
        if HEADING_RE.match(line.strip()):
            heads.append((pos, line.strip()))
        pos += len(line)
    return heads


def section_for(start: int, end: int, heads: list[tuple[int, str]]) -> str:
    """Heading in force at chunk start + any headings that begin inside the chunk."""
    names = [h for off, h in heads if off <= start][-1:]
    names += [h for off, h in heads if start < off < end]
    return " | ".join(dict.fromkeys(names))[:250] or "Preamble"


def build_chunks() -> list[Document]:
    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name="cl100k_base",
        chunk_size=config.CHUNK_TOKENS,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
        add_start_index=True,
    )
    pdfs = sorted(config.KB_DIR.glob("*.pdf"))
    if not pdfs:
        sys.exit(f"No PDFs in {config.KB_DIR}. Run: python kb_builder/make_synthetic_kb.py")

    docs: list[Document] = []
    for pdf in pdfs:
        full, offsets, title, authority = read_pdf(pdf)
        heads = find_headings(full)
        pieces = splitter.create_documents([full])
        for i, piece in enumerate(pieces):
            start = piece.metadata["start_index"]
            end = start + len(piece.page_content)
            page = bisect.bisect_right(offsets, start)
            page_end = bisect.bisect_right(offsets, max(start, end - 1))
            docs.append(Document(
                page_content=piece.page_content,
                metadata={
                    "doc_name": pdf.name,
                    "title": title,
                    "authority": authority,
                    "page": page,
                    "page_end": page_end,
                    "section": section_for(start, end, heads),
                    "chunk_id": f"{pdf.stem}::{i:03d}",
                    "n_tokens": len(ENC.encode(piece.page_content)),
                },
            ))
        print(f"  {pdf.name:<62} {len(pieces):>2} chunks  [{authority}]")
    return docs


def main(rebuild: bool = True):
    """rebuild=True wipes the index first (CLI). The app calls rebuild=False to fill an empty, already-open index."""
    print(f"Chunking: {config.CHUNK_TOKENS} tokens, overlap {config.CHUNK_OVERLAP}")
    docs = build_chunks()
    if rebuild and config.CHROMA_DIR.exists():
        shutil.rmtree(config.CHROMA_DIR)  # full rebuild keeps ingest idempotent
    store = get_vectorstore()
    store.add_documents(docs, ids=[d.metadata["chunk_id"] for d in docs])
    toks = [d.metadata["n_tokens"] for d in docs]
    print(f"\nStored {len(docs)} chunks in {config.CHROMA_DIR} "
          f"(tokens/chunk min {min(toks)}, avg {sum(toks)//len(toks)}, max {max(toks)})")


if __name__ == "__main__":
    main()
