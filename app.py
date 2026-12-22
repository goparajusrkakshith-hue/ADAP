"""
FastAPI backend for the KLH Academic Rules RAG Assistant.
Run: uvicorn app:app --reload --port 8000
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from retriever import HybridRetriever
from rag_prompt import build_prompt, SYSTEM_PROMPT

app = FastAPI(title="KLH Academic Rules RAG Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CHUNKS_PATH = os.path.join(os.path.dirname(__file__), "klh_chunks.json")
retriever = HybridRetriever(CHUNKS_PATH)

class QueryRequest(BaseModel):
    question: str
    top_k: int = 5

@app.get("/")
def serve_portal():
    portal = os.path.join(os.path.dirname(__file__), "academic_rules_portal.html")
    if os.path.exists(portal):
        return FileResponse(portal)
    return {"status": "ok", "chunks_indexed": retriever.N}

@app.post("/api/ask")
def ask_rules(req: QueryRequest):
    retrieval = retriever.search(req.question, top_k=req.top_k)
    if not retrieval["in_scope"]:
        return {
            "answer": "This information is not available in KLH_Document.pdf.",
            "in_scope": False,
            "max_score": retrieval["max_score"],
            "sources": [],
            "prompt": None,
        }

    prompt = build_prompt(req.question, retrieval["results"])
    answer = None

    # Optional Gemini LLM call if GEMINI_API_KEY is configured
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            resp = model.generate_content(prompt)
            answer = resp.text
        except Exception as e:
            answer = f"[LLM fallback due to error: {e}]"

    if not answer:
        # Extractive grounded fallback citing top retrieved passages verbatim
        top = retrieval["results"][:3]
        lines = ["Based strictly on the retrieved passages from KLH_Document.pdf:"]
        for r in top:
            snippet = r["text"].replace("\n", " ")[:420]
            lines.append(
                f"• [{r['section']} — Printed p.{r['printed_page']} / PDF p.{r['pdf_page']}]: {snippet}"
            )
        answer = "\n".join(lines)

    return {
        "answer": answer,
        "in_scope": True,
        "max_score": retrieval["max_score"],
        "sources": retrieval["results"],
        "prompt": prompt,
    }
