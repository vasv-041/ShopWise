"""
FastAPI Router — /api/dashboard
Savings analytics, favorite products, and persisted user preferences.
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
import uuid

from db import (
    get_dashboard_data,
    save_session_preferences,
    add_favorite,
    remove_favorite,
)

router = APIRouter()


class PreferencesRequest(BaseModel):
    session_id: str
    diet: list[str] = []
    budget_inr: Optional[int] = None
    brands: list[str] = []
    avoid: list[str] = []


class FavoriteRequest(BaseModel):
    session_id: str
    product: dict


@router.get("/{session_id}")
async def get_dashboard(session_id: str):
    return await get_dashboard_data(session_id)


@router.post("/preferences")
async def update_preferences(req: PreferencesRequest):
    prefs = {
        "diet": req.diet,
        "budget_inr": req.budget_inr,
        "brands": req.brands,
        "avoid": req.avoid,
    }
    await save_session_preferences(req.session_id, prefs)
    return {"status": "saved", "preferences": prefs}


@router.post("/favorites")
async def create_favorite(req: FavoriteRequest):
    fav_id = str(uuid.uuid4())[:8]
    await add_favorite(fav_id, req.session_id, req.product)
    return {"id": fav_id, "status": "added"}


@router.delete("/favorites/{session_id}/{fav_id}")
async def delete_favorite(session_id: str, fav_id: str):
    await remove_favorite(fav_id, session_id)
    return {"status": "removed"}
