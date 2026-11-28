"""
ShopWise — Database models and persistence.
Uses Firebase Cloud Firestore when Firebase credentials are configured,
with automatic fallback to local SQLite so Demo Mode works out of the box.
"""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

_default_db_path = (
    os.path.join("/tmp", "shopwise.db")
    if os.getenv("VERCEL") == "1"
    else os.path.join(os.path.dirname(__file__), "shopwise.db")
)
DB_PATH = os.getenv("SHOPWISE_DB_PATH", _default_db_path)

_firestore_client = None
_db_backend = "sqlite"


def _init_firebase():
    """Initialize Firebase Admin SDK and return a Firestore client if configured."""
    global _firestore_client, _db_backend

    if _firestore_client is not None:
        return _firestore_client

    cred_path = (os.getenv("FIREBASE_CREDENTIALS_PATH") or "").strip()
    cred_json = (os.getenv("FIREBASE_CREDENTIALS_JSON") or "").strip()
    gac_path = (os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or "").strip()
    project_id = (os.getenv("FIREBASE_PROJECT_ID") or "").strip() or None

    if not cred_path and not cred_json and not gac_path:
        return None

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        print("[db] firebase-admin not installed; falling back to SQLite.")
        return None

    try:
        if not firebase_admin._apps:
            options = {"projectId": project_id} if project_id else None
            if cred_json:
                cred = credentials.Certificate(json.loads(cred_json))
                firebase_admin.initialize_app(cred, options=options)
            elif cred_path:
                resolved = Path(cred_path)
                if not resolved.is_absolute():
                    resolved = Path(__file__).parent / resolved
                if not resolved.exists():
                    print(f"[db] Firebase credentials file not found at {resolved}; falling back to SQLite.")
                    return None
                cred = credentials.Certificate(str(resolved))
                firebase_admin.initialize_app(cred, options=options)
            else:
                firebase_admin.initialize_app(options=options)

        _firestore_client = firestore.client()
        _db_backend = "firebase"
        print("[db] Connected to Firebase Cloud Firestore.")
        return _firestore_client
    except Exception as exc:
        print(f"[db] Firebase init failed ({exc}); falling back to SQLite.")
        return None


def get_db_backend() -> str:
    """Return active database backend ('firebase' or 'sqlite')."""
    return _db_backend


# ── SQLite fallback helpers ──────────────────────────────────────────────────

def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _init_sqlite_sync():
    with _get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                id TEXT PRIMARY KEY,
                preferences TEXT DEFAULT '{}',
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS comparisons (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                products TEXT,
                result TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS favorites (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                product TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS receipts (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                raw_text TEXT,
                parsed_items TEXT,
                store TEXT,
                total REAL,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS eval_runs (
                id TEXT PRIMARY KEY,
                name TEXT,
                models TEXT,
                results TEXT,
                summary TEXT,
                created_at TEXT
            );
            """
        )


async def init_db():
    client = _init_firebase()
    if client is None:
        _init_sqlite_sync()


# ── Session Preferences ──────────────────────────────────────────────────────

async def get_session_preferences(session_id: str) -> dict:
    if _firestore_client is not None:
        doc = _firestore_client.collection("user_sessions").document(session_id).get()
        if doc.exists:
            return (doc.to_dict() or {}).get("preferences", {})
        return {}

    with _get_conn() as conn:
        row = conn.execute("SELECT preferences FROM user_sessions WHERE id = ?", (session_id,)).fetchone()
        return json.loads(row["preferences"]) if row and row["preferences"] else {}


async def save_session_preferences(session_id: str, preferences: dict):
    now = datetime.utcnow().isoformat()
    if _firestore_client is not None:
        _firestore_client.collection("user_sessions").document(session_id).set(
            {"id": session_id, "preferences": preferences, "created_at": now},
            merge=True,
        )
        return

    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_sessions (id, preferences, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET preferences = excluded.preferences
            """,
            (session_id, json.dumps(preferences), now),
        )


# ── Comparisons ──────────────────────────────────────────────────────────────

async def save_comparison(comp_id: str, session_id: str, products: list, result: dict):
    now = datetime.utcnow().isoformat()
    if _firestore_client is not None:
        _firestore_client.collection("comparisons").document(comp_id).set(
            {
                "id": comp_id,
                "session_id": session_id,
                "products": products,
                "result": result,
                "created_at": now,
            }
        )
        return

    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO comparisons (id, session_id, products, result, created_at) VALUES (?, ?, ?, ?, ?)",
            (comp_id, session_id, json.dumps(products), json.dumps(result), now),
        )


# ── Favorites ────────────────────────────────────────────────────────────────

async def add_favorite(fav_id: str, session_id: str, product: dict):
    now = datetime.utcnow().isoformat()
    if _firestore_client is not None:
        _firestore_client.collection("favorites").document(fav_id).set(
            {
                "id": fav_id,
                "session_id": session_id,
                "product": product,
                "created_at": now,
            }
        )
        return

    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO favorites (id, session_id, product, created_at) VALUES (?, ?, ?, ?)",
            (fav_id, session_id, json.dumps(product), now),
        )


