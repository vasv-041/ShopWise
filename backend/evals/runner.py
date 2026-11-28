"""
Nasiko Eval Runner — Replays benchmark tasks against multiple LLM candidates.
Aligns with the Nasiko buildathon track: "Evals for Deployed Agents"

Usage:
  python -m evals.runner --task-dir ../evals/tasks --models gpt-4o gemini-1.5-flash
"""

import asyncio
import json
import os
import time
import uuid
from pathlib import Path

from evals.grader import grade_task
from agents.unit_price import compare_unit_prices
from agents.receipt import parse_receipt
from agents.review_intel import analyze_reviews
from agents.advisor import chat_turn
from agents.discovery import discover_product

async def _run_unit_math(task: dict, model: str) -> dict:
    products = task.get("input", {}).get("products", [])
    return await compare_unit_prices(products, model=model)


async def _run_receipt_ocr(task: dict, model: str) -> dict:
    ocr_text = task.get("input", {}).get("ocr_text", "")
    return await parse_receipt(ocr_text, model=model)


async def _run_review_screen(task: dict, model: str) -> dict:
    product_name = task.get("input", {}).get("product_name", "")
    reviews = task.get("input", {}).get("reviews", [])
    return await analyze_reviews(product_name, raw_reviews=reviews, model=model)


async def _run_recommendation(task: dict, model: str) -> dict:
    query = task.get("input", {}).get("query", "")
    profile = task.get("input", {}).get("user_profile", {})
    result = await chat_turn(query, [], user_profile=profile, model=model)
    return {"reply": result.get("reply", ""), "_meta": result.get("_meta", {})}


TASK_RUNNERS = {
    "unit_math":      _run_unit_math,
    "shrinkflation":  _run_unit_math,     # same agent, different grading
    "receipt_ocr":    _run_receipt_ocr,
    "review_screen":  _run_review_screen,
    "recommendation": _run_recommendation,
}


async def run_eval_suite(
    task_dir: str,
    models: list[str],
    max_tasks: int = 100,
) -> dict:
    """
    Load all task JSON files from task_dir, run each against each model,
    grade results, and return aggregated report.
    """
    task_files = sorted(Path(task_dir).glob("*.json"))
    tasks = []
    for f in task_files:
        with open(f, encoding="utf-8") as fp:
            loaded = json.load(fp)
            if isinstance(loaded, list):
                tasks.extend(loaded)
            elif isinstance(loaded, dict):
                tasks.append(loaded)
    tasks = tasks[:max_tasks]

    if not tasks:
        return {"error": "No task files found", "task_dir": task_dir}

    run_id = str(uuid.uuid4())[:8]
    report = {
        "run_id": run_id,
        "total_tasks": len(tasks),
        "models": models,
        "results_by_model": {},
        "summary": {},
        "execution_modes": {},
        "cost_source": "Nasiko Router reported cost only; missing costs remain null",
    }

    for model in models:
        model_results = []
        total_score = 0.0
        total_latency = 0.0
        total_cost_usd = 0.0
        cost_observations = 0
        passed = 0

        for task in tasks:
            task_type = task.get("type", "unit_math")
            runner_fn = {
                "unit_math":      _run_unit_math,
                "shrinkflation":  _run_unit_math,
                "receipt_ocr":    _run_receipt_ocr,
                "review_screen":  _run_review_screen,
                "recommendation": _run_recommendation,
            }.get(task_type, _run_unit_math)

            try:
                t_start = time.perf_counter()
                actual = await runner_fn(task, model)
                latency_ms = (time.perf_counter() - t_start) * 1000

                grade = grade_task(task_type, task.get("expected", {}), actual)

                meta = actual.get("_meta", {}) if isinstance(actual, dict) else {}
                cost_usd = meta.get("cost_usd")
                mode = meta.get("execution_mode", "unknown")
                report["execution_modes"][mode] = report["execution_modes"].get(mode, 0) + 1

                total_latency += latency_ms
                total_score += grade["score"]
                if cost_usd is not None:
                    total_cost_usd += float(cost_usd)
                    cost_observations += 1
                if grade["passed"]:
                    passed += 1

                model_results.append({
                    "task_id": task.get("id", "unknown"),
                    "task_type": task_type,
                    "passed": grade["passed"],
                    "score": grade["score"],
                    "details": grade["details"],
                    "latency_ms": round(latency_ms, 1),
                    "cost_usd": round(float(cost_usd), 6) if cost_usd is not None else None,
                    "execution_mode": mode,
                })
            except Exception as e:
                model_results.append({
                    "task_id": task.get("id", "unknown"),
                    "task_type": task_type,
                    "passed": False,
                    "score": 0.0,
                    "details": f"Exception: {str(e)}",
                    "latency_ms": 0,
                    "cost_usd": None,
                    "execution_mode": "error",
                })

        n = max(len(tasks), 1)
        report["results_by_model"][model] = model_results
        report["summary"][model] = {
            "accuracy_pct": round((passed / n) * 100, 1),
            "avg_score": round(total_score / n, 3),
            "avg_latency_ms": round(total_latency / n, 1),
            "total_cost_usd": round(total_cost_usd, 6) if cost_observations == n else None,
            "cost_per_1k_tasks_usd": round((total_cost_usd / n) * 1000, 4) if cost_observations == n else None,
            "cost_observations": cost_observations,
            "tasks_passed": passed,
            "tasks_total": n,
        }

    # Compute savings vs baseline (first model)
    baseline_model = models[0]
    baseline_cost = report["summary"][baseline_model]["total_cost_usd"]
    for model in models[1:]:
        m_cost = report["summary"][model]["total_cost_usd"]
        if baseline_cost is not None and baseline_cost > 0 and report["summary"][model]["total_cost_usd"] is not None:
            savings_pct = round(((baseline_cost - m_cost) / baseline_cost) * 100, 1)
            report["summary"][model]["cost_savings_vs_baseline_pct"] = savings_pct

    return report


