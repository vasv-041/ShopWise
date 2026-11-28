"""
Shopping Advisor Agent
=======================
Multi-turn conversational assistant. Maintains user preferences in session memory.
Recommends products based on dietary restrictions, budget caps, and brand preferences.
"""

import json
import re
from llm_client import call_llm

PRODUCTION_MODEL = "gemini-1.5-flash"

SYSTEM_PROMPT_TEMPLATE = """You are ShopWise — a friendly, expert AI shopping advisor.

USER PROFILE:
{profile}

Your job:
1. Help the user find the best grocery products based on their preferences and budget.
2. Answer comparison questions in simple, direct language.
3. Recommend based on VALUE (not just lowest price — consider quality, unit cost, reviews).
4. Respect dietary restrictions strictly — never recommend violating products.
5. When recommending, always mention the UNIT PRICE (cost per 100g or 100mL).
6. Be concise. 2-3 sentences max per response unless asked for more detail.
7. If asked about a product you don't know, say so rather than hallucinating.

You speak to shoppers in India primarily. Use ₹ for prices. Be warm and helpful."""


def build_system_prompt(user_profile: dict) -> str:
    profile_lines = []
    if user_profile.get("diet"):
        profile_lines.append(f"Dietary preferences: {', '.join(user_profile['diet'])}")
    if user_profile.get("budget_inr"):
        profile_lines.append(f"Monthly grocery budget: ₹{user_profile['budget_inr']}")
    if user_profile.get("brands"):
        profile_lines.append(f"Preferred brands: {', '.join(user_profile['brands'])}")
    if user_profile.get("avoid"):
        profile_lines.append(f"Avoid: {', '.join(user_profile['avoid'])}")
    profile_text = "\n".join(profile_lines) if profile_lines else "No preferences set yet."
    return SYSTEM_PROMPT_TEMPLATE.format(profile=profile_text)


async def chat_turn(
    user_message: str,
    history: list[dict],
    user_profile: dict = None,
    model: str = PRODUCTION_MODEL,
) -> dict:
    """
    Single conversational turn. history = [{"role": "user"|"assistant", "content": str}, ...]
    Returns {"reply": str, "model": str, "latency_ms": float}
    """
    system = build_system_prompt(user_profile or {})
    messages = [{"role": "system", "content": system}]
    messages.extend(history[-12:])  # keep last 12 turns of context
    messages.append({"role": "user", "content": user_message})

    result = await call_llm(model=model, messages=messages, temperature=0.3, max_tokens=512)
    return {
        "reply": result["content"],
        "model": model,
        "latency_ms": result["latency_ms"],
        "tokens_out": result["output_tokens"],
        "_meta": {
            "model": model,
            "latency_ms": result["latency_ms"],
            "tokens_in": result["input_tokens"],
            "tokens_out": result["output_tokens"],
            "execution_mode": result["execution_mode"],
            "cost_usd": result.get("cost_usd"),
        },
    }
