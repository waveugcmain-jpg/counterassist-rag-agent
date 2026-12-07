"""Supervisor precedents: the agent learns from resolved tickets.

When a supervisor resolves a ticket with "save as precedent", the ruling is stored here. The next time
a counter agent asks a matching question, CounterAssist answers from the precedent straight away:
no retrieval, no LLM call (Rs. 0), and the answer cites the ticket and the supervisor.

Matching uses the same local embedding model as the knowledge base (free, no API call). A precedent
is used only if the new question is very close to the original (cosine >= MATCH_THRESHOLD), so a
ruling is never stretched to a different case. Precedents hold no passenger personal data.
"""
from __future__ import annotations

import json
import math
import threading
from datetime import datetime

import config

FILE = config.ROOT / "data" / "precedents.json"
MATCH_THRESHOLD = 0.86
VERDICTS = ["ALLOWED", "NOT ALLOWED", "CONDITIONAL", "ACTION REQUIRED"]


def _cos(a, b):
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


class PrecedentBook:
    def __init__(self, path=FILE):
        self.path = path
        self.lock = threading.Lock()
        self.items: list[dict] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        self._emb = None

    def _embed(self, text: str):
        if self._emb is None:
            from rag import get_embeddings
            self._emb = get_embeddings()
        return self._emb.embed_query(text)

    def add(self, ticket: dict, verdict: str, ruling: str, supervisor: str) -> dict:
        p = {
            "precedent_id": f"PRC-{len(self.items) + 1:03d}",
            "ticket_id": ticket["ticket_id"],
            "question": ticket["question"],
            "queue": ticket["supervisor_queue"],
            "sources_checked": ticket.get("sources_checked", []),
            "verdict": verdict if verdict in VERDICTS else "CONDITIONAL",
            "ruling": ruling.strip(),
            "supervisor": supervisor.strip() or "Duty Supervisor",
            "decided_at": datetime.now().isoformat(timespec="minutes"),
            "uses": 0,
        }
        p["vec"] = self._embed(p["question"])
        with self.lock:
            self.items = [x for x in self.items if x["ticket_id"] != p["ticket_id"]] + [p]
            self._save()
        return p

    def match(self, question: str) -> tuple[dict | None, float]:
        if not self.items:
            return None, 0.0
        q = self._embed(question)
        best, score = None, 0.0
        for p in self.items:
            if "vec" not in p:
                p["vec"] = self._embed(p["question"])
            s = _cos(q, p["vec"])
            if s > score:
                best, score = p, s
        if best and score >= MATCH_THRESHOLD:
            best["uses"] = best.get("uses", 0) + 1
            return best, score
        return None, score

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.items, indent=1), encoding="utf-8")
        except OSError:
            pass  # read-only host: precedents still live in memory for this server process


def answer_text(p: dict) -> str:
    """Structured answer in the same format as LLM answers, so the UI renders it identically."""
    d = datetime.fromisoformat(p["decided_at"])
    srcs = ", ".join(p["sources_checked"][:3]) or "supervisor judgement"
    return (f"VERDICT: {p['verdict']} | {p['ruling'].splitlines()[0]}\n"
            f"## Answer\n- This exact case was escalated before. **{p['supervisor']}** ({p['queue']}) ruled on it on "
            f"{d:%d %b %Y, %H:%M} in ticket **{p['ticket_id']}**.\n"
            + "".join(f"- {l.strip()}\n" for l in p["ruling"].splitlines()[1:] if l.strip())
            + f"- Documents the supervisor checked: {srcs}\n"
            f"## Next steps\n- Apply the ruling and note precedent **{p['precedent_id']}** on the check-in record.\n"
            f"- If this passenger's situation differs in any way, ask for a supervisor instead.")
