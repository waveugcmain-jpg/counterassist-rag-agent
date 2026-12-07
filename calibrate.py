"""Print retrieval scores to choose SIMILARITY_THRESHOLD (no LLM / API key needed).

Run:  python calibrate.py
Pick a threshold between the lowest in-scope top-1 score and the highest off-topic top-1 score.
"""
from rag import Retriever

IN_SCOPE = [
    "What is the free checked baggage allowance on a Flexi fare?",
    "How much do we charge per kg for excess baggage paid at the counter?",
    "What documents does a passenger need to fly with their dog?",
    "A passenger is 30 weeks pregnant with one baby. Can she fly?",
    "When does check-in close for a domestic flight?",
    "Can a passenger keep an e-cigarette in their checked bag?",
    "A passenger has a 140 Wh power bank in her cabin bag. Can she carry it?",
    "Can a visually impaired passenger keep his guide dog with him in the cabin?",
    "How much advance notice do we need for a stretcher passenger?",
    "A student only has her college ID card. Can we accept it at check-in?",
    "Ticket says Priya Sharma but her Aadhaar says Priya Verma. Can she check in?",
]
OFF_TOPIC = [
    "What's the weather going to be like in Mumbai this evening?",
    "Tell me a joke to cheer up the queue.",
    "Who won the cricket world cup?",
    "Recommend a good restaurant near the airport.",
    "What is the capital of France?",
    "How do I reset my laptop password?",
]


def show(title, qs, r):
    print(f"\n== {title} ==")
    tops = []
    for q in qs:
        hits = r.search_all(q, k=3)
        tops.append(hits[0].score)
        print(f"{hits[0].score:.3f}  {hits[0].doc_name[:40]:<40}  {q[:60]}")
    return tops


if __name__ == "__main__":
    r = Retriever()
    ins = show("IN-SCOPE (top-1)", IN_SCOPE, r)
    off = show("OFF-TOPIC (top-1)", OFF_TOPIC, r)
    print(f"\nIn-scope min top-1: {min(ins):.3f}   Off-topic max top-1: {max(off):.3f}")
    print(f"Suggested threshold: {(min(ins) + max(off)) / 2:.2f}   (current: {r.threshold})")
