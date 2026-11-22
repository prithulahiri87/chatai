# Student chat flow

The chat at `/chat` is the TechLearn Academy student tutor. It chooses a system and user prompt for the student's class and calls the model for every question. The vector-store grounding check is off until class materials are loaded into RAG.

## Page

`GET /chat` renders [ui-html/pages/chat.html](../ui-html/pages/chat.html). The class menu lists the portal student's current academy enrollments. The first question, a suggestion card, or `?q=` all call `ask()`.

`ask()` sends `POST /api/chat` with `stream: true`:

```json
{ "message": "...", "history": [], "offering_id": "...", "stream": true }
```

History is the turns that already succeeded, kept in the browser and sent with the next question. The first question uses that class's first template. A follow-up uses that class's second template: detail explanation, example, picture, live example, and conclusion. It does not repeat the story, analogy, diagram, demonstration, hands-on activity, or the five questions. The reply is a server-sent event stream:

| Event | Meaning |
| --- | --- |
| `status` | `answer` |
| `delta` | One piece of model text |
| `reset` | The previous draft failed validation and a new try is starting |
| `done` | First turn: `reply`, `story`, `analogy`, `diagram`, `demonstration`, `hands_on`, `questions`. Follow-up: `detail_explanation`, `example`, `picture`, `live_example`, `conclusion` |
| `error` | The model call failed or the JSON shape was still invalid |

On the first `done`, the thread shows the spoken reply, then Story, Analogy, Diagram, Demonstration, Hands-on activity, and five questions. A follow-up `done` shows Detail explanation, Example, Picture, Live example, and Conclusion. The picture is drawn as colored steps when it contains arrows. Text is inserted with `textContent`.

`POST /api/chat` with `"stream": false` returns that same object as JSON. [ui-python/app.py](../ui-python/app.py) uses this. `POST /v1/chat/completions` runs the same pipeline. With `"stream": true` it writes OpenAI chunks and puts the structured object on the final chunk as `tutor`.

## Class prompt

The class comes from `portal_student`, then that student's `enrolled` rows. An `offering_id` is used only when it belongs to that student. Otherwise the first enrollment is used. No enrollment uses the `default` profile.

Each class has two templates in [backend/prompts/classes/](../backend/prompts/classes/): `{class}_first.j2` for the opening answer and `{class}_detail.j2` for a follow-up. The classes are CBSE, ICSE, and WBBSE, grades 7 to 12, plus `default`. A fraction follow-up in the detail template shows the shape: detail explanation, example, picture, live example, and conclusion. The model changes that content for the student's question and class.

The first system message asks for the first template. A follow-up system message asks for the detail template and includes the earlier turns, up to 20. The follow-up user message is the question itself.

## Retrieval

The Chroma distance check is not on this path. [backend/store.py](../backend/store.py) stays in the project for when class materials are ingested. Until then, every question is sent to the model with the class prompt.

The first reply must be JSON with `reply`, `story`, `analogy`, `diagram`, `demonstration`, `hands_on`, and `questions`. `questions` is five strings about that same topic. The page shows each one with a checkbox. Checking a box sends that text as its own question, and that question uses the detail template. Checking several sends each one as a separate turn, in order, with the earlier answer kept in the conversation. A follow-up must be JSON with `detail_explanation`, `example`, `picture`, `live_example`, and `conclusion`. Pydantic requires the matching shape. A bad shape is tried again, up to three times, waiting 1 second and then 2 seconds.

## Model call

[backend/config.py](../backend/config.py) loads the project `.env` and reads three names:

- `OPENAI_API_KEY` — required before a question is sent. Empty means the model is not called.
- `OPENAI_BASE_URL` — default `https://api.openai.com/v1`
- `OPENAI_MODEL` — default `gpt-4o-mini`

The key stays in `.env` or the process environment. [backend/llm.py](../backend/llm.py) sends it only as `Authorization: Bearer` to `{OPENAI_BASE_URL}/chat/completions`, with a timeout, `stream: true`, and temperature `0.2`. A missing key on a grounded question is HTTP 503 for a JSON call, or an `error` event with status 503 for a stream. A connection failure before the first token uses the same three-try backoff.

Each turn writes one JSON log line: time, model, latency, retries, chunk count, class key, and status. The line does not include the prompt or the key.

`GET /api/health` reports `llm_configured` and the model name. It does not report the key.
