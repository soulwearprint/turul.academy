"""Child sign-in: one login code in, a normal Supabase session out.

The backend finds the child from the code (keyed hash), signs the child's Auth user in with the password derived
from the same code, and hands the session to the app, which installs it with supabase.auth.setSession. After that a
child is an ordinary user (own JWT, own progress). The child never sees or types the throwaway email.
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from core import child_codes
from core.auth import http
from core.config import settings
from core.db import db_get
from core.family import active_guardianship_of, pepper
from core.ratelimit import FailureLimiter

router = APIRouter(prefix="/api/child", tags=["child"])

# 8 wrong codes per client per 10 minutes. See core/ratelimit.py for what "per client" and "in memory" mean.
limiter = FailureLimiter(max_failures=8, window_seconds=600)


class CodeLogin(BaseModel):
    code: str


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


@router.post("/login")
async def child_login(body: CodeLogin, request: Request):
    secret = pepper()
    key = client_key(request)
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in a few minutes.")
    code = child_codes.normalize(body.code)
    rows = (await db_get("child_login_codes",
                         {"code_hash": f"eq.{child_codes.code_hash(secret, code)}", "select": "child_id,login_email"},
                         service=True)) if code else []
    if not rows:
        limiter.record_failure(key)
        raise HTTPException(status_code=401, detail="That code is not right")
    link = await active_guardianship_of(rows[0]["child_id"])
    if not link:
        raise HTTPException(status_code=401, detail="That code is not right")
    if link["consent_withdrawn_at"]:
        raise HTTPException(status_code=403, detail="This account is paused. Ask your parent.")
    resp = await http().post(
        f"{settings.supabase_url}/auth/v1/token?grant_type=password",
        headers={"apikey": settings.supabase_anon_key, "Content-Type": "application/json"},
        json={"email": rows[0]["login_email"], "password": child_codes.auth_password(secret, code)},
        timeout=15.0,
    )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Could not sign in. Ask your parent for a new code.")
    limiter.reset(key)
    s = resp.json()
    return {k: s.get(k) for k in ("access_token", "refresh_token", "expires_in", "expires_at", "token_type")}
