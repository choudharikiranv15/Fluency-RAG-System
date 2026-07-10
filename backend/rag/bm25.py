"""
BM25 Keyword Search Index

This module implements a lightweight BM25 (Best Matching 25) keyword search
index that runs alongside the vector database. BM25 excels at exact-match
retrieval for technical terms, error codes, function names, and acronyms
that pure vector/semantic search can miss.

Why BM25 + Vector Search (Hybrid)?
-----------------------------------
- Vector search captures *semantic meaning* ("car" ≈ "automobile")
- BM25 captures *exact keyword matches* ("CVE-2024-1234", "EventType", "Syslog")
- Combining both via Reciprocal Rank Fusion gives the best of both worlds.

The index is persisted as a JSON file alongside the ChromaDB directory.
"""

import json
import os
import re
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi

from backend.db.chroma import CHROMA_DB_DIR

# BM25 index file path (stored next to chroma_db)
BM25_INDEX_FILE = os.path.join(
    os.path.dirname(CHROMA_DB_DIR),
    "bm25_index.json"
)


def _tokenize(text: str) -> List[str]:
    """Simple whitespace + punctuation tokenizer for BM25."""
    text = text.lower()
    # Split on non-alphanumeric characters but keep meaningful tokens
    tokens = re.findall(r'\b[a-z0-9_]+\b', text)
    return tokens


def _load_index() -> Dict[str, Any]:
    """Load BM25 index from disk."""
    if os.path.exists(BM25_INDEX_FILE):
        try:
            with open(BM25_INDEX_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"documents": [], "metadatas": []}


def _save_index(index: Dict[str, Any]):
    """Save BM25 index to disk."""
    os.makedirs(os.path.dirname(BM25_INDEX_FILE), exist_ok=True)
    with open(BM25_INDEX_FILE, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False)


def add_to_bm25_index(chunks: list):
    """
    Add document chunks to the BM25 index.
    
    Args:
        chunks: List of LangChain Document objects with page_content and metadata.
    """
    index = _load_index()
    
    for chunk in chunks:
        index["documents"].append(chunk.page_content)
        index["metadatas"].append(chunk.metadata if chunk.metadata else {})
    
    _save_index(index)
    print(f"[BM25] Indexed {len(chunks)} chunks (total: {len(index['documents'])})")


def bm25_search(query: str, n_results: int = 10) -> List[Dict[str, Any]]:
    """
    Search the BM25 keyword index.
    
    Args:
        query: The search query string.
        n_results: Number of top results to return.
    
    Returns:
        List of dicts with 'content', 'metadata', and 'score' keys.
    """
    index = _load_index()
    
    if not index["documents"]:
        return []
    
    # Tokenize all documents and the query
    tokenized_corpus = [_tokenize(doc) for doc in index["documents"]]
    tokenized_query = _tokenize(query)
    
    if not tokenized_query:
        return []
    
    # Build BM25 model and score
    bm25 = BM25Okapi(tokenized_corpus)
    scores = bm25.get_scores(tokenized_query)
    
    # Get top-N indices sorted by score (descending)
    ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:n_results]
    
    results = []
    for idx in ranked_indices:
        if scores[idx] > 0:  # Only include documents with non-zero BM25 score
            results.append({
                "content": index["documents"][idx],
                "metadata": index["metadatas"][idx],
                "score": float(scores[idx])
            })
    
    return results


def remove_from_bm25_index(source_url: str):
    """
    Remove all entries matching a source URL from the BM25 index.
    
    Args:
        source_url: The URL whose chunks should be removed.
    """
    index = _load_index()
    
    new_docs = []
    new_metas = []
    removed = 0
    
    for doc, meta in zip(index["documents"], index["metadatas"]):
        if meta.get("source", "") != source_url:
            new_docs.append(doc)
            new_metas.append(meta)
        else:
            removed += 1
    
    index["documents"] = new_docs
    index["metadatas"] = new_metas
    _save_index(index)
    
    print(f"[BM25] Removed {removed} chunks for {source_url}")
    return removed


def clear_bm25_index():
    """Clear the entire BM25 index."""
    if os.path.exists(BM25_INDEX_FILE):
        os.remove(BM25_INDEX_FILE)
        print("[BM25] Index cleared.")
