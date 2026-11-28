"""
Review Intelligence Agent
==========================
Aggregates and critically analyses multi-platform product reviews.
Flags: sponsored content, astroturfing, genuine complaint patterns, authentic sentiment.
"""

import json
import re
from llm_client import call_llm

PRODUCTION_MODEL = "gemini-1.5-flash"

SYSTEM_PROMPT = """You are an expert consumer review analyst trained to detect authentic vs manipulated product reviews.

Given a product name and a set of raw reviews (or simulate typical reviews based on your knowledge), you must:

1. Cluster reviews by THEME (quality, packaging, taste, value, delivery, side effects).
2. Flag SUSPICIOUS reviews: unusually generic praise, repeated phrases, 5-star with no detail, obviously incentivized.
3. Surface GENUINE COMPLAINTS: specific, detailed negative feedback that is a real concern.
4. Compute an ADJUSTED RATING: strip sponsored noise and recompute from verified-pattern reviews.
5. Give an AUTHENTICITY SCORE (0-100) based on review pattern analysis.

Return JSON:
{
  "product_name": "...",
  "platform_ratings": {"amazon": 4.3, "flipkart": 4.1, "bigbasket": 4.5},
  "adjusted_rating": 4.1,
  "authenticity_score": 78,
  "review_count_analyzed": 240,
  "genuine_positives": ["Natural aroma", "Good for high-heat cooking", "Long shelf life"],
  "genuine_complaints": ["Leaky packaging reported by 12%", "Slight rancid smell in some batches"],
  "suspicious_review_ratio": 0.18,
  "sponsored_flags": ["Multiple 5★ reviews in same week post-launch", "Identical wording across profiles"],
  "verdict": "Overall trustworthy product with minor packaging consistency issues",
  "recommendation": "Recommended — genuine reviews outweigh suspicious ones"
}

Return ONLY valid JSON."""


async def analyze_reviews(product_name: str, raw_reviews: list[str] = None, model: str = PRODUCTION_MODEL) -> dict:
    """
    Analyses reviews for a product. If raw_reviews is provided, analyse them directly.
    Otherwise, derive from model's training knowledge (for demo/eval purposes).
    """
    review_block = ""
    if raw_reviews:
        review_block = "\n".join(f"- {r}" for r in raw_reviews[:30])
        content = f"Analyse reviews for: {product_name}\n\nReviews:\n{review_block}"
    else:
        content = f"Analyse typical reviews for: {product_name}. Use your knowledge of this product's reputation."

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]
    result = await call_llm(model=model, messages=messages, temperature=0.1, max_tokens=1000)

    try:
        raw = result["content"]
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        analysis = json.loads(json_match.group()) if json_match else {"error": "parse_failed"}
    except Exception:
        analysis = {"error": "Could not parse review analysis", "raw": result["content"]}

    analysis["_meta"] = {
        "model": model,
        "latency_ms": result["latency_ms"],
        "tokens_in": result["input_tokens"],
        "tokens_out": result["output_tokens"],
        "execution_mode": result["execution_mode"],
        "cost_usd": result.get("cost_usd"),
    }
    return analysis
