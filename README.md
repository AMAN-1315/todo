# Task API

A small FastAPI task API backed by Postgres, running in Docker. The app exposes basic task management endpoints and stores records in a Postgres `tasks` table.

## What it does

- Starts a FastAPI application with automatic docs
- Creates the `tasks` table on startup if it does not already exist (also seeded via `init.sql` when the container first boots)
- Supports creating, listing, updating, and deleting tasks
- Returns simple JSON responses for the root and health endpoints

## Tech Stack

- Python
- FastAPI
- Pydantic
- Postgres (Docker)
- Uvicorn

## Getting Started

### Run the whole stack (app + db)

```bash
docker compose up
```

This starts a Postgres container (with a named volume so data survives restarts) and the FastAPI app, wired together with `DATABASE_URL`.

The app runs at `http://localhost:8000`.

### Running locally without Docker (optional)

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

You'll need a local Postgres instance and a `.env` file (see `.env.example`) pointing `DATABASE_URL` at it.

### Open the docs

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Environment variables

`DATABASE_URL` is read from `.env` (gitignored). Copy `.env.example` to `.env` to get started:

```
DATABASE_URL=postgresql://todo_user:todo_pass@localhost:5432/todo_db
```

When run through `docker compose`, the app container overrides this to point at the `db` service (`db:5432`) instead of `localhost`, since that's how containers see each other on the compose network.

## API Endpoints

| Method | Endpoint | Description | Status |
|--------|----------|-------------|--------|
| GET | `/` | Basic API information | 200 |
| GET | `/Health` | Health check | 200 |
| GET | `/tasks` | List all tasks from Postgres | 200 |
| GET | `/tasks/{id}` | Get a task by ID | 200 |
| POST | `/tasks` | Create a new task | 201 |
| PUT | `/tasks/{id}` | Update an existing task | 200 |
| DELETE | `/tasks/{id}` | Delete a task | 204 |

## Task Model

Stored rows use this shape:

```json
{
  "id": 1,
  "title": "Buy milk",
  "done": false
}
```

| Field | Type | Notes |
|-------|------|-------|
| `id` | integer | Auto-assigned by Postgres (`SERIAL`) |
| `title` | string | Required and cannot be empty |
| `done` | boolean | Defaults to `false` |

## Examples

List all tasks:

```bash
curl http://localhost:8000/tasks
```

Create a task:

```bash
curl -i -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy milk"}'
```

Update a task:

```bash
curl -i -X PUT http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy rasgulla and milk", "done": true}'
```

Delete a task:

```bash
curl -i -X DELETE http://localhost:8000/tasks/1
```

## Project Structure

```text
.
├── main.py
├── requirements.txt
├── init.sql
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .env            (gitignored, not committed)
└── README.md
```

## Notes / what changed for the Postgres task

- Switched from SQLite to Postgres. `main.py` only changed its DB connection/query layer (sqlite3 → psycopg2, `?` placeholders → `%s`) — the route handlers and request/response shapes are the same as before.
- Task IDs are now auto-assigned by Postgres (`SERIAL`) instead of `randrange`, so they're sequential.
- Fixed a couple of leftover bugs from the SQLite version while doing this: a typo in the `GET /tasks` query (`execgggte`), a stray character in the old `CREATE TABLE` statement, and `GET /tasks/{id}` was referencing an undefined in-memory list instead of querying the DB.
- Postgres runs in Docker with a named volume (`pgdata`), so data survives `docker compose down` / `docker compose up`.

### Persistence check

Verified persistence by:
1. `docker compose up`
2. Created a couple of tasks via `POST /tasks`
3. `docker compose down` then `docker compose up` again
4. `GET /tasks` still returned the same rows

