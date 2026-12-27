"""Parent/child accounts: the guardianship check, the Auth admin calls and the progress summary.

Rule for every parent endpoint: the child id comes from the URL, so it is never trusted. `require_guardianship`
must succeed for (signed-in user, child id) before anything of the child's is read or changed.
"""
from datetime import date, timedelta
from typing import Optional

from fastapi import HTTPException

from .auth import http
from .config import settings
from .db import SUPABASE_HEADERS_SERVICE, db_get

CONSENT_TEXT_VERSION = "2026-12-draft-1"   # bump when the consent text changes; stored with each consent
MAX_CHILDREN = 10
CHILD_AGE_LIMIT = 16                        # from this age a pupil has their own account (spec: handover at 16)


def pepper() -> str:
    if not settings.child_code_pepper:
        raise HTTPException(status_code=503, detail="Child accounts are not set up on this server")
    return settings.child_code_pepper


async def require_guardianship(guardian_id: str, child_id: str) -> dict:
    """The active guardianship row, or 404 (the same answer whether the child exists or not)."""
    rows = await db_get(
        "guardianships",
        {"guardian_id": f"eq.{guardian_id}", "child_id": f"eq.{child_id}", "ended_at": "is.null", "select": "*"},
        service=True,
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Child not found")
    return rows[0]


async def active_guardianship_of(child_id: str) -> Optional[dict]:
    rows = await db_get(
        "guardianships", {"child_id": f"eq.{child_id}", "ended_at": "is.null", "select": "*"}, service=True
    )
    return rows[0] if rows else None


async def auth_admin_create_user(email: str, password: str) -> str:
    resp = await http().post(
        f"{settings.supabase_url}/auth/v1/admin/users",
        headers=SUPABASE_HEADERS_SERVICE,
        json={"email": email, "password": password, "email_confirm": True, "user_metadata": {"child": True}},
        timeout=15.0,
    )
    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail="Could not create the child's sign-in")
    return resp.json()["id"]


async def auth_admin_set_password(user_id: str, password: str) -> None:
    resp = await http().put(
        f"{settings.supabase_url}/auth/v1/admin/users/{user_id}",
        headers=SUPABASE_HEADERS_SERVICE,
        json={"password": password},
        timeout=15.0,
    )
    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail="Could not change the child's sign-in")


def summarise(profile: dict, xp: Optional[dict], days: list, completed: list, quizzes: list,
              topic_titles: dict, today: date, suspended: bool) -> dict:
    """What a parent sees: totals only. No per-answer data, no free text, nothing about when exactly."""
    week_ago = (today - timedelta(days=6)).isoformat()
    scores = [q["score"] for q in quizzes if q.get("score") is not None]
    per_topic: dict = {}
    for row in completed:
        t = per_topic.setdefault(row["topic_id"], {"topic_id": row["topic_id"], "lessons_completed": 0, "best_score": None})
        t["lessons_completed"] += 1
    for q in quizzes:
        if q.get("score") is None or q.get("topic_id") is None:
            continue
        t = per_topic.setdefault(q["topic_id"], {"topic_id": q["topic_id"], "lessons_completed": 0, "best_score": None})
        t["best_score"] = q["score"] if t["best_score"] is None else max(t["best_score"], q["score"])
    topics = [{**t, "title": topic_titles.get(t["topic_id"], "")} for t in per_topic.values()]
    topics.sort(key=lambda t: t["title"])
    x = xp or {}
    return {
        "child": {k: profile.get(k) for k in ("id", "display_name", "grade", "birth_year", "birth_month")},
        "suspended": suspended,
        "level": x.get("level") or 1,
        "total_xp": x.get("total_xp") or 0,
        "streak_days": x.get("streak_days") or 0,
        "total_seconds": sum(d.get("seconds_spent") or 0 for d in days),
        "last7_seconds": sum(d.get("seconds_spent") or 0 for d in days if (d.get("date") or "") >= week_ago),
        "completed_lessons": len(completed),
        "quizzes_taken": len(quizzes),
        "quiz_average": round(sum(scores) / len(scores)) if scores else None,
        "topics": topics,
    }
