"""FastAPI entry point for IndexLab backend."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.routes.index_lab import router as index_lab_router

app = FastAPI(title="IndexLab API", version="0.1.0")

app.include_router(index_lab_router, prefix="/index-lab", tags=["IndexLab"])


@app.get("/healthz")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
