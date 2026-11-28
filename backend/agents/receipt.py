"""
Receipt Analysis Agent
=======================
Accepts OCR text from an uploaded grocery bill.
Extracts structured line items, computes per-item unit prices where possible,
and compares against previous month's receipts for price inflation tracking.
"""

import json
import re
from llm_client import call_llm

PRODUCTION_MODEL = "gemini-1.5-flash"

SYSTEM_PROMPT = """You are an expert grocery receipt parser.

Given raw OCR text from a grocery store bill, extract a structured JSON with ALL line items.

Return:
{
  "store_name": "...",
  "date": "YYYY-MM-DD or null",
  "items": [
    {
      "name": "product name",
      "qty": 2,
      "unit": "kg | L | pcs | pack",
      "unit_price": 45.00,
      "total_price": 90.00,
      "discount": 0.00,
      "category": "Dairy | Grains | Oils | Vegetables | Snacks | Other"
    }
  ],
  "subtotal": 0.00,
  "discounts_total": 0.00,
  "taxes": 0.00,
  "grand_total": 0.00,
  "currency": "INR | USD",
  "confidence": "high|medium|low",
  "parsing_notes": "Any issues encountered during extraction"
}

Rules:
- If you cannot determine a value, use null (not 0).
- Normalize product names (e.g. "AMUL BTR 500G" → "Amul Butter 500g").
- Extract ALL line items even if damaged/partial text.
- Return ONLY valid JSON."""


async def parse_receipt(ocr_text: str, model: str = PRODUCTION_MODEL) -> dict:
    """
    Parse raw OCR text from a grocery receipt.
    Returns structured line items and totals.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Parse this grocery receipt:\n\n{ocr_text}"},
    ]
    result = await call_llm(model=model, messages=messages, temperature=0.0, max_tokens=1500)

    try:
        raw = result["content"]
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(json_match.group()) if json_match else {"error": "parse_failed"}
    except Exception:
        parsed = {"error": "Could not parse receipt", "raw": result["content"]}

    parsed["_meta"] = {"model": model, "latency_ms": result["latency_ms"], "tokens_in": result["input_tokens"], "tokens_out": result["output_tokens"], "execution_mode": result["execution_mode"], "cost_usd": result.get("cost_usd")}
    return parsed


async def compare_receipts(current: dict, previous: dict) -> dict:
    """
    Compare two parsed receipts (current month vs previous month).
    Returns item-level price changes and total delta.
    """
    changes = []
    prev_lookup = {item["name"].lower(): item for item in (previous.get("items") or [])}

    for item in (current.get("items") or []):
        name = item["name"].lower()
        prev_item = prev_lookup.get(name)
        if prev_item and prev_item.get("unit_price") and item.get("unit_price"):
            delta = item["unit_price"] - prev_item["unit_price"]
            pct = (delta / prev_item["unit_price"]) * 100
            changes.append({
                "name": item["name"],
                "prev_unit_price": prev_item["unit_price"],
                "curr_unit_price": item["unit_price"],
                "delta": round(delta, 2),
                "delta_pct": round(pct, 1),
                "trend": "up" if delta > 0 else ("down" if delta < 0 else "stable"),
            })

    curr_total = current.get("grand_total", 0) or 0
    prev_total = previous.get("grand_total", 0) or 0
    return {
        "item_changes": changes,
        "total_this_month": curr_total,
        "total_last_month": prev_total,
        "total_delta": round(curr_total - prev_total, 2),
        "total_delta_pct": round(((curr_total - prev_total) / prev_total) * 100, 1) if prev_total else 0,
        "items_got_cheaper": [c for c in changes if c["trend"] == "down"],
        "items_got_pricier": [c for c in changes if c["trend"] == "up"],
    }
