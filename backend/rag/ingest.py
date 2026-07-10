"""
URL Ingestion Pipeline

This module handles:
1. Crawling/scraping content from target web links.
2. Chunking web pages into smaller texts.
3. Generating text embeddings.
4. Storing the chunks in Chroma vector database AND the BM25 keyword index.
"""

from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.rag.embed import get_embeddings
from backend.db.chroma import get_chroma_client, CHROMA_DB_DIR
from backend.loaders.web import crawl_domain, load_url
from backend.rag.bm25 import add_to_bm25_index


def ingest_urls(urls: List[str], max_depth: int = 1, max_pages: int = 25) -> Dict[str, Any]:
    """
    Ingest a list of URLs into the vector database.
    Supports recursive crawling if max_depth > 0.
    
    Returns:
        dict with statistics about the ingestion
    """
    documents = []
    stats = {
        "urls_processed": 0,
        "urls_failed": 0,
        "total_chunks": 0,
        "total_documents": 0
    }
    
    print("\n" + "="*60)
    print("STEP 1: FETCHING / CRAWLING WEB LINKS")
    print("="*60)
    
    for url in urls:
        url = url.strip()
        if not url:
            continue
            
        try:
            # If max_depth is 0, we fetch just the single page
            if max_depth == 0:
                docs = load_url(url)
            else:
                docs = crawl_domain(url, max_depth=max_depth, max_pages=max_pages)
                
            if docs:
                documents.extend(docs)
                stats["urls_processed"] += 1
                stats["total_documents"] += len(docs)
            else:
                stats["urls_failed"] += 1
        except Exception as e:
            print(f"[ERROR] Failed to process URL {url}: {e}")
            stats["urls_failed"] += 1

    if not documents:
        print("\n[WARN] No documentation content to ingest!")
        return stats
    
    # Step 2: Chunking
    print("\n" + "="*60)
    print("STEP 2: CHUNKING WEB CONTENT")
    print("="*60)
    print(f"Splitting {len(documents)} document pages into chunks...")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    
    splits = text_splitter.split_documents(documents)
    stats["total_chunks"] = len(splits)
    print(f"[OK] Created {len(splits)} chunks")
    
    # Step 3: Embedding and Storage (ChromaDB)
    print("\n" + "="*60)
    print("STEP 3: GENERATING EMBEDDINGS & STORING IN CHROMADB")
    print("="*60)
    
    embedding_function = get_embeddings()
    client = get_chroma_client()
    
    vector_store = Chroma(
        client=client,
        collection_name="rag_collection",
        embedding_function=embedding_function,
    )
    
    print(f"Adding {len(splits)} chunks to vector database...")
    vector_store.add_documents(documents=splits)
    
    # Step 4: BM25 Keyword Index
    print("\n" + "="*60)
    print("STEP 4: INDEXING IN BM25 KEYWORD STORE")
    print("="*60)
    
    add_to_bm25_index(splits)
    
    print(f"\n[OK] INGESTION COMPLETE!")
    print(f"   URLs processed successfully: {stats['urls_processed']}")
    print(f"   URLs failed: {stats['urls_failed']}")
    print(f"   Total scraped pages: {stats['total_documents']}")
    print(f"   Total chunks stored: {stats['total_chunks']}")
    print(f"   Database location: {CHROMA_DB_DIR}")
    
    return stats


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        urls = sys.argv[1:]
        ingest_urls(urls, max_depth=1, max_pages=5)
    else:
        print("Usage: python -m backend.rag.ingest <url1> <url2> ...")
