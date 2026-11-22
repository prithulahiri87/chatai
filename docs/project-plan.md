# TechLearn Academy project plan

The app is one FastAPI process on the Postgres database `edcrm`. Three stores do different jobs. The academy curriculum is the live student path. The portal tables feed the sidebar. Chroma is only for chat retrieval.

Connection settings come from the environment: `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD`. The chat key is `OPENAI_API_KEY`. Nothing is hardcoded.

## How a request moves

A page starts from one student. `portal_student` uses a `student_id` query or the `spl_student` cookie when that value is a UUID. Otherwise it uses the latest Prithu Lahiri row in `public.students`. There is no login screen.

That student joins `academy.enrollments` to an offering. The offering is one board, one class, and one subject. Modules, lessons, files, the assignment, the quiz, and the lab all hang off that offering. Scores hang off the enrollment.

```
public.students
  → academy.enrollments
    → academy.offerings
      → classes + boards + subjects
      → modules
          → lessons → lesson_files (lake:// video, ppt, file)
          → one assignment → tasks
          → one quiz → questions → choices
          → one lab (tool_key)
    → module_progress, assignment_submissions, quiz_attempts, lab_sessions
```

When `module_progress.status` becomes `completed`, the trigger `module_progress_issue` inserts an `assignment_submissions` row with status `assigned`. A second trigger rejects progress if the module is not on that enrollment’s offering.

## Pages

| Route | What it does |
|---|---|
| `GET /` | Home. Profile from `public.students` and `public.accounts`. Class list from `academy.enrollments`. Older edcrm course rows are still queried and then covered by the academy enrollment. |
| `GET /modules` | CBSE Class 10 only. Subject chips are offerings that already have modules. |
| `GET /modules/{id}/lessons` | `ui-html/pages/lessons.html`. Lessons for that module. |
| `GET /modules/{id}` | Redirects to the lessons URL. |
| `GET /modules/{id}/lessons/{lesson_id}` | Lesson page. Title and summary come from the database. Explanation, Example, and Practice stay empty until an AI call fills them. The stored quiz question for that lesson is shown. |
| `GET /lab?board=&grade=` | Labs for that board and class. Opening one records a `lab_sessions` row and redirects to the tool. |
| `GET /progress` | Module completion, quiz average, lab counts, and issued assignments for the portal student. |
| `GET /chat`, `POST /api/chat`, `POST /v1/chat/completions` | RAG. Chroma collection `docs` in `backend/chroma_data`. |
| `GET /prompts`, `GET /plugins`, `POST /plugins/{id}/install` | `spl_portal.prompts` and `spl_portal.plugins`. |
| `GET /certification` | Page exists. No certificate row is stored. |

Lab tools: `python`, `data`, and `office` open static pages. `java` posts to `POST /api/java/run`. `generative` and `computer` open chat. `office` stays in the same tab. The others open a new tab.

JSON:

- `GET /api/academy/student`
- `GET /api/academy/modules`
- `GET /api/academy/labs`
- `POST /api/academy/labs/{id}/sessions`
- `GET /api/health`
- `POST /api/ingest`
- `POST /api/chat`
- `POST /v1/chat/completions`
- `POST /api/java/run`

The modules API still follows the student’s enrollment. The Module page is fixed on CBSE Class 10.

## Database

### public

Existing CRM tables. This app does not create them.

`students` holds the person: `first_name`, `last_name`, `student_number`, `grade_level`, `program_name`, `enrollment_status`, `account_id`. `accounts` is the school account. `public.enrollments`, courses, and `student_assignments` are the older CRM path the home page still reads.

### academy

Defined in `backend/academy_schema.sql`.

- `boards` → `classes` (grades 7–12, unique per board) → `offerings` with `subjects` (unique class + subject).
- `modules` belong to one offering, ordered by `sequence_no`.
- Each module has many `lessons`, and exactly one `assignments`, one `quizzes`, and one `labs`.
- `lesson_files.storage_uri` must start with `lake://`. Kind is `video`, `ppt`, or `file`.
- `labs.tool_key` is `python`, `data`, `generative`, `office`, `computer`, or `java`.
- `enrollments` join a student to an offering. Status is `enrolled`, `completed`, or `withdrawn`.
- `module_progress` status is `locked` → `in_progress` → `completed`.
- `assignment_submissions` status is `assigned` or `submitted`, with an optional score 0–100.
- `quiz_attempts` store a score. `quiz_answers` point at a choice, or keep text if the choice is deleted.
- `lab_sessions` status is `not_started`, `in_progress`, or `completed`. One session per enrollment and lab.

Child rows cascade when the parent is deleted. Quiz answers set `choice_id` to null if that choice is removed.

Triggers on `academy.module_progress`:

- `module_progress_match` — the module must belong to the enrollment’s offering.
- `module_progress_touch` — sets `updated_at`.
- `module_progress_issue` — on status `completed`, inserts the assignment submission.

### spl_portal

Sidebar seed, created in `backend/db.py`. These are not the Class 10 curriculum.

- `content_items`
- `chats`
- `prompts`
- `plugins`
- `course_weeks`
- `pillars`
- `exams`

### Chroma

Not SQL. Chunked documents for chat, collection `docs`, path `backend/chroma_data`. Seed text is `backend/knowledge/sample.md`.

## CBSE Class 10 data

Startup runs `init_academy`: schema, boards CBSE, ICSE, and WBBSE, grades 7–12, base subjects, then the Class 10 replace in `backend/academy_cbse10.py`.

- **Artificial Intelligence (417)** — 7 modules, from the AI project cycle through Advance Python.
- **Computer Applications (165)** — 7 modules, from Networking through Web practicals.
- **Personal Development Skills** — Communication, Self-Management, ICT, Entrepreneurial, and Green Skills.

Each lesson has a video, a presentation, and a notes pointer. Each module has one assignment, one quiz (one multiple-choice question per lesson, pass mark 40), and one lab. Meera Iyer and Arun Bose are enrolled in Artificial Intelligence (417).

`docs/academy-portal.md` still describes the older CBSE Class 10 pair “Python for data” and “AI project cycle”. That pair is no longer in the database.

## Work still open

1. **Lesson body.** The three sections on the lesson page are waiting for an API call. The call should write explanation, example, and practice for `data-lesson-id`. It should not invent a second copy of the lesson row.
2. **Quiz taking.** Questions are displayed. Nothing inserts `quiz_attempts` or `quiz_answers` from the page.
3. **Assignments.** The database issues a submission when a module is completed. The lesson page does not submit it or store a score.
4. **Progress on the Class 10 page.** The Module tab lists CBSE Class 10 even when the signed-in student is in another class, so most rows stay “Not started”.
5. **One enrollment story.** Home still mixes `public.enrollments` with `academy.enrollments`. New class work should use only the academy enrollment.
6. **Files.** `lake://` URIs are stored. The page lists the file name and does not open the video, slides, or PDF.
7. **Office lab.** The page is a shell until a real document server exists.
8. **Certificates.** The page is present and the schema deliberately has no certificate table.
