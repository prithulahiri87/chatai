# TechLearn Academy portal

The student portal is a FastAPI app with Jinja pages in `ui-html/` and a Postgres database. The class chat calls an OpenAI-compatible model. HTML, React, and Streamlit screens share that API.

## Layout

- `backend/` — FastAPI app, class prompts, Chroma store, and seed data
- `ui-html/` — browser UI served by the API
- `ui-react/` — Vite + React UI
- `ui-python/app.py` — Streamlit UI
- `demo_*.py`, `run.py`, `chatai.html` — Week 1 teaching demos

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
```

Edit `.env` and set `OPENAI_API_KEY`. Do not put the key in source files.

`OPENAI_BASE_URL` defaults to `https://api.openai.com/v1`. The API calls `{OPENAI_BASE_URL}/chat/completions`, so the base URL should already include `/v1`. Point `OPENAI_BASE_URL` at any OpenAI-compatible server. `OPENAI_MODEL` defaults to `gpt-4o-mini`.

## Run

From the project root, with the virtualenv active:

```bash
python backend/seed.py
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- HTML UI: http://127.0.0.1:8000
- React UI: `cd ui-react && npm install && npm run dev`, then open the printed local URL
- Python UI: `streamlit run ui-python/app.py`

## API

- `GET /api/health` — process status, whether a key is configured, and document count
- `POST /api/ingest` — JSON `{"text": "...", "source": "notes"}` or a multipart form with `file` (UTF-8 text) and optional `source`
- `POST /api/chat` — JSON `{"message": "...", "history": [{"role": "user", "content": "..."}]}` returns the tutor answer and `sources`
- `POST /v1/chat/completions` — OpenAI-style `messages` body. Retrieval runs on the latest user message. The response follows the chat-completion shape and adds a `sources` array.

If `OPENAI_API_KEY` is missing, chat routes return HTTP 503 with an explicit message. They do not invent an answer.

## Deploy

The container serves the HTML UI and the API. Set `OPENAI_API_KEY` in the host environment. Do not bake the key into the image.

```bash
docker build -t education-portal .
docker run --rm -p 8000:8000 -e OPENAI_API_KEY -e PORT=8000 education-portal
```

The process listens on `0.0.0.0` and `$PORT` (default 8000), and loads the sample knowledge file on startup.

## Week 1 teaching demos

Small Python scripts an instructor can run to show a single model call, a system prompt, the response object, and temperature. On Vocareum the key is already set. Off Vocareum, put it in `.env` next to these files.

```bash
pip install --break-system-packages openai python-dotenv
python run.py
```

| File | Shows |
|------|-------|
| `demo_first_call.py` | A single LLM call, end to end |
| `demo_system_prompt.py` | How one system prompt changes the whole voice |
| `demo_response_object.py` | Reading the response object — tokens, latency, estimated cost |
| `demo_temperature.py` | How temperature changes variability, not facts |
