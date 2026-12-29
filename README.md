# TaskManager API

A beginner-friendly REST API to create, read, update and delete tasks.
It is built with **FastAPI**, **SQLAlchemy** and **SQLite**, and it has an
automated **Pytest** test suite and a **GitHub Actions** workflow.

This project was made for the AgenticX Python Development Internship,
Project 2 – REST API with Tests.

---

## Overview

TaskManager API stores tasks in a local SQLite database. Each task has:

- a unique numeric `id` (created by the database)
- a `title` (required, 1 to 200 characters, not empty)
- a `description` (optional, up to 2000 characters, empty by default)
- a `status`: `pending`, `in_progress` or `completed` (new tasks start as `pending`)
- `created_at` and `updated_at` timestamps (UTC)

The API checks all input and returns clear JSON error messages.
Unexpected server errors return a safe message and do not show a traceback.

---

## Features

- Create, list, read, update and delete tasks.
- Filter tasks by status with `GET /tasks?status=pending`.
- Default status `pending` for new tasks.
- Unique task IDs from SQLite.
- Input validation with Pydantic:
  - empty or space-only titles are rejected,
  - invalid statuses are rejected,
  - missing fields and wrong types are rejected,
  - unknown fields are rejected,
  - non-integer IDs return HTTP 422.
- Clear HTTP status codes: `200`, `201`, `404`, `405`, `422`, `500`.
- Consistent JSON error responses.
- SQLite database with SQLAlchemy. Tables are created at startup.
- Database sessions are always closed after each request.
- Separate test database in a temporary folder. Tests never touch `taskmanager.db`.
- Interactive Swagger documentation at `/docs`.
- Automated tests with Pytest and FastAPI `TestClient`.
- GitHub Actions CI that runs the tests on push and pull request.

---

## Technology stack

| Tool | Version used | Purpose |
| --- | --- | --- |
| Python | 3.11+ (tested on 3.14.6) | Programming language |
| FastAPI | 0.170.2 | Web framework |
| Pydantic | 2.14.4 | Data validation |
| SQLAlchemy | 2.1.10 | Database access |
| SQLite | built into Python | Local database file |
| Uvicorn | 0.58.0 | ASGI web server |
| Pytest | 9.2.0 | Test runner |
| HTTPX | 0.29.0 | HTTP client used by the test client |
| GitHub Actions | — | Continuous integration |

All versions are pinned in `requirements.txt` and `pyproject.toml`.
The tested versions need Python 3.10 or newer, so Python 3.11 is the minimum
for this project.

---

## Folder structure

```text
TaskManager-API/
│
├── app/
│   ├── __init__.py          # Package version
│   ├── main.py              # FastAPI app, /health, error handlers
│   ├── database.py          # Engine, session factory, get_db, create_tables
│   ├── models.py            # SQLAlchemy Task model
│   ├── schemas.py           # Pydantic schemas and TaskStatus values
│   └── routers/
│       ├── __init__.py
│       └── tasks.py         # Task endpoints: /tasks and /tasks/{task_id}
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Test database, client and cleanup fixtures
│   ├── test_health.py       # Health endpoint and general routing tests
│   └── test_tasks.py        # Task endpoint, validation and persistence tests
│
├── .github/
│   └── workflows/
│       └── tests.yml        # GitHub Actions CI workflow
│
├── README.md
├── requirements.txt
├── pyproject.toml
├── .gitignore
├── LICENSE
└── TEST_REPORT.md
```

After you start the API, SQLite creates `taskmanager.db` in the folder where
you run the server. This file is excluded by `.gitignore`.

---

## Installation

You need **Python 3.11 or newer** and **pip**.
Check your version first:

```bash
python --version
```

### Windows

Open PowerShell or Command Prompt in the project folder.

```powershell
# 1. Go to the project folder
cd TaskManager-API

# 2. Create a virtual environment
python -m venv .venv

# 3. Activate the virtual environment
.venv\Scripts\Activate.ps1

# 4. Upgrade pip
python -m pip install --upgrade pip

# 5. Install dependencies
python -m pip install -r requirements.txt
```

If PowerShell blocks the activation script, run this once for the current user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Or use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

### Linux and macOS

Open a terminal in the project folder.

```bash
# 1. Go to the project folder
cd TaskManager-API

# 2. Create a virtual environment
python3 -m venv .venv

# 3. Activate the virtual environment
source .venv/bin/activate

# 4. Upgrade pip
python -m pip install --upgrade pip

# 5. Install dependencies
python -m pip install -r requirements.txt
```

