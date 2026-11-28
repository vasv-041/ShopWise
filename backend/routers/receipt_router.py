"""
FastAPI Router — /api/receipt
Upload receipt image → OCR → parse → compare with previous month.
"""

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid, json

from agents.receipt import parse_receipt, compare_receipts
from db import save_receipt, get_previous_receipt, get_receipt_history

router = APIRouter()


@router.post("/upload")
async def upload_receipt(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    model: str = Form("gemini-1.5-flash"),
):
    """
    Upload receipt image (JPEG/PNG). The backend performs OCR (Tesseract),
    then parses via LLM, then compares with the previous month's receipt.
    """
    # Read file bytes
    contents = await file.read()

    # OCR extraction (Tesseract — requires tesseract installed)
    try:
        import pytesseract
        from PIL import Image
        import io
        image = Image.open(io.BytesIO(contents))
        ocr_text = pytesseract.image_to_string(image)
    except Exception as e:
        # Fallback: treat file as plain text if tesseract not available
        try:
            ocr_text = contents.decode("utf-8", errors="ignore")
        except Exception:
            raise HTTPException(400, f"Could not extract text from receipt: {e}")

    if not ocr_text.strip():
        raise HTTPException(400, "No text could be extracted from the receipt image")

    # Parse via LLM
    parsed = await parse_receipt(ocr_text, model=model)

    # Save to DB
    record_id = str(uuid.uuid4())
    await save_receipt(
        record_id=record_id,
        session_id=session_id,
        raw_text=ocr_text,
        parsed_items=parsed.get("items", []),
        store=parsed.get("store_name"),
        total=parsed.get("grand_total"),
    )
    prev_parsed = await get_previous_receipt(session_id, exclude_id=record_id)

    comparison = None
    if prev_parsed:
        comparison = await compare_receipts(parsed, prev_parsed)

    return {
        "receipt_id": record_id,
        "parsed": parsed,
        "month_comparison": comparison,
    }


@router.get("/history/{session_id}")
async def receipt_history(session_id: str):
    return await get_receipt_history(session_id, limit=10)
