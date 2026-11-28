"""Smoke test for ShopWise backend agents and Nasiko eval runner."""

import asyncio
from db import init_db
from agents.discovery import discover_multiple
from agents.unit_price import compare_unit_prices
from agents.review_intel import analyze_reviews
from agents.advisor import chat_turn
from agents.receipt import parse_receipt
from evals.runner import run_eval_suite


async def main():
    await init_db()
    products = await discover_multiple(
        ["Amul Pure Ghee 1L", "Mother Dairy Desi Ghee 500ml"],
        model="gemini-1.5-flash",
    )
    comp = await compare_unit_prices(products, model="gemini-1.5-flash")
    print("Compare best_value:", comp["best_value_product"], "| savings:", comp["savings_vs_worst"])

    rev = await analyze_reviews("Amul Pure Ghee 1L", model="gemini-1.5-flash")
    print("Review auth score:", rev["authenticity_score"])

    chat = await chat_turn("Which ghee is best value?", [], model="gemini-1.5-flash")
    print("Chat reply len:", len(chat["reply"]))

    rec = await parse_receipt(
        "BIGBASKET\nAmul Butter 500g 290.00\nTata Salt 1kg 24.00\nTotal 314.00",
        model="gemini-1.5-flash",
    )
    print("Receipt items:", len(rec["items"]), "grand_total:", rec["grand_total"])

    report = await run_eval_suite(
        "../evals/tasks",
        ["gpt-4o", "gemini-1.5-flash", "llama-3.1-8b-instruct"],
        max_tasks=10,
    )
    print("Eval summary:", report["summary"])


if __name__ == "__main__":
    asyncio.run(main())
