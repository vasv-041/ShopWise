"""
ShopWise FastAPI Backend — Main Entrypoint
Orchestrates all shopping intelligence agents.
"""

import os
import uuid
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from routers import compare, chat, receipt_router, evals_router, dashboard
from voice import voice_router
from db import init_db, get_db_backend
from agents.advisor import chat_turn


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="ShopWise API",
    description="Zero-catalog AI shopping intelligence & LLM evaluation backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "https://shopwise.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(compare.router,        prefix="/api/compare",   tags=["Compare"])
app.include_router(chat.router,           prefix="/api/chat",      tags=["Advisor Chat"])
app.include_router(receipt_router.router, prefix="/api/receipt",   tags=["Receipt"])
app.include_router(evals_router.router,   prefix="/api/evals",     tags=["Eval Lab"])
app.include_router(dashboard.router,      prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(voice_router,          prefix="/api",           tags=["Voice"])


@app.get("/.well-known/agent-card.json", include_in_schema=False)
async def agent_card(request: Request):
    """A2A agent card consumed by Nasiko when deploying this service."""
    base = str(request.base_url).rstrip("/")
    return {
        "name": "shopwise-shopping-advisor",
        "description": "Compares grocery value, answers shopping questions, and respects shopper constraints.",
        "version": "1.0.0",
        "supportedInterfaces": [{"url": f"{base}/jsonrpc", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
        "capabilities": {"streaming": False, "pushNotifications": False},
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": [{"id": "shopping-advice", "name": "Shopping Advice", "description": "Answers grocery comparison and value questions.", "tags": ["shopping", "groceries", "unit-price"]}],
    }


@app.post("/jsonrpc", include_in_schema=False)
async def a2a_jsonrpc(payload: dict):
    """Minimal A2A 1.0 message/send endpoint for Nasiko agent runtime."""
    request_id = payload.get("id")
    if payload.get("jsonrpc") != "2.0" or payload.get("method") != "message/send":
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Only JSON-RPC message/send is supported"}}

    params = payload.get("params") or {}
    message = params.get("message") or {}
    text_parts = [part.get("text", "") for part in (message.get("parts") or []) if isinstance(part, dict) and isinstance(part.get("text"), str)]
    user_text = "\n".join(part for part in text_parts if part).strip()
    if not user_text:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "message.parts must contain a non-empty text part"}}

    try:
        model = os.getenv("SHOPWISE_MODEL", "gpt-4o")
        answer = await chat_turn(user_text, [], model=model)
        task_id = str(uuid.uuid4())
        context_id = message.get("contextId") or str(uuid.uuid4())
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {"task": {
                "id": task_id,
                "contextId": context_id,
                "status": {"state": "completed"},
                "artifacts": [{"artifactId": str(uuid.uuid4()), "parts": [{"text": answer["reply"]}]}],
            }},
        }
    except Exception as exc:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32000, "message": "Shopping advisor failed to complete the request"}}


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0", "database": get_db_backend()}


@app.get("/health", include_in_schema=False)
async def agent_health():
    return {"status": "ok"}
