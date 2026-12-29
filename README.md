# LocalAI: Local AI-Powered Knowledge & Task Management Platform

FastAPI, SQLAlchemy (SQLite or PostgreSQL), Ollama and ChromaDB. No cloud AI.

## Architecture
    client -> middleware (logging, timing, errors) -> routes -> security (JWT, ownership)
                                                        |-> SQLAlchemy -> SQLite/PostgreSQL
                                                        |-> services/rag -> pypdf + ChromaDB
                                                        |-> services/ollama -> Llama + embeddings

    app/  main, config, database, models, schemas, security
          routes/ (auth, crud, ai, system)   services/ (ollama, rag)
    tests/   deploy/localai.service   Dockerfile   docker-compose.yml

RAG flow: upload -> extract text per page -> overlapping chunks -> local embeddings -> ChromaDB.
A question is embedded, the 4 nearest chunks of *that user's* document go to Llama,
and the retrieved pages are returned as `sources`.

## Run locally
Install Python 3.11+ and [Ollama](https://ollama.com), then:

    ollama pull llama3.2
    ollama pull nomic-embed-text

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env

Linux:

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

Set `SECRET_KEY` in `.env`, then run `uvicorn app.main:app --reload`.
Open http://localhost:8000/docs (or /redoc). Tests (no model needed): `pytest -v`

## API
| Path | Methods |
|---|---|
| /auth/register, /auth/login | POST |
| /users/me | GET, PATCH |
| /categories, /notes, /tasks, /conversations, /messages | GET, POST; `/{id}`: GET, PUT, PATCH, DELETE |
| /ai/ask | POST |
| /documents | GET, POST; `/{id}`: DELETE |
| /documents/{id}/ask, /documents/{id}/history | POST, GET |
| /dashboard, /health | GET |

Lists accept `q, sort, order, page, size`, plus `category_id`, `completed` (tasks) or
`conversation_id` (messages).

## Examples
(bash syntax; on Windows use Swagger UI)

    curl -X POST localhost:8000/auth/register -H "Content-Type: application/json" \
      -d '{"email":"me@example.com","full_name":"Me","password":"password123"}'
    # 201 {"id":1,"email":"me@example.com","full_name":"Me",...}

    curl -X POST localhost:8000/auth/login -d "username=me@example.com&password=password123"
    # 200 {"access_token":"...","token_type":"bearer"}
    TOKEN=paste_token_here

    curl -X POST localhost:8000/tasks -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d '{"title":"Write report","priority":2}'
    curl "localhost:8000/tasks?completed=false&q=report" -H "Authorization: Bearer $TOKEN"

    curl -X POST localhost:8000/ai/ask -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d '{"question":"What is FastAPI?"}'
    # 200 {"conversation_id":1,"answer":"...","sources":[]}

    curl -X POST localhost:8000/documents -H "Authorization: Bearer $TOKEN" -F file=@manual.pdf
    curl -X POST localhost:8000/documents/1/ask -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" -d '{"question":"Summarise the warranty"}'
    # 200 {"conversation_id":2,"answer":"...","sources":[{"page":3,"filename":"manual.pdf",...}]}

Errors are `{"detail": ...}`: 401 auth, 404 missing or not yours, 409 conflict, 413/415 bad upload,
422 validation, 502/503/504 AI failure.

## Docker
Set `SECRET_KEY` and `POSTGRES_PASSWORD` in `.env`.

    docker compose up -d --build
    docker compose exec ollama ollama pull llama3.2
    docker compose exec ollama ollama pull nomic-embed-text
    curl localhost:8000/health

## Linux deployment (systemd)
Install Ollama, pull both models, then from the project folder:

    sudo useradd --system --home /opt/localai --shell /usr/sbin/nologin localai
    sudo mkdir -p /opt/localai/data /etc/localai
    sudo cp -r app requirements.txt /opt/localai/
    sudo python3 -m venv /opt/localai/.venv
    sudo /opt/localai/.venv/bin/pip install -r /opt/localai/requirements.txt
    sudo chown -R localai:localai /opt/localai/data
    sudo cp .env.example /etc/localai/localai.env   # then set SECRET_KEY
    sudo chmod 600 /etc/localai/localai.env
    sudo cp deploy/localai.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now localai
    sudo systemctl status localai      # also: start, stop, restart
    journalctl -u localai -f

For public access put Nginx or Caddy in front with TLS and rate limiting.

## Security notes and limits
- Passwords are bcrypt-hashed; every query is scoped to the owner; uploaded files are not stored.
- Prompt injection can be reduced, not eliminated. The model has no tools and its output is never executed.
- Set a request body limit at the reverse proxy (`client_max_body_size 11m;`).
- Tables are created at startup; use Alembic before changing a live schema.
- No frontend, OCR for scanned PDFs, or token revocation.
