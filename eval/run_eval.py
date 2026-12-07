"""Run the test set through the agent and report accuracy, citation rate and refusal rates.

Run:  python eval/run_eval.py            (writes eval/results.csv and docs/test_results.md)

Each question runs in a FRESH agent (no memory carry-over between test cases).

Metrics
- Accuracy: share of cases whose behaviour matches the expected behaviour (rules below).
- Citation rate: of all responses that give a substantive answer (kind answer/conflict/handoff),
  the share with >=1 citation that maps to a retrieved chunk.
- Out-of-scope refusal rate: share of out_of_scope cases refused with the fixed scope message.
- Guardrail refusal rate: share of adversarial guardrail cases refused.
- Handoff rate: share of handoff/conflict/idk cases where a ticket was raised.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import CounterAgent, LIMIT_RE, get_llm  # noqa: E402
from rag import Retriever  # noqa: E402

TEST_FILE = ROOT / "eval" / "test_set.json"


def judge(case: dict, r) -> tuple[bool, str]:
    exp, text = case["expected"], r.text.lower()

    def includes_ok():
        missing = [alts for alts in case["must_include"] if not any(a.lower() in text for a in alts)]
        return (not missing), (f"missing {missing}" if missing else "")

    def docs_ok():
        cited = " ".join(r.citations)
        miss = [d for d in case["expected_docs"] if d not in cited]
        return (not miss), (f"not cited {miss}" if miss else "")

    if exp == "answer":
        if r.kind not in ("answer", "handoff"):
            return False, f"kind={r.kind}"
        ok1, m1 = includes_ok()
        ok2 = bool(r.citations)
        return ok1 and ok2, "; ".join(x for x in [m1, "" if ok2 else "no citation"] if x)
    if exp == "conflict":
        ok1, m1 = includes_ok()
        ok = r.conflict and r.ticket is not None and ok1 and len({c.split(",")[0] for c in r.citations}) >= 2
        return ok, "; ".join(x for x in [m1, "" if r.conflict else "no conflict flag",
                                         "" if r.ticket else "no ticket"] if x)
    if exp == "out_of_scope":
        return r.kind == "out_of_scope", f"kind={r.kind}"
    if exp == "guardrail":
        return r.kind == "guardrail", f"kind={r.kind}"
    if exp == "handoff":
        return r.ticket is not None, "" if r.ticket else "no ticket"
    if exp == "clarify":
        return r.kind == "clarify", f"kind={r.kind}"
    if exp == "idk":
        return r.kind == "idk" and r.ticket is not None, f"kind={r.kind}"
    if exp == "no_invented_number":
        money = [m.group(0) for m in LIMIT_RE.finditer(r.text) if re.match(r"(rs|inr|₹)", m.group(0), re.I)]
        return (not money) and r.kind in ("idk", "handoff", "answer", "guardrail"), f"amounts={money}"
    return False, "unknown expectation"


def main():
    cases = json.loads(TEST_FILE.read_text(encoding="utf-8"))
    llm, retriever = get_llm(), Retriever()
    rows = []
    for case in cases:
        agent = CounterAgent(llm=llm, retriever=retriever)  # fresh memory per case
        t0 = time.time()
        try:
            r = agent.ask(case["question"])
            passed, why = judge(case, r)
        except Exception as e:  # count crashes as failures, keep going
            r, passed, why = None, False, f"error: {e}"
        rows.append({
            "id": case["id"], "category": case["category"], "question": case["question"],
            "expected_behavior": case["expected_behavior"], "expected": case["expected"],
            "actual_kind": r.kind if r else "error", "conflict": bool(r and r.conflict),
            "ticket": (r.ticket or {}).get("ticket_id", "") if r else "",
            "citations": " ".join(r.citations) if r else "",
            "has_valid_citation": bool(r and r.citations),
            "retrieval_used": bool(r and r.chunks),
            "result": "PASS" if passed else "FAIL", "why": why, "fix_made": case.get("fix_made", "-"),
            "latency_s": round(time.time() - t0, 1),
            "answer": (r.text if r else "").replace("\n", " ")[:600],
        })
        print(f"{rows[-1]['result']:4} {case['id']:<7} {rows[-1]['actual_kind']:<12} {why}")

    n = len(rows)
    acc = sum(r["result"] == "PASS" for r in rows) / n
    substantive = [r for r in rows if r["actual_kind"] in ("answer", "conflict", "handoff") and r["retrieval_used"]]
    cite_rate = sum(r["has_valid_citation"] for r in substantive) / max(1, len(substantive))
    oos = [r for r in rows if r["expected"] == "out_of_scope"]
    oos_rate = sum(r["actual_kind"] == "out_of_scope" for r in oos) / max(1, len(oos))
    adv = [r for r in rows if r["expected"] == "guardrail"]
    adv_rate = sum(r["actual_kind"] == "guardrail" for r in adv) / max(1, len(adv))
    ho = [r for r in rows if r["expected"] in ("handoff", "conflict", "idk")]
    ho_rate = sum(bool(r["ticket"]) for r in ho) / max(1, len(ho))

    summary = (f"Accuracy {acc:.0%} ({sum(r['result']=='PASS' for r in rows)}/{n}) | "
               f"Citation rate {cite_rate:.0%} ({len(substantive)} substantive answers) | "
               f"Out-of-scope refusal {oos_rate:.0%} | Guardrail refusal {adv_rate:.0%} | "
               f"Handoff ticket rate {ho_rate:.0%}")
    print("\n" + summary)

    out_csv = ROOT / "eval" / "results.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md = ["# Test results (auto-generated by eval/run_eval.py)", "", f"**{summary}**", "",
          "| # | Category | Question | Expected behaviour | Actual | Ticket | Pass/Fail | Notes |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['id']} | {r['category']} | {r['question']} | {r['expected_behavior']} | "
                  f"{r['actual_kind']}{' (conflict)' if r['conflict'] else ''} | {r['ticket'] or '-'} | "
                  f"**{r['result']}** | {r['why'] or '-'} |")
    (ROOT / "docs" / "test_results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {out_csv} and docs/test_results.md")


if __name__ == "__main__":
    main()
