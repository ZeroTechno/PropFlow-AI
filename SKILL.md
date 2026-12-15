# Project Rules & Engineering Standards

## 1. Cost Constraint
- **$0-cost stack only.** Every library, API, database, hosting option, and integration must operate strictly within free tiers or open-source tooling. Do not introduce paid services, paid API tiers, or paid dependencies.

## 2. Approved Tech Stack
- **Language:** Python 3.11+
- **Web Framework:** FastAPI
- **Data Validation & Schemas:** Pydantic v2
- **Primary LLM SDK:** `google-genai` (official Google GenAI SDK — do not use legacy `google-generativeai`)
- **Fallback LLM SDK:** `openai` Python SDK configured against Groq's OpenAI-compatible endpoint (`https://api.groq.com/openai/v1`)

## 3. Secrets & Configuration Security
- **Never hardcode API keys, webhook URLs, tokens, or secrets** in source code, scripts, tests, commits, or logs.
- Load all configuration exclusively from environment variables (`.env` locally).
- Keep `.env` untracked via `.gitignore` and mirror all required variable names as empty placeholders in `.env.example`:
  - `GEMINI_API_KEY`
  - `GROQ_API_KEY`
  - `DISCORD_WEBHOOK_URL`
  - `GOOGLE_SHEET_WEBHOOK_URL`

## 4. Mandatory LLM Failover & Observability
Every LLM call in this repository **must** implement deterministic primary-to-fallback failover with structured outputs and standardized telemetry:

1. **Tier 1 (Primary):** `gemini-3.5-flash` via the `google-genai` SDK.
2. **Tier 2 (Gemini Flash-Lite Failover):** `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` via the `google-genai` SDK if Tier 1 is rate-limited (`429`), overloaded (`503`), or errors.
3. **Tier 3 (Final Fallback):** Groq `openai/gpt-oss-120b` via the `openai` SDK with a JSON Schema `response_format` enforcing `"strict": true` if all Gemini Flash tiers fail or `simulate_gemini_429=true`.
4. **Failover Trigger:** Automatically advance down the chain whenever a tier raises an API/network/timeout/rate-limit/high-demand error or fails Pydantic v2 schema validation.
5. **Required Response Metadata:** Every LLM wrapper result must include:
   - `provider_used` (`str`): Identifier of the provider that fulfilled the request (e.g., `"gemini"` or `"groq"`).
   - `model_used` (`str`): Exact model that fulfilled the request (e.g., `"gemini-3.5-flash"`, `"gemini-3.5-flash-lite"`, `"gemini-3.1-flash-lite"`, or `"openai/gpt-oss-120b"`).
   - `fallback_triggered` (`bool`): `false` when served by Tier 1 (`gemini-3.5-flash`); `true` when served by any fallback tier (Flash-Lite or Groq).
   - `latency_ms` (`int` | `float`): Measured end-to-end call latency in milliseconds.
6. **Schema Validation:** Validate structured outputs with Pydantic v2 models before returning them to callers.

## 5. Frontend & Demo Standards
- Build the UI as a single-file minimalist dark-mode dashboard (`frontend/index.html`) using Tailwind CSS CDN and vanilla JavaScript (no heavy frontend build step).
- Support a `simulate_gemini_429` boolean flag on triage requests so failover behavior can be demonstrated on demand.