"""
Hybrid Search Module (Vector + BM25 + Reranking)

This module implements a production-grade retrieval pipeline:

1. Vector Search (ChromaDB) — captures semantic meaning
2. BM25 Keyword Search — captures exact term matches
3. Reciprocal Rank Fusion (RRF) — merges both result sets
4. Cross-Encoder Reranking — re-scores for precise relevance

This hybrid approach ensures that both conceptual queries ("how to integrate logs")
and exact-match queries ("EventType", "Syslog") return highly relevant results.
"""

from typing import List, Dict, Any, Optional
from langchain_chroma import Chroma
from backend.db.chroma import get_chroma_client
from backend.rag.embed import get_embeddings
from backend.rag.bm25 import bm25_search
from backend.rag.reranker import rerank


def _vector_search(query: str, n_results: int = 10, min_score: float = 0.1, filter_domain: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Perform vector similarity search against ChromaDB.
    
    Returns:
        List of dicts with 'content', 'metadata', and 'score' keys.
    """
    try:
        client = get_chroma_client()
        embedding_function = get_embeddings()
        
        vector_store = Chroma(
            client=client,
            collection_name="rag_collection",
            embedding_function=embedding_function,
        )
        
        filter_args = None
        if filter_domain:
            filter_args = {"source": {"$contains": filter_domain}}

        results_with_scores = vector_store.similarity_search_with_score(query, k=n_results, filter=filter_args)
        
        results = []
        for doc, distance in results_with_scores:
            similarity = 1 / (1 + distance)
            if similarity >= min_score:
                results.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": similarity
                })
        
        return results
        
    except Exception as e:
        print(f"   [ERROR] Vector search error: {e}")
        return []


def _reciprocal_rank_fusion(
    vector_results: List[Dict[str, Any]],
    bm25_results: List[Dict[str, Any]],
    k: int = 60
) -> List[Dict[str, Any]]:
    """
    Merge vector and BM25 results using Reciprocal Rank Fusion (RRF).
    
    RRF score = sum( 1 / (k + rank) ) for each result list the document appears in.
    This is the industry standard for combining heterogeneous search results.
    
    Args:
        vector_results: Results from vector similarity search.
        bm25_results: Results from BM25 keyword search.
        k: RRF constant (default 60, as per the original RRF paper).
    
    Returns:
        Merged and sorted list of unique documents with RRF scores.
    """
    # Use content as the deduplication key
    doc_scores = {}  # content_hash -> {"doc": ..., "rrf_score": float}
    
    # Score vector results
    for rank, result in enumerate(vector_results, 1):
        key = hash(result["content"])
        if key not in doc_scores:
            doc_scores[key] = {"doc": result, "rrf_score": 0.0}
        doc_scores[key]["rrf_score"] += 1.0 / (k + rank)
    
    # Score BM25 results
    for rank, result in enumerate(bm25_results, 1):
        key = hash(result["content"])
        if key not in doc_scores:
            doc_scores[key] = {"doc": result, "rrf_score": 0.0}
        doc_scores[key]["rrf_score"] += 1.0 / (k + rank)
    
    # Sort by RRF score (descending)
    merged = sorted(doc_scores.values(), key=lambda x: x["rrf_score"], reverse=True)
    
    # Return documents with their RRF scores
    results = []
    for entry in merged:
        doc = entry["doc"]
        doc["score"] = entry["rrf_score"]
        results.append(doc)
    
    return results


def search_documents(query: str, n_results: int = 5, min_score: float = 0.3, filter_domain: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Search for documents using the full hybrid pipeline:
    Vector Search + BM25 → RRF Fusion → Cross-Encoder Reranking.
    
    Args:
        query: The search query
        n_results: Number of final results to return (default: 5)
        min_score: Minimum similarity score threshold for vector search
        filter_domain: Optional substring to filter sources (e.g. "fluency.readme.io")
        
    Returns:
        List of dictionaries with 'content' and 'metadata' keys, reranked
        by a cross-encoder for maximum relevance.
    """
    print(f"[SEARCH] Hybrid search for: '{query}'")
    
    # Step 1: Vector search (semantic)
    print("   [1/4] Running vector search...")
    vector_results = _vector_search(query, n_results=n_results * 3, min_score=0.1, filter_domain=filter_domain)
    print(f"         Found {len(vector_results)} vector results")
    
    # Step 2: BM25 search (keyword)
    print("   [2/4] Running BM25 keyword search...")
    bm25_results = bm25_search(query, n_results=n_results * 3)
    print(f"         Found {len(bm25_results)} BM25 results")
    
    # Step 3: Reciprocal Rank Fusion
    print("   [3/4] Merging with Reciprocal Rank Fusion...")
    fused_results = _reciprocal_rank_fusion(vector_results, bm25_results)
    print(f"         Fused into {len(fused_results)} unique candidates")
    
    if not fused_results:
        print("   [WARN] No results found from either search method.")
        return []
    
    # Step 4: Cross-Encoder Reranking
    print("   [4/4] Reranking with cross-encoder...")
    reranked_results = rerank(query, fused_results, top_n=n_results)
    
    if reranked_results:
        print(f"   [OK] Returning {len(reranked_results)} reranked results")
    else:
        print(f"   [WARN] No results survived reranking")
    
    return reranked_results


def search_with_scores(query: str, n_results: int = 5) -> List[tuple]:
    """
    Search with similarity scores (for debugging/analysis).
    Uses the full hybrid pipeline.
    
    Returns:
        List of (Document, score) tuples
    """
    results = search_documents(query, n_results=n_results)
    
    print(f"[SEARCH] Search results with scores:")
    for result in results:
        score = result.get('rerank_score', result.get('score', 0))
        print(f"   Score: {score:.3f} | Source: {result['metadata'].get('source', 'unknown')}")
    
    return results


if __name__ == "__main__":
    # Test search
    test_query = "how can a customer integrate all logs sources to the fluency?"
    results = search_documents(test_query, n_results=3)
    
    if results:
        print(f"\nTop result:")
        print(results[0]['content'][:300] + "...")
