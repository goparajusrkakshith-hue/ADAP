"""
Hybrid RAG Retriever: BM25 + TF-IDF Cosine Similarity + Section-Title Boost
with calibrated out-of-scope refusal threshold.
"""
import json
import math
import re
from collections import Counter
from typing import List, Dict, Any

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "or",
    "and", "but", "if", "then", "than", "that", "this", "these", "those",
    "i", "me", "my", "you", "your", "we", "our", "it", "its", "he", "she",
    "they", "them", "their", "do", "does", "did", "can", "could", "will",
    "would", "shall", "should", "may", "might", "must", "have", "has", "had",
    "what", "when", "where", "who", "whom", "which", "how", "why", "about",
    "into", "after", "before", "between", "get", "take", "taking", "need",
    "needed", "there", "also", "any", "all", "such", "under", "from", "affect",
}

def tokenize(text: str) -> List[str]:
    text = text.lower()
    # Keep numbers, percentages, grade letters like b+, a+, dt
    tokens = re.findall(r"[a-z0-9]+(?:\+|%)?", text)
    out = []
    for t in tokens:
        if t in STOPWORDS:
            continue
        # Light suffix stripping for better recall
        if len(t) > 5 and t.endswith("ies"):
            t = t[:-3] + "y"
        elif len(t) > 5 and t.endswith("ing"):
            t = t[:-3]
        elif len(t) > 4 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        out.append(t)
    return out

class HybridRetriever:
    def __init__(self, chunks_path: str, min_score_threshold: float = 0.18):
        with open(chunks_path, "r", encoding="utf-8") as f:
            self.chunks: List[Dict[str, Any]] = json.load(f)
        self.min_score_threshold = min_score_threshold
        self.N = len(self.chunks)
        
        self.doc_tokens = []
        self.section_tokens = []
        self.df = Counter()
        self.doc_lens = []
        
        for c in self.chunks:
            dt = tokenize(c["section"] + " " + c["text"])
            st = set(tokenize(c["section"]))
            self.doc_tokens.append(dt)
            self.section_tokens.append(st)
            self.doc_lens.append(len(dt))
            for tok in set(dt):
                self.df[tok] += 1
        
        self.avgdl = sum(self.doc_lens) / max(1, self.N)
        self.idf = {
            tok: math.log((self.N - df + 0.5) / (df + 0.5) + 1.0)
            for tok, df in self.df.items()
        }
        
        # Precompute TF-IDF vectors (L2 normalized)
        self.tfidf_vecs = []
        for dt in self.doc_tokens:
            counts = Counter(dt)
            vec = {t: (1 + math.log(cnt)) * self.idf.get(t, 0.0) for t, cnt in counts.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            self.tfidf_vecs.append({t: v / norm for t, v in vec.items()})

    def _bm25(self, q_tokens: List[str], idx: int, k1: float = 1.5, b: float = 0.75) -> float:
        dt = self.doc_tokens[idx]
        dl = self.doc_lens[idx]
        counts = Counter(dt)
        score = 0.0
        for qt in q_tokens:
            if qt not in counts:
                continue
            tf = counts[qt]
            idf = self.idf.get(qt, 0.0)
            denom = tf + k1 * (1.0 - b + b * (dl / self.avgdl))
            score += idf * (tf * (k1 + 1.0)) / denom
        return score

    def _cosine(self, q_vec: Dict[str, float], idx: int) -> float:
        d_vec = self.tfidf_vecs[idx]
        return sum(val * d_vec.get(tok, 0.0) for tok, val in q_vec.items())

    def search(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return {"in_scope": False, "max_score": 0.0, "results": []}

        q_counts = Counter(q_tokens)
        q_vec_raw = {t: (1 + math.log(cnt)) * self.idf.get(t, 0.0) for t, cnt in q_counts.items() if t in self.idf}
        q_norm = math.sqrt(sum(v * v for v in q_vec_raw.values())) or 1.0
        q_vec = {t: v / q_norm for t, v in q_vec_raw.items()}

        bm25_scores = [self._bm25(q_tokens, i) for i in range(self.N)]
        max_bm25 = max(bm25_scores) or 1.0
        
        # Check domain vocabulary coverage for out-of-scope detection
        known_tokens = sum(1 for t in q_counts if t in self.idf)
        vocab_coverage = known_tokens / max(1, len(q_counts))

        scored = []
        q_set = set(q_tokens)
        for i in range(self.N):
            norm_bm25 = bm25_scores[i] / max_bm25 if bm25_scores[i] > 0 else 0.0
            cos = self._cosine(q_vec, i)
            # Heading match boost
            sec_overlap = len(q_set & self.section_tokens[i]) / max(1, len(self.section_tokens[i]))
            table_boost = 0.06 if (self.chunks[i]["type"] == "table" and cos > 0.12) else 0.0
            # Weighted raw relevance (use unnormalized BM25 signal for threshold)
            combined = 0.45 * norm_bm25 + 0.45 * cos + 0.10 * min(1.0, sec_overlap * 2) + table_boost
            raw_evidence = cos * 0.65 + (bm25_scores[i] / 12.0) * 0.35
            scored.append((combined, raw_evidence, cos, bm25_scores[i], self.chunks[i]))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = scored[:top_k]
        best_raw = top[0][1] if top else 0.0
        best_cos = top[0][2] if top else 0.0
        
        # Calibrated out-of-scope gate
        in_scope = (vocab_coverage >= 0.45 and best_cos >= 0.16 and best_raw >= self.min_score_threshold)
        
        results = [
            {
                "id": item[4]["id"],
                "section": item[4]["section"],
                "printed_page": item[4]["printed_page"],
                "pdf_page": item[4]["pdf_page"],
                "type": item[4]["type"],
                "text": item[4]["text"],
                "score": round(item[0], 4),
                "raw_evidence": round(item[1], 4),
                "cosine": round(item[2], 4),
                "bm25": round(item[3], 3),
            }
            for item in top
        ]
        return {
            "in_scope": in_scope,
            "max_score": round(best_raw, 4),
            "vocab_coverage": round(vocab_coverage, 2),
            "results": results,
        }
