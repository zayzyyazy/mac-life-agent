"""
Mac Life Agent — local FastAPI bridge for the React / Tauri frontend.

Imports existing db, approvals, and services (no duplicated business logic).
Bind to loopback only:

  uvicorn api_server:app --host 127.0.0.1 --port 8787

Health: GET http://127.0.0.1:8787/api/health
"""
from contextlib import asynccontextmanager
from pathlib import Path
import sys

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

import db
from api.routes import (
    agent_chat,
    approvals,
    audit_log,
    coding,
    dashboard,
    drafts,
    files,
    patch_drafts,
    patch_plans,
    rollback,
    settings_openai,
    terminal,
    workspaces,
)
from api.schemas import HealthResponse

API_PREFIX = "/api"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="Mac Life Agent API",
    description="HTTP bridge over existing approval-safe Python backend",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:1420",
        "http://127.0.0.1:1420",
        "tauri://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception(_request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.get(f"{API_PREFIX}/health", response_model=HealthResponse, tags=["health"])
def health():
    return HealthResponse(ok=True)


app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(workspaces.router, prefix=API_PREFIX)
app.include_router(settings_openai.router, prefix=API_PREFIX)
app.include_router(approvals.router, prefix=API_PREFIX)
app.include_router(coding.router, prefix=API_PREFIX)
app.include_router(patch_plans.router, prefix=API_PREFIX)
app.include_router(patch_drafts.router, prefix=API_PREFIX)
app.include_router(rollback.router, prefix=API_PREFIX)
app.include_router(terminal.router, prefix=API_PREFIX)
app.include_router(files.router, prefix=API_PREFIX)
app.include_router(audit_log.router, prefix=API_PREFIX)
app.include_router(drafts.router, prefix=API_PREFIX)
app.include_router(agent_chat.router, prefix=API_PREFIX)
