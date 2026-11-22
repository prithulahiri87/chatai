"""Load the versioned tutor template and the class profile for a board and grade.

Retrieved text and the student question are passed as template variables.
They are never inserted into the template source.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from jinja2.sandbox import SandboxedEnvironment

from backend.academy_flow import enrollments_for
from backend.db import one

PROMPTS_DIR = Path(__file__).resolve().parent
REFUSAL_MESSAGE = "I don't have that information in your class materials."
BOARDS = {"cbse", "icse", "wbbse"}
GRADES = {7, 8, 9, 10, 11, 12}
_UUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_CONTEXT_CLOSE = "</retrieved_context>"

_env = SandboxedEnvironment(autoescape=False, trim_blocks=True, lstrip_blocks=True)


def class_key(board: str, grade: int) -> str:
    code = (board or "").strip().lower()
    if code not in BOARDS or grade not in GRADES:
        return "default"
    return f"{code}_{grade}"


def _split_key(key: str) -> tuple[str, int]:
    board, _, grade = key.rpartition("_")
    try:
        return board, int(grade)
    except ValueError:
        return "", 0


def _template_key(key: str) -> str:
    if key != "default" and class_key(*_split_key(key)) != key:
        return "default"
    if not (PROMPTS_DIR / "classes" / f"{key}_first.j2").is_file():
        return "default"
    return key


def _class_template(key: str, kind: str):
    path = PROMPTS_DIR / "classes" / f"{_template_key(key)}_{kind}.j2"
    return _env.from_string(path.read_text(encoding="utf-8"))


def _read_profile(key: str) -> dict:
    if key != "default" and class_key(*_split_key(key)) != key:
        key = "default"
    path = PROMPTS_DIR / "classes" / f"{key}.json"
    if not path.is_file():
        path = PROMPTS_DIR / "classes" / "default.json"
    profile = json.loads(path.read_text(encoding="utf-8"))
    scope = profile["scope"]
    output = {
        "reply": f"Let's work through this together for {scope}.",
        "story": f"Give {scope} students a problem to solve, such as sorting animal photos for a school project.",
        "analogy": "Compare learning from examples to a student practicing with solved questions before trying a new one.",
        "diagram": "Labeled pictures -> training -> prediction",
        "demonstration": "Show a model making a prediction, then try a difficult example and discuss the result.",
        "hands_on": "Let students choose training examples, make predictions, and explain errors.",
        "questions": [
            "Which photos should be the training examples?",
            "What is a label on one animal photo?",
            "What happens if two photos look alike?",
            "How would you check a photo the model has not seen?",
            "What mistake should the class explain after a wrong prediction?",
        ],
    }
    return {
        "role": profile["role"],
        "scope": scope,
        "examples": [
            {
                "question": "How does a computer learn from examples?",
                "context_note": "Use this shape for every question. Change the content so it teaches the asked idea in this class.",
                "output": json.dumps(output, ensure_ascii=False),
            }
        ],
    }


def _safe_text(value: str) -> str:
    return str(value).replace(_CONTEXT_CLOSE, "").replace("\x00", "")


def render_messages(
    profile_key: str,
    question: str,
    documents: list[dict],
    subject: str = "",
    followup: bool = False,
) -> tuple[str, str]:
    kind = "detail" if followup else "first"
    system = _class_template(profile_key, kind).render(subject=_safe_text(subject)).strip()
    question = _safe_text(question)
    user = question if followup else f"The student says: {question}"
    return system, user


def resolve_class(student_id: str | None, offering_id: str | None) -> dict:
    """Pick the class profile from the student's enrollment. Unknown classes use default."""
    chosen = None
    if student_id:
        enrolled = enrollments_for(student_id)
        if offering_id and _UUID.match(offering_id):
            chosen = next((item for item in enrolled if item["offering_id"] == offering_id), None)
        if chosen is None and enrolled:
            chosen = enrolled[0]
    if chosen is None and offering_id and _UUID.match(offering_id):
        chosen = _offering(offering_id)
    if chosen is None:
        return {"key": "default", "board": "", "grade": None, "subject": "", "offering_id": ""}
    return {
        "key": class_key(chosen["board"], int(chosen["grade"])),
        "board": chosen["board"],
        "grade": int(chosen["grade"]),
        "subject": chosen.get("subject") or "",
        "offering_id": chosen.get("offering_id") or "",
    }


def _offering(offering_id: str) -> dict | None:
    return one(
        """
        SELECT o.id::text AS offering_id, b.code AS board, c.grade, sub.name AS subject
        FROM academy.offerings o
        JOIN academy.classes c ON c.id = o.class_id
        JOIN academy.boards b ON b.id = c.board_id
        JOIN academy.subjects sub ON sub.id = o.subject_id
        WHERE o.id = ?
        """,
        (offering_id,),
    )