When the virtual environment is active, your prompt starts with `(.venv)`.

On Debian or Ubuntu you may need to install the venv package first:

```bash
sudo apt update
sudo apt install python3-venv
```

---

## Run the API

Start the development server from the project folder:

```bash
python -m uvicorn app.main:app --reload
```

You will see output like this:

```text
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

On startup the app creates the `tasks` table in `taskmanager.db` if needed.
Press `Ctrl+C` to stop the server.

### Open Swagger documentation

While the server runs, open these pages in your browser:

| URL | Description |
| --- | --- |
| http://127.0.0.1:8000/docs | Swagger UI. You can try every endpoint here. |
| http://127.0.0.1:8000/redoc | ReDoc documentation. |
| http://127.0.0.1:8000/openapi.json | Raw OpenAPI schema (JSON). |

To try an endpoint in Swagger UI: open `/docs`, click an endpoint,
click **Try it out**, fill in the body, then click **Execute**.

### Database location (optional setting)

By default the database URL is `sqlite:///./taskmanager.db`.
You can use another database file with the environment variable
`TASKMANAGER_DATABASE_URL`:

```bash
# Linux and macOS
TASKMANAGER_DATABASE_URL="sqlite:///./my_tasks.db" python -m uvicorn app.main:app
```

```powershell
# Windows PowerShell
$env:TASKMANAGER_DATABASE_URL = "sqlite:///./my_tasks.db"
python -m uvicorn app.main:app
```

---

## API reference

Base URL: `http://127.0.0.1:8000`

### Allowed status values

`pending`, `in_progress`, `completed`

### Task object

```json
{
  "id": 1,
  "title": "Write project README",
  "description": "Add setup steps and test commands.",
  "status": "pending",
  "created_at": "2026-12-29T11:53:34.885024",
  "updated_at": "2026-12-29T11:53:34.885030"
}
```

### Error responses

Validation errors return HTTP 422:

```json
{
  "detail": "Validation failed.",
  "errors": [
    {
      "field": "title",
      "message": "Title must not be empty or whitespace."
    }
  ]
}
```

Other errors return a `detail` message, for example:

```json
{"detail": "Task with id 999 not found."}
```

Unexpected server errors return HTTP 500 with a safe message:

```json
{"detail": "Internal server error."}
```

The traceback is written only to the server log. It is never sent to the client.

---

### 1. Health check

`GET /health`

Returns the API status.

**Response `200 OK`**

```json
{"status": "ok"}
```

```bash
curl http://127.0.0.1:8000/health
```

---

### 2. Create a task

`POST /tasks`

Body fields:

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `title` | string | Yes | Not empty or space-only, max 200 characters |
| `description` | string | No | Max 2000 characters, default `""` |

New tasks always start with status `pending`.

**Request**

```bash
curl -X POST http://127.0.0.1:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Smoke test task", "description": "Created by curl"}'
```

**Response `201 Created`**

```json
{
  "id": 1,
  "title": "Smoke test task",
  "description": "Created by curl",
  "status": "pending",
  "created_at": "2026-12-29T11:53:34.885024",
  "updated_at": "2026-12-29T11:53:34.885030"
}
```

**Errors**

- `422` when `title` is missing or empty, or another field is invalid.

---

### 3. Get all tasks

`GET /tasks`

Returns all tasks, sorted by `id`. Use the optional `status` query parameter
to filter the list.

**Response `200 OK`**

```json
[
  {
    "id": 1,
    "title": "Smoke test task",
    "description": "Created by curl",
    "status": "pending",
    "created_at": "2026-12-29T11:53:34.885024",
    "updated_at": "2026-12-29T11:53:34.885030"
  }
]
```

```bash
curl http://127.0.0.1:8000/tasks
curl "http://127.0.0.1:8000/tasks?status=completed"
```

**Errors**

- `422` when `status` is not `pending`, `in_progress` or `completed`.

---

### 4. Get a task by ID

`GET /tasks/{task_id}`

**Response `200 OK`**

```json
{
  "id": 1,
  "title": "Smoke test task",
  "description": "Created by curl",
  "status": "pending",
  "created_at": "2026-12-29T11:53:34.885024",
  "updated_at": "2026-12-29T11:53:34.885030"
}
```

```bash
curl http://127.0.0.1:8000/tasks/1
```

