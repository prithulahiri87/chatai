# Agent

This repo is the TechLearn Academy portal: FastAPI, Jinja templates in `ui-html/`, and Postgres database `edcrm`.

## Read first

- `docs/project-plan.md` — routes, tables, and open work
- `docs/academy-portal.md` — academy table relations. CBSE Class 10 content in that file is older than `backend/academy_cbse10.py`
- `.cursor/rules/` — data and page rules
- `.cursor/skills/academy-curriculum/SKILL.md` — how to change modules and lessons

## Do

- Query `academy` for modules, lessons, quizzes, and labs. Keep student identity in `public.students`.
- Render a module’s lessons with `ui-html/pages/lessons.html`.
- Leave lesson Explanation, Example, and Practice empty until an AI call is added.
- Restart uvicorn from the project root after Python or template edits, then request the changed URL.

## Do not

- Print secrets or select `password_hash`.
- Store certificates. The schema has no certificate table.
- Delete CBSE, ICSE, or WBBSE data outside the grade and subject you were asked to change.
