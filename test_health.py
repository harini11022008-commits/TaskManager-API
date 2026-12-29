"""Tests for the health endpoint and general routing behavior."""

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    """GET /health returns HTTP 200 and a status field."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_json(client: TestClient) -> None:
    """GET /health returns a JSON content type."""
    response = client.get("/health")

    assert response.headers["content-type"].startswith("application/json")


def test_health_rejects_post(client: TestClient) -> None:
    """POST /health is not allowed and returns HTTP 405."""
    response = client.post("/health")

    assert response.status_code == 405


def test_unknown_route_returns_404(client: TestClient) -> None:
    """An unknown path returns HTTP 404 with a JSON body."""
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert "detail" in response.json()


def test_openapi_schema_lists_main_routes(client: TestClient) -> None:
    """The OpenAPI schema includes health and task routes."""
    response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health" in paths
    assert "/tasks" in paths
    assert "/tasks/{task_id}" in paths


def test_docs_page_opens(client: TestClient) -> None:
    """The Swagger UI page is served at /docs."""
    response = client.get("/docs")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