**Errors**

- `404` when the task does not exist:
  `{"detail": "Task with id 999 not found."}`
- `422` when `task_id` is not an integer (for example `/tasks/abc`).

---

### 5. Update a task

`PUT /tasks/{task_id}`

Send only the fields you want to change. Omitted fields keep their value.
At least one of `title`, `description` or `status` must be in the body
(an empty body `{}` returns the task unchanged).

| Field | Type | Rules |
| --- | --- | --- |
| `title` | string | Not empty or space-only, max 200 characters |
| `description` | string | Max 2000 characters |
| `status` | string | `pending`, `in_progress` or `completed` |

**Request**

```bash
curl -X PUT http://127.0.0.1:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "completed", "title": "Smoke test updated"}'
```

**Response `200 OK`**

```json
{
  "id": 1,
  "title": "Smoke test updated",
  "description": "Created by curl",
  "status": "completed",
  "created_at": "2026-12-29T11:53:34.885024",
  "updated_at": "2026-12-29T11:53:36.343122"
}
```

**Errors**

- `404` when the task does not exist.
- `422` for an empty title, an invalid status, a null value,
  an unknown field or a non-integer ID.

---

### 6. Delete a task

`DELETE /tasks/{task_id}`

**Response `200 OK`**

```json
{
  "detail": "Task deleted successfully.",
  "task_id": 2
}
```

```bash
curl -X DELETE http://127.0.0.1:8000/tasks/2
```

**Errors**

- `404` when the task does not exist.
- `422` when `task_id` is not an integer.

---

## Endpoint summary

| Method | Path | Success | Other codes |
| --- | --- | --- | --- |
| GET | `/health` | 200 | 405 |
| POST | `/tasks` | 201 | 422 |
| GET | `/tasks` | 200 | 422 |
| GET | `/tasks/{task_id}` | 200 | 404, 422 |
| PUT | `/tasks/{task_id}` | 200 | 404, 422 |
| DELETE | `/tasks/{task_id}` | 200 | 404, 422 |

---

## Run the tests

Activate the virtual environment, then run Pytest from the project folder:

```bash
python -m pytest -q
```

For a full list of test names:

```bash
python -m pytest -v
```

### Expected test results

With the pinned versions in `requirements.txt`, you should see:

```text
57 passed, 1 warning in 1.34s
```

The warning is a Starlette notice that recommends a package called `httpx2`.
It does not affect the tests. All tests pass.

Test counts:

- `tests/test_health.py`: 6 tests
- `tests/test_tasks.py`: 51 tests (including parametrized cases)

The tests cover:

- the health endpoint and `/docs`, `/openapi.json`
- creating valid tasks and unique IDs
- getting all tasks and one task by ID
- updating all fields or single fields
- deleting tasks
- 404 responses for missing tasks
- 422 responses for empty titles, invalid statuses, missing fields,
  wrong types, null values, unknown fields, broken JSON and invalid IDs
- status filtering and invalid status filters
- database persistence (direct SQL check and a new client)
- isolation between tests
- a safe 500 response for unexpected errors

### How the test database works

`tests/conftest.py` creates a temporary SQLite file before the app is
imported and points the app to it with `TASKMANAGER_DATABASE_URL`.
An automatic fixture deletes all rows before and after each test.
The real database `taskmanager.db` is never used or changed by the tests.
The temporary folder is removed when the test session ends.

---

## GitHub Actions CI

The workflow file is `.github/workflows/tests.yml`.

It runs on every `push` and every `pull_request`. For each Python version in
the matrix (`3.11`, `3.12`, `3.14`) it:

1. Checks out the repository.
2. Sets up Python with `actions/setup-python` and pip caching.
3. Upgrades pip and installs `requirements.txt`.
4. Runs `python -m pytest -q`.

If one test fails, the job fails and GitHub marks the run as failed.
The job runs on `ubuntu-latest` and does not need any secrets.

To see the results on GitHub, open your repository, click the **Actions** tab,
and select the latest **Tests** run.

---

## Code quality notes

- PEP 8 style, clear names, type hints and docstrings.
- The app is split into database, models, schemas, routes and main app.
- Validation uses Pydantic so invalid requests never crash the app.
- Sessions come from one `get_db` dependency and are closed in `finally`.
- No secrets are stored in the code. No TODO placeholders.

---

## License

This project uses the MIT License. See `LICENSE`.
