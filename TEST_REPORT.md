# Test Report – TaskManager API

## Environment

| Item | Value |
| --- | --- |
| Date of run | 2026-12-29 |
| Operating system | Windows (Git Bash) |
| Python | 3.14.6 |
| Pytest | 9.2.0 |
| FastAPI | 0.170.2 |
| Pydantic | 2.14.4 |
| SQLAlchemy | 2.1.10 |
| Uvicorn | 0.58.0 |
| HTTPX | 0.29.0 |

Dependencies were installed in a local virtual environment (`.venv`) from
`requirements.txt`. The virtual environment is not part of the ZIP file.

## Test command

```bash
python -m pytest -q
```

## Results

| Metric | Count |
| --- | --- |
| Tests collected | 57 |
| Passed | 57 |
| Failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Warnings | 1 |
| Time | 1.34 s |
| Exit code | 0 |

Pytest output from the final run:

```text
.........................................................                [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  ...\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
57 passed, 1 warning in 1.34s
```

The warning comes from the installed Starlette version. It recommends a
package called `httpx2` instead of `httpx` for the test client. FastAPI's
`TestClient` and all tests still work. No warning is suppressed in the project.

## Tests per file

| File | Tests collected |
| --- | --- |
| `tests/test_health.py` | 6 |
| `tests/test_tasks.py` | 51 |
| **Total** | **57** |

`tests/test_tasks.py` includes parametrized tests, so the collected count
is larger than the number of test functions.

## Required test coverage

| # | Required test area | Covered by |
| --- | --- | --- |
| 1 | Health endpoint | `test_health.py`: `test_health_returns_ok`, `test_health_returns_json`, `test_health_rejects_post` |
| 2 | Creating a valid task | `test_create_task_returns_201_and_task`, `test_create_task_gives_unique_ids`, `test_create_task_trims_spaces`, `test_create_task_description_is_optional` |
| 3 | Getting all tasks | `test_get_all_tasks_empty`, `test_get_all_tasks_returns_all_tasks` |
| 4 | Getting a task by ID | `test_get_task_by_id` |
| 5 | Updating an existing task | `test_update_task_all_fields`, `test_update_task_single_field_keeps_other_fields`, `test_update_task_status_only`, `test_update_task_trims_title`, `test_update_task_with_empty_body_keeps_task` |
| 6 | Deleting an existing task | `test_delete_task_returns_success`, `test_deleted_task_is_gone`, `test_delete_removes_only_selected_task` |
| 7 | Getting a nonexistent task | `test_get_nonexistent_task_returns_404`, `test_get_task_with_unknown_numeric_id_returns_404` |
| 8 | Updating a nonexistent task | `test_update_nonexistent_task_returns_404` |
| 9 | Deleting a nonexistent task | `test_delete_nonexistent_task_returns_404`, `test_delete_task_twice_returns_404_on_second_call` |
| 10 | Empty title validation | `test_create_task_rejects_empty_title`, `test_create_task_rejects_whitespace_title`, `test_update_task_rejects_empty_title` |
| 11 | Invalid status validation | `test_update_task_rejects_invalid_status`, `test_create_task_rejects_invalid_status_field`, `test_filter_tasks_with_invalid_status_returns_422` |
| 12 | Missing required fields | `test_create_task_rejects_missing_title`, `test_create_task_rejects_empty_body` |
| 13 | Status filtering | `test_filter_tasks_by_status`, `test_filter_tasks_with_no_matches_returns_empty_list`, `test_filter_updates_after_status_change` |
| 14 | Database persistence | `test_task_is_stored_in_sqlite`, `test_task_persists_across_new_client` |
| 15 | Isolation between tests | `clean_database` autouse fixture in `conftest.py`, checked by `test_created_data_is_removed_after_each_test` |

Additional edge cases that were tested:

- wrong field types, null values, unknown fields
- title and description length limits
- broken JSON and JSON list bodies
- non-integer IDs on GET, PUT and DELETE
- unknown method on `/health`, `/tasks`
- unknown route returns 404
- `/openapi.json` lists the main routes and `/docs` returns HTML
- rejected update does not change the stored task
- unexpected error returns HTTP 500 with a safe JSON message and no traceback

## Test database check

After the test run, I checked the project folder:

- `taskmanager.db` (the real application database) does not exist. Tests did
  not create or change it.
- No temporary test database folder was left in the project folder.
- Test data lives only in a temporary folder outside the project and is
  removed after the session.

## Live API verification

I started the real server with the default database:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8123
```

Then I sent real HTTP requests with `curl`. Results:

| Check | Result |
| --- | --- |
| `GET /health` | `200`, body `{"status":"ok"}` |
| `GET /docs` | `200`, `text/html`, title `TaskManager API - Swagger UI` |
| `GET /openapi.json` | `200` |
| `POST /tasks` (with description) | `201`, `id` 1, status `pending` |
| `POST /tasks` (title only) | `201`, `id` 2, description `""` |
| `GET /tasks` | `200`, both tasks in ID order |
| `GET /tasks/1` | `200`, correct task |
| `PUT /tasks/1` (title and status) | `200`, updated title, status `completed`, new `updated_at` |
| `GET /tasks?status=completed` | `200`, only task 1 |
| `POST /tasks` with empty title | `422`, field `title`, message `Title must not be empty or whitespace.` |
| `POST /tasks` without title | `422`, field `title`, message `Field required` |
| `PUT /tasks/1` with bad status | `422`, field `status` |
| `GET /tasks?status=bad` | `422`, field `status` |
| `GET /tasks/abc` | `422`, field `task_id` |
| `GET /tasks/999` | `404`, `Task with id 999 not found.` |
| `PUT /tasks/999` | `404`, `Task with id 999 not found.` |
| `DELETE /tasks/999` | `404`, `Task with id 999 not found.` |
| `POST /tasks` with broken JSON | `422`, safe validation message |
| `DELETE /tasks/2` | `200`, `Task deleted successfully.` |
| `GET /tasks` after delete | `200`, only task 1 |

The server log showed the expected status code for each request and no
unexpected errors. After this check, I stopped the server and deleted the
local `taskmanager.db` so it is not in the ZIP.

## Configuration checks

- `pyproject.toml` was parsed with Python's `tomllib`. It is valid TOML with
  project name `taskmanager-api`, version `1.0.0`, and `requires-python >=3.11`.
- `.github/workflows/tests.yml` was parsed with PyYAML. It has the triggers
  `push` and `pull_request`, one job `test`, and the steps: checkout, set up
  Python, install dependencies, run tests.
- Package metadata shows the pinned versions need Python 3.10 or 3.11 and
  newer, so the CI matrix (`3.11`, `3.12`, `3.14`) uses supported versions.

## Limitations and not verified

- The tests ran on **Python 3.14.6 on Windows only**. Python 3.11 and 3.12 on
  Linux were not run in this environment. The CI workflow will run them on
  GitHub after the code is pushed.
- The GitHub Actions workflow was checked for syntax and content only. It has
  not run on GitHub yet because nothing was pushed.
- SQLite is good for local use and internship tasks. It is not a database
  for large production traffic.
- The API has no user accounts or login. The task specification does not ask
  for them.
- Timestamps are stored in UTC. SQLite returns them without a timezone suffix.
