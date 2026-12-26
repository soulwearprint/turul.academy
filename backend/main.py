from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import curriculum, lessons, quiz, progress, account, nat, reports, family, child

app = FastAPI(title="Turul Academy API", version="0.1.0")

# CORS — tighten in production to ["https://turul.academy"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if True else ["https://turul.academy"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(curriculum.router)
app.include_router(lessons.router)
app.include_router(quiz.router)
app.include_router(progress.router)
app.include_router(account.router)
app.include_router(nat.router)
app.include_router(reports.router)
app.include_router(family.router)
app.include_router(child.router)


@app.get("/api/health")
async def health():
    # Railway auto-deploys this service from GitHub pushes to main as of 2026-09-08
    # (railway.json rootDirectory=/backend, watchPatterns=["backend/**"]) — previously
    # required a manual `railway up`/`redeploy`, which silently went stale for ~2 months.
    return {"status": "ok"}


@app.get("/api/healthz")
async def healthz():
    """Readiness check — verifies Supabase connectivity."""
    from core.db import db_get
    try:
        await db_get("curriculum_subjects", {"select": "id", "limit": "1"})
        return {"status": "ok", "supabase": "reachable"}
    except Exception as e:
        return {"status": "degraded", "supabase": str(e)}
