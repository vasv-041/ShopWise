"""
FastAPI Router — /api/chat (WebSocket + REST)
Advisor agent chat with session-persisted user preferences.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from pydantic import BaseModel
from typing import Optional
import json, uuid

from agents.advisor import chat_turn
from db import get_session_preferences

router = APIRouter()


class ChatRequest(BaseModel):
    session_id: str
    message: str
    history: list[dict] = []
    model: Optional[str] = "gemini-1.5-flash"


@router.post("/")
async def chat(req: ChatRequest):
    profile = await get_session_preferences(req.session_id)

    response = await chat_turn(
        user_message=req.message,
        history=req.history,
        user_profile=profile,
        model=req.model,
    )
    return response


@router.websocket("/ws/{session_id}")
async def chat_ws(websocket: WebSocket, session_id: str):
    """Real-time streaming chat via WebSocket."""
    await websocket.accept()
    history = []
    model = "gemini-1.5-flash"

    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)

            if payload.get("type") == "config":
                model = payload.get("model", model)
                continue

            user_msg = payload.get("message", "")
            if not user_msg:
                continue

            await websocket.send_json({"type": "typing"})

            response = await chat_turn(
                user_message=user_msg,
                history=history,
                user_profile={},
                model=model,
            )

            history.append({"role": "user", "content": user_msg})
            history.append({"role": "assistant", "content": response["reply"]})
            if len(history) > 24:
                history = history[-24:]

            await websocket.send_json({
                "type": "reply",
                "content": response["reply"],
                "latency_ms": response["latency_ms"],
                "model": model,
            })

    except WebSocketDisconnect:
        pass
