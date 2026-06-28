# Multimodal RAG (from scratch, local)

End-to-end RAG over documents that mix **plain text**, **slides**, and
**flowcharts/diagrams** in the same file. Built on Claude (vision +
generation) and Voyage's `voyage-multimodal-3.5` (text+image embeddings
in one shared vector space). Vector storage is **embedded Qdrant**
(file-based, no Docker/server required).

## Why this architecture

`voyage-multimodal-3.5` embeds raw images and text into the *same*
vector space, with strong understanding of screenshots, slides, figures,
and tables. That means:

- We do **not** need a vision-LLM call just to classify page layout.
  PyMuPDF already exposes this structurally: raster images and vector
  drawings (the latter is how flowcharts are usually built — rectangles
  + lines + arrows, not an embedded picture) are detected directly from
  the PDF's object model, for free, instantly.
- We do **not** need a separate text-embedding model and a separate
  image-embedding model that you'd have to reconcile at query time.
  One model, one collection, one vector space.
- A Claude vision call is used only as **optional enrichment** — to
  generate a structured caption for diagrams (explicit node/edge/decision
  text) that improves BM25 keyword matching and gives a human-readable
  citation. Retrieval still works correctly even with captioning
  disabled, since the raw diagram image itself is embedded directly.

## Pipeline

```
PDF/PPTX
  -> render each page to image (PyMuPDF)
  -> detect visual regions: embedded raster images + clustered vector
     drawings (flowchart boxes/lines/arrows) -> crop each as its own image
  -> detect text blocks, EXCLUDING any text that falls inside a visual
     region (so diagram node labels aren't double-indexed as page prose)
  -> [optional] Claude vision call: caption each visual crop with
     structured node/edge/decision description
  -> embed every chunk with voyage-multimodal-3.5
       - text chunks: embed the text
       - visual chunks: embed [caption?, image] together
  -> upsert into a single Qdrant collection (1024-dim, cosine)

Query:
  -> embed query (input_type="query")
  -> dense vector search + BM25 keyword search over the same chunk text
  -> fuse scores (dense weighted higher), small boost for visual chunks
     when the query looks diagram-oriented ("flow", "steps", "diagram"...)
  -> context assembly: if a visual chunk is in the top results, also
     pull the sibling text chunk from the same page
  -> Claude vision call: sees retrieved TEXT + retrieved IMAGES, answers
     with citations, self-reports if context was insufficient
  -> if insufficient: one escalation pass with a wider/broader retrieval
     before answering again (not a full agentic loop — single conditional
     retry, see project notes)
```

## Setup

```bash
cd multimodal-rag
pip install -r requirements.txt
cp .env.example .env
# edit .env and add your ANTHROPIC_API_KEY and VOYAGE_API_KEY
```

PPTX support requires LibreOffice installed locally (`soffice` on PATH)
since slides are converted to PDF first to preserve diagram/SmartArt
fidelity. PDF ingestion has no extra dependency.

## Run

```bash
# sanity-check the whole pipeline against the bundled synthetic test PDF
python smoke_test.py

# ingest your own documents
python main.py ingest path/to/file1.pdf path/to/file2.pptx

# ask questions
python main.py ask "What does the approval flowchart show?" --verbose
```

## Project layout

```
app/
  config.py       paths, model names, thresholds
  ingest.py       PDF/PPTX -> Chunk objects (text vs visual block detection)
  llm.py          Claude calls: visual captioning, final answer generation
  embeddings.py   Voyage multimodal embedding + Qdrant indexing/search
  retrieval.py    hybrid (dense + BM25) retrieval, score fusion, context assembly
  query.py        top-level ask() with conditional escalation
main.py           CLI
smoke_test.py     end-to-end test using the bundled synthetic PDF
make_test_pdf.py  generates data/uploads/test_doc.pdf (text + real vector flowchart)
```

## Known limitations / next steps

- **BM25 rebuilds from the full corpus on every query** (`retrieval.py:
  _all_chunks_for_bm25`). Fine up to a few thousand chunks; for larger
  corpora, persist/incrementally update the BM25 index instead of
  re-scrolling Qdrant each time.
- **Visual region detection is heuristic** (bbox clustering of vector
  drawings). It's accurate for born-digital PDFs/PPTX exports but will
  miss diagrams in scanned/rasterized PDFs (no vector drawing objects to
  detect). For scanned documents, add a fallback: if a page has zero
  PyMuPDF text blocks, treat the whole page as one visual chunk.
  - This is the right tradeoff for now: cheap analytical detection that's
    accurate on the dominant case (real PDFs/PPTX exports), explicit room
    left for a vision-LLM fallback only when the heuristic can't apply.
- **Escalation is single-shot, not a full agentic loop.** If one widened
  retrieval pass still isn't enough (e.g. true multi-hop across many
  documents), it won't keep iterating. Upgrading to a tool-calling agent
  loop (giving Claude a `search_documents` tool it can call repeatedly)
  is a natural next step — see project chat history for the design.
- **No file upload API/UI yet** — this is the CLI/local-script version
  you asked for. A FastAPI wrapper around `ingest_document` /
  `index_chunks` / `ask` would be a thin addition if you want a web UI
  next.
