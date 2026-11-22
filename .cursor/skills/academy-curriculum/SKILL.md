---
name: academy-curriculum
description: >-
  Add or change CBSE academy modules, lessons, quizzes, and labs in Postgres.
  Use when the user edits Class 10 curriculum, academy.modules, academy.lessons,
  quizzes, labs, or backend/academy_cbse10.py.
---

# Academy curriculum

## Where rows live

- Schema file: `backend/academy_schema.sql`
- Class 10 seed: `backend/academy_cbse10.py`, called at the end of `init_academy`
- Page queries: `backend/academy_flow.py`

Subjects for CBSE Class 10:

- `ai_417` — Artificial Intelligence (417)
- `ca_165` — Computer Applications (165)
- `pds` — Personal Development Skills (employability skills only)

## Add a module

1. Put the module on the right subject tuple in `academy_cbse10.py`.
2. Give every lesson a title. The seed writes one video, one ppt, and one file, each with a `lake://` URI.
3. One assignment, one quiz, and one lab are created per module. Do not insert a second one.
4. `tool_key` must be one of `python`, `data`, `generative`, `office`, `computer`, `java`.
5. Run `seed_cbse_class10` only through the existing connection. Do not wipe other boards or grades.

Skill modules (Communication, Self-Management, ICT, Entrepreneurial, Green) stay on `pds`. Do not put them back on `ai_417`.

## Check

```sql
SELECT subject.code, module.sequence_no, module.title
FROM academy.modules AS module
JOIN academy.offerings AS offering ON offering.id = module.offering_id
JOIN academy.subjects AS subject ON subject.id = offering.subject_id
JOIN academy.classes AS school_class ON school_class.id = offering.class_id
JOIN academy.boards AS board ON board.id = school_class.board_id
WHERE board.code = 'CBSE' AND school_class.grade = 10
ORDER BY subject.code, module.sequence_no;
```
