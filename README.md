# Fluency RAG System: Intelligent Knowledge Base

An intelligent, secure, and production-ready document question-answering system powered by AI agents, vector databases, and modern web technologies. This high-level architecture is designed for scale and enterprise readiness.

---

## 🎯 High-Level Overview

This system allows users to seamlessly ingest knowledge from multiple sources (documents and web links) and query them through an intuitive chat interface. Powered by Retrieval-Augmented Generation (RAG), the system ensures every answer is grounded in factual, ingested data and properly cited.

### **Core Capabilities**
- **Multi-Format & Web Ingestion:** Support for PDF, DOCX, PPTX, XLSX, TXT files, and deep web crawling.
- **Agentic Reasoning:** Uses the ReAct pattern to autonomously plan, search, and answer questions.
- **Semantic Search:** Powered by ChromaDB and high-quality embeddings.
- **Source Citations:** Every answer cites specific documents and URLs.

### **Production-Ready Security**
- **Rate Limiting:** Protects against API abuse.
- **Validation:** Strict file size checks and input sanitization.
- **Duplicate Prevention:** Automatically detects and blocks duplicate file uploads or URL crawls.

---

## 🏗️ System Architecture & Diagram

The system follows a modular architecture separating the user interface, API gateway, vector store, and AI models.

```mermaid
flowchart TD
    %% Styling
    classDef client fill:#3b82f6,stroke:#2563eb,stroke-width:2px,color:white;
    classDef api fill:#10b981,stroke:#059669,stroke-width:2px,color:white;
    classDef db fill:#f59e0b,stroke:#d97706,stroke-width:2px,color:white;
    classDef llm fill:#8b5cf6,stroke:#7c3aed,stroke-width:2px,color:white;

    %% Nodes
    A[Frontend React App]:::client
    B[FastAPI Backend]:::api
    C[Document Loaders]:::api
    D[Web Crawler]:::api
    E[(ChromaDB Vector Store)]:::db
    F[Agentic Workflow Pipeline]:::api
    G[Gemini LLM / Embedding Model]:::llm

    %% Connections
    A <-->|HTTP/REST| B
    B --> C
    B --> D
    C -->|Extract Text| F
    D -->|Scrape Web| F
    F <-->|Generate Embeddings| G
    F <-->|Store & Query Vectors| E
    B <-->|Chat & Retrieval| F
    F <-->|Reasoning & Generation| G
```

### 🔄 How the Agentic Workflow Pipeline Works

The **Agentic Workflow Pipeline** (Node F) is the brain of the system, acting as an intelligent intermediary between raw data, the vector database, and the Large Language Model (LLM). It abandons traditional linear prompt chaining in favor of a dynamic, reasoning-based approach (often using the ReAct pattern). 

Here are the key components and how they operate within the pipeline:

1. **Ingestion & Processing Component**: 
   - Receives extracted text from the Document Loaders (PDF, DOCX, etc.) or Web Crawler.
   - Applies the recursive chunking strategy to break text into manageable, overlapping segments.
   - Passes chunks to the Embedding Model (Node G) to generate semantic vectors, which are then stored in ChromaDB (Node E).

2. **The Planner Agent**: 
   - When a user asks a question via the frontend, the Planner evaluates the query's intent.
   - It formulates an optimized search strategy, deciding which keywords or semantic concepts will yield the best results from the vector store.

3. **The Retriever Component**: 
   - Executes the semantic search against ChromaDB using vector similarity.
   - Retrieves the top most relevant chunks and securely passes them back to the reasoning pipeline.

4. **The Validator Agent**:
   - Evaluates the retrieved context to ensure it actually contains the answer to the user's question. 
   - It packages the verified context and the user query, instructing the LLM (Node G) to generate an answer *strictly grounded* in the retrieved sources. If the answer isn't in the context, the bot is instructed to admit it doesn't know.

5. **Generation & Citation Mapping**:
   - The LLM generates the response, and the pipeline maps the utilized context chunks back to their original source files or URLs. It appends these as verified citations before streaming the final response to the user.
---

## 🧠 System Design Strategies

Our architecture incorporates several modern system design strategies to ensure high performance and scalability:

1. **Decoupled Architecture:** The frontend (React) and backend (FastAPI) are completely separated. This allows independent scaling, deployment, and technology upgrades.
2. **Asynchronous Processing:** The FastAPI backend relies on asynchronous processing (`async/await`) to handle multiple concurrent requests without blocking, enabling high-throughput data ingestion and responsive chat streaming.
3. **Agentic RAG Pattern:** Rather than a simple prompt chain, we utilize an agentic reasoning loop. The AI acts as a "Planner" and "Validator" to evaluate if the retrieved context is sufficient, ensuring fewer hallucinations and higher accuracy.
4. **Local Vector Store for Low Latency:** By using ChromaDB as a local persistent vector store, we achieve sub-millisecond retrieval latency without the network overhead of cloud-based vector databases.

---

## ✂️ Data Chunking Strategy

To optimize retrieval accuracy, we employ an advanced chunking strategy:

- **Recursive Character Text Splitting:** Documents are split based on a hierarchy of characters (paragraphs, sentences, words). This ensures chunks are broken at natural linguistic boundaries rather than cutting words in half.
- **Chunk Size:** Configured to ~1000 tokens per chunk. This provides enough context for the LLM to understand the semantic meaning without overwhelming the prompt limit.
- **Chunk Overlap:** We use an overlap of ~200 tokens between sequential chunks. This overlap is critical for preserving context across chunk boundaries, ensuring that ideas spanning multiple paragraphs are not lost during retrieval.

---

## 📚 Tech Stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide Icons
- **Backend:** Python, FastAPI, Uvicorn, SlowAPI (Rate Limiting)
- **AI/LLM:** Google Gemini API, LangChain
- **Vector Database:** ChromaDB

> **Performance Note:** FastAPI was selected for its native `async` support and high performance. It is served by **Uvicorn**, a lightning-fast ASGI server built on `uvloop`, enabling high-concurrency handling and real-time token streaming.

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.11+**
- **Node.js 18+**
- **Google Gemini API Key**

### 2. Backend Setup
```bash
git clone <repo-url>
cd Fluency-RAG-System
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows
pip install -r requirements.txt
```
*Create a `.env` file and add `GEMINI_API_KEY=your_key_here`*

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 4. Running the System
1. **Start Backend:** `python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000`
2. **Start Frontend:** `npm run dev` (in a separate terminal)
3. **Open Browser:** Go to `http://localhost:5173`
