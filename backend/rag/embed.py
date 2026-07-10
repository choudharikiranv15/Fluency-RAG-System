"""
Embedding Module

This module provides text embedding functionality using modern, high-quality models.

Embedding Strategy (2026):
---------------------------
We use Google's Gemini Embedding model as the primary embedding engine for
cloud-quality semantic representations. A local HuggingFace model serves as
a zero-cost fallback for offline or API-limited scenarios.

Two Options:
1. Google Gemini Embedding (Cloud, Highest Quality, 768-dim)
2. HuggingFace all-mpnet-base-v2 (Local, Free, 768-dim)
"""

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import os
from dotenv import load_dotenv

load_dotenv()


def get_embeddings(use_local=True):
    """
    Returns the embedding model.
    
    Strategy:
    1. Use local HuggingFace by default (no API limits!)
    2. Can switch to Google Gemini if needed
    
    Args:
        use_local: If True, use local embeddings. If False, try Google first.
    
    This ensures the system works even without an API key!
    """
    
    # For initial testing, use local embeddings to avoid rate limits
    if use_local:
        print("[LOCAL] Using HuggingFace embeddings (all-mpnet-base-v2)")
        print("   First run will download the model (~420MB)")
        
        return HuggingFaceEmbeddings(
            model_name="all-mpnet-base-v2",
            model_kwargs={'device': 'cpu'},  # Use 'cuda' if you have GPU
            encode_kwargs={'normalize_embeddings': True}  # Improves similarity search
        )
    
    # Try Google Gemini if requested
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if api_key:
        try:
            print("[EMBED] Using Google Gemini Embedding (Cloud)")
            return GoogleGenerativeAIEmbeddings(
                model="models/gemini-embedding-exp-03-07",
                google_api_key=api_key
            )
        except Exception as e:
            print(f"[WARN] Google Embeddings failed: {e}")
            print("[WARN] Falling back to local embeddings...")
    
    # Fallback to local embeddings
    print("[EMBED] Using local HuggingFace embeddings (all-mpnet-base-v2)")
    print("   First run will download the model (~420MB)")
    
    return HuggingFaceEmbeddings(
        model_name="all-mpnet-base-v2",
        model_kwargs={'device': 'cpu'},  # Use 'cuda' if you have GPU
        encode_kwargs={'normalize_embeddings': True}  # Improves similarity search
    )


if __name__ == "__main__":
    # Test embeddings
    embeddings = get_embeddings()
    test_text = "This is a test sentence."
    vector = embeddings.embed_query(test_text)
    print(f"\n[OK] Embedding generated!")
    print(f"   Text: '{test_text}'")
    print(f"   Vector dimension: {len(vector)}")
    print(f"   First 5 values: {vector[:5]}")
