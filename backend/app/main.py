import logging
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from backend.app.api.routes import router
from backend.app.core.auth import key
from backend.app.models.database import Dataset, session
from backend.app.services.data import bootstrap


@asynccontextmanager
async def lifespan(app):
    key()
    bootstrap()
    yield


app = FastAPI(title="CostPredict AI", version="1.0", lifespan=lifespan)
from backend.app.api.team import router as team_router

app.include_router(router)
app.include_router(team_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)
recent = defaultdict(deque)


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.monotonic()
    if request.url.path.startswith("/api/v1/auth/"):
        if len(recent) > 1000:
            for ip in list(recent):
                if not recent[ip] or recent[ip][-1] < start - 60:
                    recent.pop(ip, None)
        bucket = recent[request.client.host if request.client else "local"]
        while bucket and bucket[0] < start - 60:
            bucket.popleft()
        if len(bucket) >= 60:
            return JSONResponse({"detail": "Trop de requêtes"}, status_code=429)
        bucket.append(start)
    response = await call_next(request)
    logging.getLogger("uvicorn.error").info(
        "%s %s %d %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        (time.monotonic() - start) * 1000,
    )
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(db=Depends(session)):
    if not db.scalar(select(Dataset.id).where(Dataset.code == "4167")):
        return JSONResponse({"status": "initialisation"}, status_code=503)
    return {"status": "ready"}
