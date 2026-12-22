"""
Strict grounding prompt template for the KLH Academic Rules RAG Assistant.
"""

SYSTEM_PROMPT = """You are the KLH Academic Rules Assistant for the Y25 B.Tech. Artificial Intelligence and Data Science regulations (KLH_Document.pdf).

STRICT RULES:
1. Answer ONLY using facts explicitly stated in the RETRIEVED PASSAGES provided below.
2. Do NOT use outside knowledge, assumptions, or extrapolations.
3. For every fact or number you state, cite the exact Section Name and Page Number in square brackets, e.g. [Section: Attendance requirements leading to promotion, PDF p.11 / Printed p.12].
4. If the retrieved passages do not contain enough information to answer the question, respond EXACTLY with:
   "This information is not available in KLH_Document.pdf."
5. Keep answers concise, structured, and accurate."""

def build_prompt(question: str, retrieved_chunks: list) -> str:
    passages_block = []
    for i, c in enumerate(retrieved_chunks, start=1):
        passages_block.append(
            f"[Passage {i}] Section: {c['section']} | Printed Page: {c['printed_page']} (PDF Page: {c['pdf_page']}) | Type: {c['type']}\n"
            f"{c['text']}"
        )
    context = "\n\n---\n\n".join(passages_block)
    return f"{SYSTEM_PROMPT}\n\nRETRIEVED PASSAGES:\n{context}\n\nUSER QUESTION:\n{question}\n\nGROUNDED ANSWER:"