async def remove_favorite(fav_id: str, session_id: str):
    if _firestore_client is not None:
        doc_ref = _firestore_client.collection("favorites").document(fav_id)
        doc = doc_ref.get()
        if doc.exists and (doc.to_dict() or {}).get("session_id") == session_id:
            doc_ref.delete()
        return

    with _get_conn() as conn:
        conn.execute("DELETE FROM favorites WHERE id = ? AND session_id = ?", (fav_id, session_id))


# ── Dashboard ────────────────────────────────────────────────────────────────

async def get_dashboard_data(session_id: str) -> dict:
    if _firestore_client is not None:
        preferences = await get_session_preferences(session_id)

        comp_docs = _firestore_client.collection("comparisons").where("session_id", "==", session_id).stream()
        comparisons = [
            {
                "id": d.get("id") or doc.id,
                "products": d.get("products") or [],
                "result": d.get("result") or {},
                "created_at": d.get("created_at", ""),
            }
            for doc in comp_docs
            for d in [doc.to_dict() or {}]
        ]
        comparisons.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        comparisons = comparisons[:10]

        fav_docs = _firestore_client.collection("favorites").where("session_id", "==", session_id).stream()
        favorites = [
            {
                "id": d.get("id") or doc.id,
                "product": d.get("product") or {},
                "created_at": d.get("created_at", ""),
            }
            for doc in fav_docs
            for d in [doc.to_dict() or {}]
        ]
        favorites.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        favorites = favorites[:20]

        receipt_docs = list(_firestore_client.collection("receipts").where("session_id", "==", session_id).stream())
        receipts_count = len(receipt_docs)
        total_spend = sum(float((doc.to_dict() or {}).get("total") or 0) for doc in receipt_docs)

        estimated_savings = _estimate_savings(comparisons)

        return {
            "session_id": session_id,
            "preferences": preferences,
            "comparisons_count": len(comparisons),
            "estimated_savings_inr": round(estimated_savings, 2),
            "receipts_count": receipts_count,
            "total_tracked_spend_inr": round(total_spend, 2),
            "recent_comparisons": comparisons,
            "favorites": favorites,
        }

    with _get_conn() as conn:
        prefs_row = conn.execute("SELECT preferences FROM user_sessions WHERE id = ?", (session_id,)).fetchone()
        preferences = json.loads(prefs_row["preferences"]) if prefs_row and prefs_row["preferences"] else {}

        comp_rows = conn.execute(
            "SELECT id, products, result, created_at FROM comparisons WHERE session_id = ? ORDER BY created_at DESC LIMIT 10",
            (session_id,),
        ).fetchall()
        comparisons = [
            {
                "id": r["id"],
                "products": json.loads(r["products"] or "[]"),
                "result": json.loads(r["result"] or "{}"),
                "created_at": r["created_at"],
            }
            for r in comp_rows
        ]

        fav_rows = conn.execute(
            "SELECT id, product, created_at FROM favorites WHERE session_id = ? ORDER BY created_at DESC LIMIT 20",
            (session_id,),
        ).fetchall()
        favorites = [
            {"id": r["id"], "product": json.loads(r["product"] or "{}"), "created_at": r["created_at"]}
            for r in fav_rows
        ]

        receipt_count_row = conn.execute(
            "SELECT COUNT(*) as cnt, COALESCE(SUM(total), 0) as total_spend FROM receipts WHERE session_id = ?",
            (session_id,),
        ).fetchone()

        estimated_savings = _estimate_savings(comparisons)

        return {
            "session_id": session_id,
            "preferences": preferences,
            "comparisons_count": len(comparisons),
            "estimated_savings_inr": round(estimated_savings, 2),
            "receipts_count": receipt_count_row["cnt"] if receipt_count_row else 0,
            "total_tracked_spend_inr": round(receipt_count_row["total_spend"], 2) if receipt_count_row else 0.0,
            "recent_comparisons": comparisons,
            "favorites": favorites,
        }


def _estimate_savings(comparisons: list[dict]) -> float:
    estimated_savings = 0.0
    for c in comparisons:
        comp_items = c["result"].get("comparison", [])
        if len(comp_items) >= 2:
            prices = [i.get("unit_price", 0) for i in comp_items if i.get("unit_price")]
            if len(prices) >= 2:
                estimated_savings += max(prices) - min(prices)
    return estimated_savings


