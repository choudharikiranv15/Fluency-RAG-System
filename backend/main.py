"""
FastAPI Backend for Fluency RAG System (URL/Link Ingest version)

This is the main API server that connects the frontend to the link-based RAG backend.

Endpoints:
- POST /ingest-urls: Ingest and crawl web pages
- POST /chat: Ask questions and get answers (with streaming support)
- GET /status: Health check
- GET /documents: Get unique crawled URLs in knowledge base
- DELETE /documents: Delete a specific URL from database
- DELETE /clear: Clear the vector database
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import json
import sys
import io
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Fix Windows encoding issues with stdout/stderr (e.g. printing emojis)
if sys.platform.startswith('win'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    except Exception:
        pass

from backend.rag.ingest import ingest_urls
from backend.agents.planner import ask_question
from backend.db.chroma import get_chroma_client, CHROMA_DB_DIR
from backend.rag.bm25 import remove_from_bm25_index, clear_bm25_index

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Initialize FastAPI app
app = FastAPI(
    title="Fluency Link-based RAG System",
    description="AI-powered Q&A bot built around documentation and web links",
    version="1.0.0"
)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust as needed in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class URLIngestRequest(BaseModel):
    urls: List[str]
    max_depth: Optional[int] = 1
    max_pages: Optional[int] = 20


class ChatRequest(BaseModel):
    question: str
    provider: str = "auto"  # "gemini", "openrouter", or "auto"


class ChatResponse(BaseModel):
    answer: str
    sources: List[str]
    context: str


class StatusResponse(BaseModel):
    status: str
    message: str


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "name": "Fluency RAG System API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "POST /ingest-urls": "Ingest and crawl web pages",
            "POST /chat": "Ask questions (JSON response)",
            "POST /chat/stream": "Ask questions (SSE streaming)",
            "GET /status": "Health check",
            "GET /documents": "List unique crawled URLs",
            "DELETE /documents": "Delete a crawled URL and its chunks",
            "DELETE /clear": "Clear vector database"
        }
    }


# Health check endpoint
@app.get("/status", response_model=StatusResponse)
async def status():
    """Health check endpoint"""
    return StatusResponse(
        status="healthy",
        message="Fluency RAG System is running"
    )


# URL Ingestion endpoint
@app.post("/ingest-urls")
@limiter.limit("10/minute")
async def ingest_web_urls(request: Request, data: URLIngestRequest):
    """
    Ingest and crawl web links into the vector database.
    """
    if not data.urls:
        raise HTTPException(status_code=400, detail="No URLs provided")
        
    try:
        # Check and clean urls
        valid_urls = [url.strip() for url in data.urls if url.strip().startswith(('http://', 'https://'))]
        if not valid_urls:
            raise HTTPException(
                status_code=400,
                detail="Invalid URL formats. URLs must start with http:// or https://"
            )
            
        # Optional: Check duplicates in Chroma
        try:
            client = get_chroma_client()
            collection = client.get_or_create_collection("rag_collection")
            result = collection.get(include=['metadatas'])
            existing_urls = set()
            for meta in result['metadatas']:
                if meta and 'source' in meta:
                    existing_urls.add(meta['source'])
                    
            duplicates = [url for url in valid_urls if url in existing_urls]
            if len(duplicates) == len(valid_urls) and len(valid_urls) == 1:
                # If we ingest just one duplicate URL
                raise HTTPException(
                    status_code=409,
                    detail=f"URL already crawled: {duplicates[0]}. If you want to re-crawl, delete it first."
                )
        except HTTPException:
            raise
        except Exception as e:
            print(f"[WARN] Could not check duplicate links: {e}")

        # Run ingestion
        stats = ingest_urls(valid_urls, max_depth=data.max_depth, max_pages=data.max_pages)
        
        return {
            "status": "success",
            "message": f"Successfully crawled {stats['urls_processed']} links",
            "stats": stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Link crawling failed: {str(e)}")


# Chat endpoint
@app.post("/chat", response_model=ChatResponse)
@limiter.limit("20/minute")
async def chat(request: Request, chat_data: ChatRequest):
    """
    Ask a question and get an AI answer strictly based on crawled link contents.
    """
    if not chat_data.question or len(chat_data.question.strip()) == 0:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # Validate question length (max 500 characters)
    MAX_QUESTION_LENGTH = 500
    if len(chat_data.question) > MAX_QUESTION_LENGTH:
        raise HTTPException(
            status_code=400, 
            detail=f"Question too long. Maximum is {MAX_QUESTION_LENGTH} characters."
        )
    
    try:
        # Get answer from agent
        result = ask_question(
            chat_data.question,
            verbose=False,
            provider=chat_data.provider
        )
        
        return ChatResponse(
            answer=result['output'],
            sources=result['sources'],
            context=result['context']
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate answer: {str(e)}")


# Streaming chat endpoint
@app.post("/chat/stream")
@limiter.limit("20/minute")
async def chat_stream(request: Request, chat_data: ChatRequest):
    """
    Streaming version of the chat endpoint.
    """
    if not chat_data.question or len(chat_data.question.strip()) == 0:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    MAX_QUESTION_LENGTH = 500
    if len(chat_data.question) > MAX_QUESTION_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Question too long. Maximum is {MAX_QUESTION_LENGTH} characters."
        )

    async def generate():
        try:
            yield f"data: {json.dumps({'type': 'thinking', 'message': 'Searching crawled pages...'})}\n\n"

            from backend.rag.search import search_documents

            # Search for relevant documents
            search_results = search_documents(chat_data.question, n_results=5)

            if not search_results:
                yield f"data: {json.dumps({'type': 'answer', 'content': 'I could not find any relevant information in my indexed links.'})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                return

            # Send sources
            sources = []
            for result in search_results:
                source = result['metadata'].get('source', 'unknown')
                title = result['metadata'].get('title', '')
                citation = source
                if title:
                    citation = f"{title} ({source})"
                sources.append(citation)

            yield f"data: {json.dumps({'type': 'sources', 'sources': list(set(sources))})}\n\n"
            yield f"data: {json.dumps({'type': 'thinking', 'message': 'Generating response...'})}\n\n"

            result = ask_question(
                chat_data.question,
                verbose=False,
                provider=chat_data.provider
            )

            # Send answer
            yield f"data: {json.dumps({'type': 'answer', 'content': result['output']})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# Get unique crawled URLs
@app.get("/documents")
async def list_documents():
    """
    List all crawled URLs currently indexed in the knowledge base.
    """
    try:
        if not os.path.exists(CHROMA_DB_DIR):
            return {"documents": []}

        client = get_chroma_client()
        collection = client.get_or_create_collection("rag_collection")

        result = collection.get(include=['metadatas'])
        metadatas = result['metadatas']

        # Extract unique source URLs
        unique_urls = set()
        for meta in metadatas:
            if not meta:
                continue
            source = meta.get('source')
            if source and source.startswith(('http://', 'https://')):
                unique_urls.add(source)

        return {"documents": sorted(list(unique_urls))}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list crawled URLs: {str(e)}")


def normalize_url(url: str) -> str:
    """Helper to normalize URLs for comparison."""
    if not url:
        return ""
    # Remove scheme
    normalized = url.replace("https://", "").replace("http://", "")
    # Remove www.
    if normalized.startswith("www."):
        normalized = normalized[4:]
    # Remove trailing slash
    if normalized.endswith("/"):
        normalized = normalized[:-1]
    return normalized.lower()


# Delete a crawled URL and its chunks
@app.delete("/documents")
async def delete_document(url: str):
    """
    Delete a specific crawled URL and remove all of its chunks from ChromaDB.
    """
    try:
        client = get_chroma_client()
        collection = client.get_or_create_collection("rag_collection")

        result = collection.get(include=['metadatas'])
        ids = result['ids']
        metadatas = result['metadatas']

        target_norm = normalize_url(url)
        ids_to_delete = []
        for doc_id, meta in zip(ids, metadatas):
            if not meta:
                continue
            doc_source = meta.get('source', '')
            if target_norm == normalize_url(doc_source):
                ids_to_delete.append(doc_id)

        if ids_to_delete:
            collection.delete(ids=ids_to_delete)
            # Also remove from BM25 index
            remove_from_bm25_index(url)
            return {
                "status": "success",
                "message": f"Successfully deleted URL {url} ({len(ids_to_delete)} chunks removed)"
            }
        else:
            return {
                "status": "warning",
                "message": f"No indexed content found for URL: {url}"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete URL: {str(e)}")


# Clear database endpoint
@app.delete("/clear")
async def clear_database():
    """
    Clear the vector database.
    """
    try:
        client = get_chroma_client()
        client.reset()
        # Also clear BM25 index
        clear_bm25_index()
        return {
            "status": "success",
            "message": "Vector database and BM25 index cleared successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear database: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
