#!/usr/bin/env python3
"""
CLI for the multimodal RAG pipeline.

Usage:
    python main.py ingest path/to/file.pdf [path/to/another.pptx ...]
    python main.py ask "What does the approval flowchart show?"
    python main.py ask "..." --verbose
"""
import argparse
import sys

from app.ingest import ingest_document
from app.embeddings import index_chunks
from app.query import ask


def cmd_ingest(args):
    for path in args.paths:
        print(f"\n--- Ingesting {path} ---")
        chunks = ingest_document(path, enrich_visuals_with_caption=not args.no_caption)
        n_text = sum(1 for c in chunks if c.content_type == "text")
        n_visual = sum(1 for c in chunks if c.content_type == "visual")
        print(f"  Parsed {len(chunks)} chunks ({n_text} text, {n_visual} visual)")
        print("  Embedding + indexing...")
        index_chunks(chunks)
        print(f"  Done. doc_id={chunks[0].doc_id if chunks else 'n/a'}")


def cmd_ask(args):
    result = ask(args.query, verbose=args.verbose)
    print("\n=== ANSWER ===")
    print(result["answer"])
    print("\n=== SOURCES ===")
    for s in result["sources"]:
        print(f"  - {s['doc_name']} (p.{s['page']}, {s['content_type']})")
    if result["escalated"]:
        print("\n[note: initial retrieval was insufficient; widened search was used]")


def main():
    parser = argparse.ArgumentParser(description="Multimodal RAG CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Ingest one or more documents")
    p_ingest.add_argument("paths", nargs="+", help="Paths to PDF/PPTX files")
    p_ingest.add_argument("--no-caption", action="store_true",
                           help="Skip Claude captioning of visual blocks (faster/cheaper, "
                                "retrieval still works via raw image embedding)")
    p_ingest.set_defaults(func=cmd_ingest)

    p_ask = sub.add_parser("ask", help="Ask a question against indexed documents")
    p_ask.add_argument("query")
    p_ask.add_argument("--verbose", action="store_true")
    p_ask.set_defaults(func=cmd_ask)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
