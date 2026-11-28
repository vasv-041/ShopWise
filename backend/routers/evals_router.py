"""
FastAPI Router — /api/evals
Trigger and retrieve Nasiko eval runs (Buildathon submission core).
"""

from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
import uuid, json
from pathlib import Path

from evals.runner import run_eval_suite
from db import save_eval_run, get_eval_run_by_id, list_eval_runs_db

router = APIRouter()
TASK_DIR = str(Path(__file__).parent.parent.parent / "evals" / "tasks")


class EvalRequest(BaseModel):
    name: str = "ShopWise Benchmark Run"
    models: list[str] = ["gpt-4o", "gemini-1.5-flash"]
    max_tasks: Optional[int] = 100


ACTIVE_RUNS = {}   # run_id → status (in-memory for demo)


@router.post("/run")
async def start_eval_run(req: EvalRequest, background_tasks: BackgroundTasks):
    run_id = str(uuid.uuid4())[:8]
    ACTIVE_RUNS[run_id] = {"status": "running", "models": req.models}

    async def _run():
        try:
            report = await run_eval_suite(
                task_dir=TASK_DIR,
                models=req.models,
                max_tasks=req.max_tasks or 100,
            )
            ACTIVE_RUNS[run_id]["status"] = "complete"
            ACTIVE_RUNS[run_id]["report"] = report

            # Persist to DB
            await save_eval_run(
                run_id=run_id,
                name=req.name,
                models=req.models,
                results=report.get("results_by_model", {}),
                summary=report.get("summary", {}),
            )
        except Exception as e:
            ACTIVE_RUNS[run_id]["status"] = "failed"
            ACTIVE_RUNS[run_id]["error"] = str(e)

    background_tasks.add_task(_run)
    return {"run_id": run_id, "status": "running", "message": f"Eval run started with {len(req.models)} models"}


@router.get("/run/{run_id}")
async def get_eval_run(run_id: str):
    if run_id in ACTIVE_RUNS:
        return ACTIVE_RUNS[run_id]
    run = await get_eval_run_by_id(run_id)
    if not run:
        return {"error": "Run not found"}
    return run


@router.get("/runs")
async def list_eval_runs():
    return await list_eval_runs_db(limit=20)
