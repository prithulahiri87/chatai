"""FastAPI app: document ingest, RAG chat, and an OpenAI-style completions route."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Optional, Union

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.config import get_settings
from backend.db import init_db
from backend.pages.academy_api import router as academy_api_router
from backend.pages.certification import router as certification_router
from backend.pages.chat import router as chat_router
from backend.pages.home import router as home_router
from backend.pages.lab import router as lab_router
from backend.pages.modules import router as modules_router
from backend.pages.plugins import router as plugins_router
from backend.pages.progress import router as progress_router
from backend.pages.prompts import router as prompts_router
from backend.academy_flow import portal_student
from backend.rag import MissingApiKeyError, answer_question, iter_tutor_events, latest_user_question
from backend.store import store

HTML_DIR = Path(__file__).resolve().parent.parent / "ui-html"
ASSETS_DIR = HTML_DIR / "assets"
MAX_TEXT_CHARS = 1_000_000

app = FastAPI(title="RAG Chatbot", version="0.1.0")
init_db()
if ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="ui-assets")
app.mount("/static", StaticFiles(directory=HTML_DIR), name="ui-static")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


class HistoryItem(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(max_length=4000)
    history: list[HistoryItem] = Field(default_factory=list, max_length=40)
    offering_id: Optional[str] = None
    stream: bool = False


class CompletionMessage(BaseModel):
    role: str
    content: Optional[Union[str, list]] = None


class CompletionsRequest(BaseModel):
    model: Optional[str] = None
    messages: list[CompletionMessage]
    stream: bool = False
    offering_id: Optional[str] = None


def _llm_http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, MissingApiKeyError):
        return HTTPException(status_code=503, detail=str(exc))
    return HTTPException(status_code=502, detail=str(exc))


app.include_router(academy_api_router)
app.include_router(home_router)
app.include_router(chat_router)
app.include_router(prompts_router)
app.include_router(plugins_router)
app.include_router(lab_router)
app.include_router(modules_router)
app.include_router(progress_router)
app.include_router(certification_router)


@app.get("/api/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "llm_configured": bool(settings["api_key"]),
        "model": settings["model"],
        "documents": store.count(),
    }


@app.post("/api/ingest")
async def ingest(request: Request):
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        body = await request.json()
        text = str(body.get("text") or "")
        source = str(body.get("source") or "pasted-text").strip() or "pasted-text"
    else:
        form = await request.form()
        upload = form.get("file")
        text_field = form.get("text")
        source_field = form.get("source")
        if upload is not None and getattr(upload, "filename", None):
            raw = await upload.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise HTTPException(status_code=400, detail="Upload a UTF-8 text file.") from exc
            source = Path(str(source_field or upload.filename)).name or "upload.txt"
        else:
            text = str(text_field or "")
            source = str(source_field or "pasted-text").strip() or "pasted-text"

    text = text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Provide text or a UTF-8 file to ingest.")
    if len(text) > MAX_TEXT_CHARS:
        raise HTTPException(
            status_code=413,
            detail="Text is too large for this draft (max 1,000,000 characters).",
        )
    chunks = store.ingest(text, source)
    return {"source": source, "chunks": chunks}


def _student_id(request: Request) -> str | None:
    student = portal_student(request)
    return student["id"] if student else None


def _sse(event: dict) -> str:
    return f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"


async def _event_stream(question: str, history: list[dict], offering_id: str | None, student_id: str | None):
    async for event in iter_tutor_events(question, history, offering_id, student_id):
        yield _sse(event)


@app.post("/api/chat")
async def chat(body: ChatRequest, request: Request):
    question = body.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message is empty.")
    history = [item.model_dump() for item in body.history]
    student_id = _student_id(request)
    if body.stream:
        return StreamingResponse(
            _event_stream(question, history, body.offering_id, student_id),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    try:
        return await answer_question(question, history, body.offering_id, student_id)
    except (MissingApiKeyError, RuntimeError) as exc:
        raise _llm_http_error(exc) from exc


def _completion_body(result: dict, model: str) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": result["answer"]},
                "finish_reason": "stop",
            }
        ],
        "sources": result["sources"],
        "reply": result["reply"],
        "story": result["story"],
        "analogy": result["analogy"],
        "diagram": result["diagram"],
        "demonstration": result["demonstration"],
        "hands_on": result["hands_on"],
        "questions": result["questions"],
        "detail_explanation": result.get("detail_explanation", ""),
        "example": result.get("example", ""),
        "picture": result.get("picture", ""),
        "live_example": result.get("live_example", ""),
        "conclusion": result.get("conclusion", ""),
        "followup": bool(result.get("followup")),
        "refusal": result["refusal"],
    }


async def _openai_stream(question: str, history: list[dict], offering_id: str | None, student_id: str | None):
    settings = get_settings()
    completion_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    sent = False
    async for event in iter_tutor_events(question, history, offering_id, student_id):
        name = event["event"]
        if name == "delta":
            sent = True
            chunk = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "model": settings["model"],
                "choices": [{"index": 0, "delta": {"content": event["data"]["text"]}, "finish_reason": None}],
            }
            yield f"data: {json.dumps(chunk)}\n\n"
        elif name == "done":
            if not sent:
                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "model": settings["model"],
                    "choices": [
                        {"index": 0, "delta": {"content": event["data"]["answer"]}, "finish_reason": None}
                    ],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
            final = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "model": settings["model"],
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "tutor": event["data"],
            }
            yield f"data: {json.dumps(final)}\n\n"
        elif name == "error":
            yield f"data: {json.dumps({'error': {'message': event['data'].get('detail', 'Request failed.')}})}\n\n"
    yield "data: [DONE]\n\n"


@app.post("/v1/chat/completions")
async def chat_completions(body: CompletionsRequest, request: Request):
    messages = [item.model_dump() for item in body.messages]
    question, history = latest_user_question(messages)
    if not question:
        raise HTTPException(status_code=400, detail="messages must include a user message.")
    if len(question) > 4000:
        raise HTTPException(status_code=400, detail="Message is too long.")
    student_id = _student_id(request)
    if body.stream:
        return StreamingResponse(
            _openai_stream(question, history, body.offering_id, student_id),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    try:
        result = await answer_question(question, history, body.offering_id, student_id)
    except (MissingApiKeyError, RuntimeError) as exc:
        raise _llm_http_error(exc) from exc

    return _completion_body(result, get_settings()["model"])
