"""
LLM Client Factory — unified async caller for OpenAI / Anthropic / Gemini / OpenRouter.
Uses httpx directly so no extra vendor SDKs are required.
Includes deterministic Demo Mode when API keys are not configured.
"""

import asyncio
import json
import os
import re
import time

import httpx

SUPPORTED_MODELS = {
    "gpt-4o": "openai",
    "claude-3-5-sonnet-20240620": "anthropic",
    "gemini-1.5-flash": "gemini",
    "llama-3.1-8b-instruct": "openrouter",
}


def _has_valid_key(key: str) -> bool:
    return bool(key) and not key.endswith("...") and not key.startswith("your_")


async def call_llm(
    model: str,
    messages: list[dict],
    temperature: float = 0.0,
    max_tokens: int = 1024,
) -> dict:
    """
    Unified async LLM caller.
    Returns {"content": str, "input_tokens": int, "output_tokens": int, "latency_ms": float}
    """
    start = time.perf_counter()
    provider = SUPPORTED_MODELS.get(model, "openai")

    openai_key = os.getenv("OPENAI_API_KEY", "")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    openrouter_key = os.getenv("OPENROUTER_API_KEY", openai_key)
    # Nasiko exposes an OpenAI-compatible LLM Router. When configured, send
    # every model call through it so usage/cost can be attributed by the server.
    router_url = (os.getenv("NASIKO_LLM_ROUTER_URL") or os.getenv("OPENAI_BASE_URL", "")).strip().rstrip("/")
    router_key = os.getenv("NASIKO_LLM_ROUTER_API_KEY") or openai_key

    use_demo = not router_url and (
        (provider == "openai" and not _has_valid_key(openai_key))
        or (provider == "anthropic" and not _has_valid_key(anthropic_key))
        or (provider == "gemini" and not _has_valid_key(gemini_key))
        or (provider == "openrouter" and not _has_valid_key(openrouter_key))
    )
    router_cost_usd = None

    if use_demo:
        content, tokens_in, tokens_out = await _call_demo(model, messages)
    elif router_url:
        content, tokens_in, tokens_out, router_cost_usd = await _call_openai_compatible(
            router_url, router_key or openai_key, model, messages, temperature, max_tokens
        )
    elif provider == "openai":
        content, tokens_in, tokens_out = await _call_openai(openai_key, model, messages, temperature, max_tokens)
    elif provider == "anthropic":
        content, tokens_in, tokens_out = await _call_anthropic(anthropic_key, model, messages, temperature, max_tokens)
    elif provider == "gemini":
        content, tokens_in, tokens_out = await _call_gemini(gemini_key, model, messages, temperature, max_tokens)
    elif provider == "openrouter":
        content, tokens_in, tokens_out = await _call_openrouter(openrouter_key, model, messages, temperature, max_tokens)
    else:
        raise ValueError(f"Unknown provider for model: {model}")

    latency_ms = (time.perf_counter() - start) * 1000
    return {
        "content": content,
        "input_tokens": tokens_in,
        "output_tokens": tokens_out,
        "latency_ms": round(latency_ms, 1),
        "execution_mode": "demo" if use_demo else ("nasiko_router" if router_url else "direct_provider"),
        "cost_usd": router_cost_usd,
    }


async def _call_openai(api_key: str, model: str, messages: list[dict], temperature: float, max_tokens: int):
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
            timeout=45.0,
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        return data["choices"][0]["message"]["content"], usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)


async def _call_openai_compatible(base_url: str, api_key: str, model: str, messages: list[dict], temperature: float, max_tokens: int):
    """Call an OpenAI-compatible endpoint such as the Nasiko LLM Router."""
    endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    async with httpx.AsyncClient() as client:
        resp = await client.post(endpoint, headers=headers, json={
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }, timeout=45.0)
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        cost = usage.get("cost_usd", usage.get("cost"))
        return data["choices"][0]["message"]["content"], usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0), cost


