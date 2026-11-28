"""
ElevenLabs Conversational AI Integration for ShopWise
Uses httpx directly against ElevenLabs REST API so no extra SDK package is required.
"""

import os
import httpx
from fastapi import APIRouter, HTTPException

voice_router = APIRouter()

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
AGENT_ID = os.getenv("ELEVENLABS_AGENT_ID", "")

SHOPWISE_VOICE_SYSTEM_PROMPT = """You are ShopWise Voice — a friendly, concise AI shopping assistant.
You help shoppers compare grocery products by value (unit price per 100g or 100mL),
screen out fake reviews, detect shrinkflation, and recommend the best purchase.

Always speak in short, clear sentences — 2-3 max per response.
Lead with the most useful fact: the unit price difference or savings amount.
If asked to compare products, name the best value and the savings immediately.
You speak primarily to Indian consumers. Use ₹ for prices.
"""


async def get_signed_url() -> str:
    """Get a signed WebSocket URL for the ElevenLabs Conversational AI session."""
    if not ELEVENLABS_API_KEY or not AGENT_ID or ELEVENLABS_API_KEY.startswith("your_"):
        raise ValueError("ELEVENLABS_API_KEY and ELEVENLABS_AGENT_ID must be set in .env")

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"https://api.elevenlabs.io/v1/convai/conversation/get_signed_url?agent_id={AGENT_ID}",
            headers={"xi-api-key": ELEVENLABS_API_KEY},
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["signed_url"]


@voice_router.get("/voice/session")
async def create_voice_session():
    """Create a new ElevenLabs Conversational AI session. Frontend uses the signed_url."""
    try:
        signed_url = await get_signed_url()
        return {"signed_url": signed_url}
    except (ValueError, httpx.HTTPError, KeyError) as e:
        # Do not return provider response bodies or credential-related details to clients.
        raise HTTPException(
            status_code=503,
            detail="ElevenLabs voice is unavailable. Check the backend voice credentials and agent configuration.",
        ) from e

