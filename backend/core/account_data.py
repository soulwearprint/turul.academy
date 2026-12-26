"""Everything the backend knows about one user, in one place: what to export and how to delete it.

Both functions take the *target* user id, not "the caller", so a later parent-of-a-child endpoint can
call them for a child once it has checked the guardianship. Callers are responsible for that check.
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException

from .auth import http
from .config import settings
from .db import SUPABASE_HEADERS_SERVICE, db_get, db_patch

# (table, column that holds the user's id). Keep in step with the migrations: a new user-owned table
# belongs here, or its rows are missing from the export. Deleting the auth user removes every row in
# these tables except content_reports, whose user_id becomes NULL (reports outlive accounts).
USER_TABLES = [
    ("user_profiles", "id"),
    ("user_subjects", "user_id"),
    ("user_xp", "user_id"),
    ("user_badges", "user_id"),
    ("daily_activity", "user_id"),
    ("lesson_progress", "user_id"),
    ("quiz_results", "user_id"),
    ("nat_lesson_progress", "user_id"),
    ("nat_quiz_results", "user_id"),
    ("nat_quiz_attempts", "user_id"),
    ("content_reports", "user_id"),
]
PAGE = 1000


async def _all_rows(table: str, column: str, user_id: str) -> list:
    rows: list = []
    while True:
        page = await db_get(
            table,
            {column: f"eq.{user_id}", "select": "*", "order": "id", "limit": PAGE, "offset": len(rows)},
            service=True,
        )
        rows.extend(page)
        if len(page) < PAGE:
            return rows


async def export_user_data(user_id: str, email: Optional[str] = None) -> dict:
    """A machine-readable copy of the user's data (GDPR Art. 15/20). JSON-serialisable."""
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user": {"id": user_id, "email": email or ""},
        "tables": {table: await _all_rows(table, column, user_id) for table, column in USER_TABLES},
    }


async def delete_user(user_id: str) -> None:
    """Delete the account and every row that belongs to it. Irreversible.

    1. Blank the free-text comment on the user's error reports: the report stays (it is about the
       lesson card, not the person) but, with the link to the user gone, a comment could still
       identify them.
    2. Delete the auth user; the foreign keys (ON DELETE CASCADE) remove the rest.
    """
    await db_patch("content_reports", {"user_id": f"eq.{user_id}"}, {"comment": None}, service=True)
    resp = await http().delete(
        f"{settings.supabase_url}/auth/v1/admin/users/{user_id}",
        headers=SUPABASE_HEADERS_SERVICE,
        timeout=15.0,
    )
    if resp.status_code == 404:
        return  # already gone: deleting twice is fine
    if resp.status_code >= 400:
        # e.g. a reviewer who approved a lesson (lessons.reviewed_by has no ON DELETE action)
        raise HTTPException(
            status_code=409,
            detail="The account could not be deleted automatically. Please write to support.",
        )