# ── Receipts ─────────────────────────────────────────────────────────────────

async def save_receipt(record_id: str, session_id: str, raw_text: str, parsed_items: list, store: Optional[str], total: Optional[float]):
    now = datetime.utcnow().isoformat()
    if _firestore_client is not None:
        _firestore_client.collection("receipts").document(record_id).set(
            {
                "id": record_id,
                "session_id": session_id,
                "raw_text": raw_text,
                "parsed_items": parsed_items,
                "store": store,
                "total": total,
                "created_at": now,
            }
        )
        return

    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO receipts (id, session_id, raw_text, parsed_items, store, total, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (record_id, session_id, raw_text, json.dumps(parsed_items), store, total, now),
        )


async def get_previous_receipt(session_id: str, exclude_id: str) -> Optional[dict]:
    if _firestore_client is not None:
        docs = _firestore_client.collection("receipts").where("session_id", "==", session_id).stream()
        items = [
            doc.to_dict() or {}
            for doc in docs
            if doc.id != exclude_id and (doc.to_dict() or {}).get("id") != exclude_id
        ]
        if not items:
            return None
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        latest = items[0]
        return {"items": latest.get("parsed_items") or [], "grand_total": latest.get("total")}

    with _get_conn() as conn:
        row = conn.execute(
            "SELECT parsed_items, total FROM receipts WHERE session_id = ? AND id != ? ORDER BY created_at DESC LIMIT 1",
            (session_id, exclude_id),
        ).fetchone()
        if not row:
            return None
        return {"items": json.loads(row["parsed_items"] or "[]"), "grand_total": row["total"]}


async def get_receipt_history(session_id: str, limit: int = 10) -> list[dict]:
    if _firestore_client is not None:
        docs = _firestore_client.collection("receipts").where("session_id", "==", session_id).stream()
        rows = [doc.to_dict() or {} for doc in docs]
        rows.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return [
            {
                "id": r.get("id", ""),
                "store": r.get("store"),
                "total": r.get("total"),
                "item_count": len(r.get("parsed_items") or []),
                "created_at": r.get("created_at", ""),
            }
            for r in rows[:limit]
        ]

    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, store, total, parsed_items, created_at FROM receipts WHERE session_id = ? ORDER BY created_at DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "store": r["store"],
                "total": r["total"],
                "item_count": len(json.loads(r["parsed_items"] or "[]")),
                "created_at": r["created_at"],
            }
            for r in rows
        ]


# ── Eval Runs ────────────────────────────────────────────────────────────────

async def save_eval_run(run_id: str, name: str, models: list, results: dict, summary: dict):
    now = datetime.utcnow().isoformat()
    if _firestore_client is not None:
        _firestore_client.collection("eval_runs").document(run_id).set(
            {
                "id": run_id,
                "name": name,
                "models": models,
                "results": results,
                "summary": summary,
                "created_at": now,
            }
        )
        return

    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO eval_runs (id, name, models, results, summary, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, name, json.dumps(models), json.dumps(results), json.dumps(summary), now),
        )


async def get_eval_run_by_id(run_id: str) -> Optional[dict]:
    if _firestore_client is not None:
        doc = _firestore_client.collection("eval_runs").document(run_id).get()
        if not doc.exists:
            return None
        d = doc.to_dict() or {}
        return {
            "status": "complete",
            "id": d.get("id") or doc.id,
            "name": d.get("name", ""),
            "models": d.get("models") or [],
            "summary": d.get("summary") or {},
            "created_at": d.get("created_at", ""),
        }

    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, models, summary, created_at FROM eval_runs WHERE id = ?",
            (run_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "status": "complete",
            "id": row["id"],
            "name": row["name"],
            "models": json.loads(row["models"] or "[]"),
            "summary": json.loads(row["summary"] or "{}"),
            "created_at": row["created_at"],
        }


async def list_eval_runs_db(limit: int = 20) -> list[dict]:
    if _firestore_client is not None:
        from firebase_admin import firestore
        docs = (
            _firestore_client.collection("eval_runs")
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [
            {
                "id": d.get("id") or doc.id,
                "name": d.get("name", ""),
                "models": d.get("models") or [],
                "summary": d.get("summary") or {},
                "created_at": d.get("created_at", ""),
            }
            for doc in docs
            for d in [doc.to_dict() or {}]
        ]

    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, models, summary, created_at FROM eval_runs ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "models": json.loads(r["models"] or "[]"),
                "summary": json.loads(r["summary"] or "{}"),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

