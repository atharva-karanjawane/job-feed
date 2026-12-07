"""HTTP API for the job feed.  Run locally:  uvicorn app:app --reload"""
import logging

from fastapi import FastAPI, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from jobfeed.feed import load, search

app = FastAPI(title="Fresher job feed")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])

log = logging.getLogger("jobfeed")

# 325 posts, small enough to keep in memory. A bad data file stops startup on
# purpose: better than a server that answers with an empty feed.
JOBS = load()


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    # Log the traceback for us, send no internals to the client.
    log.exception("unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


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
