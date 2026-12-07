"""Tests for AI Meeting Summarizer."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app import app
from src.summarizer import summarize_dialogue


def test_summarize_dialogue() -> None:
    dlg = "Alice: We need to finalize the Q3 budget.\nBob: I'll send the updated spreadsheet tomorrow.\nAlice: Great, let's meet at 10am."
    res = summarize_dialogue(dlg, top_n=2)
    assert len(res["turns"]) == 3
    assert len(res["action_items"]) >= 1


def test_api_when_built() -> None:
    proc_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
    if not (proc_dir / "metrics.json").exists():
        return
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    m = client.get("/api/metrics")
    assert m.status_code == 200
    assert m.json()["test_dialogues"] == 819

    s = client.post("/api/summarize", json={"dialogue": "Alex: Let's ship the release Friday.\nSam: I'll run the regression suite tonight."})
    assert s.status_code == 200
    assert "summary" in s.json()
