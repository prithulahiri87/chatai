"""Course Modules page. CBSE Class 10 modules come from academy.modules."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from backend.academy_flow import (
    enrollment_id_for,
    lesson_content,
    module_detail,
    modules_for,
    offerings_for_class,
    portal_student,
)
from backend.pages.common import shell, templates

router = APIRouter()

CLASS_BOARD = "CBSE"
CLASS_GRADE = 10


@router.get("/modules")
def modules_page(request: Request):
    student = portal_student(request)
    offerings = offerings_for_class(CLASS_BOARD, CLASS_GRADE)
    requested = (request.query_params.get("offering") or "").strip()
    chosen = next((item for item in offerings if item["offering_id"] == requested), None)
    if chosen is None:
        chosen = next((item for item in offerings if item["subject_code"] == "ai_417"), None)
    if chosen is None and offerings:
        chosen = offerings[0]
    modules = []
    completed = 0
    if chosen:
        enrollment_id = enrollment_id_for(student["id"] if student else None, chosen["offering_id"])
        modules = modules_for(chosen["offering_id"], enrollment_id)
        completed = sum(1 for item in modules if item["status"] == "Completed")
    total = len(modules)
    percent = round(completed * 100 / total) if total else 0
    continue_href = next((item["href"] for item in modules if item["status"] != "Completed"), "")
    if not continue_href and modules:
        continue_href = modules[0]["href"]
    context = shell("modules")
    context.update(
        {
            "modules": modules,
            "offerings": offerings,
            "offering": chosen,
            "completed": completed,
            "total": total,
            "percent": percent,
            "continue_href": continue_href or "/modules",
        }
    )
    return templates.TemplateResponse(request, "pages/modules.html", context)


@router.get("/modules/{module_id}/lessons/{lesson_id}")
def lesson_content_page(request: Request, module_id: str, lesson_id: str):
    student = portal_student(request)
    detail = lesson_content(module_id, lesson_id, None)
    if detail is None:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    enrollment_id = enrollment_id_for(student["id"] if student else None, detail["offering_id"])
    if enrollment_id:
        detail = lesson_content(module_id, lesson_id, enrollment_id) or detail
    context = shell("modules")
    context["lesson"] = detail
    return templates.TemplateResponse(request, "pages/lesson.html", context)


@router.get("/modules/{module_id}/lessons")
def module_lessons_page(request: Request, module_id: str):
    student = portal_student(request)
    detail = module_detail(module_id, None)
    if detail is None:
        raise HTTPException(status_code=404, detail="Module not found.")
    enrollment_id = enrollment_id_for(student["id"] if student else None, detail["offering_id"])
    if enrollment_id:
        detail = module_detail(module_id, enrollment_id) or detail
    context = shell("modules")
    context["module"] = detail
    return templates.TemplateResponse(request, "pages/lessons.html", context)


@router.get("/modules/{module_id}")
def module_lessons_redirect(module_id: str):
    return RedirectResponse(url=f"/modules/{module_id}/lessons", status_code=303)
