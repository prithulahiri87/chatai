"""Ground a student question on Chroma, then stream a class-specific tutor answer."""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import AsyncIterator
from pydantic import BaseModel, Field, ValidationError, field_validator

from backend.config import get_settings
from backend.llm import MissingApiKeyError, log_call, stream_chat
from backend.prompts.loader import render_messages, resolve_class

MAX_RELEVANT_DISTANCE = 1.55
MAX_HISTORY = 20
MAX_HISTORY_CHARS = 4000
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class TutorAnswer(BaseModel):
    reply: str = Field(min_length=1, max_length=800)
    story: str = Field(min_length=1, max_length=2000)
    analogy: str = Field(min_length=1, max_length=2000)
    diagram: str = Field(min_length=1, max_length=1000)
    demonstration: str = Field(min_length=1, max_length=2000)
    hands_on: str = Field(min_length=1, max_length=2000)
    questions: list[str] = Field(min_length=5, max_length=5)

    @field_validator("questions")
    @classmethod
    def five_questions(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value if item and item.strip()]
        if len(cleaned) != 5:
            raise ValueError("questions must contain 5 items")
        return cleaned


def relevant_sources(sources: list[dict]) -> list[dict]:
    """Keep passages that are actually about the question. A weak nearest match is not a hit."""
    if not sources:
        return []
    best = sources[0].get("distance")
    if best is None or best > MAX_RELEVANT_DISTANCE:
        return []
    return [
        item
        for item in sources
        if item.get("distance") is None or item["distance"] <= MAX_RELEVANT_DISTANCE
    ]


def public_sources(sources: list[dict]) -> list[dict]:
    published = []
    for item in sources:
        distance = item.get("distance")
        published.append(
            {
                "source": item.get("source") or "unknown",
                "text": item.get("text") or "",
                "distance": None if distance is None else float(distance),
            }
        )
    return published


def readable(answer: TutorAnswer) -> str:
    return "\n\n".join(
        [
            answer.reply.strip(),
            "Story\n" + answer.story.strip(),
            "Analogy\n" + answer.analogy.strip(),
            "Diagram\n" + answer.diagram.strip(),
            "Demonstration\n" + answer.demonstration.strip(),
            "Hands-on activity\n" + answer.hands_on.strip(),
            "Questions\n" + "\n".join(f"- {item}" for item in answer.questions),
        ]
    )


class FollowupAnswer(BaseModel):
    detail_explanation: str = Field(min_length=1, max_length=4000)
    example: str = Field(min_length=1, max_length=2000)
    picture: str = Field(min_length=1, max_length=1000)
    live_example: str = Field(min_length=1, max_length=2000)
    conclusion: str = Field(min_length=1, max_length=800)


def _json_object(raw: str) -> dict:
    text = _FENCE.sub("", raw.strip())
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("The language model did not return JSON.")
    return json.loads(text[start : end + 1])


def parse_tutor(raw: str) -> TutorAnswer:
    return TutorAnswer.model_validate(_json_object(raw))


def parse_followup(raw: str) -> FollowupAnswer:
    return FollowupAnswer.model_validate(_json_object(raw))


def _payload(answer: TutorAnswer, sources: list[dict], class_key: str) -> dict:
    return {
        "answer": readable(answer),
        "reply": answer.reply.strip(),
        "story": answer.story.strip(),
        "analogy": answer.analogy.strip(),
        "diagram": answer.diagram.strip(),
        "demonstration": answer.demonstration.strip(),
        "hands_on": answer.hands_on.strip(),
        "questions": answer.questions,
        "refusal": False,
        "sources": public_sources(sources),
        "class_key": class_key,
    }


def prior_messages(history: list[dict]) -> list[dict]:
    messages = []
    for item in history[-MAX_HISTORY:]:
        role = item.get("role")
        content = (item.get("content") or "").strip()[:MAX_HISTORY_CHARS]
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    return messages


def readable_followup(answer: FollowupAnswer) -> str:
    return "\n\n".join(
        [
            "Detail explanation\n" + answer.detail_explanation.strip(),
            "Example\n" + answer.example.strip(),
            "Picture\n" + answer.picture.strip(),
            "Live example\n" + answer.live_example.strip(),
            "Conclusion\n" + answer.conclusion.strip(),
        ]
    )


def followup_payload(answer: FollowupAnswer, class_key: str) -> dict:
    return {
        "answer": readable_followup(answer),
        "reply": "",
        "story": "",
        "analogy": "",
        "diagram": "",
        "demonstration": "",
        "hands_on": "",
        "questions": [],
        "detail_explanation": answer.detail_explanation.strip(),
        "example": answer.example.strip(),
        "picture": answer.picture.strip(),
        "live_example": answer.live_example.strip(),
        "conclusion": answer.conclusion.strip(),
        "followup": True,
        "refusal": False,
        "sources": [],
        "class_key": class_key,
    }


