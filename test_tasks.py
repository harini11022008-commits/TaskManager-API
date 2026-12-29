"""Tests for the task endpoints."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app
from app.models import Task


def _create_task(
    client: TestClient,
    title: str = "Write project README",
    description: str = "Add setup steps and test commands.",
) -> dict:
    """Create a task through the API and return the JSON body."""
    response = client.post(
        "/tasks", json={"title": title, "description": description}
    )
    assert response.status_code == 201
    return response.json()


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_task_returns_201_and_task(
    client: TestClient, sample_payload: dict[str, str]
) -> None:
    """POST /tasks creates a task with status pending and HTTP 201."""
    response = client.post("/tasks", json=sample_payload)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["title"] == sample_payload["title"]
    assert body["description"] == sample_payload["description"]
    assert body["status"] == "pending"
    assert body["created_at"]
    assert body["updated_at"]


def test_create_task_gives_unique_ids(client: TestClient) -> None:
    """Each new task gets a different ID."""
    first = _create_task(client, title="First task")
    second = _create_task(client, title="Second task")

    assert first["id"] != second["id"]


def test_create_task_trims_spaces(client: TestClient) -> None:
    """Leading and trailing spaces are removed from title and description."""
    response = client.post(
        "/tasks",
        json={"title": "  Trim me  ", "description": "  Some details  "},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Trim me"
    assert body["description"] == "Some details"


def test_create_task_description_is_optional(client: TestClient) -> None:
    """A task without a description gets an empty description."""
    response = client.post("/tasks", json={"title": "Only a title"})

    assert response.status_code == 201
    body = response.json()
    assert body["description"] == ""
    assert body["status"] == "pending"


def test_create_task_rejects_empty_title(client: TestClient) -> None:
    """An empty title returns HTTP 422."""
    response = client.post(
        "/tasks", json={"title": "", "description": "No title"}
    )

    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Validation failed."
    assert any(error["field"] == "title" for error in body["errors"])


def test_create_task_rejects_whitespace_title(client: TestClient) -> None:
    """A title with only spaces returns HTTP 422."""
    response = client.post(
        "/tasks", json={"title": "   ", "description": "Blank title"}
    )

    assert response.status_code == 422
    body = response.json()
    assert any(error["field"] == "title" for error in body["errors"])
    assert "Title must not be empty" in body["errors"][0]["message"]


def test_create_task_rejects_missing_title(client: TestClient) -> None:
    """A missing title returns HTTP 422."""
    response = client.post("/tasks", json={"description": "No title field"})

    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Validation failed."
    assert any(error["field"] == "title" for error in body["errors"])


def test_create_task_rejects_empty_body(client: TestClient) -> None:
    """An empty JSON object returns HTTP 422."""
    response = client.post("/tasks", json={})

    assert response.status_code == 422


def test_create_task_rejects_invalid_status_field(client: TestClient) -> None:
    """The create endpoint does not accept a status field."""
    response = client.post(
        "/tasks", json={"title": "New task", "status": "completed"}
    )

    assert response.status_code == 422
    body = response.json()
    assert any(error["field"] == "status" for error in body["errors"])


def test_create_task_rejects_too_long_title(client: TestClient) -> None:
    """A title longer than 200 characters returns HTTP 422."""
    response = client.post("/tasks", json={"title": "a" * 201})

    assert response.status_code == 422


def test_create_task_rejects_too_long_description(client: TestClient) -> None:
    """A description longer than 2000 characters returns HTTP 422."""
    response = client.post(
        "/tasks", json={"title": "Valid title", "description": "a" * 2001}
    )

    assert response.status_code == 422


def test_create_task_rejects_wrong_field_type(client: TestClient) -> None:
    """A non-string title returns HTTP 422."""
    response = client.post("/tasks", json={"title": 12345})

    assert response.status_code == 422


def test_create_task_rejects_invalid_json(client: TestClient) -> None:
    """Broken JSON does not crash the API and returns HTTP 422."""
    response = client.post(
        "/tasks",
        content="{not valid json",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Validation failed."


def test_create_task_rejects_json_list_body(client: TestClient) -> None:
    """A JSON list instead of an object returns HTTP 422."""
    response = client.post("/tasks", json=["not", "an", "object"])

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


def test_get_all_tasks_empty(client: TestClient) -> None:
    """GET /tasks returns an empty list when there are no tasks."""
    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == []


def test_get_all_tasks_returns_all_tasks(client: TestClient) -> None:
    """GET /tasks returns every stored task, sorted by ID."""
    first = _create_task(client, title="First task")
    second = _create_task(client, title="Second task")

    response = client.get("/tasks")

    assert response.status_code == 200
    body = response.json()
    assert [task["id"] for task in body] == [first["id"], second["id"]]
    assert [task["title"] for task in body] == ["First task", "Second task"]


def test_get_task_by_id(client: TestClient) -> None:
    """GET /tasks/{id} returns the requested task."""
    created = _create_task(client, title="Find me")

    response = client.get(f"/tasks/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_nonexistent_task_returns_404(client: TestClient) -> None:
    """GET /tasks/{id} returns HTTP 404 for a missing task."""
    response = client.get("/tasks/9999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task with id 9999 not found."}


@pytest.mark.parametrize("task_id", ["abc", "1.5", "null"])
def test_get_task_with_invalid_id_returns_422(
    client: TestClient, task_id: str
) -> None:
    """A non-integer task ID returns HTTP 422 instead of crashing."""
    response = client.get(f"/tasks/{task_id}")

    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Validation failed."
    assert any(error["field"] == "task_id" for error in body["errors"])


@pytest.mark.parametrize("task_id", [0, -1, 123456])
def test_get_task_with_unknown_numeric_id_returns_404(
    client: TestClient, task_id: int
) -> None:
    """Unknown numeric IDs return HTTP 404."""
    response = client.get(f"/tasks/{task_id}")

    assert response.status_code == 404


def test_list_tasks_rejects_unknown_method(client: TestClient) -> None:
    """PUT /tasks is not allowed and returns HTTP 405."""
    response = client.put("/tasks", json={"title": "No ID"})

    assert response.status_code == 405


# ---------------------------------------------------------------------------
# Status filtering
# ---------------------------------------------------------------------------


def test_filter_tasks_by_status(client: TestClient) -> None:
    """?status= returns only tasks with that status."""
    pending = _create_task(client, title="Pending task")
    done = _create_task(client, title="Done task")
    client.put(f"/tasks/{done['id']}", json={"status": "completed"})
    working = _create_task(client, title="Working task")
    client.put(f"/tasks/{working['id']}", json={"status": "in_progress"})

    pending_response = client.get("/tasks", params={"status": "pending"})
    assert pending_response.status_code == 200
    assert [task["id"] for task in pending_response.json()] == [pending["id"]]

    working_response = client.get("/tasks", params={"status": "in_progress"})
    assert [task["id"] for task in working_response.json()] == [working["id"]]

    done_response = client.get("/tasks", params={"status": "completed"})
    assert [task["id"] for task in done_response.json()] == [done["id"]]


def test_filter_tasks_with_no_matches_returns_empty_list(
    client: TestClient,
) -> None:
    """A valid status with no matching tasks returns an empty list."""
    _create_task(client, title="Pending task")

    response = client.get("/tasks", params={"status": "completed"})

    assert response.status_code == 200
    assert response.json() == []


def test_filter_tasks_with_invalid_status_returns_422(client: TestClient) -> None:
    """An invalid status filter returns HTTP 422."""
    response = client.get("/tasks", params={"status": "archived"})

    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Validation failed."
    assert any(error["field"] == "status" for error in body["errors"])


def test_filter_updates_after_status_change(client: TestClient) -> None:
    """A task moves to another filter group after its status changes."""
    task = _create_task(client, title="Change me")
    client.put(f"/tasks/{task['id']}", json={"status": "completed"})

    pending = client.get("/tasks", params={"status": "pending"}).json()
    completed = client.get("/tasks", params={"status": "completed"}).json()

    assert pending == []
    assert [item["id"] for item in completed] == [task["id"]]


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


def test_update_task_all_fields(client: TestClient) -> None:
    """PUT /tasks/{id} updates title, description and status."""
    task = _create_task(client)

    response = client.put(
        f"/tasks/{task['id']}",
        json={
            "title": "Updated title",
            "description": "Updated description",
            "status": "in_progress",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == task["id"]
    assert body["title"] == "Updated title"
    assert body["description"] == "Updated description"
    assert body["status"] == "in_progress"


def test_update_task_single_field_keeps_other_fields(
    client: TestClient,
) -> None:
    """A partial update changes only the fields that are sent."""
    task = _create_task(client, title="Old title", description="Old details")

    response = client.put(f"/tasks/{task['id']}", json={"title": "New title"})

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New title"
    assert body["description"] == "Old details"
    assert body["status"] == "pending"


def test_update_task_status_only(client: TestClient) -> None:
    """The status can be updated on its own."""
    task = _create_task(client)

    response = client.put(f"/tasks/{task['id']}", json={"status": "completed"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["title"] == task["title"]


def test_update_task_trims_title(client: TestClient) -> None:
    """Spaces around an updated title are removed."""
    task = _create_task(client)

    response = client.put(
        f"/tasks/{task['id']}", json={"title": "  Trimmed title  "}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Trimmed title"


def test_update_task_with_empty_body_keeps_task(client: TestClient) -> None:
    """An empty update body returns the unchanged task."""
    task = _create_task(client)

    response = client.put(f"/tasks/{task['id']}", json={})

    assert response.status_code == 200
    assert response.json() == task


def test_update_task_rejects_empty_title(client: TestClient) -> None:
    """An empty title on update returns HTTP 422."""
    task = _create_task(client)

    response = client.put(f"/tasks/{task['id']}", json={"title": "   "})

    assert response.status_code == 422
    body = response.json()
    assert any(error["field"] == "title" for error in body["errors"])


def test_update_task_rejects_invalid_status(client: TestClient) -> None:
    """An invalid status on update returns HTTP 422."""
    task = _create_task(client)

    response = client.put(f"/tasks/{task['id']}", json={"status": "archived"})

    assert response.status_code == 422
    body = response.json()
    assert any(error["field"] == "status" for error in body["errors"])


def test_update_task_rejects_null_field(client: TestClient) -> None:
    """A field with a null value returns HTTP 422."""
    task = _create_task(client)

    response = client.put(f"/tasks/{task['id']}", json={"title": None})

    assert response.status_code == 422


def test_update_task_rejects_unknown_field(client: TestClient) -> None:
    """An unknown field on update returns HTTP 422."""
    task = _create_task(client)

    response = client.put(f"/tasks/{task['id']}", json={"priority": "high"})

    assert response.status_code == 422


def test_update_nonexistent_task_returns_404(client: TestClient) -> None:
    """PUT /tasks/{id} returns HTTP 404 for a missing task."""
    response = client.put("/tasks/9999", json={"title": "No task here"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Task with id 9999 not found."}


def test_update_task_with_invalid_id_returns_422(client: TestClient) -> None:
    """A non-integer ID on update returns HTTP 422."""
    response = client.put("/tasks/abc", json={"title": "Invalid ID"})

    assert response.status_code == 422


def test_update_does_not_change_database_on_invalid_input(
    client: TestClient, db_session: Session
) -> None:
    """A rejected update leaves the stored task unchanged."""
    task = _create_task(client, title="Keep my title")

    client.put(f"/tasks/{task['id']}", json={"status": "wrong"})

    stored = db_session.get(Task, task["id"])
    assert stored is not None
    assert stored.title == "Keep my title"
    assert stored.status == "pending"


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_task_returns_success(client: TestClient) -> None:
    """DELETE /tasks/{id} removes the task and returns HTTP 200."""
    task = _create_task(client)

    response = client.delete(f"/tasks/{task['id']}")

    assert response.status_code == 200
    assert response.json() == {
        "detail": "Task deleted successfully.",
        "task_id": task["id"],
    }


def test_deleted_task_is_gone(client: TestClient) -> None:
    """A deleted task can no longer be read."""
    task = _create_task(client)

    client.delete(f"/tasks/{task['id']}")
    response = client.get(f"/tasks/{task['id']}")

    assert response.status_code == 404


def test_delete_nonexistent_task_returns_404(client: TestClient) -> None:
    """DELETE /tasks/{id} returns HTTP 404 for a missing task."""
    response = client.delete("/tasks/9999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task with id 9999 not found."}


def test_delete_task_twice_returns_404_on_second_call(
    client: TestClient,
) -> None:
    """Deleting the same task twice returns HTTP 404 the second time."""
    task = _create_task(client)

    first = client.delete(f"/tasks/{task['id']}")
    second = client.delete(f"/tasks/{task['id']}")

    assert first.status_code == 200
    assert second.status_code == 404


def test_delete_task_with_invalid_id_returns_422(client: TestClient) -> None:
    """A non-integer ID on delete returns HTTP 422."""
    response = client.delete("/tasks/abc")

    assert response.status_code == 422


def test_delete_removes_only_selected_task(client: TestClient) -> None:
    """Deleting one task keeps the other tasks."""
    keep = _create_task(client, title="Keep this task")
    remove = _create_task(client, title="Remove this task")

    client.delete(f"/tasks/{remove['id']}")
    response = client.get("/tasks")

    assert [task["id"] for task in response.json()] == [keep["id"]]


# ---------------------------------------------------------------------------
# Persistence, isolation and unexpected errors
# ---------------------------------------------------------------------------


def test_task_is_stored_in_sqlite(
    client: TestClient, db_session: Session, sample_payload: dict[str, str]
) -> None:
    """A created task is written to the SQLite database."""
    created = _create_task(
        client, title=sample_payload["title"], description=sample_payload["description"]
    )

    stored = db_session.get(Task, created["id"])

    assert stored is not None
    assert stored.title == sample_payload["title"]
    assert stored.description == sample_payload["description"]
    assert stored.status == "pending"


def test_task_persists_across_new_client(
    client: TestClient, sample_payload: dict[str, str]
) -> None:
    """A task is still available after the application starts again."""
    created = _create_task(
        client, title=sample_payload["title"], description=sample_payload["description"]
    )

    with TestClient(app) as fresh_client:
        response = fresh_client.get(f"/tasks/{created['id']}")

    assert response.status_code == 200
    assert response.json()["title"] == sample_payload["title"]


def test_created_data_is_removed_after_each_test(
    client: TestClient,
) -> None:
    """A test starts with a clean database, even after earlier tests ran."""
    first = client.get("/tasks")
    _create_task(client, title="Temporary task")
    second = client.get("/tasks")

    assert first.json() == []
    assert len(second.json()) == 1


def test_unexpected_error_returns_safe_500_response(
    client: TestClient,
) -> None:
    """Internal errors return HTTP 500 without traceback details."""

    def broken_db() -> Generator[Session, None, None]:
        raise RuntimeError("Simulated database failure")
        yield  # pragma: no cover

    app.dependency_overrides[get_db] = broken_db
    try:
        with TestClient(app, raise_server_exceptions=False) as safe_client:
            response = safe_client.get("/tasks")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    assert "Traceback" not in response.text
    assert "Simulated database failure" not in response.text
