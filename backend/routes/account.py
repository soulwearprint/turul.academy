from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from datetime import date
from core.auth import get_current_user, SupabaseUser
from core.db import db_get, db_post, db_patch
from core.content import grade_ranges, with_content_grades
from core.age import validate_birth_date

router = APIRouter(prefix="/api/account", tags=["account"])


class ProfileSetup(BaseModel):
    display_name: str
    grade: Optional[int] = None
    school: Optional[str] = None
    preferred_mode: Optional[str] = None
    gamification_level: str = "light"
    language: str = "hu"


class BirthDate(BaseModel):
    birth_year: int
    birth_month: int
    parent_email: Optional[str] = None


@router.get("/me")
async def get_profile(user: SupabaseUser = Depends(get_current_user)):
    profiles = await db_get("user_profiles", {"id": f"eq.{user.id}", "select": "*"}, service=True)
    if not profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    # A child account (created by a parent) cannot delete itself or add children; the app hides those.
    return {**profiles[0], "is_child": await active_guardianship_of(user.id) is not None}


@router.post("/me")
async def create_profile(body: ProfileSetup, user: SupabaseUser = Depends(get_current_user)):
    existing = await db_get("user_profiles", {"id": f"eq.{user.id}", "select": "id"}, service=True)
    if existing:
        raise HTTPException(status_code=409, detail="Profile already exists — use PATCH to update")

    return await db_post("user_profiles", {
        "id": user.id,
        "display_name": body.display_name,
        "grade": body.grade,
        "school": body.school,
        "preferred_mode": body.preferred_mode,
        "gamification_level": body.gamification_level,
        "language": body.language,
    }, service=True)


@router.post("/me/birth-date")
async def set_birth_date(body: BirthDate, user: SupabaseUser = Depends(get_current_user)):
    """The only way birth month/year (and the parent email that goes with it) get written.

    ⚠️ GDPR: set once. The database refuses end-user writes to these columns (v12/v13), so this
    endpoint is the single place that applies the under-13 check; changing a wrong date is a
    support job, not a self-service one (otherwise the check is one PATCH away from being bypassed).
    """
    profiles = await db_get("user_profiles", {"id": f"eq.{user.id}", "select": "birth_year,birth_month"}, service=True)
    if not profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    if profiles[0].get("birth_year") and profiles[0].get("birth_month"):
        raise HTTPException(status_code=409, detail="Birth date is already set")
    error = validate_birth_date(date.today(), body.birth_year, body.birth_month, body.parent_email)
    if error:
        raise HTTPException(status_code=422, detail=error)
    payload = {"birth_year": body.birth_year, "birth_month": body.birth_month}
    if (body.parent_email or "").strip():
        payload["parent_email"] = body.parent_email.strip()
    return await db_patch("user_profiles", {"id": f"eq.{user.id}"}, payload, service=True)


@router.patch("/me")
async def update_profile(body: ProfileSetup, user: SupabaseUser = Depends(get_current_user)):
    payload = body.model_dump(exclude_none=True)
    return await db_patch("user_profiles", {"id": f"eq.{user.id}"}, payload, service=True)


@router.get("/me/export")
async def export_my_data(user: SupabaseUser = Depends(get_current_user)):
    """A copy of everything stored about the signed-in user, as a JSON file download."""
    data = await export_user_data(user.id, user.email)
    return JSONResponse(data, headers={"Content-Disposition": 'attachment; filename="turul-adataim.json"'})


@router.delete("/me")
async def delete_my_account(confirm: str = "", user: SupabaseUser = Depends(get_current_user)):
    """Delete the account and all its data. Irreversible; ?confirm=DELETE so a stray request can't do it."""
    if confirm != "DELETE":
        raise HTTPException(status_code=422, detail="Pass confirm=DELETE to delete the account")
    if await active_guardianship_of(user.id):
        raise HTTPException(status_code=403, detail="Ask your parent to delete this account")
    await delete_user(user.id)
    return {"ok": True}


@router.get("/me/subjects")
async def get_enrolled_subjects(user: SupabaseUser = Depends(get_current_user)):
    rows = await db_get(
        "user_subjects",
        {
            "user_id": f"eq.{user.id}",
            "select": "*,subject:curriculum_subjects(id,code,name,name_hu,grade_min,grade_max)",
        },
        service=True,
    )
    ranges = await grade_ranges()
    for r in rows:
        with_content_grades(r.get("subject"), ranges)
    return rows


@router.post("/me/subjects/{subject_id}")
async def enrol_subject(subject_id: str, user: SupabaseUser = Depends(get_current_user)):
    existing = await db_get(
        "user_subjects",
        {"user_id": f"eq.{user.id}", "subject_id": f"eq.{subject_id}", "select": "id"},
        service=True,
    )
    if existing:
        raise HTTPException(status_code=409, detail="Already enrolled in this subject")
    return await db_post("user_subjects", {"user_id": user.id, "subject_id": subject_id}, service=True)
