"""FastAPI backend for PropFlow AI Property Lead Triage & Underwriting Automation."""

from __future__ import annotations

import io
import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader

from backend.agent import extract_lead_with_fallback
from backend.comps_api import lookup_comps
from backend.integrations import dispatch_triage_integrations

load_dotenv()

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "leads.db"
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="PropFlow API",
    description="AI Property Lead Triage & Underwriting Automation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TriageJSONRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="Raw inbound property lead text.")
    simulate_gemini_429: bool = Field(
        default=False,
        description="Simulate a Gemini 429 error to demonstrate Groq failover.",
    )


class ApproveLeadRequest(BaseModel):
    draft_reply: str | None = Field(
        default=None,
        description="Optional edited draft reply to persist when approving.",
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status TEXT NOT NULL DEFAULT 'Pending',
                source_filename TEXT,
                raw_text TEXT NOT NULL,
                sender_name TEXT NOT NULL,
                property_address TEXT NOT NULL,
                asking_price REAL NOT NULL,
                property_type TEXT NOT NULL,
                condition_notes TEXT NOT NULL,
                urgency_level TEXT NOT NULL,
                missing_info TEXT NOT NULL,
                draft_reply TEXT NOT NULL,
                matched_comp_id TEXT,
                matched_comp_address TEXT,
                matched_city TEXT,
                match_confidence TEXT,
                estimated_arv REAL NOT NULL,
                spread REAL NOT NULL,
                spread_pct REAL NOT NULL,
                deal_rating TEXT NOT NULL,
                avg_price_per_sqft REAL,
                market_notes TEXT,
                comparable_sales TEXT NOT NULL,
                provider_used TEXT NOT NULL,
                model_used TEXT NOT NULL,
                fallback_triggered INTEGER NOT NULL,
                fallback_reason TEXT,
                latency_ms REAL NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _row_to_lead_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "status": row["status"],
        "source_filename": row["source_filename"],
        "raw_text": row["raw_text"],
        "sender_name": row["sender_name"],
        "property_address": row["property_address"],
        "asking_price": row["asking_price"],
        "property_type": row["property_type"],
        "condition_notes": row["condition_notes"],
        "urgency_level": row["urgency_level"],
        "missing_info": json.loads(row["missing_info"]),
        "draft_reply": row["draft_reply"],
        "matched_comp_id": row["matched_comp_id"],
        "matched_comp_address": row["matched_comp_address"],
        "matched_city": row["matched_city"],
        "match_confidence": row["match_confidence"],
        "estimated_arv": row["estimated_arv"],
        "spread": row["spread"],
        "spread_pct": row["spread_pct"],
        "deal_rating": row["deal_rating"],
        "avg_price_per_sqft": row["avg_price_per_sqft"],
        "market_notes": row["market_notes"],
        "comparable_sales": json.loads(row["comparable_sales"]),
        "provider_used": row["provider_used"],
        "model_used": row["model_used"],
        "fallback_triggered": bool(row["fallback_triggered"]),
        "fallback_reason": row["fallback_reason"],
        "latency_ms": row["latency_ms"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"true", "1", "yes", "on"}


def _extract_text_from_upload(filename: str, content: bytes) -> str:
    lower_name = filename.lower()
    if lower_name.endswith(".txt"):
        return content.decode("utf-8", errors="replace").strip()
    if lower_name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        return "\n\n".join(p for p in pages if p).strip()
    raise HTTPException(
        status_code=400,
        detail="Unsupported file type. Only .txt and .pdf uploads are supported.",
    )


init_db()


@app.get("/api/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "PropFlow"}


@app.post("/api/triage")
async def triage_lead(request: Request) -> dict[str, Any]:
    """Triage a raw property lead (JSON payload or .txt/.pdf file upload)."""
    content_type = (request.headers.get("content-type") or "").lower()
    raw_text = ""
    source_filename: str | None = None
    simulate_gemini_429 = _parse_bool(request.query_params.get("simulate_gemini_429"))

    if "application/json" in content_type:
        try:
            body = await request.json()
            parsed = TriageJSONRequest.model_validate(body)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Invalid JSON payload: {exc}") from exc
        raw_text = parsed.raw_text.strip()
        simulate_gemini_429 = simulate_gemini_429 or parsed.simulate_gemini_429
    elif "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        if "simulate_gemini_429" in form:
            simulate_gemini_429 = simulate_gemini_429 or _parse_bool(form.get("simulate_gemini_429"))

        uploaded = form.get("file")
        if uploaded is not None and hasattr(uploaded, "read") and getattr(uploaded, "filename", None):
            source_filename = str(uploaded.filename)
            file_bytes = await uploaded.read()
            raw_text = _extract_text_from_upload(source_filename, file_bytes)
        else:
            raw_text = str(form.get("raw_text") or "").strip()
    else:
        raise HTTPException(
            status_code=415,
            detail="Use application/json or multipart/form-data (.txt/.pdf upload).",
        )

    if not raw_text:
        raise HTTPException(status_code=400, detail="No lead text found in request or uploaded file.")

    try:
        extraction_result = await run_in_threadpool(
            extract_lead_with_fallback,
            raw_text,
            simulate_gemini_429,
        )
    except Exception as exc:
        logger.exception("Lead extraction failed on both primary and fallback providers.")
        raise HTTPException(status_code=502, detail=f"LLM extraction failed: {exc}") from exc

    lead_data = extraction_result["lead"]
    comps = lookup_comps(
        property_address=lead_data["property_address"],
        asking_price=lead_data["asking_price"],
        property_type=lead_data["property_type"],
    )

    now = _utc_now()
    with _get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO leads (
                status, source_filename, raw_text,
                sender_name, property_address, asking_price, property_type,
                condition_notes, urgency_level, missing_info, draft_reply,
                matched_comp_id, matched_comp_address, matched_city, match_confidence,
                estimated_arv, spread, spread_pct, deal_rating, avg_price_per_sqft,
                market_notes, comparable_sales,
                provider_used, model_used, fallback_triggered, fallback_reason, latency_ms,
                created_at, updated_at
            ) VALUES (
                ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?
            )
            """,
            (
                "Pending",
                source_filename,
                raw_text,
                lead_data["sender_name"],
                lead_data["property_address"],
                float(lead_data["asking_price"]),
                lead_data["property_type"],
                lead_data["condition_notes"],
                lead_data["urgency_level"],
                json.dumps(lead_data["missing_info"]),
                lead_data["draft_reply"],
                comps["matched_comp_id"],
                comps["matched_comp_address"],
                comps["matched_city"],
                comps["match_confidence"],
                comps["estimated_arv"],
                comps["spread"],
                comps["spread_pct"],
                comps["deal_rating"],
                comps["avg_price_per_sqft"],
                comps["market_notes"],
                json.dumps(comps["comparable_sales"]),
                extraction_result["provider_used"],
                extraction_result["model_used"],
                int(extraction_result["fallback_triggered"]),
                extraction_result["fallback_reason"],
                extraction_result["latency_ms"],
                now,
                now,
            ),
        )
        lead_id = cursor.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()

    lead_record = _row_to_lead_dict(row)
    integrations = await run_in_threadpool(dispatch_triage_integrations, lead_record)
    return {**lead_record, "integrations": integrations}


@app.get("/api/leads")
async def list_leads(status: str | None = None) -> list[dict[str, Any]]:
    """Return all saved leads from SQLite, optionally filtered by status."""
    with _get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM leads WHERE lower(status) = lower(?) ORDER BY id DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
    return [_row_to_lead_dict(row) for row in rows]


@app.post("/api/approve/{lead_id}")
async def approve_lead(
    lead_id: int,
    payload: ApproveLeadRequest | None = None,
) -> dict[str, Any]:
    """Approve a lead in SQLite (optionally saving an edited draft_reply)."""
    now = _utc_now()
    with _get_conn() as conn:
        existing = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found.")
        if payload and payload.draft_reply is not None:
            conn.execute(
                "UPDATE leads SET status = 'Approved', draft_reply = ?, updated_at = ? WHERE id = ?",
                (payload.draft_reply, now, lead_id),
            )
        else:
            conn.execute(
                "UPDATE leads SET status = 'Approved', updated_at = ? WHERE id = ?",
                (now, lead_id),
            )
        conn.commit()
        updated = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()

    return _row_to_lead_dict(updated)


@app.post("/api/reject/{lead_id}")
async def reject_lead(lead_id: int) -> dict[str, Any]:
    """Reject a lead in SQLite."""
    now = _utc_now()
    with _get_conn() as conn:
        existing = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found.")
        conn.execute(
            "UPDATE leads SET status = 'Rejected', updated_at = ? WHERE id = ?",
            (now, lead_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()

    return _row_to_lead_dict(updated)


FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
