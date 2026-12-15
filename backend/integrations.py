"""External webhook integrations (Discord rich embeds & Google Sheets) for PropFlow."""

from __future__ import annotations

import logging
import os
from typing import Any

import requests
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

DEAL_COLORS: dict[str, int] = {
    "Strong Buy": 0x10B981,   # Emerald
    "Needs Review": 0xF59E0B, # Amber
    "Pass": 0x64748B,         # Slate
}


def _format_currency(amount: float | int | None) -> str:
    if amount is None or float(amount) == 0.0:
        return "Not Provided"
    return f"${float(amount):,.0f}"


def _format_provider_badge(lead: dict[str, Any]) -> str:
    provider = (lead.get("provider_used") or "").lower()
    model = lead.get("model_used") or ""
    fallback = bool(lead.get("fallback_triggered"))

    if provider == "groq":
        return f"Groq Failover ({model or 'openai/gpt-oss-120b'})"
    if fallback:
        return f"Gemini Flash-Lite Failover ({model or 'gemini-3.5-flash-lite'})"
    return f"Gemini Flash ({model or 'gemini-3.5-flash'})"


def send_discord_embed(lead: dict[str, Any]) -> dict[str, Any]:
    """Send a rich Discord Webhook embed for a triaged property lead.

    Logs a warning and returns cleanly without raising if DISCORD_WEBHOOK_URL is blank
    or the webhook request fails.
    """
    load_dotenv(override=True)
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        logger.warning("DISCORD_WEBHOOK_URL is blank; skipping Discord embed notification.")
        return {"sent": False, "status": "skipped", "reason": "DISCORD_WEBHOOK_URL not configured"}

    deal_rating = str(lead.get("deal_rating") or "Needs Review")
    color = DEAL_COLORS.get(deal_rating, 0x64748B)
    address = str(lead.get("property_address") or "Unknown Address")
    sender = str(lead.get("sender_name") or "Unknown")
    prop_type = str(lead.get("property_type") or "Unknown")
    urgency = str(lead.get("urgency_level") or "Medium")

    asking_str = _format_currency(lead.get("asking_price"))
    arv_str = _format_currency(lead.get("estimated_arv"))
    spread_val = float(lead.get("spread") or 0.0)
    spread_pct = float(lead.get("spread_pct") or 0.0)
    spread_str = (
        f"${spread_val:,.0f} ({spread_pct:.1f}%)"
        if float(lead.get("asking_price") or 0.0) > 0
        else "Pending Asking Price"
    )

    provider_badge = _format_provider_badge(lead)
    latency_ms = float(lead.get("latency_ms") or 0.0)
    draft_reply = str(lead.get("draft_reply") or "No draft reply generated.")
    if len(draft_reply) > 1000:
        draft_reply = draft_reply[:997] + "..."

    embed = {
        "title": f"PropFlow Lead #{lead.get('id', '?')} — {deal_rating}",
        "description": (
            f"**{address}**\n"
            f"{prop_type} • Submitted by **{sender}** • Urgency: **{urgency}**"
        ),
        "color": color,
        "fields": [
            {"name": "Property Address", "value": address, "inline": True},
            {"name": "Asking Price", "value": asking_str, "inline": True},
            {"name": "Est. Spread (vs. ARV)", "value": f"{spread_str}\nARV: {arv_str}", "inline": True},
            {"name": "Deal Rating", "value": deal_rating, "inline": True},
            {"name": "Active LLM Provider", "value": provider_badge, "inline": True},
            {"name": "Latency", "value": f"{latency_ms:.0f} ms", "inline": True},
            {"name": "Draft Reply", "value": draft_reply, "inline": False},
        ],
        "footer": {
            "text": "PropFlow AI Lead Triage & Underwriting • $0-Cost Stack",
        },
    }

    try:
        resp = requests.post(webhook_url, json={"embeds": [embed]}, timeout=6)
        if 200 <= resp.status_code < 300:
            return {"sent": True, "status": "sent", "http_status": resp.status_code}
        logger.warning("Discord webhook returned non-2xx status %s.", resp.status_code)
        return {"sent": False, "status": "error", "http_status": resp.status_code}
    except Exception as exc:
        logger.warning("Discord webhook dispatch failed: %s", exc)
        return {"sent": False, "status": "error", "reason": str(exc)}


def post_to_google_sheet(lead: dict[str, Any]) -> dict[str, Any]:
    """Optionally POST a structured JSON lead row to GOOGLE_SHEET_WEBHOOK_URL.

    Logs a warning and returns cleanly without raising if GOOGLE_SHEET_WEBHOOK_URL is blank
    or the webhook request fails.
    """
    load_dotenv(override=True)
    webhook_url = os.getenv("GOOGLE_SHEET_WEBHOOK_URL", "").strip()
    if not webhook_url:
        logger.warning("GOOGLE_SHEET_WEBHOOK_URL is blank; skipping Google Sheet sync.")
        return {"sent": False, "status": "skipped", "reason": "GOOGLE_SHEET_WEBHOOK_URL not configured"}

    missing_info = lead.get("missing_info") or []
    row_payload = {
        "id": lead.get("id"),
        "created_at": lead.get("created_at"),
        "status": lead.get("status"),
        "sender_name": lead.get("sender_name"),
        "property_address": lead.get("property_address"),
        "property_type": lead.get("property_type"),
        "asking_price": lead.get("asking_price"),
        "estimated_arv": lead.get("estimated_arv"),
        "spread": lead.get("spread"),
        "spread_pct": lead.get("spread_pct"),
        "deal_rating": lead.get("deal_rating"),
        "urgency_level": lead.get("urgency_level"),
        "condition_notes": lead.get("condition_notes"),
        "missing_info": ", ".join(missing_info) if isinstance(missing_info, list) else str(missing_info),
        "draft_reply": lead.get("draft_reply"),
        "provider_used": lead.get("provider_used"),
        "model_used": lead.get("model_used"),
        "fallback_triggered": lead.get("fallback_triggered"),
        "latency_ms": lead.get("latency_ms"),
        "matched_city": lead.get("matched_city"),
    }

    try:
        resp = requests.post(webhook_url, json=row_payload, timeout=6)
        if 200 <= resp.status_code < 300:
            return {"sent": True, "status": "sent", "http_status": resp.status_code}
        logger.warning("Google Sheet webhook returned non-2xx status %s.", resp.status_code)
        return {"sent": False, "status": "error", "http_status": resp.status_code}
    except Exception as exc:
        logger.warning("Google Sheet webhook dispatch failed: %s", exc)
        return {"sent": False, "status": "error", "reason": str(exc)}


def dispatch_triage_integrations(lead: dict[str, Any]) -> dict[str, Any]:
    """Run all post-triage integrations safely without raising."""
    return {
        "discord": send_discord_embed(lead),
        "google_sheet": post_to_google_sheet(lead),
    }
