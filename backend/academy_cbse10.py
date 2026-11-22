"""CBSE Class 10 Artificial Intelligence (417), Computer Applications (165),
and Personal Development Skills.

Units and lessons follow the CBSE Class 10 syllabi. Employability skills sit
under Personal Development Skills. Lesson files are lake:// pointers.
No passwords are written.
"""

from __future__ import annotations

_FILE_KINDS = (
    ("video", "mp4", "video/mp4"),
    ("ppt", "pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    ("file", "pdf", "application/pdf"),
)

# Employability skills for CBSE Class 10. These modules belong to Personal
# Development Skills, not to subject 417.
PDS_SKILLS = (
    {
        "title": "Communication Skills-II",
        "tool_key": "office",
        "lessons": (
            "Methods of communication",
            "Verbal communication",
            "Non-verbal communication",
            "Communication cycle and feedback",
            "Barriers to effective communication",
            "Parts of speech",
            "Sentences",
        ),
    },
    {
        "title": "Self-Management Skills-II",
        "tool_key": "computer",
        "lessons": (
            "Stress and stress management",
            "Self-motivation",
            "Self-confidence and positive thinking",
            "Goal setting",
        ),
    },
    {
        "title": "ICT Skills-II",
        "tool_key": "computer",
        "lessons": (
            "Operating systems and file management",
            "Computer care and maintenance",
            "Basic computer operations",
            "Internet, email, and digital communication",
        ),
    },
    {
        "title": "Entrepreneurial Skills-II",
        "tool_key": "office",
        "lessons": (
            "Qualities of an entrepreneur",
            "Thinking like an entrepreneur",
            "Starting a small business",
            "Barriers to entrepreneurship",
        ),
    },
    {
        "title": "Green Skills-II",
        "tool_key": "data",
        "lessons": (
            "Sustainable development",
            "Our role in sustainable development",
            "Green skills and green jobs",
        ),
    },
)

# Part B subject skills for Artificial Intelligence (417).
AI_417 = (
    {
        "title": "Revisiting AI Project Cycle and Ethical Frameworks",
        "tool_key": "generative",
        "lessons": (
            "Revisiting the AI project cycle",
            "Three domains of AI and their applications",
            "Need for ethical frameworks",
            "Types of ethical frameworks",
            "Bioethics and a healthcare case study",
        ),
    },
    {
        "title": "Advanced Concepts of Modeling in AI",
        "tool_key": "generative",
        "lessons": (
            "Differentiate AI, machine learning, and deep learning",
            "Common terminologies used with data",
            "Rule-based and learning-based approaches",
            "Supervised learning: classification and regression",
            "Unsupervised learning: clustering and association",
            "Neural networks and how a model makes a decision",
        ),
    },
    {
        "title": "Evaluating Models",
        "tool_key": "data",
        "lessons": (
            "What evaluation is and why it is needed",
            "Train-test split",
            "Accuracy and error",
            "Classification and the confusion matrix",
            "Precision, recall, and F1 score",
            "Bias, transparency, and accuracy",
        ),
    },
    {
        "title": "Statistical Data",
        "tool_key": "data",
        "lessons": (
            "Introduction to data science and its applications",
            "No-code and low-code AI tools",
            "Orange Data Mining",
            "Palmer Penguins case study",
        ),
    },
    {
        "title": "Computer Vision",
        "tool_key": "python",
        "lessons": (
            "Introduction to computer vision",
            "Applications of computer vision",
            "Pixels, resolution, grayscale, and RGB images",
            "Convolution operator",
            "Convolutional neural networks",
        ),
    },
    {
        "title": "Natural Language Processing",
        "tool_key": "python",
        "lessons": (
            "Features of natural languages",
            "Introduction to natural language processing",
            "Stages of NLP",
            "Script bots and smart bots",
            "Text normalisation",
            "Bag of words and TF-IDF",
            "Sentiment analysis walkthrough",
        ),
    },
    {
        "title": "Advance Python",
        "tool_key": "python",
        "lessons": (
            "Jupyter Notebook",
            "Virtual environments and packages",
            "Variables, data types, and operators",
            "Control structures",
            "Functions and built-in libraries",
        ),
    },
)

CA_165 = (
    {
        "title": "Networking",
        "tool_key": "computer",
        "lessons": (
            "Internet, the web, servers, and browsers",
            "Internet protocols: TCP/IP, HTTP, HTTPS, SMTP, and POP3",
            "Remote login and file transfer",
            "Search, information retrieval, and finding people",
            "Web services from email to e-governance",
            "Mobile technologies: SMS, MMS, and 3G to 5G",
        ),
    },
    {
        "title": "HTML documents",
        "tool_key": "computer",
        "lessons": (
            "Create and save an HTML document",
            "html, head, title, and body",
            "Headings, paragraphs, breaks, and comments",
            "Bold, italic, underline, and font",
        ),
    },
    {
        "title": "Lists, images, and links",
        "tool_key": "computer",
        "lessons": (
            "Ordered, unordered, and description lists",
            "Images, superscript, and subscript",
            "Anchor links, mailto, and targets",
            "Embed audio and video",
        ),
    },
    {
        "title": "Tables and forms",
        "tool_key": "computer",
        "lessons": (
            "Tables with rows, headings, and cells",
            "Rowspan and colspan",
            "Text, password, radio, and checkbox controls",
            "Lists and combo boxes",
        ),
    },
    {
        "title": "Cascading Style Sheets",
        "tool_key": "computer",
        "lessons": (
            "Colour, background, and borders",
            "Margin, height, width, and outline",
            "Font family, style, and size",
            "Align and float",
        ),
    },
    {
        "title": "Cyber ethics",
        "tool_key": "office",
        "lessons": (
            "Netiquettes",
            "Software licences and open source",
            "Intellectual property, plagiarism, and digital property rights",
            "Freedom of information and the digital divide",
            "E-commerce privacy, fraud, and secure transmission",
        ),
    },
    {
        "title": "Web practicals",
        "tool_key": "computer",
        "lessons": (
            "Static pages and a multi-page website",
            "Style sheets on a class page",
            "Pictures, audio, and video in a page",
            "A page on plagiarism and digital property",
        ),
    },
)

SUBJECTS = (
    ("ai_417", "Artificial Intelligence (417)", "ai-417", AI_417),
    ("ca_165", "Computer Applications (165)", "ca-165", CA_165),
    ("pds", "Personal Development Skills", "personal-development", PDS_SKILLS),
)

def seed_cbse_class10(conn) -> None:
    """Replace older CBSE Class 10 course rows with subjects 417 and 165."""
    school_class = conn.execute(
        """
        SELECT school_class.id
        FROM academy.classes AS school_class
        JOIN academy.boards AS board ON board.id = school_class.board_id
        WHERE board.code = 'CBSE' AND school_class.grade = 10
        """
    ).fetchone()
    if school_class is None:
        return
    _clear_previous_cbse10(conn)
    for code, name, slug, modules in SUBJECTS:
        subject_id = _subject_id(conn, code, name)
        offering_id = _offering_id(conn, school_class["id"], subject_id)
        if code == "pds":
            _place_skill_modules(conn, offering_id, slug, modules)
            continue
        existing = conn.execute(
            "SELECT COUNT(*) AS n FROM academy.modules WHERE offering_id = %s",
            (offering_id,),
        ).fetchone()["n"]
        if existing:
            continue
        _insert_course(conn, offering_id, slug, modules)
    _enroll_sample_students(conn)


def _place_skill_modules(conn, offering_id, slug: str, modules) -> None:
    """Keep employability-skill modules on Personal Development Skills."""
    titles = [item["title"] for item in modules]
    found = conn.execute(
        """
        SELECT module.id, module.offering_id, module.title
        FROM academy.modules AS module
        JOIN academy.offerings AS offering ON offering.id = module.offering_id
        JOIN academy.classes AS school_class ON school_class.id = offering.class_id
        JOIN academy.boards AS board ON board.id = school_class.board_id
        WHERE board.code = 'CBSE'
          AND school_class.grade = 10
          AND module.title = ANY(%s)
        """,
        (titles,),
    ).fetchall()
    elsewhere = [row for row in found if row["offering_id"] != offering_id]
    if elsewhere:
        module_ids = [row["id"] for row in elsewhere]
        sources = {row["offering_id"] for row in elsewhere}
        conn.execute(
            "DELETE FROM academy.module_progress WHERE module_id = ANY(%s)",
            (module_ids,),
        )
        conn.execute(
            """
            UPDATE academy.modules
            SET sequence_no = sequence_no + 1000, offering_id = %s
            WHERE id = ANY(%s)
            """,
            (offering_id, module_ids),
        )
        _renumber(conn, offering_id, titles)
        for source_id in sources:
            _renumber(conn, source_id, ())
            _keep_one_module_open(conn, source_id)
        return
    if not found:
        _insert_course(conn, offering_id, slug, modules)


def _renumber(conn, offering_id, preferred: list[str] | tuple) -> None:
    rows = conn.execute(
        """
        SELECT id, title, sequence_no
        FROM academy.modules
        WHERE offering_id = %s
        ORDER BY sequence_no, title
        """,
        (offering_id,),
    ).fetchall()
    if not rows:
        return
    conn.execute(
        """
        UPDATE academy.modules
        SET sequence_no = sequence_no + 1000
        WHERE offering_id = %s AND sequence_no < 1000
        """,
        (offering_id,),
    )
    order = {title: index for index, title in enumerate(preferred, start=1)}
    next_no = len(order)
    for row in rows:
        sequence = order.get(row["title"])
        if sequence is None:
            next_no += 1
            sequence = next_no
        conn.execute(
            "UPDATE academy.modules SET sequence_no = %s WHERE id = %s",
            (sequence, row["id"]),
        )


def _keep_one_module_open(conn, offering_id) -> None:
    first = conn.execute(
        """
        SELECT id FROM academy.modules
        WHERE offering_id = %s
        ORDER BY sequence_no
        LIMIT 1
        """,
        (offering_id,),
    ).fetchone()
    if first is None:
        return
    enrollments = conn.execute(
        "SELECT id FROM academy.enrollments WHERE offering_id = %s AND status = 'enrolled'",
        (offering_id,),
    ).fetchall()
    for enrollment in enrollments:
        open_row = conn.execute(
            """
            SELECT id FROM academy.module_progress
            WHERE enrollment_id = %s AND status = 'in_progress'
            """,
            (enrollment["id"],),
        ).fetchone()
        if open_row:
            continue
        conn.execute(
            """
            INSERT INTO academy.module_progress (enrollment_id, module_id, status)
            VALUES (%s, %s, 'in_progress')
            ON CONFLICT (enrollment_id, module_id)
            DO UPDATE SET status = 'in_progress'
            """,
            (enrollment["id"], first["id"]),
        )


def _clear_previous_cbse10(conn) -> None:
    conn.execute(
        """
        DELETE FROM academy.enrollments AS enrollment
        USING academy.offerings AS offering,
              academy.classes AS school_class,
              academy.boards AS board,
              academy.subjects AS subject
        WHERE enrollment.offering_id = offering.id
          AND offering.class_id = school_class.id
          AND school_class.board_id = board.id
          AND offering.subject_id = subject.id
          AND board.code = 'CBSE'
          AND school_class.grade = 10
          AND subject.code NOT IN ('ai_417', 'ca_165', 'pds')
        """
    )
    conn.execute(
        """
        DELETE FROM academy.modules AS module
        USING academy.offerings AS offering,
              academy.classes AS school_class,
              academy.boards AS board,
              academy.subjects AS subject
        WHERE module.offering_id = offering.id
          AND offering.class_id = school_class.id
          AND school_class.board_id = board.id
          AND offering.subject_id = subject.id
          AND board.code = 'CBSE'
          AND school_class.grade = 10
          AND subject.code NOT IN ('ai_417', 'ca_165', 'pds')
        """
    )
    conn.execute(
        """
        DELETE FROM academy.offerings AS offering
        USING academy.classes AS school_class,
              academy.boards AS board,
              academy.subjects AS subject
        WHERE offering.class_id = school_class.id
          AND school_class.board_id = board.id
          AND offering.subject_id = subject.id
          AND board.code = 'CBSE'
          AND school_class.grade = 10
          AND subject.code NOT IN ('ai_417', 'ca_165', 'pds')
        """
    )


def _subject_id(conn, code: str, name: str):
    row = conn.execute(
        """
        INSERT INTO academy.subjects (code, name)
        VALUES (%s, %s)
        ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
        RETURNING id
        """,
        (code, name),
    ).fetchone()
    return row["id"]


def _offering_id(conn, class_id, subject_id):
    row = conn.execute(
        """
        INSERT INTO academy.offerings (class_id, subject_id)
        VALUES (%s, %s)
        ON CONFLICT (class_id, subject_id) DO NOTHING
        RETURNING id
        """,
        (class_id, subject_id),
    ).fetchone()
    if row:
        return row["id"]
    return conn.execute(
        "SELECT id FROM academy.offerings WHERE class_id = %s AND subject_id = %s",
        (class_id, subject_id),
    ).fetchone()["id"]


def _insert_course(conn, offering_id, slug: str, modules) -> None:
    for module_no, module in enumerate(modules, start=1):
        lessons = module["lessons"]
        created = conn.execute(
            """
            INSERT INTO academy.modules (offering_id, sequence_no, title, summary)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (offering_id, module_no, module["title"], f"{len(lessons)} lessons · 1 quiz · 1 lab"),
        ).fetchone()
        assignment = conn.execute(
            """
            INSERT INTO academy.assignments (module_id, title, instructions)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (
                created["id"],
                f"{module['title']} assignment",
                "This assignment opens after the module is completed.",
            ),
        ).fetchone()
        quiz = conn.execute(
            """
            INSERT INTO academy.quizzes (module_id, title, pass_mark)
            VALUES (%s, %s, 40)
            RETURNING id
            """,
            (created["id"], f"{module['title']} quiz"),
        ).fetchone()
        conn.execute(
            """
            INSERT INTO academy.labs (module_id, title, tool_key, instructions)
            VALUES (%s, %s, %s, %s)
            """,
            (
                created["id"],
                f"{module['title']} lab",
                module["tool_key"],
                f"Complete the Class 10 lab for {module['title']}.",
            ),
        )
        for lesson_no, title in enumerate(lessons, start=1):
            lesson = conn.execute(
                """
                INSERT INTO academy.lessons (module_id, sequence_no, title, summary)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (created["id"], lesson_no, title, f"CBSE Class 10 lesson: {title}."),
            ).fetchone()
            base = f"lake://edulake/raw/academy/cbse/class-10/{slug}/{module_no:02d}/lesson-{lesson_no}"
            for kind, extension, content_type in _FILE_KINDS:
                conn.execute(
                    """
                    INSERT INTO academy.lesson_files
                        (lesson_id, kind, file_name, content_type, storage_uri)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (lesson["id"], kind, f"lesson-{lesson_no}.{extension}", content_type, f"{base}.{extension}"),
                )
            conn.execute(
                """
                INSERT INTO academy.assignment_tasks (assignment_id, sequence_no, prompt)
                VALUES (%s, %s, %s)
                """,
                (assignment["id"], lesson_no, f"Write two points you learned about {title}."),
            )
            question = conn.execute(
                """
                INSERT INTO academy.quiz_questions (quiz_id, sequence_no, prompt, question_type)
                VALUES (%s, %s, %s, 'mcq')
                RETURNING id
                """,
                (quiz["id"], lesson_no, f"What is the focus of the lesson '{title}'?"),
            ).fetchone()
            for label, correct in (
                (f"The Class 10 topic: {title}.", True),
                ("A school password stored in the lesson.", False),
            ):
                conn.execute(
                    """
                    INSERT INTO academy.quiz_choices (question_id, label, is_correct)
                    VALUES (%s, %s, %s)
                    """,
                    (question["id"], label, correct),
                )


def _enroll_sample_students(conn) -> None:
    offering = conn.execute(
        """
        SELECT offering.id
        FROM academy.offerings AS offering
        JOIN academy.classes AS school_class ON school_class.id = offering.class_id
        JOIN academy.boards AS board ON board.id = school_class.board_id
        JOIN academy.subjects AS subject ON subject.id = offering.subject_id
        WHERE board.code = 'CBSE' AND school_class.grade = 10 AND subject.code = 'ai_417'
        """
    ).fetchone()
    if offering is None:
        return
    students = conn.execute(
        """
        SELECT id FROM public.students
        WHERE student_number IN ('STU-ACADEMY-CBSE-10-01', 'STU-ACADEMY-CBSE-10-02')
        """
    ).fetchall()
    first_module = conn.execute(
        """
        SELECT id FROM academy.modules
        WHERE offering_id = %s
        ORDER BY sequence_no
        LIMIT 1
        """,
        (offering["id"],),
    ).fetchone()
    modules = conn.execute(
        "SELECT id, sequence_no FROM academy.modules WHERE offering_id = %s ORDER BY sequence_no",
        (offering["id"],),
    ).fetchall()
    if first_module is None:
        return
    for student in students:
        enrollment = conn.execute(
            """
            INSERT INTO academy.enrollments (student_id, offering_id, status)
            VALUES (%s, %s, 'enrolled')
            ON CONFLICT (student_id, offering_id) DO NOTHING
            RETURNING id
            """,
            (student["id"], offering["id"]),
        ).fetchone()
        if enrollment is None:
            continue
        for module in modules:
            status = "in_progress" if module["id"] == first_module["id"] else "locked"
            conn.execute(
                """
                INSERT INTO academy.module_progress (enrollment_id, module_id, status)
                VALUES (%s, %s, %s)
                ON CONFLICT (enrollment_id, module_id) DO NOTHING
                """,
                (enrollment["id"], module["id"], status),
            )
