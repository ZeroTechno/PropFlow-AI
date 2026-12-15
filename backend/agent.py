"""PropFlow LLM lead extraction agent with mandatory Gemini -> Groq failover."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
import logging
import os
import time
from typing import Any, Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()

logger = logging.getLogger(__name__)

GEMINI_PRIMARY_MODEL = os.getenv("GEMINI_PRIMARY_MODEL", "gemini-3.5-flash")
GEMINI_LITE_MODELS = [
    m.strip()
    for m in os.getenv(
        "GEMINI_LITE_MODELS",
        "gemini-3.5-flash-lite,gemini-3.1-flash-lite",
    ).split(",")
    if m.strip()
]
GEMINI_FAILOVER_CHAIN = [GEMINI_PRIMARY_MODEL, *GEMINI_LITE_MODELS]
GEMINI_TIMEOUT_S = float(os.getenv("GEMINI_TIMEOUT_S", "5.0"))
GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_TIMEOUT_S = float(os.getenv("GROQ_TIMEOUT_S", "15.0"))

SYSTEM_PROMPT = """You are PropFlow, an expert North American real estate acquisitions and underwriting analyst.
Extract structured property lead details from the raw inbound message, email, SMS, or broker flyer.

Rules:
- Populate every required field accurately from the provided text.
- If sender_name is not stated, return "Unknown".
- If property_address is missing, return "Unknown".
- asking_price must be a numeric float in local currency (e.g., 385000.0). If not mentioned, return 0.0 and list "Asking price" in missing_info.
- property_type should be a clear category (e.g., "Single Family", "Duplex", "Townhouse", "Condo", "Multi-Family", or "Unknown").
- urgency_level must be exactly one of: "High", "Medium", or "Low".
- missing_info must list concrete underwriting gaps (e.g., square footage, roof/HVAC age, current rent roll, repair estimate, closing timeline, inspection access).
- draft_reply must be a concise, polite, ready-to-send acquisitions reply acknowledging the lead and asking for any missing underwriting info.
- Return valid JSON strictly matching the schema."""


class LeadExtraction(BaseModel):
    sender_name: str = Field(..., description="Name of the sender, seller, agent, or wholesaler.")
    property_address: str = Field(..., description="Full property address including city and state/province.")
    asking_price: float = Field(..., description="Asking price as a float; 0.0 if not specified.")
    property_type: str = Field(..., description="Property category such as Single Family, Duplex, Townhouse, Condo, or Multi-Family.")
    condition_notes: str = Field(..., description="Summary of property condition, rehab needs, or occupancy.")
    urgency_level: Literal["High", "Medium", "Low"] = Field(..., description="Deal urgency level.")
    missing_info: list[str] = Field(..., description="List of missing underwriting details needed to evaluate the deal.")
    draft_reply: str = Field(..., description="Professional follow-up reply to the sender.")


LEAD_EXTRACTION_STRICT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sender_name": {
            "type": "string",
            "description": "Name of the sender, seller, agent, or wholesaler ('Unknown' if absent).",
        },
        "property_address": {
            "type": "string",
            "description": "Full property address including city and state/province ('Unknown' if absent).",
        },
        "asking_price": {
            "type": "number",
            "description": "Numeric asking price as a float (0.0 if not stated).",
        },
        "property_type": {
            "type": "string",
            "description": "Property category such as Single Family, Duplex, Townhouse, Condo, or Multi-Family.",
        },
        "condition_notes": {
            "type": "string",
            "description": "Summary of property condition, repair needs, or occupancy notes.",
        },
        "urgency_level": {
            "type": "string",
            "enum": ["High", "Medium", "Low"],
            "description": "Urgency level of the lead.",
        },
        "missing_info": {
            "type": "array",
            "items": {"type": "string"},
            "description": "List of missing underwriting items.",
        },
        "draft_reply": {
            "type": "string",
            "description": "Concise, professional follow-up reply.",
        },
    },
    "required": [
        "sender_name",
        "property_address",
        "asking_price",
        "property_type",
        "condition_notes",
        "urgency_level",
        "missing_info",
        "draft_reply",
    ],
    "additionalProperties": False,
}


def _call_gemini(raw_text: str, model: str = GEMINI_PRIMARY_MODEL) -> LeadExtraction:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured in environment.")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=max(10000, int(GEMINI_TIMEOUT_S * 1000)),
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    response = client.models.generate_content(
        model=model,
        contents=raw_text,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=LeadExtraction,
            temperature=0.1,
        ),
    )

    if response.parsed is not None:
        return LeadExtraction.model_validate(response.parsed)

    text = (response.text or "").strip()
    if not text:
        raise ValueError(f"Gemini ({model}) returned an empty response.")

    return LeadExtraction.model_validate_json(text)


def _call_gemini_with_timeout(raw_text: str, model: str, timeout_s: float) -> LeadExtraction:
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(_call_gemini, raw_text, model)
    try:
        return future.result(timeout=timeout_s)
    except FuturesTimeoutError as exc:
        future.cancel()
        raise TimeoutError(f"Exceeded {timeout_s:.1f}s cutoff") from exc
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def _call_groq(raw_text: str) -> LeadExtraction:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured in environment.")

    client = OpenAI(
        api_key=api_key,
        base_url=GROQ_BASE_URL,
        timeout=GROQ_TIMEOUT_S,
        max_retries=1,
    )
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": raw_text},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "lead_extraction",
                "strict": True,
                "schema": LEAD_EXTRACTION_STRICT_SCHEMA,
            },
        },
        temperature=0.1,
    )

    content = (completion.choices[0].message.content or "").strip()
    if not content:
        raise ValueError("Groq returned an empty response.")

    return LeadExtraction.model_validate_json(content)


def extract_lead_with_fallback(
    raw_text: str,
    simulate_gemini_429: bool = False,
) -> dict[str, Any]:
    """Extract a property lead with tiered failover:
    1. Gemini Flash (`gemini-3.5-flash`)
    2. Gemini Flash-Lite (`gemini-3.5-flash-lite` -> `gemini-3.1-flash-lite`)
    3. Groq (`openai/gpt-oss-120b` with `strict: true` JSON schema)

    Always returns a dictionary containing the validated `lead` data plus
    `provider_used`, `model_used`, `fallback_triggered`, `fallback_reason`, and `latency_ms`.
    """
    load_dotenv(override=True)
    start = time.perf_counter()
    errors: list[str] = []
    lead: LeadExtraction | None = None
    provider_used = ""
    model_used = ""
    fallback_triggered = False

    if simulate_gemini_429:
        fallback_triggered = True
        errors.append("Simulated 429 RESOURCE_EXHAUSTED from Gemini API")
        logger.warning(
            "Simulated Gemini 429 triggered; falling back directly to Groq %s.",
            GROQ_MODEL,
        )
    else:
        for idx, gemini_model in enumerate(GEMINI_FAILOVER_CHAIN):
            try:
                lead = _call_gemini_with_timeout(
                    raw_text,
                    model=gemini_model,
                    timeout_s=GEMINI_TIMEOUT_S,
                )
                provider_used = "gemini"
                model_used = gemini_model
                fallback_triggered = idx > 0
                break
            except Exception as exc:
                errors.append(f"{gemini_model}: {exc}")
                next_target = (
                    GEMINI_FAILOVER_CHAIN[idx + 1]
                    if idx + 1 < len(GEMINI_FAILOVER_CHAIN)
                    else f"Groq {GROQ_MODEL}"
                )
                logger.warning(
                    "Gemini model %s failed (%s); falling back to %s.",
                    gemini_model,
                    exc.__class__.__name__,
                    next_target,
                )

    if lead is None:
        fallback_triggered = True
        lead = _call_groq(raw_text)
        provider_used = "groq"
        model_used = GROQ_MODEL

    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    fallback_reason = " | ".join(errors) if errors else None

    return {
        "lead": lead.model_dump(),
        "provider_used": provider_used,
        "model_used": model_used,
        "fallback_triggered": fallback_triggered,
        "fallback_reason": fallback_reason,
        "latency_ms": latency_ms,
    }
