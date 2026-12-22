import json
from retriever import HybridRetriever

TEST_QUERIES = [
    "What is the minimum attendance needed for course promotion and to write the semester-end exam?",
    "I have 78% attendance because of a medical emergency. Can I write the semester-end exam, what must I do, and will I get attendance marks?",
    "In the College of Engineering, how are marks split between Semester-In and Semester-End evaluation, and what is needed to pass?",
    "Under absolute grading, what letter grade and grade point does 72% get? When can relative grading be used?",
    "What are the conditions for First Class with Distinction, and does taking a supplementary exam affect it?",
    "Who is eligible for a betterment exam, and how does it affect an Honors degree?",
    "What is the maximum number of credits I can register for in a regular semester and in the summer term?",
    "What is the difference between a Minor degree and a Double Major in additional credits required?",
    "What are the penalties for copying from unauthorised material and for impersonation in an examination?",
    "Can I change my branch? Who is eligible, and from which semester does the change take effect?",
]

OUT_OF_SCOPE = [
    "What is the hostel mess fee and room rent per semester?",
    "Who is the current Prime Minister of India?",
    "How do I apply for a campus bus pass in Hyderabad?",
]

retriever = HybridRetriever("artifacts/file_generation/ttl=63d/intermediate/klh_chunks.json")

print("=== 10 TEST QUERIES RETRIEVAL AUDIT ===")
for i, q in enumerate(TEST_QUERIES, 1):
    res = retriever.search(q, top_k=3)
    top_refs = [f"{r['section']} (Pr.p.{r['printed_page']}/PDF p.{r['pdf_page']}, cos={r['cosine']})" for r in res["results"]]
    print(f"Q{i} [in_scope={res['in_scope']}, raw={res['max_score']}, cov={res['vocab_coverage']}]:")
    for ref in top_refs:
        print(f"   - {ref}")

print("\n=== OUT-OF-SCOPE PROBES ===")
for q in OUT_OF_SCOPE:
    res = retriever.search(q, top_k=2)
    print(f"OOS '{q}' -> in_scope={res['in_scope']} (raw={res['max_score']}, cov={res['vocab_coverage']}, top_cos={res['results'][0]['cosine']})")
