import os
import uuid

import httpx
from fastapi import FastAPI, Request

app = FastAPI(title="ShopWise Nasiko Agent", docs_url=None, redoc_url=None)

SYSTEM_PROMPT = """You are ShopWise, a concise grocery shopping advisor for shoppers in India.
Help compare products by unit price when prices and quantities are supplied. Respect
dietary restrictions and budgets stated by the user. Never invent product facts,
prices, reviews, or savings. If required information is missing, ask for it. Use ₹
for Indian rupee prices and keep replies to 2-3 sentences."""


@app.get("/.well-known/agent-card.json")
async def agent_card(request: Request):
    base = str(request.base_url).rstrip("/")
    return {
        "name": "shopwise-shopping-advisor",
        "description": "Compares grocery value and answers constrained shopping questions.",
        "version": "1.0.0",
        "supportedInterfaces": [{"url": f"{base}/jsonrpc", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
        "capabilities": {"streaming": False, "pushNotifications": False},
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": [{"id": "shopping-advice", "name": "Shopping Advice", "description": "Answers grocery comparison and value questions.", "tags": ["shopping", "groceries", "unit-price"]}],
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/jsonrpc")
async def message_send(payload: dict):
    request_id = payload.get("id")
    if payload.get("jsonrpc") != "2.0" or payload.get("method") != "message/send":
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Only JSON-RPC message/send is supported"}}
    message = (payload.get("params") or {}).get("message") or {}
    user_text = "\n".join(
        part["text"] for part in (message.get("parts") or [])
        if isinstance(part, dict) and isinstance(part.get("text"), str)
    ).strip()
    if not user_text:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "Provide a non-empty text part"}}

    base_url = os.getenv("OPENAI_BASE_URL", "").strip().rstrip("/")
    api_key = os.getenv("OPENAI_API_KEY", "")
    model = os.getenv("SHOPWISE_MODEL", "gpt-4o")
    if not base_url:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32000, "message": "Nasiko router base URL is not configured"}}
    endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(endpoint, headers=headers, json={
                "model": model,
                "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_text}],
                "temperature": 0.1,
                "max_tokens": 512,
            })
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
        return {"jsonrpc": "2.0", "id": request_id, "result": {"task": {
            "id": str(uuid.uuid4()),
            "contextId": message.get("contextId") or str(uuid.uuid4()),
            "status": {"state": "completed"},
            "artifacts": [{"artifactId": str(uuid.uuid4()), "parts": [{"text": answer}]}],
        }}}
    except Exception:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32000, "message": "Shopping advisor failed to complete the request"}}
