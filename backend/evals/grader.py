"""
Nasiko Eval Grader — Deterministic task grading engine for ShopWise benchmarks.

Each task has:
  - input: the query/product data
  - expected: ground truth (unit_price, extracted fields, verdict, etc.)
  - type: "unit_math" | "shrinkflation" | "receipt_ocr" | "review_screen" | "recommendation"

Grading is DETERMINISTIC — no LLM-as-judge for numeric tasks.
"""

import json
import math
from typing import Any


def grade_task(task_type: str, expected: Any, actual: Any) -> dict:
    """
    Returns {"passed": bool, "score": float (0-1), "details": str}
    """
    graders = {
        "unit_math":       _grade_unit_math,
        "shrinkflation":   _grade_shrinkflation,
        "receipt_ocr":     _grade_receipt_ocr,
        "review_screen":   _grade_review_screen,
        "recommendation":  _grade_recommendation,
    }
    grader = graders.get(task_type, _grade_generic)
    return grader(expected, actual)


def _grade_unit_math(expected: dict, actual: dict) -> dict:
    """
    Checks unit price calculation. Tolerance: ±1% of expected value.
    expected: {"unit_price": 61.0, "unit": "per_100ml", "best_value": "Amul Pure Ghee 1L"}
    """
    errors = []
    score = 0.0
    total = 0

    # Unit price check (highest weight — 60%)
    exp_price = expected.get("unit_price")
    act_comp = actual.get("comparison", [])
    act_price = None
    for item in act_comp:
        if item.get("is_best_value"):
            act_price = item.get("unit_price")
            break

    if exp_price is not None and act_price is not None:
        total += 1
        rel_err = abs(act_price - exp_price) / exp_price
        if rel_err <= 0.01:   # within 1%
            score += 0.6
        elif rel_err <= 0.05:  # within 5% — partial credit
            score += 0.3
            errors.append(f"Unit price off by {rel_err*100:.1f}%: got {act_price}, expected {exp_price}")
        else:
            errors.append(f"Unit price wrong: got {act_price}, expected {exp_price}")

    # Best value product check (40%)
    exp_best = expected.get("best_value", "").lower()
    act_best = (actual.get("best_value_product") or "").lower()
    if exp_best:
        total += 1
        if exp_best in act_best or act_best in exp_best:
            score += 0.4
        else:
            errors.append(f"Best value wrong: got '{act_best}', expected '{exp_best}'")

    passed = score >= 0.9
    return {"passed": passed, "score": round(score, 3), "details": "; ".join(errors) or "OK"}


def _grade_shrinkflation(expected: dict, actual: dict) -> dict:
    """
    expected: {"shrinkflation_detected": true, "product": "Lay's Classic 50g"}
    """
    exp_flag = expected.get("shrinkflation_detected", False)
    # Look for shrinkflation flags in comparison items
    act_flag = any(
        item.get("shrinkflation_flag", False)
        for item in (actual.get("comparison") or [])
    )
    passed = act_flag == exp_flag
    score = 1.0 if passed else 0.0
    detail = "OK" if passed else f"Expected shrinkflation={exp_flag}, got {act_flag}"
    return {"passed": passed, "score": score, "details": detail}


def _grade_receipt_ocr(expected: dict, actual: dict) -> dict:
    """
    Checks item extraction completeness and accuracy.
    expected: {"items": [{"name": "Amul Butter 500g", "total_price": 290}], "grand_total": 1230}
    """
    errors = []
    score = 0.0

    exp_items = {i["name"].lower(): i for i in expected.get("items", [])}
    act_items = {i["name"].lower(): i for i in (actual.get("items") or [])}

    matched = 0
    for name, exp_item in exp_items.items():
        # fuzzy name match
        act_match = next((a for k, a in act_items.items() if name[:6] in k or k[:6] in name), None)
        if act_match:
            matched += 1
            # price tolerance ±5%
            ep = exp_item.get("total_price", 0)
            ap = act_match.get("total_price", 0)
            if ep and ap and abs(ap - ep) / ep > 0.05:
                errors.append(f"Price mismatch for {name}: expected {ep}, got {ap}")

    item_score = matched / max(len(exp_items), 1)
    score += item_score * 0.7

    # Grand total check (30%)
    exp_total = expected.get("grand_total", 0)
    act_total = actual.get("grand_total", 0)
    if exp_total and act_total and abs(act_total - exp_total) / exp_total <= 0.02:
        score += 0.3

    passed = score >= 0.75
    detail = f"Items matched: {matched}/{len(exp_items)}. " + ("; ".join(errors) or "Totals OK")
    return {"passed": passed, "score": round(score, 3), "details": detail}


def _grade_review_screen(expected: dict, actual: dict) -> dict:
    """
    expected: {"has_suspicious": true, "authenticity_score_max": 75}
    """
    errors = []
    score = 0.0

    exp_suspicious = expected.get("has_suspicious", False)
    act_suspicious = (actual.get("suspicious_review_ratio", 0) or 0) > 0.1
    if act_suspicious == exp_suspicious:
        score += 0.5
    else:
        errors.append(f"Suspicious detection wrong: expected {exp_suspicious}, got {act_suspicious}")

    exp_max_auth = expected.get("authenticity_score_max", 100)
    act_auth = actual.get("authenticity_score", 100)
    if act_auth <= exp_max_auth:
        score += 0.5
    else:
        errors.append(f"Authenticity score too high: got {act_auth}, expected ≤ {exp_max_auth}")

    passed = score >= 0.75
    return {"passed": passed, "score": round(score, 3), "details": "; ".join(errors) or "OK"}


def _grade_recommendation(expected: dict, actual: dict) -> dict:
    """
    expected: {"recommended_contains": "amul", "must_not_contain": "palm oil"}
    actual: advisor text response (string)
    """
    if isinstance(actual, dict):
        actual = actual.get("reply", "")
    response_text = actual.lower() if isinstance(actual, str) else str(actual).lower()
    errors = []
    score = 0.0

    if expected.get("recommended_contains"):
        keyword = expected["recommended_contains"].lower()
        if keyword in response_text:
            score += 0.6
        else:
            errors.append(f"Expected recommendation to include '{keyword}'")

    if expected.get("must_not_contain"):
        bad = expected["must_not_contain"].lower()
        if bad not in response_text:
            score += 0.4
        else:
            errors.append(f"Response mentions banned item '{bad}'")

    passed = score >= 0.9
    return {"passed": passed, "score": round(score, 3), "details": "; ".join(errors) or "OK"}


def _grade_generic(expected: Any, actual: Any) -> dict:
    passed = str(expected).lower() in str(actual).lower()
    return {"passed": passed, "score": 1.0 if passed else 0.0, "details": "Generic string match"}