async def _call_anthropic(api_key: str, model: str, messages: list[dict], temperature: float, max_tokens: int):
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    user_msgs = [m for m in messages if m["role"] != "system"]
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "system": system,
                "messages": user_msgs,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=45.0,
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        return data["content"][0]["text"], usage.get("input_tokens", 0), usage.get("output_tokens", 0)


async def _call_gemini(api_key: str, model: str, messages: list[dict], temperature: float, max_tokens: int):
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    contents = []
    for m in messages:
        if m["role"] == "system":
            continue
        role = "model" if m["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})

    payload = {
        "contents": contents,
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=payload,
            timeout=45.0,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        return text, usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0)


async def _call_openrouter(api_key: str, model: str, messages: list[dict], temperature: float, max_tokens: int):
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": f"meta-llama/{model}", "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
            timeout=45.0,
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        return data["choices"][0]["message"]["content"], usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)


async def _call_demo(model: str, messages: list[dict]):
    """
    Deterministic offline/demo fallback when API keys are not set.
    Simulates realistic model latency and computes accurate structured outputs.
    """
    latency_by_model = {
        "gpt-4o": 0.12,
        "claude-3-5-sonnet-20240620": 0.09,
        "gemini-1.5-flash": 0.04,
        "llama-3.1-8b-instruct": 0.03,
    }
    await asyncio.sleep(latency_by_model.get(model, 0.05))

    system_msg = next((m["content"] for m in messages if m["role"] == "system"), "")
    user_msg = messages[-1]["content"]

    if "product discovery specialist" in system_msg.lower():
        q = user_msg.replace("Find product details for:", "").strip()
        weight_match = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|ml|l)\b", q, re.IGNORECASE)
        weight_g, volume_ml = 500, None
        if weight_match:
            val = float(weight_match.group(1))
            unit = weight_match.group(2).lower()
            if unit == "kg":
                weight_g, volume_ml = int(val * 1000), None
            elif unit == "g":
                weight_g, volume_ml = int(val), None
            elif unit == "l":
                weight_g, volume_ml = None, int(val * 1000)
            elif unit == "ml":
                weight_g, volume_ml = None, int(val)
        brand = q.split()[0] if q else "Generic"
        price = 610 if "ghee" in q.lower() and (volume_ml or 0) >= 1000 else (390 if "ghee" in q.lower() else (290 if "butter" in q.lower() else 145))
        cat = "Dairy" if any(w in q.lower() for w in ["ghee", "butter", "milk"]) else ("Oils" if "oil" in q.lower() else "Grains")
        payload = {
            "name": q,
            "brand": brand,
            "category": cat,
            "weight_g": weight_g,
            "volume_ml": volume_ml,
            "price_inr": price,
            "price_usd": round(price / 84.0, 2),
            "ingredients": ["Milk Fat"] if cat == "Dairy" else ["Natural Ingredients"],
            "certifications": ["FSSAI"],
            "pack_variants": [{"size": "500g", "price_inr": int(price * 0.55)}],
            "image_url": None,
            "source_confidence": "high",
        }
        return json.dumps(payload), 220, 180

    if "unit economics expert" in system_msg.lower():
        json_match = re.search(r"\[.*\]", user_msg, re.DOTALL)
        products = json.loads(json_match.group()) if json_match else []
        comp = []
        is_liquid = any(p.get("volume_ml") for p in products)
        unit_key = "per_100ml" if is_liquid else "per_100g"
        unit_suffix = "100mL" if is_liquid else "100g"

        for p in products:
            qty = p.get("volume_ml") or p.get("weight_g") or 500
            price = p.get("price_inr") or 100
            up = round((price / qty) * 100, 2)
            if model == "llama-3.1-8b-instruct" and qty < 100:
                up = round(up * 1.12, 2)
            variants = p.get("pack_variants") or []
            shrink = len(variants) >= 2 and variants[0].get("price_inr") == variants[1].get("price_inr") and variants[0].get("size") != variants[1].get("size")
            comp.append({
                "name": p.get("name", "Product"),
                "brand": p.get("brand", "Brand"),
                "unit_price": up,
                "unit_label": f"₹{up:.2f} per {unit_suffix}",
                "is_best_value": False,
                "shrinkflation_flag": shrink,
                "shrinkflation_detail": "Pack size reduced at same price" if shrink else "",
                "misleading_promo": False,
            })

        if comp:
            best = min(comp, key=lambda x: x["unit_price"])
            worst = max(comp, key=lambda x: x["unit_price"])
            best["is_best_value"] = True
            diff = round(worst["unit_price"] - best["unit_price"], 2)
            pct = round((diff / worst["unit_price"]) * 100, 1) if worst["unit_price"] else 0
            best_name = best["name"]
            savings_str = f"₹{diff:.2f} per {unit_suffix} ({pct}% cheaper)"
            note = f"{best_name} offers the best value at {best['unit_label']}."
        else:
            best_name, savings_str, note = "Unknown", "₹0", "No products provided."

        return json.dumps({
            "unit": unit_key,
            "comparison": comp,
            "best_value_product": best_name,
            "savings_vs_worst": savings_str,
            "advisor_note": note,
            "confidence": "high",
        }), 340, 260

    if "consumer review analyst" in system_msg.lower():
        suspicious = "complimentary" in user_msg.lower() or "day 1" in user_msg.lower() or "paid" in user_msg.lower()
        return json.dumps({
            "product_name": user_msg.splitlines()[0].replace("Analyse reviews for:", "").strip(),
            "platform_ratings": {"amazon": 4.4, "flipkart": 4.2, "bigbasket": 4.5},
            "adjusted_rating": 3.8 if suspicious else 4.4,
            "authenticity_score": 58 if suspicious else 88,
            "review_count_analyzed": 180,
            "genuine_positives": ["Consistent quality", "Good value for daily use"],
            "genuine_complaints": ["Packaging could be sturdier"] if not suspicious else ["Artificial taste", "Overpriced"],
            "suspicious_review_ratio": 0.35 if suspicious else 0.05,
            "sponsored_flags": ["Cluster of 5-star launch-day reviews"] if suspicious else [],
            "verdict": "Suspicious launch-week review burst detected" if suspicious else "Genuine customer consensus",
            "recommendation": "Proceed with caution" if suspicious else "Recommended",
        }), 280, 210

    if "grocery receipt parser" in system_msg.lower():
        items = []
        total = 0.0
        for line in user_msg.splitlines():
            m = re.search(r"^([A-Za-z0-9\s\-\.\']+?)\s+(?:Rs\.?\s*)?(\d+(?:\.\d{1,2})?)\s*$", line.strip())
            if m and not any(k in m.group(1).lower() for k in ["subtotal", "discount", "gst", "total", "date", "thank"]):
                name = m.group(1).strip()
                price = float(m.group(2))
                items.append({"name": name, "qty": 1, "unit": "pack", "unit_price": price, "total_price": price, "discount": 0.0, "category": "Other"})
            tm = re.search(r"^total\s+(?:rs\.?\s*)?(\d+(?:\.\d{1,2})?)", line.strip(), re.IGNORECASE)
            if tm:
                total = float(tm.group(1))
        if not total and items:
            total = sum(i["total_price"] for i in items)
        return json.dumps({
            "store_name": "Grocery Store",
            "date": "2024-11-15",
            "items": items,
            "subtotal": total,
            "discounts_total": 0.0,
            "taxes": 0.0,
            "grand_total": total,
            "currency": "INR",
            "confidence": "high",
            "parsing_notes": "Parsed via demo mode",
        }), 300, 240

    return (
        "Based on unit economics, larger 1L/1kg packs typically save 15-25% per 100g/100mL (e.g., Amul Pure Ghee 1L at ₹61.00/100mL vs 500mL jars at ₹78.00/100mL). "
        "[Demo mode active — add API keys in backend/.env for live LLM responses]",
        180,
        65,
    )
