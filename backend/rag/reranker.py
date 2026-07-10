"""
Cross-Encoder Reranker Module

This module provides a reranking layer that dramatically improves retrieval
precision. After the initial retrieval (hybrid search) fetches candidate
chunks, the reranker re-scores each one using a cross-encoder model.

Why Reranking?
--------------
- Initial retrieval (vector/BM25) is fast but approximate.
- A cross-encoder jointly encodes the query AND document together,
  producing a much more accurate relevance score.
- This ensures the #1 result is truly the most relevant, not just
  the closest vector or the highest keyword match.

Model: cross-encoder/ms-marco-MiniLM-L-6-v2
- Lightweight (~80MB), fast inference on CPU.
- Trained on MS MARCO passage ranking dataset.
- Industry standard for production reranking.
"""

from sentence_transformers import CrossEncoder
from typing import List, Dict, Any

# Lazy-loaded singleton to avoid reloading the model on every call
_reranker_model = None


def _get_reranker():
    """Load the cross-encoder model (singleton pattern)."""
    global _reranker_model
    if _reranker_model is None:
        print("[RERANKER] Loading cross-encoder model (first call)...")
        _reranker_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
        print("[RERANKER] Model loaded successfully.")
    return _reranker_model


def rerank(query: str, candidates: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
    """
    Rerank candidate documents using a cross-encoder for precise relevance scoring.
    
    Args:
        query: The user's search query.
        candidates: List of dicts with 'content', 'metadata', and 'score' keys
                    (output from hybrid search).
        top_n: Number of top results to return after reranking.
    
    Returns:
        List of reranked dicts, sorted by cross-encoder relevance score (highest first).
    """
    if not candidates:
        return []
    
    model = _get_reranker()
    
    # Create query-document pairs for the cross-encoder
    pairs = [(query, candidate["content"]) for candidate in candidates]
    
    # Get cross-encoder scores
    scores = model.predict(pairs)
    
    # Attach reranker scores to candidates
    for i, candidate in enumerate(candidates):
        candidate["rerank_score"] = float(scores[i])
    
    # Sort by reranker score (descending) and return top-N
    reranked = sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)[:top_n]
    
    print(f"[RERANKER] Reranked {len(candidates)} candidates -> top {len(reranked)}")
    if reranked:
        print(f"   [INFO] Top rerank score: {reranked[0]['rerank_score']:.4f}")
    
    return reranked
