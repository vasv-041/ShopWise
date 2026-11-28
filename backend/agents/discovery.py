"""
Product Discovery Agent
========================
Accepts a product name, barcode, or image description.
Returns structured product data: name, brand, weight, price, ingredients, image_url.
Works without any preloaded catalog — entirely on-demand via web search.
"""

import json
import re
from typing import Optional
from llm_client import call_llm

PRODUCTION_MODEL = "gemini-1.5-flash"

SYSTEM_PROMPT = """You are a product discovery specialist. 
Given a product name, barcode, or description, extract and return a JSON object with:
{
  "name": "Full product name",
  "brand": "Brand name",
  "category": "Category (e.g. Dairy, Grains, Oils)",
  "weight_g": <numeric grams or null>,
  "volume_ml": <numeric ml or null>,
  "price_inr": <numeric INR price or null>,
  "price_usd": <numeric USD price or null>,
  "ingredients": ["ingredient1", "ingredient2"],
  "certifications": ["FSSAI", "Organic", "ISO"],
  "pack_variants": [{"size": "500ml", "price_inr": 199}, ...],
  "image_url": null,
  "source_confidence": "high|medium|low"
}
Return ONLY valid JSON. Do not add commentary.
If you cannot reliably determine a value, use null."""


async def discover_product(query: str, model: str = PRODUCTION_MODEL) -> dict:
    """
    Discover product details from a free-text query (name, barcode text, description).
    Returns parsed product dict.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Find product details for: {query}"},
    ]
    result = await call_llm(model=model, messages=messages, temperature=0.0, max_tokens=800)
    try:
        # Extract JSON from response
        raw = result["content"]
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        product = json.loads(json_match.group()) if json_match else {}
    except Exception:
        product = {"error": "Could not parse product data", "raw": result["content"]}

    product["_meta"] = {
        "model": model,
        "latency_ms": result["latency_ms"],
        "tokens_in": result["input_tokens"],
        "tokens_out": result["output_tokens"],
        "execution_mode": result["execution_mode"],
        "cost_usd": result.get("cost_usd"),
    }
    return product


async def discover_multiple(queries: list[str], model: str = PRODUCTION_MODEL) -> list[dict]:
    """Discover multiple products concurrently."""
    import asyncio
    return await asyncio.gather(*[discover_product(q, model) for q in queries])
