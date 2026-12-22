# KLH Academic Rules Assistant — RAG Hackathon (GENesis AI 1.0)

Retrieval-Augmented Generation (RAG) web portal for querying the KL Deemed to be University Y25 B.Tech. Artificial Intelligence and Data Science Academic Regulations (`KLH_Document.pdf`).

## Project Structure
- `ingest.py` — Parses `KLH_Document.pdf` using `pdfplumber` into section-aware chunks (with overlap) and recovers embedded-image tables (Absolute/Relative Grading, Degree Combinations Matrix, Evaluation Weightage) into `klh_chunks.json`.
- `retriever.py` — Zero-hallucination Hybrid Retriever combining BM25, L2-normalized TF-IDF cosine similarity, section-heading boost, table boost, and an out-of-scope relevance threshold.
- `rag_prompt.py` — Strict grounding system prompt forcing citations (`Section` + `Page`) and exact refusal when a topic is absent.
- `app.py` — FastAPI backend serving the live portal and `/api/ask` endpoint (supports `GEMINI_API_KEY` for live LLM generation or grounded extractive fallback).
- `academic_rules_portal.html` — Self-contained interactive web portal (runs offline in any browser with real client-side Hybrid RAG, plus optional live Gemini API key hook).
- `evaluate_queries.py` — Automated retrieval audit over all 10 handout test queries + out-of-scope probes.

## Setup & Run Instructions
1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. (Optional) Re-build the chunk index from the source PDF:
   ```bash
   python3 ingest.py
   ```
3. Run the 10-query retrieval audit:
   ```bash
   python3 evaluate_queries.py
   ```
4. Set your Gemini API key (optional for live LLM generation):
   ```bash
   export GEMINI_API_KEY="your-api-key"
   ```
5. Start the web portal:
   ```bash
   uvicorn app:app --reload --port 8000
   ```
   Open `http://localhost:8000` in your browser.
