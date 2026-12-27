"""Parent endpoints: add a child, reset their login code, see a summary, withdraw consent, export, delete.

Everything here is for the signed-in parent; the child id in the URL is checked against `guardianships`
(core.family.require_guardianship) before anything is read or changed.
"""
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import child_codes
from core.account_data import delete_user, export_user_data
from core.age import age_on, validate_birth_date
from core.auth import SupabaseUser, get_current_user
from core.config import settings
from core.db import db_delete, db_get, db_patch, db_post
from core.family import (
    CHILD_AGE_LIMIT, CONSENT_TEXT_VERSION, MAX_CHILDREN, auth_admin_create_user, auth_admin_set_password,
    active_guardianship_of, pepper, require_guardianship, summarise,
)
from core.xp import live_streak, today_local
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api/family", tags=["family"])


class NewChild(BaseModel):
    nickname: str
    grade: Optional[int] = None
    birth_year: int
    birth_month: int
    consent: bool = False
    consent_text_version: str = ""


class Consent(BaseModel):
    granted: bool
    consent_text_version: str = ""


def _need_confirmed_parent(user: SupabaseUser) -> None:
    if not user.email_confirmed:
        raise HTTPException(status_code=403, detail="Confirm your email address first")


@router.get("/consent-text-version")
async def consent_text_version():
    return {"version": CONSENT_TEXT_VERSION}


@router.get("/children")
async def list_children(user: SupabaseUser = Depends(get_current_user)):
    links = await db_get(
        "guardianships", {"guardian_id": f"eq.{user.id}", "ended_at": "is.null", "select": "*", "order": "created_at"},
        service=True,
    )
    if not links:
        return []
    ids = ",".join(l["child_id"] for l in links)
    profiles = {p["id"]: p for p in await db_get(
        "user_profiles", {"id": f"in.({ids})", "select": "id,display_name,grade,birth_year,birth_month"}, service=True)}
    return [{**profiles.get(l["child_id"], {"id": l["child_id"]}),
             "suspended": l["consent_withdrawn_at"] is not None} for l in links]


@router.post("/children", status_code=201)
async def add_child(body: NewChild, user: SupabaseUser = Depends(get_current_user)):
    """Create the child's own account. The login code is in this response and nowhere else: it cannot be read again."""
    secret = pepper()
    _need_confirmed_parent(user)
    if await active_guardianship_of(user.id):
        raise HTTPException(status_code=403, detail="A child account cannot add children")
    if not body.consent:
        raise HTTPException(status_code=422, detail="The parent's consent is required")
    if body.consent_text_version != CONSENT_TEXT_VERSION:
        raise HTTPException(status_code=409, detail="The consent text has changed; reload the page")
    nickname = body.nickname.strip()
    if not 1 <= len(nickname) <= 30:
        raise HTTPException(status_code=422, detail="Nickname must be 1-30 characters")
    if body.grade is not None and not 1 <= body.grade <= 12:
        raise HTTPException(status_code=422, detail="Grade must be between 1 and 12")
    today = date.today()
    error = validate_birth_date(today, body.birth_year, body.birth_month, user.email)
    if error:
        raise HTTPException(status_code=422, detail=error)
    if age_on(today, body.birth_year, body.birth_month) >= CHILD_AGE_LIMIT:
        raise HTTPException(status_code=422, detail=f"From {CHILD_AGE_LIMIT} a pupil signs up for their own account")
    existing = await db_get(
        "guardianships", {"guardian_id": f"eq.{user.id}", "ended_at": "is.null", "select": "id"}, service=True)
    if len(existing) >= MAX_CHILDREN:
        raise HTTPException(status_code=409, detail="Too many children on this account")

    code = child_codes.new_code()
    email = child_codes.synthetic_email(settings.child_email_domain)
    child_id = await auth_admin_create_user(email, child_codes.auth_password(secret, code))
    try:
        await db_post("user_profiles", {
            "id": child_id, "display_name": nickname, "grade": body.grade,
            "birth_year": body.birth_year, "birth_month": body.birth_month,
            "parent_email": user.email, "parental_consent_at": datetime.now(timezone.utc).isoformat(),
        }, service=True)
        await db_post("guardianships", {
            "guardian_id": user.id, "child_id": child_id, "consent_text_version": body.consent_text_version,
        }, service=True)
        await db_post("child_login_codes", {
            "child_id": child_id, "code_hash": child_codes.code_hash(secret, code), "login_email": email,
        }, service=True)
    except Exception:
        await delete_user(child_id)   # nothing half-made is left behind
        raise
    return {"child": {"id": child_id, "display_name": nickname}, "code": child_codes.display_code(code)}


