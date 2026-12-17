"""FastAPI app: JSON API plus a one-page UI."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .answer import ask
from .corpus import load_chunks, note_index

app = FastAPI(title="Grounded Clinical Q&A", version="1.0.0",
              description="Answers only from synthetic discharge notes, with citations and guardrails.")

UI = (Path(__file__).resolve().parent / "static" / "index.html").read_text(encoding="utf-8")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return UI


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "notes": len(note_index()), "chunks": len(load_chunks())}


@app.get("/api/notes")
def notes() -> list[dict]:
    return note_index()


@app.get("/api/notes/{note_id}")
def note(note_id: str) -> dict:
    sections = [{"section": c.section, "text": c.text} for c in load_chunks() if c.note_id == note_id.upper()]
    if not sections:
        raise HTTPException(404, "No such note")
    return {"id": note_id.upper(), "sections": sections}


@app.post("/api/ask")
def ask_endpoint(q: Question) -> dict:
    return ask(q.question).to_dict()
