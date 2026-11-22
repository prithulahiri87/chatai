"""New Chat page."""

from fastapi import APIRouter, Request

from backend.academy_flow import enrollments_for, portal_student
from backend.config import get_settings
from backend.pages.common import shell, templates

router = APIRouter()


@router.get("/chat")
def chat_page(request: Request):
    context = shell("chat")
    student = portal_student(request)
    context["offerings"] = enrollments_for(student["id"]) if student else []
    context["model_name"] = get_settings()["model"]
    return templates.TemplateResponse(request, "pages/chat.html", context)
