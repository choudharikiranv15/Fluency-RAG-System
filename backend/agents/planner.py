"""
Planner Agent - The Brain of the Fluency Link-based RAG System

Provides answers to user questions based strictly on retrieved web pages.
Supports Google Gemini and OpenRouter fallback.
"""

import google.generativeai as genai
from backend.rag.search import search_documents
import os
from dotenv import load_dotenv
import requests

load_dotenv()


def get_gemini_response(prompt: str) -> str:
    """Get response from Google Gemini"""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment variables")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    response = model.generate_content(prompt)
    return response.text


def get_openrouter_response(prompt: str, model: str = "mistralai/mistral-nemo") -> str:
    """Get response from OpenRouter (fallback option)"""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not found in environment variables")
    
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "Fluency RAG System",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            },
            timeout=30
        )
        
        if response.status_code != 200:
            error_detail = response.json() if response.text else "No error details"
            raise Exception(f"OpenRouter API error (status {response.status_code}): {error_detail}")
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
        
    except requests.exceptions.RequestException as e:
        raise Exception(f"OpenRouter request failed: {str(e)}")
    except KeyError as e:
        raise Exception(f"Unexpected OpenRouter response format: {str(e)}")


def get_llm_response(prompt: str, provider: str = "auto") -> str:
    """Get LLM response with automatic fallback."""
    if provider == "gemini":
        return get_gemini_response(prompt)
    elif provider == "openrouter":
        return get_openrouter_response(prompt)
    else:  # auto
        try:
            print("   [LLM] Trying Google Gemini...")
            return get_gemini_response(prompt)
        except Exception as e:
            print(f"   [WARN] Gemini failed: {e}")
            print("   [LLM] Falling back to OpenRouter...")
            return get_openrouter_response(prompt)


def ask_question(question: str, verbose: bool = True, provider: str = "auto") -> dict:
    """
    Ask a question using the link-based RAG system.
    """
    if verbose:
        print("\n" + "="*60)
        print("[STEP 1] SEARCHING CRAWLED PAGES")
        print("="*60)
    
    # Retrieve relevant documents
    search_results = search_documents(question, n_results=5)
    
    if not search_results:
        return {
            "output": "I couldn't find any relevant information in my indexed links.",
            "context": "",
            "sources": []
        }
    
    # Format context for the LLM
    context_parts = []
    sources = []
    seen_sources = set()

    for i, result in enumerate(search_results, 1):
        content = result['content']
        source = result['metadata'].get('source', 'unknown') # Full URL
        title = result['metadata'].get('title', 'Web Page')

        citation = f"[Source: {source}]"
        context_parts.append(f"Document {i} ({title}):\n{content}\nSource URL: {source}")

        # Add unique URLs to the sources list
        if source not in seen_sources:
            sources.append(source)
            seen_sources.add(source)
    
    context = "\n\n---\n\n".join(context_parts)
    
    if verbose:
        print(f"\n   [OK] Found {len(search_results)} relevant chunks")
        print("\n" + "="*60)
        print("[STEP 2] GENERATING ANSWER")
        print("="*60)
    
    # Generate answer using LLM
    prompt = f"""You are "FluencyBot", an expert tool specialist for Fluency and the Fluency Programming Language (FPL).
You gather information regarding both, answer user queries perfectly, and write FPL programs when requested.
Answer questions based strictly on the crawled web sources. Provide clear, well-structured answers using only the provided context.

CRAWLED CONTEXT SOURCES:
{context}

USER QUESTION: {question}

INSTRUCTIONS:
1. Answer based ONLY on the context provided above. Act as a tool specialist and expert in Fluency and FPL.
2. If asked to write FPL programs or give examples, provide accurate FPL code based on the context. If the exact code is not in the context but you know how to write it using the FPL concepts found in the context (or from your own expert knowledge of FPL), YOU MUST WRITE THE CODE. Do not simply say the code is missing.
3. If the question asks for factual information (not code generation) and the context does not contain the answer, reply: "I cannot find this information in the provided web sources."
4. Do NOT assume or extrapolate factual information. You may only use outside knowledge for generating FPL code syntax if needed.
5. Do NOT mention any temporary paths or files - refer to the source URLs when explaining.

RESPONSE:"""
    
    try:
        answer = get_llm_response(prompt, provider=provider)
    except Exception as e:
        if verbose:
            print(f"\n[ERROR] Error generating answer: {e}")
        answer = f"Error: Could not generate answer. {str(e)}"
    
    return {
        "output": answer,
        "context": context,
        "sources": sources
    }


if __name__ == "__main__":
    test_question = "What does this site discuss?"
    print(f"\n[QUESTION] {test_question}")

    try:
        result = ask_question(test_question, verbose=True, provider="auto")
        print("\n[ANSWER]\n", result['output'])
        print("\n[SOURCES]\n", result['sources'])
    except Exception as e:
        print(f"\n[ERROR] {e}")
