"""
Unit Price & Quantity Comparison Agent
=======================================
Accepts 2+ product dicts (from Discovery Agent) and returns:
- Normalized unit prices (per 100g or 100mL)
- Best value verdict
- Shrinkflation detection
- Misleading promo detection
"""

import json
import re
from llm_client import call_llm

PRODUCTION_MODEL = "gemini-1.5-flash"

SYSTEM_PROMPT = """You are a unit economics expert for consumer grocery products.
Given a list of products (each with weight/volume, price, and pack variants), you must:

1. Normalize ALL prices to cost per 100g (for solids) or cost per 100mL (for liquids).
2. Identify the BEST VALUE product (lowest unit cost with acceptable quality).
3. Detect SHRINKFLATION if pack variants show the same price with reduced quantity.
4. Detect MISLEADING PROMOTIONS (e.g. "buy 2 get 1 50% off" that is worse than a bulk pack).
5. Report the SAVINGS: how much cheaper the best value is per 100g vs the most expensive.

Return JSON:
{
  "unit": "per_100g | per_100ml",
  "comparison": [
    {
      "name": "...",
      "brand": "...",
      "unit_price": <float>,
      "unit_label": "₹X.XX per 100g",
      "is_best_value": true|false,
      "shrinkflation_flag": true|false,
      "shrinkflation_detail": "...",
      "misleading_promo": false|"detail string"
    }
  ],
  "best_value_product": "product name",
  "savings_vs_worst": "₹X.XX per 100g (X% cheaper)",
  "advisor_note": "One-line human recommendation",
  "confidence": "high|medium|low"
}

Return ONLY valid JSON."""


async def compare_unit_prices(products: list[dict], model: str = PRODUCTION_MODEL) -> dict:
    """
    Takes a list of product dicts (from Discovery Agent).
    Returns structured comparison with unit prices and verdicts.
    """
    product_text = json.dumps(products, indent=2)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Compare these products:\n{product_text}"},
    ]
    result = await call_llm(model=model, messages=messages, temperature=0.0, max_tokens=1200)

    try:
        raw = result["content"]
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        comparison = json.loads(json_match.group()) if json_match else {"error": "parse_failed"}
    except Exception:
        comparison = {"error": "Could not parse comparison", "raw": result["content"]}

    comparison["_meta"] = {
        "model": model,
        "latency_ms": result["latency_ms"],
        "tokens_in": result["input_tokens"],
        "tokens_out": result["output_tokens"],
        "execution_mode": result["execution_mode"],
        "cost_usd": result.get("cost_usd"),
    }
    return comparison