@router.post("/children/{child_id}/reset-code")
async def reset_code(child_id: str, user: SupabaseUser = Depends(get_current_user)):
    secret = pepper()
    await require_guardianship(user.id, child_id)
    code = child_codes.new_code()
    await auth_admin_set_password(child_id, child_codes.auth_password(secret, code))
    await db_patch("child_login_codes", {"child_id": f"eq.{child_id}"},
                   {"code_hash": child_codes.code_hash(secret, code),
                    "rotated_at": datetime.now(timezone.utc).isoformat()}, service=True)
    return {"code": child_codes.display_code(code)}


@router.get("/children/{child_id}/summary")
async def child_summary(child_id: str, user: SupabaseUser = Depends(get_current_user)):
    link = await require_guardianship(user.id, child_id)
    cid = f"eq.{child_id}"
    profiles = await db_get("user_profiles", {"id": cid, "select": "id,display_name,grade,birth_year,birth_month"}, service=True)
    xp = await db_get("user_xp", {"user_id": cid, "select": "*"}, service=True)
    days = await db_get("daily_activity", {"user_id": cid, "select": "date,seconds_spent"}, service=True)
    completed = await db_get("nat_lesson_progress", {"user_id": cid, "status": "eq.completed", "select": "topic_id"}, service=True)
    legacy_done = await db_get("lesson_progress", {"user_id": cid, "status": "eq.completed", "select": "lesson_id"}, service=True)
    quizzes = await db_get("nat_quiz_results", {"user_id": cid, "select": "topic_id,score"}, service=True)
    topic_ids = sorted({r["topic_id"] for r in completed} | {q["topic_id"] for q in quizzes if q.get("topic_id")})
    titles = {}
    if topic_ids:
        rows = await db_get("curriculum_topics", {"id": f"in.({','.join(topic_ids)})", "select": "id,title,title_hu"}, service=True)
        titles = {r["id"]: r.get("title_hu") or r.get("title") or "" for r in rows}
    x = dict(xp[0]) if xp else {}
    x["streak_days"] = live_streak(xp[0] if xp else None)
    out = summarise(profiles[0] if profiles else {"id": child_id}, x, days, completed, quizzes, titles,
                    today_local(), link["consent_withdrawn_at"] is not None)
    out["completed_lessons"] += len(legacy_done)
    return out


@router.post("/children/{child_id}/consent")
async def set_consent(child_id: str, body: Consent, user: SupabaseUser = Depends(get_current_user)):
    """Withdraw consent (the child's login is suspended; their data stays until the parent deletes it) or give it again."""
    await require_guardianship(user.id, child_id)
    now = datetime.now(timezone.utc).isoformat()
    if body.granted:
        _need_confirmed_parent(user)
        if body.consent_text_version != CONSENT_TEXT_VERSION:
            raise HTTPException(status_code=409, detail="The consent text has changed; reload the page")
        await db_patch("guardianships", {"guardian_id": f"eq.{user.id}", "child_id": f"eq.{child_id}"},
                       {"consent_withdrawn_at": None, "consent_at": now, "consent_text_version": body.consent_text_version},
                       service=True)
        await db_patch("user_profiles", {"id": f"eq.{child_id}"}, {"parental_consent_at": now}, service=True)
    else:
        await db_patch("guardianships", {"guardian_id": f"eq.{user.id}", "child_id": f"eq.{child_id}"},
                       {"consent_withdrawn_at": now}, service=True)
        await db_patch("user_profiles", {"id": f"eq.{child_id}"}, {"parental_consent_at": None}, service=True)
    return {"ok": True, "suspended": not body.granted}


@router.get("/children/{child_id}/export")
async def export_child(child_id: str, user: SupabaseUser = Depends(get_current_user)):
    await require_guardianship(user.id, child_id)
    data = await export_user_data(child_id)
    return JSONResponse(data, headers={"Content-Disposition": 'attachment; filename="turul-gyermek-adatai.json"'})


@router.delete("/children/{child_id}")
async def delete_child(child_id: str, confirm: str = "", user: SupabaseUser = Depends(get_current_user)):
    await require_guardianship(user.id, child_id)
    if confirm != "DELETE":
        raise HTTPException(status_code=422, detail="Pass confirm=DELETE to delete the child's account")
    await delete_user(child_id)
    return {"ok": True}
