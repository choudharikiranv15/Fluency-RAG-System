# Standard Operating Procedure (SOP): Fluency RAG System

## 1. Why this is built?
In the cybersecurity domain, Security Operations Center (SOC) analysts, engineers, and incident responders are frequently overwhelmed by massive volumes of log data, intricate tool documentation, and complex domain-specific languages like the Fluency Programming Language (FPL). 

This Agentic RAG (Retrieval-Augmented Generation) System is built to solve these critical bottlenecks:
- **Accelerate Security Operations:** Quickly retrieve exact configurations, FPL scripts, and integration steps without manually scouring through lengthy wikis or documentation sites.
- **Reduce Mean Time to Resolution (MTTR):** Provide security teams with instant, grounded answers regarding log source integrations (e.g., AWS CloudWatch, Cisco Umbrella, Local Syslog).
- **Prevent Hallucinations in SecOps:** Security operations cannot tolerate inaccurate AI advice. This system strictly limits answers to validated, ingested sources, ensuring a high degree of operational safety, reliability, and accuracy.

## 2. How to build?
### Prerequisites
- Python 3.11+
- Node.js 18+
- Active API Key for Google Gemini

### Backend Setup
1. Clone the repository and navigate to the project directory.
2. Initialize a Python virtual environment: `python -m venv venv`
3. Activate the environment: `.\venv\Scripts\Activate.ps1` (Windows) or `source venv/bin/activate` (Linux/Mac).
4. Install dependencies: `pip install -r requirements.txt`
5. Create a `.env` file in the root directory and add: `GEMINI_API_KEY=your_api_key_here`
6. Start the API Server: `python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000`

### Frontend Setup
1. Navigate to the `frontend` directory.
2. Install dependencies: `npm install`
3. Start the UI: `npm run dev`

## 3. How to use?
1. **Access the System:** Navigate to `http://localhost:5173` in your web browser.
2. **Ingest Knowledge:** 
   - Use the **Upload Area** to ingest local documentation files (PDFs, DOCX, TXT, etc.).
   - Use the **Web Crawler** input to ingest URLs (e.g., official Fluency documentation or FPL references). The system will recursively crawl and index these pages.
3. **Query the System:**
   - Type your security, integration, or FPL query into the chat box.
   - Example: *"Write an FPL script to parse AWS CloudTrail logs."* or *"How do I integrate Cisco Umbrella events?"*
4. **Review Citations:** Always verify the generated response by checking the cited sources provided at the bottom of the AI's answer.

## 4. Usecases
This system is highly adaptable for various security-focused scenarios:
- **Log Source Integration Assistance:** Instantly retrieve step-by-step guides for connecting new log sources (e.g., AWS Firehose, Syslog collectors) to the SIEM.
- **FPL Code Generation:** Generate syntax-accurate Fluency Programming Language scripts for data parsing, correlation, or alert generation based on official FPL documentation.
- **Incident Playbook Retrieval:** Upload organization-specific incident response playbooks and query the bot during an active incident for exact mitigation steps.
- **Compliance & Auditing:** Query ingested compliance frameworks (NIST, SOC2, ISO27001) mapped against internal policies to rapidly assess organizational posture.

## 5. Helpful Info & Security Guidelines
- **Data Privacy:** All vector data is stored locally in the `chroma_db` directory. No proprietary documents are uploaded to a public cloud vector store.
- **API Rate Limiting:** The backend is protected by SlowAPI to prevent denial-of-service (DoS) attacks or API token exhaustion. 
- **Prompt Integrity:** The AI agents are hard-coded to refuse answering questions outside of the ingested context. If a user asks a general or unrelated question, it will gracefully decline, maintaining the integrity of the tool.
