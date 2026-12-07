"""HTTP API for the job feed.  Run locally:  uvicorn app:app --reload"""
from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from jobfeed.feed import load, search

app = FastAPI(title="Fresher job feed")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])

JOBS = load()  # 325 posts, small enough to keep in memory; read once at startup


@app.get("/")
def index():
    return {"try": "/jobs?city=Pune&q=analyst", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok", "posts": len(JOBS)}


@app.get("/jobs")
def jobs(
    response: Response,
    city: str | None = Query(None, max_length=50, description="e.g. Pune, bangalore"),
    q: str | None = Query(None, max_length=100, description="part of the job title"),
    fresher_only: bool = True,
):
    """Fresher jobs filtered by city and title, newest first."""
    rows = search(JOBS, city=city, role_contains=q, fresher_only=fresher_only)
    response.headers["X-Total-Count"] = str(len(rows))
    return rows
