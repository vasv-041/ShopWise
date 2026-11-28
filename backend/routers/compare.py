"""
FastAPI Router — /api/compare
Orchestrates Discovery + Unit Price + Review agents for a product comparison request.
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
import asyncio, uuid

from agents.discovery import discover_multiple
from agents.unit_price import compare_unit_prices
from agents.review_intel import analyze_reviews
from db import save_comparison

router = APIRouter()


class CompareRequest(BaseModel):
    queries: list[str]              # e.g. ["Amul Ghee 1L", "Mother Dairy Ghee 500ml"]
    include_reviews: bool = True
    model: Optional[str] = "gemini-1.5-flash"
    session_id: Optional[str] = "shopwise-default"


@router.post("/")
async def compare_products(req: CompareRequest):
    if len(req.queries) < 2:
        return {"error": "Provide at least 2 product queries to compare"}

    # Step 1: Discover all products concurrently
    products = await discover_multiple(req.queries, model=req.model)

    # Step 2: Run unit price comparison
    comparison = await compare_unit_prices(products, model=req.model)

    result = {
        "id": str(uuid.uuid4())[:8],
        "products": products,
        "comparison": comparison,
    }

    # Step 3: Optionally fetch review intelligence (run concurrently)
    if req.include_reviews:
        review_tasks = [
            analyze_reviews(p.get("name", q), model=req.model)
            for p, q in zip(products, req.queries)
        ]
        reviews = await asyncio.gather(*review_tasks, return_exceptions=True)
        result["reviews"] = [
            r if not isinstance(r, Exception) else {"error": str(r)}
            for r in reviews
        ]

    await save_comparison(result["id"], req.session_id or "shopwise-default", products, comparison)
    return result
