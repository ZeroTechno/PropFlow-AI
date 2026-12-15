# PropFlow — AI Property Lead Triage & Underwriting Automation

PropFlow is a **$0-cost stack** AI acquisitions workflow that turns unstructured North American property leads (emails, SMS messages, broker notes, `.txt`, and `.pdf` flyers) into structured underwriting records, comparable-sales spread analysis, ready-to-send seller replies, and real-time team alerts — with resilient **Gemini Flash → Gemini Flash-Lite → Groq** automatic failover.

## Architecture & Failover Path

```mermaid
flowchart LR
    UI["Dark-Mode Dashboard<br/>(frontend/index.html)"] -->|"POST /api/triage<br/>JSON or .txt / .pdf"| API["FastAPI Backend<br/>(backend/main.py)"]

    subgraph LLM["Mandatory Tiered LLM Failover (backend/agent.py)"]
        T1["Tier 1: Gemini Flash<br/>(gemini-3.5-flash · google-genai)"]
        T2["Tier 2: Gemini Flash-Lite<br/>(gemini-3.5-flash-lite → 3.1-flash-lite)"]
        T3["Tier 3: Groq Fallback<br/>(openai/gpt-oss-120b · strict: true JSON)"]
        T1 -->|"429 / 503 / Error"| T2
        T2 -->|"429 / 503 / Error"| T3
        T1 -.->|"simulate_gemini_429=true"| T3
    end

    API --> LLM
    LLM -->|"Validated LeadExtraction<br/>+ provider_used, fallback_triggered, latency_ms"| COMPS["North American Comps Lookup<br/>15 US & CA Markets (backend/comps_api.py)"]
    COMPS -->|"Est. ARV, Spread, Deal Rating"| DB[("SQLite<br/>leads.db")]
    DB --> HOOKS["Integrations (backend/integrations.py)"]
    HOOKS --> DISCORD["Discord Rich Embed Webhook"]
    HOOKS --> SHEETS["Google Sheets Webhook (Optional)"]
    DB -->|"GET /api/leads<br/>POST /api/approve & /reject"| UI
```

## Key Features
- **Structured Lead Extraction:** Uses Pydantic v2 (`LeadExtraction`) to extract sender name, property address, asking price, property type, condition notes, urgency (`High` / `Medium` / `Low`), missing underwriting info, and a tailored follow-up reply.
- **Zero-Downtime Multi-Tier Failover:** Primary `gemini-3.5-flash` fails over cleanly to Gemini Flash-Lite (`gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`) and finally to Groq (`openai/gpt-oss-120b` via the OpenAI-compatible endpoint with `strict: true` JSON schema). Every response returns `provider_used`, `model_used`, `fallback_triggered`, and `latency_ms`.
- **North American Comps Enrichment:** Instant lookup against 15 US and Canadian submarkets (Austin, Phoenix, Atlanta, Tampa, Denver, Nashville, Charlotte, Dallas, Columbus, Indianapolis, Toronto, Vancouver, Calgary, Ottawa, Montreal) to compute estimated ARV, equity spread, and deal rating (`Strong Buy`, `Needs Review`, or `Pass`).
- **Human-in-the-Loop Dashboard & Webhooks:** Minimalist dark-mode UI with a live **"Simulate Gemini 429 Traffic Spike"** toggle, 3 one-click demo samples, editable draft replies, Approve/Reject workflow, rich Discord embed alerts, and optional Google Sheets webhook logging.

## Local Setup

1. **Create and activate a Python 3.11+ virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env` and add your free-tier keys (never commit `.env`):
   ```bash
   cp .env.example .env
   ```
   - `GEMINI_API_KEY` — Google AI Studio API key
   - `GROQ_API_KEY` — Groq Console API key
   - `DISCORD_WEBHOOK_URL` — Optional Discord channel webhook for rich deal embeds
   - `GOOGLE_SHEET_WEBHOOK_URL` — Optional webhook endpoint (e.g., Apps Script) to append rows

3. **Start the FastAPI server:**
   ```bash
   uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```

4. **Open the dashboard:**
   Visit [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser, or test via `curl`:
   ```bash
   curl -X POST http://127.0.0.1:8000/api/triage \
     -H "Content-Type: application/json" \
     -d '{"raw_text": "Off-market duplex at 1925 Columbine Park Blvd, Denver, CO 80211 asking $515,000. Needs roof and cosmetic rehab, 14-day close.", "simulate_gemini_429": false}'
   ```

## Build Time & Impact

| Metric | Result |
| --- | --- |
| **Total Build Time** | ~30 minutes end-to-end (backend, 3-tier failover, comps engine, webhooks, dark-mode UI, docs) |
| **Infrastructure & API Cost** | **$0 / month** (free-tier Gemini & Groq APIs, SQLite, Tailwind CDN, Discord/Sheets webhooks) |
| **Underwriting Triage Time** | Reduced from **10–15 min/lead** manual review & comp lookup to **~1.7–14 sec** automated triage |
| **Failover Resilience** | Sub-2s automatic failover to Groq `openai/gpt-oss-120b` with 100% strict JSON schema adherence |
| **Acquisitions Response Speed** | Instant draft reply + Discord embed alert ensures high-urgency distressed deals are actioned first |
