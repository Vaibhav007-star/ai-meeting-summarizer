"""FastAPI backend for AI Meeting Summarizer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.summarizer import summarize_dialogue

PROJECT_ROOT = Path(__file__).resolve().parent
PROC_DIR = PROJECT_ROOT / "data" / "processed"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
STATIC_DIR = PROJECT_ROOT / "static"

app = FastAPI(title="AI Meeting Summarizer", version="1.0.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class SummarizeRequest(BaseModel):
    dialogue: str = Field(..., min_length=10, max_length=30000)
    top_n: int = Field(3, ge=1, le=8)


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((TEMPLATES_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/metrics")
def metrics() -> Any:
    return json.loads((PROC_DIR / "metrics.json").read_text(encoding="utf-8"))


@app.get("/api/samples")
def samples() -> Any:
    return json.loads((PROC_DIR / "samples.json").read_text(encoding="utf-8"))


@app.post("/api/summarize")
def summarize(req: SummarizeRequest) -> dict[str, Any]:
    return summarize_dialogue(req.dialogue, top_n=req.top_n)
