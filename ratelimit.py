"""Spend guard: keeps API credit use bounded on the public demo.

Three layers, all tunable from env / Streamlit secrets:
  1. Answer cache    - the same question for the same passenger is answered once, then served free.
  2. Per-session cap - RL_SESSION_MAX questions per browser session, RL_COOLDOWN_S seconds apart.
  3. Global daily cap - RL_DAILY_MAX paid questions per day across ALL visitors (shared in-process).
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from datetime import date

SESSION_MAX = int(os.getenv("RL_SESSION_MAX", "15"))
COOLDOWN_S = float(os.getenv("RL_COOLDOWN_S", "5"))
DAILY_MAX = int(os.getenv("RL_DAILY_MAX", "120"))
MAX_QUESTION_CHARS = int(os.getenv("RL_MAX_CHARS", "500"))
CACHE_SIZE = 300


class GlobalBudget:
    """Process-wide state shared by every session (one Streamlit server process)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.day = date.today()
        self.used = 0
        self.cache: dict[str, object] = {}

    def _roll(self):
        if date.today() != self.day:
            self.day, self.used = date.today(), 0

    def remaining(self) -> int:
        with self.lock:
            self._roll()
            return max(0, DAILY_MAX - self.used)

    def take(self) -> bool:
        with self.lock:
            self._roll()
            if self.used >= DAILY_MAX:
                return False
            self.used += 1
            return True

    def refund(self):
        with self.lock:
            self.used = max(0, self.used - 1)

    def get(self, key: str):
        with self.lock:
            return self.cache.get(key)

    def put(self, key: str, value):
        with self.lock:
            if len(self.cache) >= CACHE_SIZE:
                self.cache.pop(next(iter(self.cache)))
            self.cache[key] = value


def cache_key(question: str, context: str) -> str:
    norm = " ".join(question.lower().split()).rstrip("?!. ")
    return hashlib.sha256(f"{norm}||{context}".encode()).hexdigest()


def check(state: dict, budget: GlobalBudget, question: str) -> str | None:
    """Return a refusal message if this question must not be sent to the LLM, else None."""
    if len(question) > MAX_QUESTION_CHARS:
        return f"Please keep questions under {MAX_QUESTION_CHARS} characters."
    if state.get("rl_used", 0) >= SESSION_MAX:
        return (f"This session has used its {SESSION_MAX} questions (demo credit guard). "
                "Open a new browser tab to start a new session.")
    wait = COOLDOWN_S - (time.time() - state.get("rl_last", 0.0))
    if wait > 0:
        return f"Please wait {wait:.0f}s before the next question."
    if budget.remaining() <= 0:
        return f"The demo's daily limit of {DAILY_MAX} questions has been reached. Try again tomorrow."
    return None


def record(state: dict):
    state["rl_used"] = state.get("rl_used", 0) + 1
    state["rl_last"] = time.time()
