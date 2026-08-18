# Composio 100-App Research Agent — AI Product Ops Pipeline

An automated research pipeline and analysis engine built to evaluate the API surfaces, authentication methods, access tier requirements, and AI agent toolkit viability for 100 applications across 10 core categories.

## Architecture

1. **Layer 1: Native Composio SDK Toolkit Lookup (`composio`)**  
   Queries Composio's verified catalog (`composio.toolkits.get`) as ground truth for verified auth schemes and immediate availability.
2. **Layer 2: Grounded Gemini Research Agent (`google-genai`)**  
   Fallback engine leveraging `gemini-3.6-flash` paired with live Google Search grounding to retrieve current developer documentation and parse exact schema outputs.
3. **Layer 3: Verification & Auditing Loop**  
   Deterministic 15-app sampling pipeline cross-checking Pass 1 outputs against primary documentation, generating `results_v2.json`.

---

## Setup & Execution

### 1. Virtual Environment & Dependencies
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install composio google-genai python-dotenv pandas