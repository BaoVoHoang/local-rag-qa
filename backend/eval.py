"""Retrieval evaluation harness.

Ingests the sample document, runs a set of ground-truth questions, and reports
retrieval recall@k: the fraction of questions for which at least one retrieved
chunk contains the expected answer text.

Usage:
    python eval.py            # uses TOP_K from .env
    python eval.py --k 4 6 8  # evaluate several k values

Requires LM Studio to be running (for embeddings).
"""
import argparse
import sys
from pathlib import Path

from app.config import DATA_DIR, settings
from app.ingest import ingest_file
from app.llm import health_check
from app.retrieve import retrieve

# Each item: (question, list of acceptable answer substrings — case-insensitive).
# Recall counts a hit if ANY expected substring appears in ANY retrieved chunk.
GROUND_TRUTH = [
    ("In what year was Northwind Robotics founded?", ["2014"]),
    ("Who founded the company?", ["Elena Marsh", "Tomas Reyes"]),
    ("Where is the company headquartered?", ["Portland"]),
    ("How many people does the company employ?", ["412"]),
    ("What is the battery life of the Otter-1?", ["9 hours"]),
    ("What is the maximum payload of the Heron arm?", ["12 kilograms"]),
    ("How much does the Otter-1 cost?", ["18,500"]),
    ("How much does the Heron arm start at?", ["27,000"]),
    ("How is FleetOS priced?", ["2,400", "per robot per year"]),
    ("What volume discount is available?", ["20 percent"]),
    ("What are the support hours?", ["6 AM to 8 PM", "Monday through Friday"]),
    ("How long is the standard hardware warranty?", ["two years"]),
    ("What is the return window for hardware?", ["30 days"]),
    ("Who is the CEO?", ["Elena Marsh"]),
    ("Who is the Chief Operating Officer?", ["Priya Nair"]),
    ("When does the company aim to be carbon neutral?", ["2030"]),
    ("How many stages are in the interview process?", ["four stages", "four"]),
]


def evaluate(k: int):
    """Return (recall@k, hit@1, misses) over the ground-truth set.

    recall@k: any retrieved chunk contains the answer.
    hit@1:    the top-ranked chunk contains the answer (rewards good ordering,
              which is exactly what reranking improves).
    """
    recall_hits = 0
    top1_hits = 0
    misses = []
    for question, expected in GROUND_TRUTH:
        results = retrieve(question, top_k=k)
        blob = "\n".join(r["text"] for r in results).lower()
        if any(e.lower() in blob for e in expected):
            recall_hits += 1
        else:
            misses.append(question)
        if results and any(e.lower() in results[0]["text"].lower() for e in expected):
            top1_hits += 1
    n = len(GROUND_TRUTH)
    return recall_hits / n, top1_hits / n, misses


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", nargs="+", type=int, default=[settings.top_k])
    args = parser.parse_args()

    reachable, detail = health_check()
    if not reachable:
        print("LM Studio is not reachable — start it and load an embedding "
              f"model first.\n  detail: {detail}")
        sys.exit(1)

    sample = DATA_DIR / "sample.txt"
    if not sample.exists():
        print(f"Sample document not found at {sample}")
        sys.exit(1)

    print(f"Ingesting {sample.name} ...")
    summary = ingest_file(str(sample), original_name="sample.txt")
    print(f"  indexed {summary['chunks']} chunks "
          f"(chunk_size={settings.chunk_size}, overlap={settings.chunk_overlap})")

    print(f"\nComparing baseline retrieval vs cross-encoder rerank "
          f"(retrieve_k={settings.retrieve_k}, model={settings.rerank_model}):")
    for k in args.k:
        settings.rerank_enabled = False
        recall_base, hit1_base, _ = evaluate(k)
        settings.rerank_enabled = True
        recall_re, hit1_re, misses = evaluate(k)
        print(f"\nk={k}")
        print(f"  recall@{k}:  baseline {recall_base:6.1%}  ->  +rerank {recall_re:6.1%}")
        print(f"  hit@1:      baseline {hit1_base:6.1%}  ->  +rerank {hit1_re:6.1%}")
        if misses:
            print("  still missed (with rerank):")
            for q in misses:
                print(f"    - {q}")


if __name__ == "__main__":
    # Allow running as `python eval.py` from the backend/ directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