def build_chat_messages(
    question: str, history: list[dict], sources: list[dict], class_key: str, subject: str = ""
) -> list[dict]:
    prior = prior_messages(history)
    system, user = render_messages(class_key, question, sources, subject, followup=bool(prior))
    messages = [{"role": "system", "content": system}]
    messages.extend(prior)
    messages.append({"role": "user", "content": user})
    return messages


async def prepare_turn(question: str, offering_id: str | None, student_id: str | None) -> dict:
    class_info = await asyncio.to_thread(resolve_class, student_id, offering_id)
    return {"class_info": class_info, "sources": []}


async def iter_tutor_events(
    question: str,
    history: list[dict] | None,
    offering_id: str | None,
    student_id: str | None,
) -> AsyncIterator[dict]:
    """Yield status, delta, reset, done, or error events. Retrieval is not required yet."""
    history = history or []
    started = time.perf_counter()
    settings = get_settings()
    prepared = await prepare_turn(question, offering_id, student_id)
    class_key = prepared["class_info"]["key"]
    sources = prepared["sources"]
    yield {"event": "status", "data": {"stage": "answer", "class_key": class_key}}
    subject = prepared["class_info"].get("subject") or ""
    messages = build_chat_messages(question, history, sources, class_key, subject)
    followup = bool(prior_messages(history))
    last_detail = "The language model did not return a usable answer."
    for attempt in range(3):
        if attempt:
            yield {"event": "reset", "data": {}}
            await asyncio.sleep(2 ** (attempt - 1))
        parts: list[str] = []
        try:
            async for delta in stream_chat(messages, json_mode=True):
                parts.append(delta)
                yield {"event": "delta", "data": {"text": delta}}
            if followup:
                detail = parse_followup("".join(parts))
                log_call(
                    model=settings["model"],
                    latency_ms=int((time.perf_counter() - started) * 1000),
                    retries=attempt,
                    chunks=0,
                    class_key=class_key,
                    status="ok",
                )
                yield {"event": "done", "data": followup_payload(detail, class_key)}
                return
            answer = parse_tutor("".join(parts))
        except MissingApiKeyError as exc:
            yield {"event": "error", "data": {"detail": str(exc), "status": 503}}
            return
        except (ValidationError, ValueError, json.JSONDecodeError):
            last_detail = "The language model did not return a usable answer."
            if attempt == 2:
                log_call(
                    model=settings["model"],
                    latency_ms=int((time.perf_counter() - started) * 1000),
                    retries=attempt,
                    chunks=len(sources),
                    class_key=class_key,
                    status="invalid",
                )
                yield {"event": "error", "data": {"detail": last_detail}}
            continue
        except RuntimeError as exc:
            log_call(
                model=settings["model"],
                latency_ms=int((time.perf_counter() - started) * 1000),
                retries=attempt,
                chunks=len(sources),
                class_key=class_key,
                status="error",
            )
            yield {"event": "error", "data": {"detail": str(exc)}}
            return
        else:
            log_call(
                model=settings["model"],
                latency_ms=int((time.perf_counter() - started) * 1000),
                retries=attempt,
                chunks=len(sources),
                class_key=class_key,
                status="ok",
            )
            yield {"event": "done", "data": _payload(answer, sources, class_key)}
            return


async def answer_question(
    question: str,
    history: list[dict] | None = None,
    offering_id: str | None = None,
    student_id: str | None = None,
) -> dict:
    result = None
    async for event in iter_tutor_events(question, history, offering_id, student_id):
        if event["event"] == "done":
            result = event["data"]
        elif event["event"] == "error":
            detail = event["data"].get("detail") or "The language model did not return a usable answer."
            if event["data"].get("status") == 503:
                raise MissingApiKeyError(detail)
            raise RuntimeError(detail)
    if result is None:
        raise RuntimeError("The language model did not return a usable answer.")
    return result


def latest_user_question(messages: list[dict]) -> tuple[str | None, list[dict]]:
    """Split an OpenAI-style message list into the latest user turn and prior turns."""
    history: list[dict] = []
    question = None
    for message in messages:
        role = message.get("role")
        content = message.get("content") or ""
        if isinstance(content, list):
            content = " ".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and part.get("type", "text") == "text"
            )
        content = str(content).strip()
        if role == "user":
            if question is not None:
                history.append({"role": "user", "content": question})
            question = content
        elif role == "assistant" and content:
            history.append({"role": "assistant", "content": content})
    return question, history
