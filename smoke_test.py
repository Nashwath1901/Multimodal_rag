"""
Quick smoke test. Run this after setting up your .env to confirm the
whole pipeline (ingestion -> embedding -> indexing -> retrieval ->
generation) works end-to-end against the bundled synthetic test PDF.

    python smoke_test.py
"""
import shutil
from pathlib import Path

from app import config
from app.ingest import ingest_document
from app.embeddings import index_chunks
from app.query import ask

TEST_PDF = "data/uploads/test_doc.pdf"


def reset_index():
    # wipe local qdrant + crops/pages so this test is repeatable
    for p in [config.QDRANT_PATH, str(config.CROPS_DIR), str(config.PAGES_DIR)]:
        shutil.rmtree(p, ignore_errors=True)
    Path(config.CROPS_DIR).mkdir(parents=True, exist_ok=True)
    Path(config.PAGES_DIR).mkdir(parents=True, exist_ok=True)


def main():
    print("Resetting local index for a clean test run...")
    reset_index()

    print(f"\nIngesting {TEST_PDF} ...")
    chunks = ingest_document(TEST_PDF, enrich_visuals_with_caption=True)
    print(f"  -> {len(chunks)} chunks "
          f"({sum(c.content_type=='text' for c in chunks)} text, "
          f"{sum(c.content_type=='visual' for c in chunks)} visual)")
    for c in chunks:
        if c.content_type == "visual":
            print(f"  visual chunk caption: {c.caption}")

    print("\nEmbedding + indexing...")
    index_chunks(chunks)

    test_queries = [
        "What is the refund approval flowchart?",
        "What happens if a refund request is under $200?",
        "What is the escalation policy if a manager rejects a refund?",
    ]

    for q in test_queries:
        print(f"\n{'='*70}\nQ: {q}")
        result = ask(q, verbose=True)
        print(f"A: {result['answer']}")
        print(f"Sources: {result['sources']}")


if __name__ == "__main__":
    main()
